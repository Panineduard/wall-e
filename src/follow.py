import utime
import config
import distance

_SEARCH = 0
_TRACK  = 1


class Follower:
    """Follows a target using the single HC-SR04 mounted on the head.

    One sensor only sees straight ahead, so the bearing to the target comes
    from panning the neck: sweep a few angles, take the nearest hit as the
    direction, then keep the head aimed there while the tracks pivot to bring
    it back to centre. Distance holding happens once the head is roughly
    forward again.

    Off until the web UI switches it on — Wall-E never starts chasing on his
    own. The sweep is spread one angle per `update()` so the main loop keeps
    servicing the button and web requests.
    """

    def __init__(self, motors, servos=None):
        self._motors    = motors
        self._servos    = servos
        self.active     = False
        self._mode      = _SEARCH
        self._scan_i    = 0
        self._scan      = []
        self._angle     = config.SERVO_NECK_CENTER
        self._ticks     = 0
        self._last_seen = utime.ticks_ms()
        self._found     = False   # latched once he has closed in on the target
        self._announce  = False   # pending "I found you", collected by main

    # ── control ──────────────────────────────────────────────────────────────
    def start(self):
        self.active = True
        self._last_seen = utime.ticks_ms()
        self._restart_search()

    def stop(self):
        self.active = False
        self._motors.stop()
        self._center_head()

    def pause(self):
        """Stop moving but stay switched on — re-acquires on the next tick."""
        self._motors.stop()
        self._restart_search()

    def _restart_search(self):
        self._mode   = _SEARCH
        self._scan_i = 0
        self._scan   = []
        self._found  = False      # a fresh target can be announced again

    def take_found(self):
        """True once each time he closes in on the target. Clears on read.

        The main loop owns the speaker, so this is collected there rather than
        spoken from inside the follow tick.
        """
        if self._announce:
            self._announce = False
            return True
        return False

    def phase(self):
        """Short ASCII description for the OLED."""
        if self._mode == _SEARCH:
            return "searching"
        return "found you" if self._found else "tracking"

    # ── head ─────────────────────────────────────────────────────────────────
    def _angles(self):
        # without servos there is nothing to pan — only look straight ahead
        if not self._servos:
            return (config.SERVO_NECK_CENTER,)
        return config.FOLLOW_SCAN_ANGLES

    def _look(self, angle):
        angle = max(config.FOLLOW_HEAD_MIN, min(config.FOLLOW_HEAD_MAX, angle))
        travel = abs(angle - self._angle)
        self._angle = angle
        if self._servos and travel:
            self._servos.neck.write(angle)
            # settle scales with travel — a sweep wrapping 180°→0° takes far
            # longer to arrive than a 45° step, and pinging mid-swing reads
            # whatever the sensor happened to be pointing at on the way
            utime.sleep_ms(config.FOLLOW_HEAD_SETTLE_MS +
                           travel * config.FOLLOW_HEAD_DEG_MS)

    def _center_head(self):
        self._look(config.SERVO_NECK_CENTER)

    # ── main tick ────────────────────────────────────────────────────────────
    def update(self):
        """Call from the main loop. Returns True while follow mode is on."""
        if not self.active:
            return False
        if self._mode == _SEARCH:
            return self._search()
        return self._track()

    def _search(self):
        """One sweep angle per call — ping here, decide once the sweep is done."""
        angles = self._angles()
        self._look(angles[self._scan_i])
        self._scan.append(distance.read_cm_median())
        self._scan_i += 1

        if self._scan_i < len(angles):
            return True

        best_a, best_cm = self._bearing(angles, self._scan)
        self._scan_i = 0
        self._scan   = []

        if best_a is None:
            self._motors.stop()     # nothing in range — sweep again
            return True

        self._look(best_a)
        self._mode      = _TRACK
        self._ticks     = 0
        self._last_seen = utime.ticks_ms()
        print("Follow: locked on at", int(best_cm), "cm, head", best_a)
        return True

    def _track(self):
        self._ticks += 1
        if self._ticks % config.FOLLOW_RECHECK_N == 0:
            self._reaim()

        cm  = distance.read_cm_median()
        now = utime.ticks_ms()

        if cm is None or cm > config.FOLLOW_MAX_CM:
            self._motors.stop()
            if utime.ticks_diff(now, self._last_seen) > config.FOLLOW_LOST_MS:
                print("Follow: target lost — sweeping")
                self._restart_search()
            return True
        self._last_seen = now

        # caught up — announce once, and re-arm only after the target pulls
        # away again, so settling inside the deadband doesn't repeat it
        if not self._found and cm <= config.FOLLOW_FOUND_CM:
            self._found    = True
            self._announce = True
            print("Follow: found target at", int(cm), "cm")
        elif self._found and cm > config.FOLLOW_FOUND_CM + config.FOLLOW_FOUND_CLEAR_CM:
            self._found = False

        # head is off to one side — pivot the body to bring it back to centre
        off = self._angle - config.SERVO_NECK_CENTER
        if abs(off) > config.FOLLOW_CENTER_DEG:
            if off > 0:
                self._motors.turn_left(config.FOLLOW_TURN_SPEED,
                                       ramp_ms=config.FOLLOW_RAMP_MS)
                give_back = -config.FOLLOW_TURN_DEG
            else:
                self._motors.turn_right(config.FOLLOW_TURN_SPEED,
                                        ramp_ms=config.FOLLOW_RAMP_MS)
                give_back = config.FOLLOW_TURN_DEG
            utime.sleep_ms(config.FOLLOW_TURN_MS)
            self._motors.stop()
            # the body swung that way, so the head needs less offset than before
            self._look(self._angle + give_back)
            return True

        # aimed roughly forward — hold the set distance
        error = cm - config.FOLLOW_TARGET_CM
        if cm < config.FOLLOW_MIN_CM:
            self._pulse(self._motors.backward)      # too close — always retreat
        elif error > config.FOLLOW_DEADBAND_CM:
            self._pulse(self._motors.forward)
        elif error < -config.FOLLOW_DEADBAND_CM:
            self._pulse(self._motors.backward)
        else:
            self._motors.stop()                     # inside the deadband
        return True

    def _reaim(self):
        """Peek either side of the current aim, follow the target if it drifted."""
        if not self._servos:
            return
        base   = self._angle
        probes = (base, base - config.FOLLOW_SCAN_STEP, base + config.FOLLOW_SCAN_STEP)
        reads  = []
        for a in probes:
            self._look(a)
            reads.append(distance.read_cm_median())
        best_a, _ = self._bearing(probes, reads)
        self._look(base if best_a is None else best_a)

    # ── helpers ──────────────────────────────────────────────────────────────
    def _bearing(self, angles, reads):
        """Aim angle for the nearest target, or (None, None) if nothing is in range.

        Neighbouring sweep angles usually both see the same target at nearly the
        same range, so picking the single closest reading lands on an arbitrary
        edge of it — and when the two tie, on whichever was swept first. That
        loses the very left/right information the sweep exists to recover.
        Averaging every angle that sees the target aims at its middle instead.
        """
        best = None
        for cm in reads:
            if cm is not None and cm <= config.FOLLOW_MAX_CM:
                if best is None or cm < best:
                    best = cm
        if best is None:
            return None, None

        total = n = 0
        for i in range(len(angles)):
            cm = reads[i]
            if cm is None or cm > config.FOLLOW_MAX_CM:
                continue
            if cm - best <= config.FOLLOW_GROUP_CM:   # same target, not a far wall
                total += angles[i]
                n += 1
        return total // n, best

    def _pulse(self, drive):
        # Hold for the full pulse AFTER the ramp. The ramp is spin-up, not
        # travel — subtracting it from a 120 ms burst left no hold at all and
        # the tracks never actually moved.
        drive(config.FOLLOW_SPEED, ramp_ms=config.FOLLOW_RAMP_MS)
        utime.sleep_ms(config.FOLLOW_PULSE_MS)
        self._motors.stop()
