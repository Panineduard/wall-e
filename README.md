# Wall-E Robot — AI Talking Robot on ESP32

A MicroPython-powered Wall-E robot that listens, thinks, and talks using cloud AI (Ukrainian and English),
streams video from its own camera and is driven from a phone like a remote-controlled rover.

| | | |
|:-:|:-:|:-:|
| ![Wall-E, front](docs/images/photo-front.jpg) | ![Wall-E, side](docs/images/photo-side.jpg) | ![Electronics inside](docs/images/photo-inside.jpg) |
| Front | Side | Inside |

> Photos: drop your own pictures into `docs/images/` with the same names
> (`photo-front.jpg`, `photo-side.jpg`, `photo-inside.jpg`) and they show up here.

## Features

- **Voice dialog** — press the button (or the web page), speak; Whisper → GPT → TTS answers in the robot's voice.
- **Voice commands** — "їдь вперед", "поверни голову", "розкажи казку", "танцюй" and more.
- **Remote-control page** (`http://<robot-ip>/`) — live camera, round joystick with car-like steering,
  head buttons, tales, "say this", Wi-Fi setup; works full-screen on a phone (installable as an app).
- **Camera** — AI-Thinker ESP32-CAM (`camera/RobotCam`) linked to the robot over UART: it takes the robot's
  Wi-Fi, streams MJPEG and has a flash LED; the robot switches it on and off.
- **Follow mode** — the HC-SR04 on the head finds you and the tracks follow.
- **OLED status** — what Wall-E is doing, its IP, distance ahead.
- **Soft driving** — tracks ramp up over ~0.5 s; the robot moves only while you hold the control.
- **3D-printed body** — FreeCAD generators in `3d/` (PETG on a Bambu A1 mini).

| Phone | Desktop |
|:-:|:-:|
| <img src="docs/images/ui-phone.png" width="260" alt="Remote-control page on a phone"> | <img src="docs/images/ui-desktop.png" width="560" alt="Remote-control page on a desktop"> |

| 3D body (FreeCAD) | Camera mount |
|:-:|:-:|
| <img src="docs/images/body-3d.png" width="380" alt="3D model of the body"> | <img src="docs/images/camera-mount.png" width="380" alt="Camera mount with snap hooks"> |

## Hardware

