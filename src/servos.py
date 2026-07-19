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


class Servo:
    def __init__(self, pin):
        self._pwm = PWM(Pin(pin), freq=50)

    def write(self, angle):
        angle = max(0, min(180, angle))
        self._pwm.duty_u16(_angle_to_duty(angle))

    def deinit(self):
        self._pwm.deinit()


class Servos:
    def __init__(self):
        self.right = Servo(config.SERVO_RIGHT_PIN)
        self.left  = Servo(config.SERVO_LEFT_PIN)
        self.neck  = Servo(config.SERVO_NECK_PIN)
        self._dancing = False
        self._stop_dance = [True]
        self.reset()

    def calibrate(self):
        self.right.write(0)
        self.left.write(0)
        utime.sleep_ms(1000)
        self.right.write(90)
        self.left.write(90)
        utime.sleep_ms(1000)
        self.reset()

    def reset(self):
        self.right.write(config.SERVO_RIGHT_REST)
        self.left.write(config.SERVO_LEFT_REST)
        self.neck.write(config.SERVO_NECK_CENTER)

    def wave(self, times=3):
        for _ in range(times):
            self.right.write(110)
            self.left.write(10)
            utime.sleep_ms(250)
            self.right.write(config.SERVO_RIGHT_REST)
            self.left.write(config.SERVO_LEFT_REST)
            utime.sleep_ms(250)

    def start_talking(self):
        self.neck.write(config.SERVO_NECK_CENTER - 15)

    def stop_talking(self):
        self.neck.write(config.SERVO_NECK_CENTER)

    def start_driving(self):
        self.neck.write(config.SERVO_NECK_CENTER + 10)
        self.right.write(60)
        self.left.write(60)

    def stop_driving(self):
        self.reset()

    def _dance_loop(self, stop_flag):
        c = config.SERVO_NECK_CENTER
        # Right servo: REST=10,  UP=110
        # Left servo:  REST=100, UP=10
        # (neck, right, left, ms)
        moves = [
            # both hands up x2
            (c,      110, 10,  500),
            (c,      10,  110, 250),
            (c,      110, 10,  500),
            (c,      10,  110, 250),
            # shake right hand
            (c + 25, 110, 110, 220),
            (c + 25, 10,  110, 220),
            (c + 25, 110, 110, 220),
            (c + 25, 10,  110, 220),
            # shake left hand
            (c - 25, 10,  10,  220),
            (c - 25, 10,  110, 220),
            (c - 25, 10,  10,  220),
            (c - 25, 10,  110, 220),
            # alternate arms
            (c - 35, 110, 110, 350),
            (c + 35, 10,  10,  350),
            (c - 35, 110, 110, 350),
            (c + 35, 10,  10,  350),
            # quick head bob, arms held up
            (c - 30, 110, 10,  200),
            (c + 30, 110, 10,  200),
            (c - 30, 110, 10,  200),
            (c + 30, 110, 10,  200),
            # pump the right arm, then the left
            (c,      110, 110, 190),
            (c,      10,  110, 190),
            (c,      110, 110, 190),
            (c,      10,  110, 190),
            (c,      10,  10,  190),
            (c,      10,  110, 190),
            (c,      10,  10,  190),
            (c,      10,  110, 190),
            # slow wide head sweep, arms out
            (c - 40, 110, 10,  450),
            (c + 40, 110, 10,  450),
            (c,      110, 10,  300),
            # robot lean — head and arms swing the same way
            (c + 35, 110, 110, 300),
            (c - 35, 10,  10,  300),
            (c + 35, 110, 110, 300),
            (c - 35, 10,  10,  300),
            # both hands up finish
            (c,      110, 10,  500),
            (c,      10,  110, 300),
        ]
        i = 0
        try:
            while not stop_flag[0]:
                neck, r, l, ms = moves[i % len(moves)]
                self.neck.write(neck)
                self.right.write(r)
                self.left.write(l)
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
        if hasattr(self, '_stop_dance'):
            self._stop_dance[0] = True

    def stop_dancing(self, timeout_ms=1500):
        """Signal the dance thread and wait for it to actually exit."""
        self.cancel_dance()
        waited = 0
        while self._dancing and waited < timeout_ms:
            utime.sleep_ms(20)
            waited += 20
        self.reset()
