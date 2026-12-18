import utime
from machine import Pin

import wifi_manager
import audio_out
import ai_client
import storyteller
import tts_stream
import web_server
import display
import lang
import commands
import config

# ── optional hardware ────────────────────────────────────────────────────────
if config.ENABLE_MOTORS:
    import motors
    _motors = motors.Motors()
else:
    _motors = None

if config.ENABLE_SERVOS:
    import servos
    _servos = servos.Servos()
else:
    _servos = None

if config.ENABLE_DISTANCE:
    import distance

_follower = None
if config.ENABLE_DISTANCE and config.ENABLE_FOLLOW and _motors:
    import follow
    _follower = follow.Follower(_motors, _servos)

_button  = Pin(config.BUTTON_PIN, Pin.IN, Pin.PULL_UP)
_history = []
_mic     = None   # global mic — deinited during playback, reinited after

# Imported only when listening is enabled: with ENABLE_MIC off the I2S driver
# and its buffers are dead weight on a board this tight for RAM.
if config.ENABLE_MIC:
    import audio_in


def _mic_on():
    global _mic
    if not config.ENABLE_MIC:
        return
    if _mic is None:
        _mic = audio_in.make_mic()


def _mic_off():
    global _mic
    if _mic is not None:
        _mic.deinit()
        _mic = None


def _mic_flush(ms):
    """Drop whatever the mic picked up while Wall-E was talking.

    No-op with ENABLE_MIC off — the call sites are all in `finally` blocks
    around playback, so they must stay harmless rather than be deleted.
    """
    if config.ENABLE_MIC and _mic is not None:
        audio_in.flush(_mic, ms=ms)


# ── helpers ──────────────────────────────────────────────────────────────────
def _avoid():
    if not _motors:
        return
    _motors.stop()
    utime.sleep_ms(200)
    _motors.backward()
    utime.sleep_ms(600)
    _motors.turn_right()
    utime.sleep_ms(500)
    _motors.stop()


_last_blocked = [None]   # None, not 0 — ticks_ms() can legitimately BE 0


def _say_blocked(cm):
    """Warn about the obstacle that just stopped a forward command."""
    now = utime.ticks_ms()
    if (_last_blocked[0] is not None
            and utime.ticks_diff(now, _last_blocked[0]) < config.BLOCKED_SPEAK_MS):
        return                      # already said it — the guard fires every tick
    _last_blocked[0] = now
    print("Blocked at", cm, "cm")
    _speak(lang.phrase("BLOCKED_PHRASE"))


def _guard_forward():
    """Stop the tracks if something gets close while forward is held.

    Runs continuously rather than as a check when the button is pressed: a
    pre-flight check refuses to move at all on a single wild reading, and does
    nothing about an obstacle that appears once Wall-E is already rolling.
    """
    if not (_motors and config.ENABLE_DISTANCE and config.ENABLE_FORWARD_GUARD):
        return
    # Manual web driving (pad, buttons, keyboard) is the driver's call: no
    # automatic stop there unless switched back on. Voice drives keep their guard.
    if not getattr(config, "FORWARD_GUARD_MANUAL", False):
        return
    if not web_server.driving_forward():
        return

    cm = distance.read_cm_median()
    web_server.set_distance(cm)
    if cm is None or cm >= config.DIST_OBSTACLE_CM:
        return

    print("Forward blocked at", int(cm), "cm")
    _motors.stop()
    if _servos:
        _servos.stop_driving()
    web_server.clear_driving()
    web_server.set_status(web_server.S_BLOCKED)
    _say_blocked(int(cm))
    # speaking blocks this loop for seconds — a forward press landing during the
    # announcement would have driven unguarded, so drop it again on the way out
    _motors.stop()
    web_server.clear_driving()
    # _say_blocked stays quiet when it spoke a moment ago: without this the
    # status (and STOP! on the OLED) stuck long after the way was clear
    web_server.set_status(web_server.S_READY)


def _full_stop():
    """Any Stop button — halt motion, dance, speech, follow, and dialog or
    command listening. The web thread has already cut the audio and motors;
    this finishes the job on the main thread. He then waits for a button."""
    web_server.clear_driving()
    web_server.set_dialog(False)
    if _motors:
        _motors.cancel_dance()
        _motors.stop()
    if _servos:
        _servos.cancel_dance()
    _stop_dance_flag[0] = True
    if _follower and _follower.active:
        _set_follow(False)
    if _servos:
        _servos.reset()


