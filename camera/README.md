# WALL-E camera (ESP32-CAM)

AI-Thinker ESP32-CAM (OV2640, 4 MB PSRAM) that streams what WALL-E sees.
Two sketches share the same camera code and the same saved picture settings:

| Sketch | When to use | Needs the robot |
|---|---|---|
| [`CamSetup/`](CamSetup/CamSetup.ino) | On the bench: set up Wi-Fi, check the picture, tune and save picture settings | no |
| [`RobotCam/`](RobotCam/RobotCam.ino) | Mounted in the robot: asks WALL-E for its Wi-Fi over UART, WALL-E switches it on/off | yes (works alone too) |

Both are built for board **AI Thinker ESP32-CAM** (`esp32:esp32:esp32cam`), core esp32 4.0.0.
The camera has no display: its state goes to WALL-E's OLED.

## Flashing (ESP32-CAM-MB shield)

The shield's auto-reset does not work on this PC. Verified sequence:

1. Unplug USB.
2. Hold **both** buttons: **IO0** and **RST**.
3. Plug USB in while holding both.
4. Release **RST**, keep **IO0** held until the log shows `Writing at 0x...`.
5. When it says `Hard resetting...`, press **RST** to start the sketch.

Upload speed 115200 (Tools → Upload Speed). Port: the CH340, usually COM11.
More troubleshooting: `D:\Arduino\ESP-32Cam\README.md`.

## CamSetup: first-time setup

1. Flash `CamSetup`, press RST, open Serial Monitor at 115200.
2. No Wi-Fi saved yet: the camera opens the network **WALL-E-cam** (password: `SETUP_AP_PASS` in `secrets.h`, copy it from `secrets.example.h`).
   Join it from a phone; the setup page opens by itself (or go to `http://192.168.4.1`).
   Pick the same Wi-Fi WALL-E uses (2.4 GHz) and type its password.
3. The camera joins it and prints:
   ```
   Camera ready: http://192.168.x.x
     picture settings: http://192.168.x.x/setup
     video:            http://192.168.x.x:81/stream
   ```
4. Open `/setup` → **Усі налаштування**: pick resolution (VGA is a good start for driving),
   quality, vertical flip / mirror for how the camera is mounted, brightness.
   Back on `/setup` press **Зберегти**. The settings are kept in the camera's flash and
   `RobotCam` uses them too.

Forget Wi-Fi: open `/wifi-reset?confirm=1` (RobotCam: also the `WIFI RESET` command).
IO0 is the camera clock pin: it is never used as a button, or the sensor fails to start (error 0x106).
Red LED on the back: solid = connecting, blinking = setup network open, off = on Wi-Fi.

## RobotCam: in the robot

### Wiring

| WALL-E (ESP32-S3) | | ESP32-CAM | Note |
|---|---|---|---|
| GPIO 6 (TX) | → 1 kΩ → | IO13 (RX) | |
| GPIO 16 (RX) | ← 1 kΩ ← | IO2 (TX) | |
| GND | — | GND | common ground is required |
| 5V | — | 5V | from the logic supply, **not** the motor pack |

- Both boards are 3.3 V logic: no level shifter.
- The 1 kΩ series resistors limit back-powering when only one board is on (e.g. the camera
  on USB for flashing while the robot is off). Without them, do not leave the link connected
  while one side is unpowered.
- The camera draws up to ~300 mA with Wi-Fi and more with the flash LED on. Motor current dips
  on a shared supply reset it (brownout), the same way they reset WALL-E.
- GPIO 6 and 16 on the S3 were freed when the L298N went to the 4-wire hookup.
- IO2 is a boot-strap pin: it only matters while flashing, and the robot's RX input never drives it.

### UART protocol

115200 8N1, one command per line (`\n`).

| Robot → camera | Effect |
|---|---|
| `PING` | camera answers with its full state |
| `CAM ON` / `CAM OFF` | allow / stop the video (`/stream`, `/capture`); an open stream ends |
| `FLASH <0..255>` | white LED brightness (headlight) |
| `WIFI <ssid>\t<password>` | answer to `WIFI?` (or any time): join this network and remember it |
| `NOWIFI` | answer to `WIFI?`: the robot is not on Wi-Fi itself (e.g. its own setup network is open) |
| `WIFI RESET` | forget Wi-Fi and reboot |

| Camera → robot | Meaning |
|---|---|
| `HELLO walle-cam` | after boot and on `PING` |
| `WIFI?` | asks for the robot's network: right after boot, then every 3 s while the camera is off Wi-Fi; after an answer it waits 15 s before asking again |
| `READY <ip>` | on Wi-Fi, video at `http://<ip>:81/stream` |
| `SETUP WALL-E-cam` | no Wi-Fi, setup network is open |
| `NOWIFI` | connecting or Wi-Fi lost |
| `CAM ON` / `CAM OFF` | camera state after every change |
| `LIVE` / `IDLE` | a browser is / is not watching |
| `ERR <text>` | e.g. `ERR camera init failed` |

Typical start: camera boots → `HELLO`, `CAM ON`, `NOWIFI`, `WIFI?` → robot answers
`WIFI <its ssid>\t<its password>` → camera `READY 192.168.x.x` → robot puts the IP on its web page and OLED and sends
`CAM ON` while someone is watching, `CAM OFF` otherwise.

The robot's answer wins over the network the camera has saved: if they differ, the camera
switches. If the robot answers `NOWIFI` (or does not answer), the camera tries its saved network.
Without a robot, RobotCam keeps the saved Wi-Fi and after 20 s without a connection opens
`WALL-E-cam`, like CamSetup.

### Embedding the video in a page

```html
<img src="http://<camera-ip>:81/stream" alt="WALL-E camera">
```

One viewer at a time: a second browser waits until the first one closes the stream.

## Robot side (to do)

Not written yet: a MicroPython module on WALL-E (`UART(1, 115200, tx=6, rx=16)`) that answers
`WIFI?` with `wifi_manager.ssid()` and its password from `wifi_manager.saved()` (or `NOWIFI`
when the robot is in setup mode), sends `CAM ON`/`CAM OFF`, keeps the camera IP, adds it to `/status`, a camera panel on
`static/index.html`, and a camera line on the OLED.
