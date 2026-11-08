import utime
from machine import Pin

import wifi_manager
import audio_out
import ai_client
import storyteller
import tts_stream
import web_server
import display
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
    _speak(config.BLOCKED_PHRASE)


def _guard_forward():
    """Stop the tracks if something gets close while forward is held.

    Runs continuously rather than as a check when the button is pressed: a
    pre-flight check refuses to move at all on a single wild reading, and does
    nothing about an obstacle that appears once Wall-E is already rolling.
    """
    if not (_motors and config.ENABLE_DISTANCE and config.ENABLE_FORWARD_GUARD):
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


def _full_stop():
    web_server.clear_driving()
    """Panic stop — drop everything Wall-E is doing."""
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
        _speak(config.FOLLOW_GREETING)
        _follower.start()
        print("Follow: on")
    else:
        _follower.stop()
        print("Follow: off")


def _speak(text):
    """Deinit mic, play TTS, reinit mic with flush."""
    import gc
    gc.collect()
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
        utime.sleep_ms(300)
        _mic_on()
        _mic_flush(1500)


def _talk():
    global _history

    if not config.ENABLE_MIC:
        print("Mic disabled (config.ENABLE_MIC) — ignoring listen request")
        return

    print("Listening...")
    if _servos:
        _servos.neck.write(60)

    wav = audio_in.record_vad(_mic)

    if _servos:
        _servos.neck.write(config.SERVO_NECK_CENTER)

    if wav is None:
        return

    print("Transcribing...")
    web_server.set_status(web_server.S_THINKING, "hearing you")
    try:
        text = ai_client.transcribe(wav)
    except Exception as e:
        print("STT error:", e)
        return
    print("You said: [" + str(len(text)) + " chars]")
    if not text:
        return

    print("Thinking...")
    web_server.set_status(web_server.S_THINKING)
    if _servos:
        _servos.neck.write(120)
    try:
        reply, _history = ai_client.chat(text, _history)
        if len(_history) > 10:
            _history = _history[-10:]
    except Exception as e:
        print("LLM error:", e)
        if _servos:
            _servos.neck.write(config.SERVO_NECK_CENTER)
        return
    print("Wall-E reply: [" + str(len(reply)) + " chars]")

    if _servos:
        _servos.neck.write(config.SERVO_NECK_CENTER)

    print("Speaking...")
    web_server.set_status(web_server.S_SPEAKING)
    _mic_off()
    if _servos:
        _servos.start_talking()
    try:
        storyteller.tell_text(reply)
    finally:
        if _servos:
            _servos.stop_talking()
        utime.sleep_ms(300)
        _mic_on()
        _mic_flush(1500)
    if _servos:
        _servos.reset()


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
            if pending[0] == "trigger":
                if config.ENABLE_MIC:
                    web_server.set_status(web_server.S_LISTENING)
                _talk()
                if _follower:
                    _follower.pause()
                ws.ready()
            elif pending[0] == "stop":
                _full_stop()
                ws.ready()
            elif pending[0] == "content":
                _, kind, key = pending
                _web_on_content(kind, key, web_server.set_status)
                ws.ready()
            elif pending[0] == "disco":
                web_server.set_status(web_server.S_DISCO)
                _disco(ws)
                ws.ready()
            elif pending[0] == "stopdance":
                _stop_dance_flag[0] = True
            elif pending[0] == "follow":
                _set_follow(pending[1])
                ws.ready()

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
                    _speak(config.FOLLOW_FOUND_PHRASE)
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
                _talk()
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

def _run_dance(ws):
    _stop_dance_flag[0] = False
    web_server.set_status(web_server.S_DISCO)
    if _motors: _motors.start_dancing()
    if _servos: _servos.start_dancing()
    print("Dancing...")
    deadline = utime.ticks_add(utime.ticks_ms(), _SONG_DURATION_MS)
    try:
        while utime.ticks_diff(deadline, utime.ticks_ms()) > 0:
            p = ws.pop_pending()
            # "stop" too — popping it here and dropping it swallowed the panic
            # stop for the whole 3.5 minutes of the song
            if p and p[0] in ("stopdance", "stop"):
                break
            utime.sleep_ms(200)
    finally:
        if _motors: _motors.stop_dancing()
        if _servos: _servos.stop_dancing()
        utime.sleep_ms(300)
        _mic_off()
        _mic_on()
        _mic_flush(1000)
        # drain any stale pending actions accumulated during dance
        for _ in range(5):
            ws.pop_pending()
        print("Dance done")