def _set_follow(on):
    """Web UI toggled follow mode. Announces himself before starting the hunt."""
    if not _follower:
        return
    web_server.set_follow(on)
    if on:
        web_server.set_status(web_server.S_SPEAKING, "follow mode on")
        _speak(lang.phrase("FOLLOW_GREETING"))
        _follower.start()
        print("Follow: on")
    else:
        _follower.stop()
        print("Follow: off")


def _speak(text):
    """Deinit mic, play TTS, reinit mic with flush."""
    import gc
    gc.collect()
    storyteller.reset()     # clear a previous Stop, or this phrase is cut at once
    _mic_off()
    if _servos:
        _servos.start_talking()
    try:
        for attempt in range(2):
            try:
                tts_stream.speak_stream(text)
                break
            except Exception as e:
                print("TTS error attempt", attempt + 1, ":", e)
    finally:
        if _servos:
            _servos.stop_talking()
        utime.sleep_ms(100)
        _mic_on()
        _mic_flush(config.MIC_FLUSH_MS)


def _say_reply(text):
    """Speak a GPT reply — chunked, so long tales and songs play in full."""
    _mic_off()
    if _servos:
        _servos.start_talking()
    try:
        storyteller.tell_text(text)
    finally:
        if _servos:
            _servos.stop_talking()
        utime.sleep_ms(100)
        _mic_on()
        _mic_flush(config.MIC_FLUSH_MS)


def _stop_requested(ws):
    p = ws.peek_pending() if ws else None
    return bool(p) and p[0] == "stop"


def _talk(ws=None, in_dialog=False, cmd_mode=False):
    """Listen once, answer, and carry out any command in the answer.

    Returns True if someone spoke (the dialog keeps going), False on silence.
    """
    global _history

    if not config.ENABLE_MIC:
        print("Mic disabled (config.ENABLE_MIC) — ignoring listen request")
        return False

    print("Listening...")
    tag = "commands" if cmd_mode else ("dialog" if in_dialog else None)
    web_server.set_status(web_server.S_LISTENING, tag)
    if _servos:
        _servos.neck.write(60)
    # commands are short — stop listening sooner after the user goes quiet
    wav = audio_in.record_vad(_mic, config.CMD_SILENCE_MS if cmd_mode else None,
                              (lambda: ws.peek_pending() is not None) if ws else None)
    if _servos:
        _servos.neck.write(config.SERVO_NECK_CENTER)
    if wav is None:
        return False

    print("Transcribing...")
    web_server.set_status(web_server.S_THINKING, "hearing you")
    t0 = utime.ticks_ms()               # [T] lines: per-stage latency, for tuning
    try:
        text = ai_client.transcribe(wav)
    except Exception as e:
        print("STT error:", e)
        return False
    print("You said:", repr(text), " [T] stt",
          utime.ticks_diff(utime.ticks_ms(), t0), "ms")
    if commands.is_noise(text):
        print("Ignored: looks like noise, not speech")
        return False
    lang.note(text)                     # fixed lines follow the language spoken

    if _stop_requested(ws):
        return True                     # Stop pressed while he was listening
    # fast path: plain short commands skip GPT and move straight away
    steps = commands.quick(text)
    if steps:
        print("Quick command:", [st["action"] for st in steps],
              " [T] speech end -> motion", utime.ticks_diff(utime.ticks_ms(), t0), "ms")
        _remember(text, "(doing: " + ", ".join(st["action"] for st in steps) + ")")
        _run_steps(ws, steps)
        return True

    print("Thinking...")
    web_server.set_status(web_server.S_THINKING)
    if _servos:
        _servos.neck.write(120)
    try:
        reply, say, _history, steps = ai_client.chat_tools(
            text, _history, commands.TOOLS,
            commands.SYSTEM_EXTRA + (commands.CMD_EXTRA if cmd_mode else ""),
            force_tool=cmd_mode)
        _trim_history()
    except Exception as e:
        print("LLM error:", e)
        return True
    finally:
        if _servos:
            _servos.neck.write(config.SERVO_NECK_CENTER)

    if _stop_requested(ws):
        return True                     # Stop pressed while he was thinking
    steps = commands.clean(steps)
    physical = [st for st in steps if st["action"] != "end_dialog"]
    print("Wall-E reply:", repr(reply[:80]), "steps:", steps,
          " [T] speech end -> answer", utime.ticks_diff(utime.ticks_ms(), t0), "ms")

    # act first — the motion is the acknowledgement; the "Їду!" line would
    # cost a whole TTS round trip before the tracks even start
    if physical:
        _run_steps(ws, physical)
        if _stop_requested(ws):
            return True                 # Stop during the moves — say nothing after
    else:
        reply = reply or say
    if cmd_mode and physical:
        reply = ""                    # command mode: do it, don't talk about it
    if reply:
        web_server.set_status(web_server.S_SPEAKING, tag)
        _say_reply(reply)
    if len(physical) != len(steps):
        web_server.set_dialog(False)          # end_dialog — after the goodbye
    if _servos:
        _servos.reset()
    return True


