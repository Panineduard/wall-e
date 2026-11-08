"""Do the tracks move, and does each one go both ways? Run before debugging.

    mpremote connect COM<N> run tools/motor_test.py

Prop the robot up so the tracks spin free, then watch them. This talks to the
pins directly and deliberately bypasses motors.py, so nothing in the drive logic
can colour the result.

It holds the enable pin HIGH for the whole run and moves the tracks with the two
direction pins alone: no PWM, no ramp, full power the instant it starts. That is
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
    Check that side's wiring: the two direction pins, the enable pin, the motor
    terminals, and the shared ground between the L298N and the board. If the
    L298N's ENA/ENB jumper is fitted, the enable pin is tied to +5 V and this
    test cannot control it — which is harmless here, since the robot holds that
    pin HIGH anyway, but it means an enable wiring fault would be invisible.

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


def _run(name, in_a, in_b, en_pin):
    a  = Pin(in_a, Pin.OUT)
    b  = Pin(in_b, Pin.OUT)
    en = Pin(en_pin, Pin.OUT)
    print("\n--- %s track (IN %d/%d, EN %d) ---" % (name, in_a, in_b, en_pin))
    try:
        en.value(1)             # held HIGH for the whole run, as the robot does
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
        en.value(0)


try:
    _run("RIGHT", config.MOTOR_R_IN1, config.MOTOR_R_IN2, config.MOTOR_R_EN)
    _run("LEFT",  config.MOTOR_L_IN3, config.MOTOR_L_IN4, config.MOTOR_L_EN)
    print("\nDone. Did both tracks run both ways, at full speed?")
    print("  yes -> the motor path is fine, any fault is in software")
    print("  no  -> see the notes at the top of this file")
except KeyboardInterrupt:
    print("\nstopped")
