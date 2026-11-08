# Wall-E Robot — AI Talking Robot on ESP32

A MicroPython-powered Wall-E robot that listens, thinks, and talks using cloud AI (Ukrainian language).

## Hardware

| Part | Role |
|------|------|
| LILYGO TTGO T8 V1.7 (ESP32-WROVER) | Brain — MicroPython, WiFi, 4 MB PSRAM |
| MAX98357 I2S mono amplifier (3 W) | Audio output → speaker |
| INMP441 MEMS microphone (I2S) | Audio input ← microphone |
| L298N dual motor driver | Track motors (left + right) |
| Servo motor | Neck / head pan |
| HC-SR04 ultrasonic sensor | Mounted on the head — obstacle avoidance + follow mode |
| 0.91" SSD1306 OLED (128×32, I2C) | Status screen — what Wall-E is doing right now |

## AI Pipeline

```
[BOOT button] or [Web UI button]
        │
        ▼
  MEMS mic (I2S)
        │  PCM audio buffer (in PSRAM)
        ▼
  Whisper API  ──→  transcribed text (Ukrainian)
        │
        ▼
  GPT-4o       ──→  reply text (Ukrainian)
        │
        ▼
  OpenAI TTS   ──→  PCM audio (voice: alloy)
        │
        ▼
  MAX98357 (I2S) ──→ speaker
```

## Project Layout

```
wall-e/
├── src/                  # MicroPython source — deploy to board
│   ├── main.py           # State machine (idle → listen → think → speak)
│   ├── config.py         # Pin map, WiFi credentials, API keys, feature flags
│   ├── wifi_manager.py   # WiFi connect / auto-reconnect
│   ├── motors.py         # L298N PWM track control
│   ├── servos.py         # Neck servo
│   ├── distance.py       # HC-SR04 distance measurement
│   ├── follow.py         # Follow mode — head sweep for bearing, tracks to steer
│   ├── display.py        # OLED status screen (own thread)
│   ├── ssd1306.py        # SSD1306 OLED driver (from micropython-lib)
│   ├── audio_in.py       # I2S mic → PCM capture → WAV bytes
│   ├── audio_out.py      # WAV bytes → I2S → MAX98357
│   └── ai_client.py      # Whisper STT + GPT-4o + OpenAI TTS
├── tools/
│   └── upload.py         # Bulk upload src/ to board via mpremote
├── firmware/             # MicroPython .bin file (not committed)
├── wall-e.ino            # Original Arduino demo (reference only)
└── README.md
```

## Wiring

### Power rails

| TTGO T8 Pin | Voltage | Connect to |
|-------------|---------|------------|
| 3V3 | 3.3 V | MEMS mic VDD only |
| 5V | 5 V | MAX98357 VIN, HC-SR04 VCC, L298N logic |
| GND | 0 V | all modules — any GND pin, they are all shared |

> All GND pins on the board are internally connected. One GND pin per module is enough; you do not need a separate GND for each one.

> **Motor supply is separate.** The L298N motor rail (VS/12V terminal) wants its own pack —
> 7.4 V (2S LiPo) or 6×AA — with grounds tied together. The L298N drops ~2 V across its
> H-bridge, so **the motors always see supply minus ~2 V**: a 5 V USB bank leaves ~3 V at
> the motor, which is not enough to move loaded tracks.

**If the tracks buzz but barely move**, work through these in order:

1. **Measure the voltage at the motor terminals while it is trying to move**, not at rest.
   A sagging reading means the supply cannot deliver the stall current.
2. **Raise `MOTOR_SPEED_DANCE` / `FOLLOW_SPEED`.** Duty below roughly 40 % of 1023 often
   cannot break static friction at all.
3. **Soften the start.** Every move ramps from its current duty to the target over
   `MOTOR_RAMP_MS` in `MOTOR_RAMP_STEPS` increments, rather than stepping straight there.
   Lengthen the ramp or add steps if the supply still sags. `MOTOR_RAMP_MS = 0` reverts to
   stepping straight to the target.