def _remember(user_text, assistant_text):
    _history.append({"role": "user", "content": user_text})
    _history.append({"role": "assistant", "content": assistant_text})
    _trim_history()


def _trim_history():
    global _history
    if len(_history) > config.DIALOG_HISTORY:
        _history = _history[-config.DIALOG_HISTORY:]


# ── voice commands ───────────────────────────────────────────────────────────
def _drive_for(ws, action, ms):
    """Drive for `ms`, stopping early on /stop or an obstacle ahead."""
    if not _motors:
        return
    full, turn = web_server.speeds()
    guard = (action == "forward" and config.ENABLE_DISTANCE
             and config.ENABLE_FORWARD_GUARD)
    if guard:
        cm = distance.read_cm_median()
        if cm is not None and cm < config.DIST_OBSTACLE_CM:
            _say_blocked(int(cm))
            return
    web_server.set_status(web_server.S_DRIVING, action)
    if action == "forward":
        _motors.forward(full)
        if _servos:
            _servos.start_driving()
    elif action == "backward":
        _motors.backward(full)
    elif action == "left":
        _motors.turn_left(turn)
    elif action == "right":
        _motors.turn_right(turn)
    end = utime.ticks_add(utime.ticks_ms(), ms)
    blocked = None
    try:
        while utime.ticks_diff(end, utime.ticks_ms()) > 0:
            if _stop_requested(ws):
                break
            if guard:
                cm = distance.read_cm()
                if cm is not None and cm < config.DIST_OBSTACLE_CM:
                    blocked = cm
                    break
            utime.sleep_ms(40)
    finally:
        _motors.stop()
        if _servos:
            _servos.stop_driving()
    if blocked is not None:
        web_server.set_status(web_server.S_BLOCKED)
        _say_blocked(int(blocked))
        web_server.set_status(web_server.S_READY)


def _run_steps(ws, steps):
    c = config.SERVO_NECK_CENTER
    for st in steps:
        if _stop_requested(ws):
            return
        a = st["action"]
        print("Command:", a)
        if a in ("forward", "backward", "left", "right"):
            _drive_for(ws, a, st["ms"])
        elif a == "stop":
            _full_stop()
        elif a in ("head_left", "head_right", "head_center") and _servos:
            t = getattr(config, "SERVO_NECK_TURN", 80)   # same as the web ← / →
            _servos.neck.write(c + t if a == "head_left" else
                               c - t if a == "head_right" else c)
            utime.sleep_ms(400)
        elif a == "dance":
            _run_dance(ws, config.VOICE_DANCE_S * 1000)
        elif a in ("tale", "song"):
            _web_on_content(a, st["key"], web_server.set_status)
        elif a == "follow_on":
            _set_follow(True)
        elif a == "follow_off":
            _set_follow(False)
        elif a == "end_dialog":
            web_server.set_dialog(False)


def _dialog(ws):
    """Hands-free listening: keep listening after each answer until the user
    goes quiet, says goodbye, or presses Stop in the UI.

    Two modes, picked in the UI: "talk" is free conversation, "cmd" treats
    every phrase as an order and just carries it out.
    """
    cmd = web_server.dialog_mode() == "cmd"
    tag = "commands" if cmd else "dialog"
    print("Dialog: on, mode", "cmd" if cmd else "talk")
    web_server.set_status(web_server.S_SPEAKING, tag)
    _speak(lang.phrase("CMD_GREETING" if cmd else "DIALOG_GREETING"))
    silent = 0
    while web_server.dialog_active():
        p = ws.pop_pending()
        if p:
            if p[0] == "dialog":                  # switched Діалог <-> Команди
                now_cmd = web_server.dialog_mode() == "cmd"
                if now_cmd != cmd:
                    cmd = now_cmd
                    tag = "commands" if cmd else "dialog"
                    _speak(lang.phrase("CMD_GREETING" if cmd else "DIALOG_GREETING"))
            else:
                _dispatch(ws, p)                  # Stop or another button: do it,
            silent = 0                            # then go back to listening
            continue
        limit = config.CMD_MAX_SILENCE if cmd else config.DIALOG_MAX_SILENCE
        if _talk(ws, in_dialog=True, cmd_mode=cmd):
            silent = 0
        elif ws.peek_pending():
            continue                              # cut short by a button, not silence
        else:
            silent += 1
            if silent >= limit:
                web_server.set_status(web_server.S_SPEAKING, tag)
                _speak(lang.phrase("DIALOG_BYE"))
                break
    web_server.set_dialog(False)
    if _follower:
        _follower.pause()
    print("Dialog: off")


