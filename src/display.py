"""0.91" SSD1306 OLED (128x32) — shows what Wall-E is doing right now.

Runs in its own thread and redraws from state the rest of the code already
keeps (web_server status, follow mode, distance), so nothing has to remember
to "update the screen". The main loop spends seconds at a time blocked in TTS
playback; a thread keeps the screen honest through that.

Layout (8x8 built-in font, ASCII only — no Cyrillic):

    +--------------------------------+
    |  T A L K I N G                 |  rows 0-15: status, double size
    |kolobok                        /|  row 16:    detail + busy spinner
    |42cm  spd78%   F                |  row 24:    distance, speed, follow
    +--------------------------------+

Everything is wrapped so a missing or flaky display can never take the robot
down: no OLED at boot → disabled; I2C error mid-run → retry later.
"""
import _thread
import framebuf
import utime
from machine import I2C, Pin

import config
import web_server

_W = 128
_H = 32

_oled = None
_follower = None
_boot = [None, None]          # (title-line detail, sub line) while booting
_scratch = framebuf.FrameBuffer(bytearray(64), 64, 8, framebuf.MONO_HLSB)

_TITLES = {
    web_server.S_READY:     "READY",
    web_server.S_LISTENING: "LISTEN",
    web_server.S_THINKING:  "THINKING",
    web_server.S_SPEAKING:  "TALKING",
    web_server.S_TALE:      "STORY",
    web_server.S_SONG:      "SINGING",
    web_server.S_DISCO:     "DANCING",
    web_server.S_ANNOUNCE:  "TALKING",
    web_server.S_BLOCKED:   "BLOCKED",
}
_SPIN = "-\\|/"


# ── public API ───────────────────────────────────────────────────────────────
def start(follower=None):
    """Probe for the OLED and start the redraw thread. Safe if none is wired."""
    global _oled, _follower
    _follower = follower
    if not config.ENABLE_OLED:
        return
    try:
        _oled = _open()
    except Exception as e:
        print("[OLED] not available:", e)
        _oled = None
        return
    print("[OLED] ok")
    _thread.start_new_thread(_loop, ())


def boot(msg, sub=None):
    """Boot-phase message. boot(None) hands the screen to live status."""
    _boot[0] = msg
    _boot[1] = sub


# ── internals ────────────────────────────────────────────────────────────────
def _open():
    import ssd1306
    i2c = I2C(0, scl=Pin(config.OLED_SCL), sda=Pin(config.OLED_SDA),
              freq=400000)
    if config.OLED_ADDR not in i2c.scan():
        raise OSError("no device at 0x%02x" % config.OLED_ADDR)
    oled = ssd1306.SSD1306_I2C(_W, _H, i2c, addr=config.OLED_ADDR)
    if config.OLED_FLIP:
        oled.rotate(0)        # driver init is 'normal'; 0 turns it 180°
    oled.contrast(config.OLED_CONTRAST)
    return oled


def _big(text, x, y):
    """Draw text at 2x size (16 px tall, max 8 chars across 128 px)."""
    text = text[:8]
    _scratch.fill(0)
    _scratch.text(text, 0, 0, 1)
    for py in range(8):
        for px in range(len(text) * 8):
            if _scratch.pixel(px, py):
                _oled.fill_rect(x + px * 2, y + py * 2, 2, 2, 1)


def _distance_text():
    if not config.ENABLE_DISTANCE:
        return ""
    import distance
    cm = distance.last_cm(2000)
    return "--cm" if cm is None else "%dcm" % cm


def _scene():
    """(title, detail, footer, busy) describing what Wall-E is doing."""
    if _boot[0] is not None:
        return "WALL-E", _boot[0], _boot[1] or "", True

    status = web_server.status()
    detail = web_server.detail() or ""
    busy = True

    if status == web_server.S_READY:
        driving = web_server.driving()
        if driving:
            title, detail = "DRIVING", driving
        elif _follower and _follower.active:
            title, detail = "FOLLOW", _follower.phase()
        else:
            import wifi_manager
            title, detail, busy = "READY", wifi_manager.ip(), False
    else:
        title = _TITLES.get(status, status)
        if status == web_server.S_BLOCKED and not detail:
            detail = "obstacle ahead"

    footer = _distance_text()
    if config.ENABLE_MOTORS:
        footer += "  spd%d%%" % web_server.speed_pct()
    if _follower and _follower.active:
        footer += "  F"
    return title, detail, footer.strip(), busy


def _draw(title, detail, footer, spin):
    o = _oled
    o.fill(0)
    _big(title, 0, 0)
    o.text(detail[:15], 0, 16, 1)
    if spin is not None:
        o.text(_SPIN[spin], 120, 16, 1)
    o.text(footer[:16], 0, 24, 1)
    o.show()


def _loop():
    global _oled
    last = None
    tick = 0
    while True:
        try:
            if _oled is None:
                _oled = _open()      # reconnect after an I2C error
                last = None
            title, detail, footer, busy = _scene()
            spin = (tick % 4) if busy else None
            key = (title, detail, footer)
            if key != last:
                _draw(title, detail, footer, spin)
                last = key
            elif spin is not None:
                # only the spinner moved — skip re-rendering the 2x title
                _oled.fill_rect(120, 16, 8, 8, 0)
                _oled.text(_SPIN[spin], 120, 16, 1)
                _oled.show()
        except Exception as e:
            print("[OLED] error:", e)
            _oled = None
            utime.sleep_ms(2000)
        tick += 1
        utime.sleep_ms(config.OLED_REFRESH_MS)
