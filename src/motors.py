from machine import Pin, PWM
import utime
import _thread
import config

class Motors:
    def __init__(self):
        self._r_in1 = Pin(config.MOTOR_R_IN1, Pin.OUT)
        self._r_in2 = Pin(config.MOTOR_R_IN2, Pin.OUT)
        self._r_en  = PWM(Pin(config.MOTOR_R_EN), freq=1000)

        self._l_in3 = Pin(config.MOTOR_L_IN3, Pin.OUT)
        self._l_in4 = Pin(config.MOTOR_L_IN4, Pin.OUT)
        self._l_en  = PWM(Pin(config.MOTOR_L_EN), freq=1000)

        self.stop()

    def _right(self, duty, fwd):
        self._r_in1.value(1 if fwd else 0)
        self._r_in2.value(0 if fwd else 1)
        self._r_en.duty(duty)

    def _left(self, duty, fwd):
        self._l_in3.value(1 if fwd else 0)
        self._l_in4.value(0 if fwd else 1)
        self._l_en.duty(duty)

    def _kick(self, r_fwd, l_fwd, r_on=True, l_on=True):
        """Brief full-power pulse to break static friction before the real speed.

        Getting the tracks moving from rest takes much more torque than keeping
        them moving, so a low duty that sustains motion fine still can't start
        it — the motors just buzz. Costs MOTOR_KICK_MS of overshoot.
        """
        if not config.MOTOR_KICK_MS:
            return
        k = config.MOTOR_SPEED_KICK
        self._right(k if r_on else 0, r_fwd)
        self._left(k if l_on else 0, l_fwd)
        utime.sleep_ms(config.MOTOR_KICK_MS)

    def forward(self, speed=None, kick=False):
        s = speed or config.MOTOR_SPEED_FULL
        if kick:
            self._kick(True, True)
        self._right(s, True)
        self._left(s, True)

    def backward(self, speed=None, kick=False):
        s = speed or config.MOTOR_SPEED_FULL
        if kick:
            self._kick(False, False)
        self._right(s, False)
        self._left(s, False)

    def turn_left(self, speed=None, kick=False):
        s = speed or config.MOTOR_SPEED_TURN
        if kick:
            self._kick(False, True)
        self._right(s, False)
        self._left(s, True)

    def turn_right(self, speed=None, kick=False):
        s = speed or config.MOTOR_SPEED_TURN
        if kick:
            self._kick(True, False)
        self._right(s, True)
        self._left(s, False)

    def stop(self):
        self._r_in1.value(0)
        self._r_in2.value(0)
        self._l_in3.value(0)
        self._l_in4.value(0)
        self._r_en.duty(0)
        self._l_en.duty(0)

    def _dance_loop(self, stop_flag):
        s = config.MOTOR_SPEED_DANCE
        h = s * 2 // 3   # slower track, for wide sweeping arcs
        # (right_duty, right_fwd, left_duty, left_fwd, ms)
        # Per-track duty so one track can idle (pivot on it) or run slower (arc).
        # Both duties 0 = pause. Every moving step gets a kickstart, so keep
        # steps at least ~150 ms or the kick is most of the move.
        steps = [
            # --- classic spin right, spin left ---
            (s, True,  s, False, 400),
            (0, False, 0, False,  80),
            (s, False, s, True,  400),
            (0, False, 0, False,  80),
            # --- shimmy: fast little alternating pivots ---
            (s, True,  s, False, 170),
            (s, False, s, True,  170),
            (s, True,  s, False, 170),
            (s, False, s, True,  170),
            (0, False, 0, False, 100),
            # --- bounce: forward / back on the spot ---
            (s, True,  s, True,  300),
            (s, False, s, False, 300),
            (s, True,  s, True,  300),
            (s, False, s, False, 300),
            (0, False, 0, False, 100),
            # --- one-track pivots: swing round on alternate tracks ---
            (s, True,  0, False, 350),
            (0, False, 0, False,  70),
            (0, False, s, True,  350),
            (0, False, 0, False,  70),
            (s, False, 0, False, 350),
            (0, False, 0, False,  70),
            (0, False, s, False, 350),
            (0, False, 0, False, 100),
            # --- wide arcs: one track slower than the other ---
            (s, True,  h, True,  450),
            (h, True,  s, True,  450),
            (s, False, h, False, 400),
            (h, False, s, False, 400),
            (0, False, 0, False, 100),
            # --- stutter step: three quick nudges forward, then back ---
            (s, True,  s, True,  160),
            (0, False, 0, False,  90),
            (s, True,  s, True,  160),
            (0, False, 0, False,  90),
            (s, True,  s, True,  160),
            (0, False, 0, False,  90),
            (s, False, s, False, 420),
            (0, False, 0, False, 120),
            # --- big finish: long spin each way ---
            (s, True,  s, False, 900),
            (0, False, 0, False, 150),
            (s, False, s, True,  900),
            (0, False, 0, False, 200),
        ]
        i = 0
        prev = None      # last step that actually moved, for reversal detection
        while not stop_flag[0]:
            rd, rf, ld, lf, ms = steps[i % len(steps)]
            if rd == 0 and ld == 0:
                self.stop()
                prev = None
            else:
                if prev and ((rd and prev[0] and rf != prev[1]) or
                             (ld and prev[2] and lf != prev[3])):
                    self.stop()                          # coast before reversing
                    utime.sleep_ms(config.MOTOR_REVERSE_MS)
                    ms = max(0, ms - config.MOTOR_REVERSE_MS)
                self._kick(rf, lf, rd > 0, ld > 0)
                self._right(rd, rf)
                self._left(ld, lf)
                ms = max(0, ms - config.MOTOR_KICK_MS)   # kick already ran
                prev = (rd, rf, ld, lf)
            utime.sleep_ms(ms)
            i += 1
        self.stop()

    def start_dancing(self):
        self._stop_dance = [False]
        _thread.start_new_thread(self._dance_loop, (self._stop_dance,))

    def stop_dancing(self):
        if hasattr(self, '_stop_dance'):
            self._stop_dance[0] = True
            utime.sleep_ms(500)