4. **Lower `MOTOR_BREAKAWAY`.** Starting from rest the ramp climbs past the target to this
   duty to break static friction, then eases back. It is reached via the ramp, so it is
   not a step change — but it is still the highest current the pack sees. `0` disables the
   overshoot.

### The board resets while dancing

Almost always a **brownout**: motor current sags the 3.3 V rail below the ESP32's
detector threshold. The dip lasts milliseconds, far too brief to see on the power LED, so
a steady LED does **not** rule this out.

Confirm it rather than guessing — `main.py` prints the reason for the last restart at
boot. Watch with `mpremote connect COM<N> repl`, trigger a dance, and read the line after
it comes back:

```
Reset cause: 6 ['BROWNOUT_RESET']
```

If it says brownout, work down the list above, starting with a separate motor pack. If it
says `WDT_RESET` or something else, the cause is elsewhere — the ramp and supply are not
the problem.

---

### MEMS Microphone (INMP441) → TTGO T8

| Mic Pin | TTGO T8 | Notes |
|---------|---------|-------|
| VDD | 3V3 | 3.3 V only — 5 V will damage it |
| GND | GND | |
| SCK (BCLK) | GPIO 26 | bit clock — **shared** with the amp's BCLK |
| WS (LRC) | GPIO 22 | word select — **shared** with the amp's LRC |
| SD (DOUT) | GPIO 33 | data out |
| L/R | GND | **must be connected** — selects left channel |

> **Why the mic shares the amp's clocks:** the board has no free output pins left, so the
> mic's SCK/WS sit in parallel with the amp's BCLK/LRC, freeing GPIO 32/25 for the OLED.
> This works only because mic and speaker never run at the same time — `main.py` turns the
> mic off before every playback. Any new code that plays audio must keep doing that.

---

### MAX98357 Amplifier → TTGO T8

| Amp Pin | TTGO T8 | Notes |
|---------|---------|-------|
| VIN | 5V | |
| GND | GND | |
| BCLK | GPIO 26 | bit clock |
| LRC | GPIO 22 | word select |
| DIN | GPIO 21 | data in |
| SD | GPIO 19 | shutdown — HIGH = on, LOW = mute |
| GAIN | — | see volume note below |

Connect your speaker (4 Ω or 8 Ω) to the amp's **+** and **−** output terminals.

**Volume / GAIN pin:**

| GAIN wiring | Volume |
|-------------|--------|
| Unconnected (floating) | 9 dB — default |
| GAIN → GND | 6 dB — quieter |
| GAIN → SD pin (GPIO 19) | 15 dB — **maximum, recommended** |

> To get maximum volume with zero CPU cost: bridge the **GAIN** pin directly to the **SD** pin on the MAX98357 board with a short wire or solder bridge.

---

### L298N Motor Driver → TTGO T8

| L298N Pin | TTGO T8 | Notes |
|-----------|---------|-------|
| IN1 | GPIO 27 | right motor direction |
| IN2 | GPIO 4 | right motor direction |
| ENA | GPIO 14 | right motor PWM speed — add 10kΩ pull-down to GND |
| IN3 | GPIO 13 | left motor direction |
| IN4 | GPIO 12 | left motor direction |
| ENB | GPIO 15 | left motor PWM speed — add 10kΩ pull-down to GND |
| 5V | 5V | logic power |
| GND | GND | |

---

### Servos → TTGO T8

| Servo | TTGO T8 | Notes |
|-------|---------|-------|
| Neck signal | GPIO 23 | PWM 50 Hz |
| VCC (all) | 5V | |
| GND (all) | GND | |

---

### HC-SR04 Distance Sensor → TTGO T8

| HC-SR04 Pin | TTGO T8 | Notes |
|-------------|---------|-------|
| VCC | 5V | |
| GND | GND | |
| TRIG | GPIO 2 | |
| ECHO | GPIO 36 (silkscreened **`VP`** or **`SVP`**) | input-only pin — **not 5 V tolerant**, see divider below |

> **Note on labelling:** the T8 does not print `36` on the board. GPIO 36 is marked `VP` or
> `SVP` depending on board revision — both mean SENSOR_VP. The adjacent `VN` / `SVN` is GPIO 39.

