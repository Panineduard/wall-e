"""0.91" SSD1306 OLED (128x32) — shows what Wall-E is doing, with animation.

Runs in its own thread and redraws from state the rest of the code already
keeps (web_server status, follow mode, distance), so nothing has to remember
to "update the screen". The main loop spends seconds at a time blocked in TTS
playback; a thread keeps the screen alive through that.

Layout (8x8 built-in font, ASCII only — no Cyrillic):

    +------+-------------------------+
    | anim |  T A L K                |  x 32..127, rows 0-15: status, 2x size
    | 30px |kolobok                  |  row 16: detail
    |      |42cm  TALK  F            |  row 24: distance, mode, follow
    +------+-------------------------+

The left 30 px is a pixel-art Wall-E (or an effect) that changes per state:
jumps while booting and dancing, blinks when idle, rolls its tracks when
driving, pulses rings when listening, bounces dots when thinking, and shows a
voice equaliser when talking.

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
_TX = 32                      # text column starts here; animation lives left of it

_oled = None
_follower = None
_boot = [None, None]          # (detail, sub line) while booting
_scratch = framebuf.FrameBuffer(bytearray(48), 48, 8, framebuf.MONO_HLSB)
# the 2x title is rendered once per change into this buffer and blitted
# every frame — scaling it pixel by pixel each frame would eat the CPU
_title_fb = framebuf.FrameBuffer(bytearray(96 * 16 // 8), 96, 16, framebuf.MONO_HLSB)
_title_cached = [None]

# 6 chars max: 2x font is 16 px per char and the text column is 96 px wide
_TITLES = {
    web_server.S_READY:     "READY",
    web_server.S_LISTENING: "LISTEN",
    web_server.S_THINKING:  "THINK",
    web_server.S_SPEAKING:  "TALK",
    web_server.S_TALE:      "STORY",
    web_server.S_SONG:      "SING",
    web_server.S_DISCO:     "DANCE",
    web_server.S_ANNOUNCE:  "TALK",
    web_server.S_BLOCKED:   "STOP!",
    web_server.S_DRIVING:   "DRIVE",
}

# animation per state; anything unlisted gets "idle"
_ANIM = {
    "BOOT": "jump", web_server.S_DISCO: "jump",
    web_server.S_LISTENING: "rings", web_server.S_THINKING: "dots",
    web_server.S_SPEAKING: "eq", web_server.S_ANNOUNCE: "eq",
    web_server.S_TALE: "eq", web_server.S_SONG: "eq",
    web_server.S_DRIVING: "drive", "DRIVING": "drive",
    web_server.S_BLOCKED: "alert", "FOLLOW": "look",
}
_JUMP = (0, -3, -6, -8, -8, -6, -3, 0, 1, 0)   # y offsets: up, hang, land, squash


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


# ── hardware ─────────────────────────────────────────────────────────────────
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
    _title_cached[0] = None
    return oled


# ── text ─────────────────────────────────────────────────────────────────────
def _title(text):
    """Blit the 2x title, re-rendering into the cache only when it changes."""
    text = text[:6]
    if _title_cached[0] != text:
        _title_fb.fill(0)
        _scratch.fill(0)
        _scratch.text(text, 0, 0, 1)
        for py in range(8):
            for px in range(len(text) * 8):
                if _scratch.pixel(px, py):
                    _title_fb.fill_rect(px * 2, py * 2, 2, 2, 1)
        _title_cached[0] = text
    _oled.blit(_title_fb, _TX, 0)


# ── Wall-E sprite: 22 x 22, top-left at (x, y) ───────────────────────────────
def _robot(x, y, f, blink=False, look=0, tread=0):
    o = _oled
    # eyes: two binocular boxes on a neck; `look` shifts pupils (-1 / 0 / 1)
    for ex in (x + 3, x + 12):
        o.fill_rect(ex, y, 7, 5, 1)
        if blink:
            o.fill_rect(ex + 1, y + 1, 5, 3, 0)
            o.hline(ex + 1, y + 2, 5, 1)
        else:
            o.fill_rect(ex + 1, y + 1, 5, 3, 0)
            o.fill_rect(ex + 2 + look, y + 1, 2, 3, 1)
    o.vline(x + 10, y + 4, 3, 1)
    o.vline(x + 11, y + 4, 3, 1)
    # body: a box with a little hatch, like a compactor door
    o.rect(x + 3, y + 7, 16, 9, 1)
    o.hline(x + 6, y + 10, 10, 1)
    o.hline(x + 6, y + 12, 10, 1)
    # tracks: an outlined slab with treads; `tread` scrolls them while driving
    o.rect(x, y + 16, 22, 6, 1)
    for i in range(1, 22, 4):
        tx = x + (i + tread) % 20 + 1
        o.vline(tx, y + 17, 4, 1)


def _anim(kind, f):
    """Draw frame `f` of animation `kind` in the 30 x 32 left column."""
    o = _oled
    if kind == "jump":
        dy = _JUMP[f % len(_JUMP)]
        _robot(4, 9 + dy, f)
        if dy == 1:                                   # landing puff
            o.pixel(1, 31, 1); o.pixel(28, 31, 1)
    elif kind == "drive":
        _robot(4, 9, f, tread=f % 4)
        for i in range(3):                            # speed lines behind him
            o.hline(0, 12 + i * 4, 2 + (f + i) % 3, 1)
    elif kind == "rings":
        r = 3 + (f % 4) * 4                           # sound reaching his ears
        o.ellipse(15, 16, r, r, 1)
        o.fill_rect(13, 12, 5, 8, 1)                  # little microphone
        o.vline(15, 20, 3, 1)
    elif kind == "dots":
        for i in range(3):
            up = 3 if (f % 3) == i else 0
            o.fill_rect(5 + i * 8, 15 - up, 4, 4, 1)
    elif kind == "eq":
        for i in range(5):                            # pseudo-random voice bars
            h = 3 + ((f * 7 + i * 13) * (i + 3)) % 20
            o.fill_rect(2 + i * 5, 26 - h, 4, h, 1)
    elif kind == "alert":
        _robot(4, 9, f, blink=(f % 2 == 0))
        if f % 2:
            o.fill_rect(27, 0, 3, 7, 1)               # "!"
            o.fill_rect(27, 9, 3, 2, 1)
    elif kind == "look":
        _robot(4, 9, f, look=(-1, 0, 1, 0)[(f // 3) % 4])
    else:                                             # idle: blink now and then
        _robot(4, 9, f, blink=(f % 25) in (0, 1))


# ── state → picture ──────────────────────────────────────────────────────────
def _distance_text():
    if not config.ENABLE_DISTANCE:
        return ""
    import distance
    cm = distance.last_cm(2000)
    return "--cm" if cm is None else "%dcm" % cm


def _scene():
    """(title, detail, footer, anim) describing what Wall-E is doing."""
    if _boot[0] is not None:
        return "WALL-E", _boot[0], _boot[1] or "", "jump"

    status = web_server.status()
    detail = web_server.detail() or ""

    if status == web_server.S_READY:
        driving = web_server.driving()
        if driving:
            title, detail, anim = "DRIVE", driving, "drive"
        elif _follower and _follower.active:
            title, detail, anim = "FOLLOW", _follower.phase(), "look"
        else:
            # idle: the distance ahead in big digits (READY when no echo)
            import wifi_manager
            d = _distance_text()
            title = d if d and d != "--cm" else "READY"
            detail, anim = wifi_manager.ip(), "idle"
    else:
        title = _TITLES.get(status, status)
        anim = _ANIM.get(status, "idle")
        if status == web_server.S_BLOCKED and not detail:
            detail = "obstacle!"

    footer = "" if title.endswith("cm") else _distance_text()
    mode = web_server.dialog_mode()
    if mode:
        footer += "  CMD" if mode == "cmd" else "  TALK"
    if _follower and _follower.active:
        footer += "  F"
    return title, detail, footer.strip(), anim


def _draw(title, detail, footer, anim, f):
    o = _oled
    o.fill(0)
    _anim(anim, f)
    _title(title)
    o.text(detail[:12], _TX, 16, 1)
    o.text(footer[:12], _TX, 24, 1)
    o.show()


def _loop():
    global _oled
    f = 0
    while True:
        try:
            if _oled is None:
                _oled = _open()      # reconnect after an I2C error
            title, detail, footer, anim = _scene()
            _draw(title, detail, footer, anim, f)
        except Exception as e:
            print("[OLED] error:", e)
            _oled = None
            utime.sleep_ms(2000)
        f += 1
        utime.sleep_ms(config.OLED_REFRESH_MS)
