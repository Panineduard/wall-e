from machine import Pin, time_pulse_us
import utime
import _thread
import config

_trig = Pin(config.DIST_TRIG, Pin.OUT)
_echo = Pin(config.DIST_ECHO, Pin.IN)

# The web server thread pings this sensor (obstacle check before driving
# forward) while the main loop may be pinging it for follow mode. Two
# overlapping pings read each other's echo, so serialise them.
_lock = _thread.allocate_lock()

# Most recent good reading and when it was taken — read by the OLED so it can
# show distance without pinging the sensor itself.
_last = [None, 0]


def _remember(cm):
    if cm is not None:
        _last[0] = cm
        _last[1] = utime.ticks_ms()
    return cm


def last_cm(max_age_ms):
    """Latest reading if it is younger than max_age_ms, else None."""
    if _last[0] is None or utime.ticks_diff(utime.ticks_ms(), _last[1]) > max_age_ms:
        return None
    return int(_last[0])


def _ping():
    """One raw measurement. Caller must hold _lock."""
    _trig.value(0)
    utime.sleep_us(2)
    _trig.value(1)
    utime.sleep_us(10)
    _trig.value(0)

    duration = time_pulse_us(_echo, 1, 30000)  # 30 ms timeout ≈ 5 m max
    if duration < 0:
        return None  # timeout — nothing detected
    return duration * 0.0171  # µs → cm  (speed of sound / 2)


def read_cm():
    with _lock:
        return _remember(_ping())


def read_cm_median(samples=3):
    """Median of a few pings — the HC-SR04 throws occasional wild readings."""
    vals = []
    with _lock:
        for i in range(samples):
            d = _ping()
            if d is not None:
                vals.append(d)
            if i < samples - 1:
                utime.sleep_ms(config.DIST_SETTLE_MS)
    if not vals:
        return None
    vals.sort()
    return _remember(vals[len(vals) // 2])


def start_monitor(skip=None, on_reading=None, period_ms=None):
    """Ping in the background so the OLED and the web page always show the
    distance ahead, not only while driving. skip() -> True pauses it (follow
    mode pings on its own schedule); on_reading(cm) publishes each result."""
    period = period_ms or getattr(config, "DIST_MONITOR_MS", 330)

    def _run():
        while True:
            try:
                if not (skip and skip()):
                    cm = read_cm()
                    if on_reading:
                        on_reading(cm)
            except Exception as e:
                print("[DIST] monitor error:", e)
            utime.sleep_ms(period)

    _thread.start_new_thread(_run, ())


def is_obstacle():
    dist = read_cm()
    return dist is not None and dist < config.DIST_OBSTACLE_CM