> **ECHO level shifting:** with the HC-SR04 powered from 5V its ECHO output swings to 5 V,
> which exceeds the ESP32's 3.3 V input rating. Drop it with a divider:
> `ECHO ──[1 kΩ]──┬── SVP (GPIO 36)`
> `               └──[2 kΩ]── GND`

---

### OLED Status Display (0.91" SSD1306, 128×32) → TTGO T8

| OLED Pin | TTGO T8 | Notes |
|----------|---------|-------|
| VCC | 3V3 | 3.3 V keeps the I2C lines at 3.3 V |
| GND | GND | |
| SCL | GPIO 32 | freed by moving the mic onto the amp clocks |
| SDA | GPIO 25 | |

The module has its own pull-up resistors, so nothing else is needed.

What it shows:

```
DANCING          ← what he is doing, double size
kolobok        / ← detail (tale name, drive direction, follow phase, IP when idle) + busy spinner
42cm  spd78%  F  ← last distance reading, drive speed, F = follow mode on
```

During boot it shows the boot stage (booting → WiFi → hello) and flags **BROWNOUT reset!**
if that is why the board last restarted. Settings are the `OLED_*` values in `config.py`;
set `OLED_FLIP = True` if it is mounted upside down. No display connected is fine — it logs
`[OLED] not available` and carries on.

---

### Follow Mode

`ENABLE_DISTANCE` + `ENABLE_FOLLOW` put a **🎯 Слідкуй за мною** toggle in the web UI.
Follow mode stays off until you press it — Wall-E never starts chasing on his own. On
switch-on he announces «Йду тебе шукати!» (`FOLLOW_GREETING`) and begins searching.
Tunables live in `config.py` (`FOLLOW_*`).

**Direction comes from turning the head.** The HC-SR04 rides on the neck and reads
straight ahead only, so left/right is recovered by panning: Wall-E sweeps the neck across
`FOLLOW_SCAN_ANGLES` — a full 180°, so he can spot you almost beside him — takes the
nearest hit as the bearing to you, keeps the head aimed there, then pivots the tracks
until the head is back near centre — head finds you, body turns to follow.

> ⚠️ **Check the neck's mechanical range before running this.** `FOLLOW_HEAD_MIN` /
> `FOLLOW_HEAD_MAX` default to a full 0–180°. If the head physically cannot turn that far
> the servo stalls against its stop, draws locked-rotor current and will burn out. Narrow
> them to whatever the head actually reaches.

When he closes to within `FOLLOW_FOUND_CM` he announces «Я тебе знайшов!»
(`FOLLOW_FOUND_PHRASE`). It fires once per acquisition — sitting inside the deadband will
not repeat it, and it re-arms only after you move back past
`FOLLOW_FOUND_CM + FOLLOW_FOUND_CLEAR_CM`.

Because neighbouring sweep angles usually both see you at nearly the same range, the
bearing is the *average* of every angle that sees you (within `FOLLOW_GROUP_CM`), not the
single closest reading. Taking the closest alone lands on an arbitrary edge of the target
and loses the left/right information when two angles tie.

How it behaves:

- Sweeps one angle per main-loop tick, so the button and web UI stay responsive. Five
  angles over 180° means a full sweep takes roughly 2 s — wider coverage costs
  acquisition speed. Drop angles from `FOLLOW_SCAN_ANGLES` to trade back.
- Head settle time scales with travel (`FOLLOW_HEAD_SETTLE_MS` + `FOLLOW_HEAD_DEG_MS` per
  degree). A sweep wrapping 180°→0° needs far longer to arrive than a 45° step, and
  pinging mid-swing measures whatever the sensor passed on the way.
- Once locked, re-aims the head every `FOLLOW_RECHECK_N` ticks by probing
  ±`FOLLOW_SCAN_STEP` either side of the current aim.
- Pivots the body when the head is more than `FOLLOW_CENTER_DEG` off centre.
  `FOLLOW_TURN_DEG` is how much head offset one `FOLLOW_TURN_MS` burst buys back — it only
  needs to be approximately right, the loop converges either way.
