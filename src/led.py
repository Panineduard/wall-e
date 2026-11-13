"""On-board RGB LED (WS2812) of the ESP32-S3 DevKitC-1 as a status light.

Talking: the LED pulses with the loudness of the speech you actually hear —
tts_stream records a level per slice of audio, and this thread looks up the
slice that is playing right now (the DMA buffer runs ~1.4 s behind the
download, so the level of the chunk just received would be early).

Listening: steady dim green. Thinking: slow purple breathing. Otherwise off.

DevKitC-1 v1.0 wires the LED to GPIO 48, v1.1 to GPIO 38. Both pins are unused
by the robot, so the same colour goes to both and either revision works.
"""
import _thread
import utime
from machine import Pin
import config
import web_server
import tts_stream

_TALK = (web_server.S_SPEAKING, web_server.S_ANNOUNCE,
         web_server.S_TALE, web_server.S_SONG)
_TICK_MS = 30
_MAX = getattr(config, "LED_MAX", 90)    # the bare LED is blinding at 255

_leds = []


def start():
    if not getattr(config, "ENABLE_LED", True):
        return
    from neopixel import NeoPixel
    for p in getattr(config, "LED_PINS", (48, 38)):
        try:
            _leds.append(NeoPixel(Pin(p, Pin.OUT), 1))
        except Exception as e:
            print("[LED] pin", p, e)
    if _leds:
        _show((0, 0, 0))
        _thread.start_new_thread(_loop, ())
        print("[LED] ok")


def _show(c):
    for n in _leds:
        n[0] = c
        n.write()


def _loop():
    last = None
    glow = 0          # smoothed talk level, 0..255
    f = 0
    while True:
        try:
            s = web_server.status()
            if s in _TALK:
                lv = tts_stream.level()
                # fast attack, slower release: syllables flash, gaps fade
                glow = lv if lv > glow else glow - (glow - lv) // 3
                v = glow * _MAX // 255
                c = (0, v * 2 // 3, v)                    # Wall-E eye cyan-blue
            elif s == web_server.S_LISTENING:
                g = _MAX // 4
                c = (0, g, 0)
                glow = 0
            elif s == web_server.S_THINKING:
                t = f % 40
                v = (t if t < 20 else 40 - t) * _MAX // 40   # 0..half, ~1.2 s
                c = (v, 0, v)
                glow = 0
            else:
                c = (0, 0, 0)
                glow = 0
            if c != last:
                _show(c)
                last = c
        except Exception as e:
            print("[LED] error:", e)
            utime.sleep_ms(1000)
        f += 1
        utime.sleep_ms(_TICK_MS)
