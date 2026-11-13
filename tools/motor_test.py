"""Do the tracks move, and does each one go both ways? Run before debugging.

    mpremote connect COM<N> run tools/motor_test.py

Prop the robot up so the tracks spin free, then watch them. This talks to the
pins directly and deliberately bypasses motors.py, so nothing in the drive logic
can colour the result.

The L298N's ENA/ENB jumpers are fitted (4-wire hookup), so the enable is always
on and the tracks move with the two IN pins alone: no PWM, no ramp, full power
the instant it starts. That is
NOT how the robot drives — motors.py ramps every move, because starting flat out
browns out the supply. This test is deliberately the worst case, which is what
makes it a useful power diagnostic.

    If the board resets when you run this but is stable under normal driving,
    that is the brownout, and it confirms the ramp is doing its job. Prop the
    robot up, keep the run short, and expect a reset on a marginal pack.

WHAT YOU SHOULD SEE
    Each track runs forward for two seconds, coasts, then runs back for two
    seconds. Both should be equally fast. If so, the motor path is fine and any
    fault is in software.

IF A TRACK DOES NOT MOVE AT ALL
    Check that side's wiring: the two IN pins, the motor terminals, the shared
    ground between the L298N and the board — and that the ENA/ENB jumper for
    that side is fitted. Without it the enable floats and the track never runs.

IF BOTH TRACKS ARE SLOW
    It is power, not code — this test is already giving them everything the
    driver can pass. Measure at the motor terminals WHILE it is driving, not at
    rest. The L298N drops ~2 V, so a 7.4 V pack leaves ~5.4 V at the motor and a
    5 V bank leaves ~3 V, which will not move loaded tracks.

IF A TRACK RUNS THE WRONG WAY
    Swap that motor's two terminals, or swap its IN pins in config.py.
"""
import utime
from machine import Pin

import config

HOLD_MS = 2000
PAUSE_MS = 700


def _run(name, in_a, in_b):
    a  = Pin(in_a, Pin.OUT)
    b  = Pin(in_b, Pin.OUT)
    print("\n--- %s track (IN %d/%d) ---" % (name, in_a, in_b))
    try:
        print("  forward")
        a.value(1); b.value(0)
        utime.sleep_ms(HOLD_MS)

        print("  coast")
        a.value(0); b.value(0)
        utime.sleep_ms(PAUSE_MS)

        print("  reverse")
        a.value(0); b.value(1)
        utime.sleep_ms(HOLD_MS)
    finally:
        # must run even on Ctrl-C, or the track keeps spinning
        a.value(0)
        b.value(0)


try:
    _run("RIGHT", config.MOTOR_R_IN1, config.MOTOR_R_IN2)
    _run("LEFT",  config.MOTOR_L_IN3, config.MOTOR_L_IN4)
    print("\nDone. Did both tracks run both ways, at full speed?")
    print("  yes -> the motor path is fine, any fault is in software")
    print("  no  -> see the notes at the top of this file")
except KeyboardInterrupt:
    print("\nstopped")