# ── button dispatch ──────────────────────────────────────────────────────────
def _dispatch(ws, pending):
    """Run one action queued by the web page. Used both when idle and inside
    dialog mode, so a button works at any time — not only between dialogs."""
    kind = pending[0]
    if kind == "trigger":
        _talk(ws)
        if _follower:
            _follower.pause()
    elif kind == "dialog":
        _dialog(ws)
    elif kind == "stop":
        _full_stop()
    elif kind == "content":
        _, what, key = pending
        _web_on_content(what, key, web_server.set_status)
    elif kind == "disco":
        web_server.set_status(web_server.S_DISCO)
        _disco(ws)
    elif kind == "stopdance":
        _stop_dance_flag[0] = True
        return
    elif kind == "follow":
        _set_follow(pending[1])
    elif kind == "say":
        web_server.set_status(web_server.S_SPEAKING, "say")
        print("Say:", pending[1])
        _say_reply(pending[1])
    ws.ready()


# ── conversation loop ────────────────────────────────────────────────────────
def _converse(ws, duration_ms=86400000):
    global _history
    _history = []
    deadline = utime.ticks_add(utime.ticks_ms(), duration_ms)
    print("Ready. Press BOOT or use web UI.")
    utime.sleep_ms(1000)  # ignore spurious button press during boot

    while utime.ticks_diff(deadline, utime.ticks_ms()) > 0:
        pending = ws.pop_pending()
        if pending:
            _dispatch(ws, pending)

        _guard_forward()

        if _follower and _follower.active:
            # let the web UI drive without follow mode fighting the controls
            if web_server.manual_drive_recent(config.FOLLOW_MANUAL_MS):
                _follower.pause()
            else:
                # no `continue` — pulses are short, so keep polling the button
                _follower.update()
                if _follower.take_found():
                    _motors.stop()          # don't roll on while he talks
                    web_server.set_status(web_server.S_SPEAKING, "found you!")
                    _speak(lang.phrase("FOLLOW_FOUND_PHRASE"))
                    # the hunt is over — stop, centre the head, untoggle the UI
                    if getattr(config, "FOLLOW_STOP_ON_FOUND", True):
                        _set_follow(False)
                    ws.ready()
        elif not _follower and config.ENABLE_DISTANCE and distance.is_obstacle():
            _avoid()
            continue

        # BOOT button only ever triggered listening, so it goes quiet with the mic
        if config.ENABLE_MIC and _button.value() == 0:
            utime.sleep_ms(50)
            if _button.value() == 0:
                while _button.value() == 0:
                    utime.sleep_ms(10)
                _talk(ws)
                if _follower:
                    _follower.pause()
                ws.ready()

        utime.sleep_ms(50)

    _history = []
    _mic_off()
    if _servos:
        _servos.reset()


# ── dance / disco ────────────────────────────────────────────────────────────
_SONG_DURATION_MS = 210000
_stop_dance_flag = [False]

def _run_dance(ws, duration_ms=None):
    _stop_dance_flag[0] = False
    web_server.set_status(web_server.S_DISCO)
    if _motors: _motors.start_dancing()
    if _servos: _servos.start_dancing()
    print("Dancing...")
    deadline = utime.ticks_add(utime.ticks_ms(), duration_ms or _SONG_DURATION_MS)
    try:
        while utime.ticks_diff(deadline, utime.ticks_ms()) > 0:
            # Any button ends the dance. Only "stopdance" is consumed here;
            # anything else (Stop, a tale, …) stays queued for the caller, so
            # it is carried out instead of being silently dropped.
            p = ws.peek_pending()
            if p:
                if p[0] == "stopdance":
                    ws.pop_pending()
                break
            utime.sleep_ms(200)
    finally:
        if _motors: _motors.stop_dancing()
        if _servos: _servos.stop_dancing()
        utime.sleep_ms(300)
        _mic_off()
        _mic_on()
        _mic_flush(config.MIC_FLUSH_MS)
        print("Dance done")

