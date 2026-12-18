"""ESP32-CAM link: UART to the camera board (firmware camera/RobotCam).

The camera asks "WIFI?" and this module answers with the network the robot is
on, so both end up on the same Wi-Fi. The camera then reports "READY <ip>" and
the web page shows its video from http://<ip>:81/stream.

Protocol (115200 8N1, one line each) — see camera/README.md.
"""
import _thread
import utime
from machine import UART
import config

_uart = None
# boots counts HELLOs: the camera says it after every (re)start, and the page
# reconnects the video when it changes — a frozen <img> never reports an error
_state = {"ip": "", "wifi": "", "on": None, "live": False, "err": "", "seen": False, "boots": 0}


def _send(line):
    if _uart:
        _uart.write(line + "\n")
    print("[CAM>]", "WIFI ..." if line.startswith("WIFI ") else line)


def _answer_wifi():
    """Hand the camera the robot's own network, or NOWIFI when there is none."""
    import wifi_manager
    ssid = wifi_manager.ssid()
    if not ssid or wifi_manager.in_setup():
        _send("NOWIFI")
        return
    pw = ""
    for n in wifi_manager._candidates():
        if n["ssid"] == ssid:
            pw = n["password"]
            break
    _send("WIFI " + ssid + "\t" + pw)


def _handle(line):
    _state["seen"] = True
    print("[CAM<]", line)
    if line.startswith("HELLO"):
        _state["boots"] += 1
    elif line == "WIFI?":
        _answer_wifi()
    elif line.startswith("READY "):
        _state["ip"] = line[6:].strip()
        _state["wifi"] = "ready"
    elif line.startswith("SETUP"):
        _state["ip"] = ""
        _state["wifi"] = "setup"
    elif line == "NOWIFI":
        _state["ip"] = ""
        _state["wifi"] = "nowifi"
    elif line == "CAM ON":
        _state["on"] = True
    elif line == "CAM OFF":
        _state["on"] = False
    elif line == "LIVE":
        _state["live"] = True
    elif line == "IDLE":
        _state["live"] = False
    elif line.startswith("ERR "):
        _state["err"] = line[4:]


def _loop():
    buf = b""
    last_ping = utime.ticks_ms()
    while True:
        try:
            n = _uart.any()
            if n:
                buf += _uart.read(n)
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    # MicroPython ignores errors="ignore" and raises on bad UTF-8:
                    # keep printable ASCII only (garbage arrives while the camera reboots)
                    line = bytes(c for c in raw if 32 <= c < 127).decode().strip()
                    if line:
                        _handle(line)
                if len(buf) > 256:
                    buf = b""
            # camera rebooted or plugged in later: a PING makes it report again
            if utime.ticks_diff(utime.ticks_ms(), last_ping) > 30000:
                last_ping = utime.ticks_ms()
                if not _state["ip"]:
                    _send("PING")
        except Exception as e:
            print("[CAM] loop error:", repr(e))
        utime.sleep_ms(50)


def start():
    """Open the UART and listen in the background. Safe to call once at boot."""
    global _uart
    if _uart:
        return
    _uart = UART(config.CAM_UART_ID, baudrate=115200,
                 tx=config.CAM_TX, rx=config.CAM_RX, rxbuf=512)
    _thread.start_new_thread(_loop, ())
    _send("PING")


def wifi_changed():
    """The robot just got onto Wi-Fi: tell the camera without waiting to be asked."""
    if _uart:
        _answer_wifi()


def set_on(on):
    _send("CAM ON" if on else "CAM OFF")


def flash(duty):
    _send("FLASH %d" % max(0, min(255, int(duty))))


def ip():
    return _state["ip"]


def state():
    """For /status: what the web page needs to show the video."""
    s = dict(_state)
    s["stream"] = ("http://" + s["ip"] + ":81/stream") if s["ip"] else ""
    return s
