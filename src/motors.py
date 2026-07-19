from machine import Pin
import utime
import _thread
import config


# There is no speed control. A track is moving or it is not.
#
# The enable pin is held HIGH the whole time the board is powered — the same
# state the L298N sits in when you fit its ENA/ENB jumper, and the same reason
# the motors run flat out for a moment at power-on before software touches
# anything. That is the speed this robot is supposed to have, so nothing is
# allowed between it and the motor: no PWM, no duty, no ramp, no slider.
#
# Direction and movement come from the two direction pins alone:
#     IN1=1 IN2=0  forward        IN1=0 IN2=1  reverse
#     IN1=0 IN2=0  stop (coast)
class Track:
    """One side's motor: two direction pins, and an enable pin held HIGH."""

    def __init__(self, in_a, in_b, en):
        self._a  = Pin(in_a, Pin.OUT)
        self._b  = Pin(in_b, Pin.OUT)
        self._en = Pin(en, Pin.OUT)
        self._en.value(1)       # HIGH now and for good — never touched again
        self.moving = False
        self.fwd    = True
        self.stop()

    def set(self, moving, fwd):
        """Drive or coast. Use Motors.drive() normally."""
        if moving:
            self._a.value(1 if fwd else 0)
            self._b.value(0 if fwd else 1)
        else:
            self._a.value(0)
            self._b.value(0)
        self.moving = bool(moving)
        self.fwd    = fwd

    def stop(self):
        self._a.value(0)
        self._b.value(0)
        self.moving = False


class Motors:
    def __init__(self):
        self.right = Track(config.MOTOR_R_IN1, config.MOTOR_R_IN2, config.MOTOR_R_EN)
        self.left  = Track(config.MOTOR_L_IN3, config.MOTOR_L_IN4, config.MOTOR_L_EN)
        self._dancing = False
        self._stop_dance = [True]

    # ── core drive ───────────────────────────────────────────────────────────
    def drive(self, r_on, rf, l_on, lf):
        """Set both tracks moving or stopped, immediately.

        `r_on`/`l_on` are true/false, not speeds — a track runs at whatever the
        motors are capable of or it coasts. Returns 0, kept so callers timing a
        burst do not need to special-case a start-up cost that no longer exists.
        """
        # A track that is spinning must not be slammed into reverse: flipping
        # the direction pins while it still has momentum shorts the motor's
        # back-EMF through the bridge. Coasting first costs no time and avoids
        # it. This is the one thing left between a button and the motor, and it
        # is not a speed limit — both pins simply go low for an instant.
        if (self.right.moving and rf != self.right.fwd) or \
           (self.left.moving  and lf != self.left.fwd):
            self.right.stop()
            self.left.stop()

        self.right.set(r_on, rf)
        self.left.set(l_on, lf)
        return 0

    # ── named moves ──────────────────────────────────────────────────────────
    # No speed argument: there is no speed to give. Every move runs the tracks
    # as fast as the motors go, which is the whole point.
    def forward(self):
        return self.drive(True, True, True, True)

    def backward(self):
        return self.drive(True, False, True, False)

    def turn_left(self):
        return self.drive(True, False, True, True)

    def turn_right(self):
        return self.drive(True, True, True, False)

    def stop(self):
        self.right.stop()
        self.left.stop()

    # ── dance ────────────────────────────────────────────────────────────────
    def _dance_loop(self, stop_flag):
        # (right_on, right_fwd, left_on, left_fwd, ms)
        # 1/0 is whether that track runs at all — there is no speed to vary, so
        # the choreography is made of direction, which track moves, and timing.
        # Both tracks 0 = pause. Every step is at full speed from the first
        # millisecond, so the times below are the whole of the movement; they
        # are shorter than they used to be because nothing is spin-up any more.
        steps = [
            # --- classic spin right, spin left ---
            (1, True,  1, False, 400),
            (0, False, 0, False,  80),
            (1, False, 1, True,  400),
            (0, False, 0, False,  80),
            # --- shimmy: fast little alternating pivots ---
            (1, True,  1, False, 170),
            (1, False, 1, True,  170),
            (1, True,  1, False, 170),
            (1, False, 1, True,  170),
            (0, False, 0, False, 100),
            # --- bounce: forward / back on the spot ---
            (1, True,  1, True,  300),
            (1, False, 1, False, 300),
            (1, True,  1, True,  300),
            (1, False, 1, False, 300),
            (0, False, 0, False, 100),
            # --- one-track pivots: swing round on alternate tracks ---
            (1, True,  0, False, 350),
            (0, False, 0, False,  70),
            (0, False, 1, True,  350),
            (0, False, 0, False,  70),
            (1, False, 0, False, 350),
            (0, False, 0, False,  70),
            (0, False, 1, False, 350),
            (0, False, 0, False, 100),
            # --- weave: short alternating one-track bursts, drifting forward.
            # This used to be wide arcs done by running one track slower, which
            # needed a speed the hardware no longer offers. Alternating which
            # track drives gives the same swinging look out of on/off alone.
            (1, True,  0, False, 140),
            (0, False, 1, True,  140),
            (1, True,  0, False, 140),
            (0, False, 1, True,  140),
            (1, False, 0, False, 140),
            (0, False, 1, False, 140),
            (0, False, 0, False, 100),
            # --- stutter step: three quick nudges forward, then back ---
            (1, True,  1, True,  160),
            (0, False, 0, False,  90),
            (1, True,  1, True,  160),
            (0, False, 0, False,  90),
            (1, True,  1, True,  160),
            (0, False, 0, False,  90),
            (1, False, 1, False, 420),
            (0, False, 0, False, 120),
            # --- big finish: long spin each way ---
            (1, True,  1, False, 900),
            (0, False, 0, False, 150),
            (1, False, 1, True,  900),
            (0, False, 0, False, 200),
        ]
        i = 0
        try:
            while not stop_flag[0]:
                rd, rf, ld, lf, ms = steps[i % len(steps)]
                if rd == 0 and ld == 0:
                    self.stop()
                else:
                    # ms is hold time AFTER the ramp, not including it —
                    # subtracting the ramp left the shorter steps (a reversal
                    # needs a ramp down and back up) with no hold at all
                    self.drive(rd, rf, ld, lf)
                utime.sleep_ms(ms)
                i += 1
        finally:
            # must run even if the loop raises, or the tracks keep driving with
            # no thread left alive to stop them
            self.stop()
            self._dancing = False

    def start_dancing(self):
        # A second thread would fight the first for the same PWM, and replacing
        # _stop_dance orphans the first one — it never sees the stop flag and
        # drives the motors forever.
        if self._dancing:
            return
        self._stop_dance = [False]
        self._dancing = True
        _thread.start_new_thread(self._dance_loop, (self._stop_dance,))

    def cancel_dance(self):
        """Signal the dance thread to quit, without waiting for it.

        Safe to call from the web thread — the stop button must not block on a
        sleep while the tracks are still running.
        """
        self._stop_dance[0] = True

    def stop_dancing(self, timeout_ms=1500):
        """Signal the dance thread and wait for it to actually exit.

        A blind sleep is not enough — steps run up to 900 ms, so the thread
        could still be mid-step and re-drive the motors after we stopped them.
        """
        self.cancel_dance()
        waited = 0
        while self._dancing and waited < timeout_ms:
            utime.sleep_ms(20)
            waited += 20
        self.stop()
