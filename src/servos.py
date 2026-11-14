from machine import Pin, PWM
import utime
import _thread
import config

# At 50 Hz the period is 20 ms.
# duty_u16 maps 0-65535 to 0-20 ms.
# Typical servo pulse: 0.5 ms (0°) … 2.5 ms (180°)
_MIN_US = 500
_MAX_US = 2500
_PERIOD_US = 20000

def _angle_to_duty(angle):
    us = _MIN_US + (_MAX_US - _MIN_US) * angle // 180
    return us * 65535 // _PERIOD_US


# A cheap servo held at one angle keeps hunting around it (jitter, buzzing),
# worse on a noisy supply. So pulses are sent only while the head moves, then
# switched off: with no signal the servo goes limp and quiet, and the light
# head just stays where it is.
_RELEASE_BASE_MS = 120    # after the last write, plus travel time below
_RELEASE_DEG_MS = 2       # SG90 ~0.1 s / 60 deg = 1.7 ms/deg


class Servo:
    def __init__(self, pin):
        self._pwm = PWM(Pin(pin), freq=50, duty_u16=0)
        self._angle = None
        self._timer = None
        try:
            from machine import Timer
            self._timer = Timer(0)
        except Exception as e:
            print("[SERVO] no timer, holding:", e)

    def _release(self, _t=None):
        self._pwm.duty_u16(0)

    def write(self, angle):
        angle = max(0, min(180, angle))
        if angle == self._angle:
            return          # already there — waking it up only makes it twitch
        travel = abs(angle - self._angle) if self._angle is not None else 180
        self._angle = angle
        self._pwm.duty_u16(_angle_to_duty(angle))
        if self._timer:
            self._timer.init(mode=self._timer.ONE_SHOT,
                             period=_RELEASE_BASE_MS + travel * _RELEASE_DEG_MS,
                             callback=self._release)

    def deinit(self):
        if self._timer:
            self._timer.deinit()
        self._pwm.deinit()


class Servos:
    """Neck servo only — the hand servos were removed from the build."""

    def __init__(self):
        self.neck  = Servo(config.SERVO_NECK_PIN)
        self._dancing = False
        self._stop_dance = [True]
        self.reset()

    def reset(self):
        self.neck.write(config.SERVO_NECK_CENTER)

    def start_talking(self):
        self.neck.write(config.SERVO_NECK_CENTER - 15)

    def stop_talking(self):
        self.neck.write(config.SERVO_NECK_CENTER)

    def start_driving(self):
        self.neck.write(config.SERVO_NECK_CENTER + 10)

    def stop_driving(self):
        self.reset()

    def _dance_loop(self, stop_flag):
        c = config.SERVO_NECK_CENTER
        # (neck angle, ms)
        moves = [
            # look side to side
            (c + 25, 440), (c - 25, 440), (c + 25, 440), (c - 25, 440),
            # alternate wide
            (c - 35, 350), (c + 35, 350), (c - 35, 350), (c + 35, 350),
            # quick head bob
            (c - 30, 200), (c + 30, 200), (c - 30, 200), (c + 30, 200),
            # slow wide sweep
            (c - 40, 450), (c + 40, 450), (c, 300),
            # finish facing forward
            (c, 800),
        ]
        i = 0
        try:
            while not stop_flag[0]:
                neck, ms = moves[i % len(moves)]
                self.neck.write(neck)
                i += 1
                utime.sleep_ms(ms)
        finally:
            self.reset()
            self._dancing = False

    def start_dancing(self):
        # see Motors.start_dancing — a second thread orphans the first
        if self._dancing:
            return
        self._stop_dance = [False]
        self._dancing = True
        _thread.start_new_thread(self._dance_loop, (self._stop_dance,))

    def cancel_dance(self):
        """Signal the dance thread to quit, without waiting for it."""
        self._stop_dance[0] = True

    def stop_dancing(self, timeout_ms=1500):
        """Signal the dance thread and wait for it to actually exit."""
        self.cancel_dance()
        waited = 0
        while self._dancing and waited < timeout_ms:
            utime.sleep_ms(20)
            waited += 20
        self.reset()