| Part | Role |
|------|------|
| ESP32-S3-DevKitC-1 **N16R8** | Brain — MicroPython, Wi-Fi, 16 MB flash, 8 MB PSRAM |
| MAX98357 I2S mono amplifier (3 W) | Audio output → speaker |
| INMP441 MEMS microphone (I2S) | Audio input ← microphone |
| L298N dual motor driver | Track motors (left + right) |
| Servo motor | Neck / head pan |
| HC-SR04 ultrasonic sensor | Mounted on the head — obstacle avoidance + follow mode |
| 0.91" SSD1306 OLED (128×32, I2C) | Status screen — what Wall-E is doing right now |
| AI-Thinker ESP32-CAM (OV2640) | Video stream + flash LED, UART link to the S3 (see `camera/README.md`) |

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
│   ├── main.py           # State machine (idle → listen → think → speak), commands, guards
│   ├── config.example.py # Template: copy to config.py (git-ignored) and fill in Wi-Fi + API key
│   ├── wifi_manager.py   # Saved networks, auto-reconnect, setup access point
│   ├── web_server.py     # Remote-control page + JSON API (/status, /drive, /cam, /say ...)
│   ├── camera.py         # UART link to the ESP32-CAM
│   ├── motors.py         # L298N tracks: ramps, joystick mix, watchdog
│   ├── servos.py         # Neck servo (pulses cut after each move)
│   ├── distance.py       # HC-SR04 distance + background monitor
│   ├── follow.py         # Follow mode — head sweep for bearing, tracks to steer
│   ├── display.py        # OLED status screen (own thread)
│   ├── ssd1306.py        # SSD1306 OLED driver (from micropython-lib)
│   ├── audio_in.py       # I2S mic → PCM capture → WAV bytes
│   ├── audio_out.py      # WAV bytes → I2S → MAX98357
│   ├── tts_stream.py     # Streamed TTS playback
│   ├── ai_client.py      # Whisper STT + GPT + OpenAI TTS
│   ├── commands.py       # Voice command matching
│   ├── storyteller.py    # Tales
│   ├── persona.py, lang.py, led.py
├── static/               # Web page (index.html), manifest, icon, dance music
├── content/              # Tales and songs
├── camera/               # ESP32-CAM sketches: RobotCam (on the robot), CamSetup (bench)
├── 3d/                   # FreeCAD body: part generators, assembly, print jobs
├── docs/images/          # Pictures for this README
├── tools/
│   ├── upload.py         # Bulk upload src/ + static/ to board via mpremote
│   ├── motor_test.py
│   └── gen_schematic.py  # Builds electrical-schematic.html
├── electrical-schematic.html / .pdf, wiring.html
├── firmware/             # MicroPython .bin file (not committed)
├── wall-e.ino            # Original Arduino demo (reference only)
└── README.md
```

## Wiring

![Signal wiring](docs/images/schematic-signals.png)

![Power rails](docs/images/schematic-power.png)

Full schematic with the pin table: [electrical-schematic.pdf](electrical-schematic.pdf)
(generated from `electrical-schematic.html` by `tools/gen_schematic.py`).


> **Board: ESP32-S3-DevKitC-1 N16R8.** It replaced a LILYGO TTGO T8 V1.7 whose flash chip
> stopped responding (2026-11) — most likely after supply spikes from the motors, so take
> the power advice below seriously. Header names: **J1** = left row (3V3 at the top),
> **J3** = right row (GND at the top), viewed with the USB ports pointing down.
>
> **Pins never to use on this board:** 26–37 (flash + octal PSRAM), 19/20 (USB), 43/44
> (UART0), 0/3/45/46 (boot strapping), 38/48 (on-board RGB LED). **No pin is 5 V
> tolerant.**

### Power rails

| S3 Pin | Voltage | Connect to |
|-------------|---------|------------|
| 3V3 | 3.3 V | INMP441 VDD, OLED VCC |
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

### MEMS Microphone (INMP441) → ESP32-S3

| Mic Pin | S3 GPIO | Notes |
|---------|---------|-------|
| VDD | 3V3 | 3.3 V only — 5 V will damage it |
| GND | GND | |
| SCK (BCLK) | GPIO 10 | bit clock |
| WS (LRC) | GPIO 11 | word select |
| SD (DOUT) | GPIO 12 | data out |
| L/R | GND | **must be connected** — selects left channel |

> The mic now has its own I2S pins (on the TTGO it had to share the amp's clocks).

---

### MAX98357 Amplifier → ESP32-S3

| Amp Pin | S3 GPIO | Notes |
|---------|---------|-------|
| VIN | 5V | |
| GND | GND | |
| BCLK | GPIO 17 | bit clock |
| LRC | GPIO 18 | word select |
| DIN | GPIO 8 | data in |
| SD | GPIO 9 | shutdown — HIGH = on, LOW = mute |
| GAIN | — | see volume note below |

Connect your speaker (4 Ω or 8 Ω) to the amp's **+** and **−** output terminals.

**Volume / GAIN pin:**

| GAIN wiring | Gain |
|-------------|------|
| **100 kΩ resistor from GAIN to GND** | 15 dB — **maximum** |
| GAIN → GND directly | 12 dB |
| Unconnected (floating) | 9 dB — default |
| GAIN → VDD (or the SD pin, which is HIGH while playing) | 6 dB — quieter |
| 100 kΩ from GAIN to VDD | 3 dB — quietest |

> Values from the MAX98357A datasheet. Tying GAIN to the SD pin is a common tip, but SD is
> HIGH during playback, so that gives 6 dB, which is *quieter* than leaving GAIN floating.
> Worse, `main.py` toggles SD for every phrase, so GAIN is not at a fixed level. On this
> robot that jumper made the speaker distort from about −12 dBFS up. **Do not tie GAIN to SD.**


---

### L298N Motor Driver → ESP32-S3

| L298N Pin | S3 GPIO | Notes |
|-----------|---------|-------|
| IN1 | GPIO 4 | right motor — PWM forward |
| IN2 | GPIO 5 | right motor — PWM reverse |
| IN3 | GPIO 7 | left motor — PWM forward |
| IN4 | GPIO 15 | left motor — PWM reverse |
| ENA / ENB | — | **keep the jumpers on** (enable tied to 5 V on the module) |
| 5V | 5V | logic power |
| GND | GND | |

> **4-wire hookup.** With the ENA/ENB jumpers fitted the bridge is always enabled, so
> `motors.py` sets both direction and speed on the IN pins: PWM on IN1 and IN2 held LOW
> drives forward, the reverse pair drives backward, both LOW coasts. GPIO 6 and 16
> (the old ENA/ENB wires) are free.

---

### Servos → ESP32-S3

| Servo | S3 GPIO | Notes |
|-------|---------|-------|
| Neck signal | GPIO 13 | PWM 50 Hz |
| VCC (all) | 5V | |
| GND (all) | GND | |

---

### HC-SR04 Distance Sensor → ESP32-S3

| HC-SR04 Pin | S3 GPIO | Notes |
|-------------|---------|-------|
| VCC | 5V | |
| GND | GND | |
| TRIG | GPIO 2 | |
| ECHO | GPIO 1 | **not 5 V tolerant** — through the divider below |

> **ECHO level shifting:** with the HC-SR04 powered from 5V its ECHO output swings to 5 V,
> which exceeds the S3's 3.3 V input rating. Drop it with a divider:
> `ECHO ──[1 kΩ]──┬── GPIO 1`
> `               └──[2 kΩ]── GND`

---

### Wi-Fi setup

At boot Wall-E tries every saved network that is in range (strongest first), then
`WIFI_SSID` from `config.py` as a fallback. Networks are added from the **WI-FI**
section of the web page and stored on the board in `/wifi.json` — no re-upload needed.

If none connects, he opens his own network **`WALL-E-setup`** (password `SETUP_AP_PASSWORD`,
in `config.py`) and the OLED shows its name and address. Join it from a
phone: the setup page pops up by itself (captive portal; otherwise open
`http://192.168.4.1`). Pick your network, type the password, press **Підключити** —
the robot saves it and restarts into normal mode. Driving from the page still works
while in setup mode; voice and tales need the internet and wait until he is online.

