from machine import Pin, PWM
import utime
import _thread
import config


def _u16(duty):
    # 0–1023 → 0–65535, so 1023 is a true 100 % (held HIGH, no pulses)
    return duty * 65535 // 1023


class Track:
    """One side's motor on two wires (the L298N's ENA/ENB jumper stays fitted).

    The enable pin is tied HIGH on the module, so speed and direction both come
    from the IN pins: PWM on one, the other held LOW. Forward pulses IN_A,
    reverse pulses IN_B, both LOW = coast.

    Remembers its own duty and direction so a ramp can start from where the
    track actually is rather than assuming it was stopped.
    """

    def __init__(self, in_a, in_b):
        self._a = PWM(Pin(in_a), freq=config.MOTOR_PWM_FREQ, duty_u16=0)
        self._b = PWM(Pin(in_b), freq=config.MOTOR_PWM_FREQ, duty_u16=0)
        self.duty = 0
        self.fwd  = True
        self.stop()

    def set(self, duty, fwd):
        """Step straight to a duty — no ramp. Use Motors.drive() normally."""
        duty = max(0, min(1023, int(duty)))
        # drop the idle pin first, so both are never driven at once
        if fwd:
            self._b.duty_u16(0)
            self._a.duty_u16(_u16(duty))
        else:
            self._a.duty_u16(0)
            self._b.duty_u16(_u16(duty))
        self.duty = duty
        self.fwd  = fwd

    def stop(self):
        self._a.duty_u16(0)
        self._b.duty_u16(0)
        self.duty = 0


def _mix_target(v):
    """Joystick share -100..100 -> signed duty; tiny values are dead zone."""
    if -8 < v < 8:
        return 0                    # inner track near the 90° mark: stand still
    lo = getattr(config, "MOTOR_MIX_MIN_DUTY", config.MOTOR_MIN_DUTY)
    hi = config.MOTOR_SPEED_FULL
    d = lo + (hi - lo) * (abs(v) - 8) // 92
    return d if v > 0 else -d