def _disco(ws):
    _run_dance(ws)
    if ws.peek_pending():
        return                          # cut short by a button — skip the outro
    web_server.set_status(web_server.S_THINKING, "how did I do?")
    try:
        outro, _ = ai_client.chat(
            "You are Wall-E and you just finished dancing. Ask the person how they "
            "liked your dance moves. One short sentence, plain text, in "
            + ("English." if lang.current() == "en" else "Ukrainian."),
            []
        )
    except Exception:
        outro = lang.phrase("DANCE_OUTRO")
    web_server.set_status(web_server.S_SPEAKING, "how did I do?")
    _speak(outro)


# ── web handlers ─────────────────────────────────────────────────────────────
def _web_on_content(kind, key, status_fn):
    """Tell a tale / sing a song from its text file, word for word.

    Used to ask GPT to "tell the tale" — it improvised a different, shorter
    version every time. Now the file is the script and GPT is not involved;
    only the voice (TTS) is generated, with expressive storyteller direction.
    """
    folder = "/tales/" if kind == "tale" else "/songs/"
    path = folder + (key or "") + ".txt"
    name = (key or kind).replace("_", " ")     # ASCII key — the OLED has no Cyrillic
    status_fn(web_server.S_TALE if kind == "tale" else web_server.S_SONG, name)
    style = (config.TALE_TTS_MODEL, config.TALE_VOICE,
             config.TALE_STYLE if kind == "tale" else config.SONG_STYLE)
    _mic_off()
    if _servos:
        _servos.start_talking()
    try:
        storyteller.tell(path, style)
    finally:
        if _servos:
            _servos.stop_talking()
        utime.sleep_ms(100)
        _mic_on()
        _mic_flush(config.MIC_FLUSH_MS)


# ── boot ─────────────────────────────────────────────────────────────────────
# Boot facts — a fixed, checked list rather than asking GPT: it confidently
# produced "Tesla invented alternating current", and a demo robot announcing
# a wrong "well-known fact" is worse than a repeated one. Also boots ~3 s faster.
_FACTS = (
    "Майкл Фарадей у 1831 році відкрив електромагнітну індукцію — на ній досі працюють генератори всіх електростанцій.",
    "Ісаак Ньютон пропустив сонячне світло крізь призму і показав, що біле світло — це суміш усіх кольорів веселки.",
    "Альберт Ейнштейн отримав Нобелівську премію не за теорію відносності, а за пояснення фотоефекту.",
    "Георг Ом у 1827 році встановив, що струм у провіднику пропорційний напрузі. Це закон Ома, з нього починається вся електроніка.",
    "Алессандро Вольта у 1800 році зібрав першу електричну батарею, вольтів стовп. На його честь названо одиницю напруги — вольт.",
    "Джеймс Клерк Максвелл передбачив, що світло — це електромагнітна хвиля, ще до того, як хтось зміг це перевірити.",
    "Генріх Герц наприкінці 1880-х першим отримав і зловив радіохвилі. На його честь одиниця частоти називається герц.",
    "Транзистор винайшли в 1947 році Бардін, Браттейн і Шоклі. Сьогодні в одному процесорі їх мільярди.",
    "Марія Склодовська-Кюрі — перша людина, яка отримала дві Нобелівські премії: з фізики і з хімії.",
    "Галілео Галілей у 1610 році в саморобний телескоп відкрив чотири найбільші супутники Юпітера.",
    "Ернест Резерфорд у 1911 році відкрив атомне ядро і показав, що атом майже повністю порожній.",
    "Ганс Крістіан Ерстед у 1820 році помітив, що струм у дроті відхиляє стрілку компаса. Так народився електромагнетизм.",
    "Нікола Тесла створив асинхронний двигун змінного струму. Такі двигуни досі крутять більшість верстатів на заводах.",
    "Оле Ремер у 1676 році першим виміряв, що світло має скінченну швидкість, спостерігаючи за супутниками Юпітера.",
    "Вільгельм Рентген у 1895 році відкрив рентгенівські промені і став першим лауреатом Нобелівської премії з фізики.",
    "Нільс Бор у 1913 році запропонував модель атома, де електрони рухаються лише певними дозволеними орбітами.",
    "Андре-Марі Ампер описав, як притягуються і відштовхуються провідники зі струмом. Його ім'ям названо одиницю сили струму.",
    "Ейнштейн показав, що маса й енергія пов'язані формулою E дорівнює m c квадрат. Саме тому світять зорі.",
    "Світло від Сонця летить до Землі приблизно вісім хвилин. Тож ми завжди бачимо Сонце таким, яким воно було вісім хвилин тому.",
    "Бенджамін Франклін своїм дослідом з повітряним змієм показав, що блискавка — це електрика, і винайшов громовідвід.",
)