- Drives in short bursts: a `FOLLOW_RAMP_MS` soft start, then `FOLLOW_PULSE_MS` held at
  `FOLLOW_SPEED`, then stop and re-measure. The pulse and turn times are hold time *after*
  the ramp — the ramp is spin-up, not travel, so it is not deducted from them.
- Holds `FOLLOW_TARGET_CM` with a `FOLLOW_DEADBAND_CM` dead zone so he doesn't twitch.
- Always retreats below `FOLLOW_MIN_CM`, whatever else is going on.
- Goes back to sweeping after the target has been missing for `FOLLOW_LOST_MS`.
- Yields to the web UI drive buttons for `FOLLOW_MANUAL_MS` after each command.
- Never drives while nothing is in range — no target means keep sweeping, not move.

**Follow mode replaces obstacle avoidance** — the two contradict each other, since `_avoid()`
retreats from anything within `DIST_OBSTACLE_CM` while follow mode wants to sit at
`FOLLOW_TARGET_CM`. `FOLLOW_MIN_CM` serves as the collision floor instead. Set
`ENABLE_FOLLOW = False` to get avoidance back.

---

### Trigger Button

The built-in **BOOT button** (GPIO 0) is used as the talk trigger — no extra wiring needed.

---

## Getting Started

### 1. Create a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

> If PowerShell blocks script execution run:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 2. Install host tools

```powershell
pip install mpremote esptool
```

### 3. Flash MicroPython firmware

Download **Firmware (Support for SPIRAM / WROVER)** from:
`https://micropython.org/download/ESP32_GENERIC/`

Place the `.bin` file in the `firmware/` folder, then:

```powershell
# Erase chip
esptool --chip esp32 --port COM7 erase_flash

# Flash (replace filename with your download)
esptool --chip esp32 --port COM7 --baud 460800 write_flash -z 0x1000 firmware\ESP32_GENERIC-SPIRAM-20260406-v1.28.0.bin
```

### 4. Configure the project

Edit `src/config.py`:
- Set `WIFI_SSID` and `WIFI_PASSWORD`
- Set `OPENAI_API_KEY`
- Set feature flags for hardware not yet connected:

```python
ENABLE_MOTORS   = False   # set True when L298N is wired
ENABLE_SERVOS   = False   # set True when servos are wired
ENABLE_DISTANCE = False   # set True when HC-SR04 is wired
ENABLE_FOLLOW   = False   # follow mode — needs DISTANCE + MOTORS, see above
```

### 5. Upload source files

```powershell
python tools/upload.py COM7
```

### 6. Run

Open REPL and soft-reboot:

```powershell
mpremote connect COM7 repl
# then press Ctrl+D to reboot
```

Or just reset the board — `main.py` runs automatically on boot.

Open `http://<board-ip>` in a browser to use the web UI (talk, fairy tales, songs, dance, motor control, head control).

Or press the **BOOT button** on the board to talk directly.

---

## Iterating after changes

```powershell
# Upload a single changed file
mpremote connect COM7 fs cp src/audio_in.py :/audio_in.py

# Upload everything
python tools/upload.py COM7

# Reset board
mpremote connect COM7 reset
```

---

## Quick Reference

| Task | Command |
|------|---------|
| Open REPL | `mpremote connect COM7 repl` |
| List files on board | `mpremote connect COM7 fs ls /` |
| Upload one file | `mpremote connect COM7 fs cp src/X.py :/X.py` |
| Upload all | `python tools/upload.py COM7` |
| Reset board | `mpremote connect COM7 reset` |
| Watch serial logs | `mpremote connect COM7` |

---

## State Machine

```
IDLE ──[button]──▶ LISTENING ──[4 s]──▶ THINKING
                                              │
                   IDLE ◀──── SPEAKING ◀──────┘
                   IDLE ◀── AVOIDING (obstacle detected)
```

## Dependencies (MicroPython built-ins — nothing to install on board)

- `machine.I2S` — audio in/out
- `machine.PWM` + `machine.Pin` — servos, motors
- `network` — WiFi
- `urequests` — HTTP API calls
- `ujson` — JSON parsing
- `utime` — timing