class Motors:
    def __init__(self):
        self.right = Track(config.MOTOR_R_IN1, config.MOTOR_R_IN2)
        self.left  = Track(config.MOTOR_L_IN3, config.MOTOR_L_IN4)
        self._dancing = False
        self._stop_dance = [True]
        # stop() bumps the generation: a ramp still running (in any thread)
        # sees it changed and quits instead of driving the tracks again
        self._gen = 0
        self._lock = _thread.allocate_lock()
        # web joystick: last mix() call and whether the watchdog is armed
        self._mix_t = 0
        self._mix_on = False
        self._mix_dog = False

    # ── core drive ───────────────────────────────────────────────────────────
    def drive(self, rd, rf, ld, lf, ramp_ms=None, steps=None, gen=None):
        """Ease both tracks to their target duties. Returns ms consumed.

        Stepping straight to a duty pulls the entire current swing in one go;
        that cliff is what browns out a supply shared with the ESP32. The ramp
        spreads it over MOTOR_RAMP_MS, and both tracks move together so the
        robot does not veer on the way up.

        Reversing a track that is still spinning eases it down to zero first —
        slamming full forward into full reverse is the harshest draw there is,
        and hard on the H-bridge besides.
        """
        ms    = config.MOTOR_RAMP_MS if ramp_ms is None else ramp_ms
        steps = steps or config.MOTOR_RAMP_STEPS
        used  = 0
        # gen comes from the caller when the ramp runs in a thread: taken at the
        # button press, so a Stop that lands before the thread starts still wins
        if gen is None:
            gen = self._gen
        elif gen != self._gen:
            return 0

        # direction flip while moving — ramp down before changing direction
        flip_r = self.right.duty and rf != self.right.fwd
        flip_l = self.left.duty  and lf != self.left.fwd
        if flip_r or flip_l:
            used += self._ramp(0 if flip_r else self.right.duty, self.right.fwd,
                               0 if flip_l else self.left.duty,  self.left.fwd,
                               ms, steps, gen)

        # from rest, climb past the target to break static friction
        peak_r = rd
        peak_l = ld
        if config.MOTOR_BREAKAWAY:
            if rd and not self.right.duty:
                peak_r = max(rd, config.MOTOR_BREAKAWAY)
            if ld and not self.left.duty:
                peak_l = max(ld, config.MOTOR_BREAKAWAY)

        used += self._ramp(peak_r, rf, peak_l, lf, ms, steps, gen)
        if self._gen != gen:
            return used                 # stopped while ramping
        if peak_r != rd or peak_l != ld:
            # Hold the kick. The ramp only reaches the breakaway duty on its
            # final step, so dropping straight back to the target gave it one
            # step interval at full torque — enough on a hard floor, not enough
            # to break a track loose on carpet.
            if config.MOTOR_KICK_MS > 0:
                utime.sleep_ms(config.MOTOR_KICK_MS)
                used += config.MOTOR_KICK_MS
            with self._lock:
                if self._gen == gen:
                    self.right.set(rd, rf)      # ease back off the breakaway overshoot
                    self.left.set(ld, lf)
        return used

    def _set_both(self, rd, rf, ld, lf, gen):
        """Set both tracks unless stop() came in meanwhile. False = stopped."""
        with self._lock:
            if gen is not None and self._gen != gen:
                return False
            self.right.set(rd, rf)
            self.left.set(ld, lf)
            return True

    def _ramp(self, r_target, rf, l_target, lf, ms, steps, gen=None):
        r0, l0 = self.right.duty, self.left.duty

        # Starting from rest, begin the ramp at MOTOR_MIN_DUTY rather than 0.
        # Below that a loaded track only buzzes and draws stall current, so a
        # ramp from 0 spends its first half going nowhere — which is most of
        # why starting on a soft surface failed. Only applies on the way up;
        # ramp-downs and reversals still ease all the way to 0.
        floor = config.MOTOR_MIN_DUTY
        if floor:
            if r_target and not r0:
                r0 = min(floor, r_target)
            if l_target and not l0:
                l0 = min(floor, l_target)

        if ms <= 0 or steps <= 1 or (r0 == r_target and l0 == l_target):
            self._set_both(r_target, rf, l_target, lf, gen)
            return 0
        dt = ms // steps
        for i in range(1, steps + 1):
            if not self._set_both(r0 + (r_target - r0) * i // steps, rf,
                                  l0 + (l_target - l0) * i // steps, lf, gen):
                return dt * i
            utime.sleep_ms(dt)
        return dt * steps

    # ── named moves ──────────────────────────────────────────────────────────
    # Each returns the milliseconds the ramp consumed, so callers driving in
    # short bursts can subtract it and keep the burst the length they meant.
    def forward(self, speed=None, ramp_ms=None):
        s = speed or config.MOTOR_SPEED_FULL
        return self.drive(s, True, s, True, ramp_ms)

    def backward(self, speed=None, ramp_ms=None):
        s = speed or config.MOTOR_SPEED_FULL
        return self.drive(s, False, s, False, ramp_ms)

    def turn_left(self, speed=None, ramp_ms=None, wait=True):
        s = speed or config.MOTOR_SPEED_TURN
        return self._turn(s, False, s, True, ramp_ms, wait)

    def turn_right(self, speed=None, ramp_ms=None, wait=True):
        s = speed or config.MOTOR_SPEED_TURN
        return self._turn(s, True, s, False, ramp_ms, wait)

    def _turn(self, rd, rf, ld, lf, ramp_ms, wait):
        # pivots ease in over MOTOR_TURN_RAMP_MS unless the caller asks otherwise
        if ramp_ms is None:
            ramp_ms = getattr(config, "MOTOR_TURN_RAMP_MS", None)
            steps = getattr(config, "MOTOR_TURN_RAMP_STEPS", None)
        else:
            steps = None
        if wait:
            return self.drive(rd, rf, ld, lf, ramp_ms, steps)
        # wait=False (web buttons): ramp in the background, so the web thread is
        # free at once and a Stop arriving mid-ramp is handled immediately
        gen = self._gen
        try:
            _thread.start_new_thread(self.drive, (rd, rf, ld, lf, ramp_ms, steps, gen))
        except Exception:
            return self.drive(rd, rf, ld, lf, ramp_ms, steps, gen)   # no thread left: block
        return 0

    def stop(self):
        with self._lock:
            self._gen += 1
            self._mix_on = False
            self.right.stop()
            self.left.stop()

    # ── web joystick ─────────────────────────────────────────────────────────
    def mix(self, x, y):
        """Drive from the web joystick: x = turn, y = speed, both -100..100.

        Steering like a car, not a spin: the knob's distance from the centre is
        the speed, its angle from straight ahead bends the path. The outer track
        runs at that speed, the inner one slows linearly with the angle and
        stops at 90° (knob fully sideways): the robot swings round the standing
        track. x > 0 makes the right track the outer one, as turn_right() does.
        Spinning on the spot stays on the keyboard / voice. The page repeats the call
        about 10 times a second while the finger is down; every call moves each
        track toward its target by at most the elapsed time's share of
        MOTOR_MIX_RAMP_MS (0 -> full), so it eases without blocking. If the
        calls stop for MOTOR_MIX_TIMEOUT_MS the watchdog stops the tracks.
        """
        import math
        x = max(-100, min(100, int(x)))
        y = max(-100, min(100, int(y)))
        speed = min(100, int(math.sqrt(x * x + y * y)))
        # Lower half, by angle below horizontal - no sudden flips anywhere:
        #   0..FADE      forward swing that slows down to a stop as the knob drops
        #   FADE..REV    neutral: standing still
        #   REV..90      reverse, easing in from 0 at REV to full REV_FULL..90
        if y < 0:
            below = math.degrees(math.atan2(-y, abs(x)))
            fade = getattr(config, "MOTOR_MIX_FADE_DEG", 45)
            rev = getattr(config, "MOTOR_MIX_REVERSE_DEG", 60)
            full = getattr(config, "MOTOR_MIX_REVERSE_FULL_DEG", 80)
            if below < fade:
                speed = int(speed * (1 - below / fade))
                y = 0                                            # forward swing
            elif below < rev:
                speed = 0
            else:
                speed = -int(speed * min(1, (below - rev) / max(1, full - rev)))
        ang = math.degrees(math.atan2(abs(x), abs(y))) if (x or y) else 0   # 0 ahead .. 90 sideways
        inner = int(speed * (1 - ang / 90))
        r, l = (speed, inner) if x > 0 else (inner, speed)
        now = utime.ticks_ms()
        dt = utime.ticks_diff(now, self._mix_t) if self._mix_on else 100
        self._mix_t = now
        dt = max(20, min(200, dt))
        step = 1023 * dt // getattr(config, "MOTOR_MIX_RAMP_MS", 500)
        with self._lock:
            self._mix_on = True
            for tr, v in ((self.right, r), (self.left, l)):
                tr_set = _mix_target(v)
                cur = tr.duty if tr.fwd else -tr.duty
                nv = min(tr_set, cur + step) if tr_set > cur else max(tr_set, cur - step)
                floor = getattr(config, "MOTOR_MIX_MIN_DUTY", config.MOTOR_MIN_DUTY)
                if nv and abs(nv) < floor:
                    # below the floor a track only buzzes: start from it, or cut to 0
                    nv = 0 if abs(tr_set) < floor else (floor if tr_set > 0 else -floor)
                if nv:
                    tr.set(abs(nv), nv > 0)
                else:
                    tr.stop()
        if not self._mix_dog:
            self._mix_dog = True
            _thread.start_new_thread(self._mix_watchdog, ())
        return r, l

    def _mix_watchdog(self):
        limit = getattr(config, "MOTOR_MIX_TIMEOUT_MS", 400)
        while True:
            utime.sleep_ms(100)
            if self._mix_on and utime.ticks_diff(utime.ticks_ms(), self._mix_t) > limit:
                print("[MOT] joystick silent: stop")
                self.stop()

    # ── dance ────────────────────────────────────────────────────────────────
    def _dance_loop(self, stop_flag):
        s = config.MOTOR_SPEED_DANCE
        h = s * 2 // 3   # slower track, for wide sweeping arcs
        # (right_duty, right_fwd, left_duty, left_fwd, ms)
        # Per-track duty so one track can idle (pivot on it) or run slower (arc).
        # Both duties 0 = pause. drive() ramps into every step, so keep steps
        # comfortably longer than MOTOR_RAMP_MS.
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