def _print_reset_cause():
    """Say why the board last restarted.

    A brownout (motor current sagging the 3.3 V rail) looks identical to a
    crash from the outside — the power LED does not visibly flicker during a
    dip lasting a few milliseconds. This distinguishes them.
    """
    import machine
    rc = machine.reset_cause()
    names = []
    for n in ("PWRON_RESET", "HARD_RESET", "WDT_RESET", "DEEPSLEEP_RESET",
              "SOFT_RESET", "BROWNOUT_RESET"):
        if hasattr(machine, n) and getattr(machine, n) == rc:
            names.append(n)
    print("Reset cause:", rc, names or "(unmapped — see esp_reset_reason_t)")
    return names[0] if names else str(rc)


def main():
    cause = _print_reset_cause()
    display.start(_follower)
    if config.ENABLE_DISTANCE:
        try:
            distance.start_monitor(skip=lambda: bool(_follower and _follower.active),
                                   on_reading=web_server.set_distance)
        except Exception as e:
            print("[DIST] monitor not started:", e)
    try:
        import led
        led.start()          # on-board RGB LED pulses while he talks
    except Exception as e:
        print("[LED] not available:", e)
    # a brownout is invisible on the power LED — put it where it can be seen
    display.boot("booting", "BROWNOUT reset!" if cause == "BROWNOUT_RESET" else None)
    print("Wall-E booting... (7s upload window)")
    utime.sleep(7)
    try:
        import camera
        camera.start()       # answers the camera's "WIFI?" (NOWIFI until we are on)
    except Exception as e:
        print("[CAM] not available:", e)
    display.boot("WiFi...", "searching")
    if not wifi_manager.connect():
        _setup_mode()
        return
    ip = wifi_manager.ip()
    print("WiFi OK —", ip, wifi_manager.ssid())
    try:
        import camera
        camera.wifi_changed()    # hand the camera our network right away
    except Exception as e:
        print("[CAM]", e)
    print("Web UI: http://" + ip)

    _ws = web_server.WebServer(_motors, None, None, servos=_servos)
    _ws.start()

    _mic_on()
    print("Ready. Open http://" + wifi_manager.ip())
    display.boot("hello!", ip)
    import os
    greeting = "Воллі тута! " + _FACTS[os.urandom(1)[0] % len(_FACTS)]
    print("Speaking greeting...")
    _speak(greeting)
    print("Greeting done")
    display.boot(None)
    _converse(_ws)


def _setup_mode():
    """No known Wi-Fi in reach: open the setup network and wait.

    Nothing that needs the internet works here (voice, tales), but the web
    page is served, so the robot can still be driven from a phone. Joining a
    network from the page restarts the robot into normal mode.
    """
    wifi_manager.start_setup()
    ap_ip = wifi_manager.ip()
    print("WiFi setup: join", config.SETUP_AP_SSID, "and open http://" + ap_ip)
    display.boot(config.SETUP_AP_SSID, ap_ip)   # stays: boot() is never cleared here
    _ws = web_server.WebServer(_motors, None, None, servos=_servos)
    _ws.start()
    while True:
        p = _ws.pop_pending()
        if p and p[0] == "stop":
            _full_stop()
        _guard_forward()
        utime.sleep_ms(100)


# Hold the BOOT button while the board powers up (or during a soft reset) to
# skip straight to the REPL. Without this main.py takes over on every boot and
# never returns, so mpremote's soft reset lands right back on a busy board and
# reports "could not enter raw repl" — leaving no way in but to catch the 7 s
# window by hand.
if _button.value() == 0:
    print("BOOT held — skipping main(), dropping to REPL")
else:
    main()
