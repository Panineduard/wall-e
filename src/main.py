import utime
from machine import Pin

import wifi_manager
import audio_in
import audio_out
import ai_client
import storyteller
import tts_stream
import web_server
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


def _mic_on():
    global _mic
    if _mic is None:
        _mic = audio_in.make_mic()


def _mic_off():
    global _mic
    if _mic is not None:
        _mic.deinit()
        _mic = None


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


def _set_follow(on):
    """Web UI toggled follow mode. Announces himself before starting the hunt."""
    if not _follower:
        return
    web_server.set_follow(on)
    if on:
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
        audio_in.flush(_mic, ms=1500)


def _talk():
    global _history

    print("Listening...")
    if _servos:
        _servos.neck.write(60)

    wav = audio_in.record_vad(_mic)

    if _servos:
        _servos.neck.write(config.SERVO_NECK_CENTER)

    if wav is None:
        return

    print("Transcribing...")
    try:
        text = ai_client.transcribe(wav)
    except Exception as e:
        print("STT error:", e)
        return
    print("You said: [" + str(len(text)) + " chars]")
    if not text:
        return

    print("Thinking...")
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
    if _servos:
        _servos.wave(1)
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
        audio_in.flush(_mic, ms=1500)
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
                web_server.set_status(web_server.S_LISTENING)
                _talk()
                if _follower:
                    _follower.pause()
                ws.ready()
            elif pending[0] == "stop":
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

        if _follower and _follower.active:
            # let the web UI drive without follow mode fighting the controls
            if web_server.manual_drive_recent(config.FOLLOW_MANUAL_MS):
                _follower.pause()
            else:
                # no `continue` — pulses are short, so keep polling the button
                _follower.update()
        elif not _follower and config.ENABLE_DISTANCE and distance.is_obstacle():
            _avoid()
            continue

        if _button.value() == 0:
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
            if p and p[0] == "stopdance":
                break
            utime.sleep_ms(200)
    finally:
        if _motors: _motors.stop_dancing()
        if _servos: _servos.stop_dancing()
        utime.sleep_ms(300)
        _mic_off()
        _mic_on()
        audio_in.flush(_mic, ms=1000)
        # drain any stale pending actions accumulated during dance
        for _ in range(5):
            ws.pop_pending()
        print("Dance done")

def _disco(ws):
    _run_dance(ws)
    try:
        outro, _ = ai_client.chat(
            "Ти Валлі — щойно станцював. Запитай як тобі вдалися танцювальні рухи. Одне коротке речення, без тегів.",
            []
        )
    except Exception:
        outro = "Ну як тобі мої танцювальні рухи?"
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
    status_fn(web_server.S_TALE if kind == "tale" else web_server.S_SONG)
    try:
        reply, _ = ai_client.chat(prompt, [])
    except Exception as e:
        print("LLM error:", e)
        return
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
        audio_in.flush(_mic, ms=1500)


# ── boot ─────────────────────────────────────────────────────────────────────
def main():
    print("Wall-E booting... (7s upload window)")
    utime.sleep(7)
    wifi_manager.connect()
    ip = wifi_manager.ip()
    print("WiFi OK —", ip)
    print("Web UI: http://" + ip)

    if _servos:
        _servos.calibrate()

    _ws = web_server.WebServer(_motors, None, None, servos=_servos)
    _ws.start()

    _mic_on()
    print("Ready. Open http://" + wifi_manager.ip())
    print("Greeting: asking GPT...")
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
    _converse(_ws)


main()
