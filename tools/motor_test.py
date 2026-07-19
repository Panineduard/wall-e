"""Does PWM actually control motor speed? Run before debugging speed in software.

    mpremote connect COM<N> run tools/motor_test.py

Prop the robot up so the tracks spin free, then watch them. Each duty is held
for two seconds with no ramp and no breakaway kick — this talks to the pins
directly and deliberately bypasses motors.py, so nothing in the drive logic can
colour the result.

WHAT YOU SHOULD SEE
    Clearly different speeds, each step faster than the last: 300 crawls, 1023
    rips. PWM works, and any speed problem is in software.

WHAT IT MEANS IF THE TOP STEP IS SLOWER THAN THE ONE BELOW IT
    The 950 and 1023 steps are there to catch exactly this. If 1023 is no
    faster than 950 — or slower — the fault is electrical, not software: at full
    duty the motors draw continuously, the pack sags, and the L298N's own ~2 V
    drop grows with the current it is passing, so the motor can end up seeing
    less voltage than it did at 93 %. That is a power problem — a stiffer pack
    and heavier motor wiring — and no config value will work around it.

    This test always uses PWM, including at 1023 — the same as the robot does
    by default. (If you have turned on config.MOTOR_FULL_IS_LEVEL, the robot
    holds the enable pin HIGH at full duty instead and this test no longer
    matches it at the top step.)

WHAT IT MEANS IF EVERY STEP LOOKS THE SAME
    The enable pin is not doing anything, and no config value will ever change
    that. Almost always the L298N's ENA/ENB jumpers: those little plastic
    shunts tie EN to +5 V, which pins the driver permanently on and makes it
    ignore the PWM entirely. Pull them off and wire ENA -> MOTOR_R_EN and
    ENB -> MOTOR_L_EN. Otherwise check those two wires and the board's ground.

    (If nothing moves at all, that is a different fault: power or wiring.)
"""
import utime
from machine import Pin, PWM

import config

STEPS = (300, 600, 850, 950, 1023)
HOLD_MS = 2000


def _run(name, in_a, in_b, en_pin):
    a  = Pin(in_a, Pin.OUT)
    b  = Pin(in_b, Pin.OUT)
    en = PWM(Pin(en_pin), freq=config.MOTOR_PWM_FREQ)
    print("\n--- %s track (IN %d/%d, EN %d) ---" % (name, in_a, in_b, en_pin))
    try:
        a.value(1)
        b.value(0)
        for duty in STEPS:
            pct = duty * 100 // 1023
            print("  duty %4d  (%3d%% of full scale)" % (duty, pct))
            en.duty(duty)
            utime.sleep_ms(HOLD_MS)
    finally:
        # must run even on Ctrl-C, or the track keeps spinning
        en.duty(0)
        a.value(0)
        b.value(0)
        en.deinit()


try:
    _run("RIGHT", config.MOTOR_R_IN1, config.MOTOR_R_IN2, config.MOTOR_R_EN)
    _run("LEFT",  config.MOTOR_L_IN3, config.MOTOR_L_IN4, config.MOTOR_L_EN)
    print("\nDone. Did the speed change between steps?")
    print("  yes -> PWM works, the fault is in software")
    print("  no  -> check the ENA/ENB jumpers (see the notes at the top of this file)")
except KeyboardInterrupt:
    print("\nstopped")