def _disco(ws):
    _run_dance(ws)
    web_server.set_status(web_server.S_THINKING, "how did I do?")
    try:
        outro, _ = ai_client.chat(
            "Ти Валлі — щойно станцював. Запитай як тобі вдалися танцювальні рухи. Одне коротке речення, без тегів.",
            []
        )
    except Exception:
        outro = "Ну як тобі мої танцювальні рухи?"
    web_server.set_status(web_server.S_SPEAKING, "how did I do?")
    _speak(outro)


# ── web handlers ─────────────────────────────────────────────────────────────
def _web_on_content(kind, key, status_fn):
    prompts = {
        ("tale", "sirko"):          "Розкажи казку про собаку Сірка повністю.",
        ("tale", "kolobok"):        "Розкажи казку Колобок повністю.",
        ("tale", "ivasyk"):         "Розкажи казку Івасик-Телесик повністю.",
        ("song", "smarahdove_nebo"):"Заспівай пісню Смарагдове небо повністю.",
    }
    prompt = prompts.get((kind, key), "Розкажи щось цікаве.")
    name = (key or kind).replace("_", " ")     # ASCII key — the OLED has no Cyrillic
    status_fn(web_server.S_THINKING, name)
    try:
        reply, _ = ai_client.chat(prompt, [])
    except Exception as e:
        print("LLM error:", e)
        return
    status_fn(web_server.S_TALE if kind == "tale" else web_server.S_SONG, name)
    _mic_off()
    if _servos:
        _servos.start_talking()
    try:
        storyteller.tell_text(reply)
    finally:
        if _servos:
            _servos.stop_talking()
        utime.sleep_ms(300)
        _mic_on()
        _mic_flush(1500)


# ── boot ─────────────────────────────────────────────────────────────────────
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
    # a brownout is invisible on the power LED — put it where it can be seen
    display.boot("booting", "BROWNOUT reset!" if cause == "BROWNOUT_RESET" else None)
    print("Wall-E booting... (7s upload window)")
    utime.sleep(7)
    display.boot("WiFi...", config.WIFI_SSID)
    wifi_manager.connect()
    ip = wifi_manager.ip()
    print("WiFi OK —", ip)
    print("Web UI: http://" + ip)

    _ws = web_server.WebServer(_motors, None, None, servos=_servos)
    _ws.start()

    _mic_on()
    print("Ready. Open http://" + wifi_manager.ip())
    print("Greeting: asking GPT...")
    display.boot("hello!", ip)
    greeting = None
    try:
        greeting, _ = ai_client.chat(
            "Ти — Валлі, смішний маленький робот. Скажи 'Воллі тута!' і додай один кумедний випадковий факт про штучний інтелект або життя. Без тегів, одне-два речення.",
            []
        )
        print("Greeting:", len(greeting), "chars")
    except Exception as e:
        print("Greeting error:", e)
    if not greeting:
        greeting = "Воллі тута! Цікавий факт — роботи не сплять, але дуже люблять, коли їх заряджають!"
    print("Speaking greeting...")
    _speak(greeting)
    print("Greeting done")
    display.boot(None)
    _converse(_ws)


# Hold the BOOT button while the board powers up (or during a soft reset) to
# skip straight to the REPL. Without this main.py takes over on every boot and
# never returns, so mpremote's soft reset lands right back on a busy board and
# reports "could not enter raw repl" — leaving no way in but to catch the 7 s
# window by hand.
if _button.value() == 0:
    print("BOOT held — skipping main(), dropping to REPL")
else:
    main()