---

### OLED Status Display (0.91" SSD1306, 128×32) → ESP32-S3

| OLED Pin | S3 GPIO | Notes |
|----------|---------|-------|
| VCC | 3V3 | 3.3 V keeps the I2C lines at 3.3 V |
| GND | GND | |
| SCL | GPIO 42 | |
| SDA | GPIO 41 | |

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

Download the **ESP32_GENERIC_S3 — variant SPIRAM_OCT** firmware (octal PSRAM, which is
what the "R8" in N16R8 means) from:
`https://micropython.org/download/ESP32_GENERIC_S3/`

The DevKitC-1 has two USB ports. Flash through the one marked **UART** (or **COM**). If
it will not connect, hold **BOOT**, tap **RST**, release BOOT, and try again.

```powershell
# Erase chip
esptool --chip esp32s3 --port COM7 erase-flash

# Flash — on the S3 the image goes to address 0 (the old ESP32 used 0x1000)
esptool --chip esp32s3 --port COM7 --baud 460800 write-flash -z 0 firmware\ESP32_GENERIC_S3-SPIRAM_OCT-<date>-v1.28.0.bin
```

Check that the PSRAM was found: `mpremote connect COM7 exec "import gc; print(gc.mem_free())"`
should print several million bytes, not ~300 000.

### 4. Configure the project

Copy `src/config.example.py` to `src/config.py` (git-ignored) and edit it:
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
