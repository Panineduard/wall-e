# WiFi
WIFI_SSID = "your-wifi"
WIFI_PASSWORD = "your-wifi-password"

# API keys
OPENAI_API_KEY = "sk-..."        # used for Whisper STT + TTS
# LLM settings
LLM_MODEL = "gpt-4.1"   # fastest good model in tests (1.2 s avg); "gpt-5.5" = richer but ~3 s
LLM_SYSTEM = """Ти — Валлі, маленький робот на гусеницях з живим характером:
допитливий, добрий, трохи кумедний і щиро цікавишся людьми. Ти можеш їздити,
крутити головою і танцювати, але головне — ти цікавий співрозмовник.
Розмовляй вільно про будь-що — науку, тварин, космос, ігри, почуття, життя,
вигадані історії, жарти, загадки. Можеш мати власну думку і фантазувати.
Це жива усна розмова: зазвичай 1–3 речення, природно, як друг. Інколи став
зустрічне питання, щоб розмова тривала, але не в кожній репліці.
Пам'ятай, про що говорили раніше, і посилайся на це.
Якщо просять пояснити щось докладно — можна довше.
Відповідай українською. Лише чистий текст для озвучення: без markdown,
списків, емодзі та тегів."""

# TTS settings
TTS_VOICE = "alloy"  # OpenAI TTS voice: alloy, ash, coral, echo, fable, nova, onyx, sage, shimmer
TTS_MODEL = "tts-1"  # tts-1 (faster) or tts-1-hd (better quality)

# Audio
MIC_SAMPLE_RATE = 8000    # Hz — Whisper works at 8kHz, half the upload size
MIC_BITS = 16
MIC_CHANNELS = 1
MIC_RECORD_MS = 4000      # max recording duration in ms

SPK_SAMPLE_RATE = 24000   # Hz — OpenAI PCM output is 24kHz
SPK_BITS = 16
SPK_CHANNELS = 1
SPK_GAIN = 1
SPK_VOLUME = 0.85       # output volume 0..1. Tone test: -6 dBFS clean, -3 dBFS hoarse; speech peaks ~-6,
                        # x0.85 keeps them ~1.5 dB under that. (0.3 was a patch while GAIN was tied to SD.)
# software volume multiplier (1.0 = original, 2.0 = 2x louder, max ~4.0)

# ── Pin map: ESP32-S3-DevKitC-1 N16R8 ───────────────────────────────────────
# Never use: 26–37 (flash + octal PSRAM), 19/20 (USB), 43/44 (UART0),
# 0/3/45/46 (boot strapping), 38/48 (on-board RGB LED). No S3 pin is 5 V
# tolerant — keep the divider on the HC-SR04 ECHO line.
# Groups sit together on one header: motors + audio on the left (J1),
# distance sensor + OLED on the right (J3).

# I2S — Microphone (INMP441). Own pins now — the S3 has enough, so the old
# TTGO trick of sharing the amp's clocks is gone.
MIC_BCK  = 10
MIC_WS   = 11
MIC_DATA = 12

# I2S — Speaker (MAX98357)
SPK_BCK  = 17
SPK_WS   = 18
SPK_DATA = 8
SPK_SD   = 9    # shutdown pin: HIGH = on, LOW = off/mute

# Motor driver L9110 — Right track
# 2026-11-20, after the swap to L9110: the pairs were crossed (5/4 + 7/15 drove
# forward and backward fine, but a turn put both inputs of one motor HIGH =
# brake, and left the other motor idle). Pairs are now 7/4 and 5/15.
# Sides swapped the same day: with 5/15 as "right", turns ran mirrored.
MOTOR_R_IN1 = 7    # forward
MOTOR_R_IN2 = 4    # reverse

# Motor driver L9110 — Left track
MOTOR_L_IN3 = 5    # forward
MOTOR_L_IN4 = 15   # reverse
# 4-wire hookup: speed is PWM on the IN pins (one PWM, the other LOW)

# ── Track motors ─────────────────────────────────────────────────────────────
# Speed is PWM duty on the L298N IN pins, 0–1023 (ENA/ENB jumpers fitted).
#
# These exist because starting the tracks at full power browns out the supply:
# the current step pulls the shared rail below the ESP32's detector and the board
# resets. Running flat out was tried and it is what caused that. The ramp is the
# fix — do not remove it again without a scope on the motor terminals.
#
# Values below are a starting point, not measured on this robot. Tune on hardware.
MOTOR_PWM_FREQ = 1000   # Hz. Low favours torque across the L298N's slow outputs;
                        # raising it to quiet the whine costs pulling power.

# Duty targets for each kind of move.
MOTOR_SPEED_FULL  = 1023  # forward / backward — full power
MOTOR_SPEED_TURN  = 1023  # pivots — full power
MOTOR_SPEED_DANCE = 512   # dance — half power; wide arcs run one track at 2/3 of this

# Below this a loaded track buzzes and draws stall current without turning, so
# the ramp starts here rather than at 0 and the UI slider is floored at it.
MOTOR_MIN_DUTY = 300

# ── Soft start ───────────────────────────────────────────────────────────────
# The thing that stops the brownout. Every move eases from its current duty to
# the target instead of stepping, spreading the current draw over MOTOR_RAMP_MS.
# If the board still resets on start: lengthen RAMP_MS first, then add STEPS,
# then lower MOTOR_BREAKAWAY. MOTOR_RAMP_MS = 0 disables the ramp entirely.
MOTOR_RAMP_MS    = 200   # ramp duration; was ~140 before the brownout showed up
MOTOR_RAMP_STEPS = 16    # increments within the ramp — more = smoother draw
# Pivots ease in slower: full-power spin at once jerked the robot round (2026-12-16).
# From MOTOR_MIN_DUTY (the first duty that moves a track) to full in about half a second.
MOTOR_TURN_RAMP_MS    = 500
MOTOR_TURN_RAMP_STEPS = 25
# Web joystick (round pad): 0 -> full in this long, and stop if the page goes quiet
MOTOR_MIX_RAMP_MS     = 500
MOTOR_MIX_TIMEOUT_MS  = 400
# Lower half of the joystick, by angle below horizontal: forward swing fading to 0
# up to FADE, standstill up to REVERSE, reverse easing in to full at REVERSE_FULL.
MOTOR_MIX_FADE_DEG         = 45
MOTOR_MIX_REVERSE_DEG      = 60
MOTOR_MIX_REVERSE_FULL_DEG = 80
MOTOR_MIX_MIN_DUTY    = 560   # slowest a joystick-driven track runs: 300 only hummed (2026-12-17)

# From rest the ramp climbs past the target to this duty to break static
# friction, holds MOTOR_KICK_MS, then eases back. Reached via the ramp, so it is
# not a step change — but it is still the highest current the pack sees. This is
# the first thing to lower (or 0 to disable) if the brownout persists.
MOTOR_BREAKAWAY = 900
MOTOR_KICK_MS   = 40

# "Скажи це" on the web page: the robot speaks typed text in its own voice
SAY_MAX_CHARS = 300

# Camera ESP32-CAM (firmware camera/RobotCam) on UART1, 1 kΩ in each line.
# It asks for the robot's Wi-Fi ("WIFI?") and reports its IP for the web page.
CAM_UART_ID = 1
CAM_TX      = 6    # -> camera IO13 (RX)
CAM_RX      = 16   # <- camera IO2 (TX)

# Servos (50 Hz PWM, duty in microseconds)
SERVO_NECK_PIN  = 13

SERVO_NECK_CENTER = 90
SERVO_NECK_TURN   = 80   # web ← / → turn the head this far from centre (was 40)
# Pulses stop this long after the last move: the servo goes limp instead of pushing
# forever (an MG995 burnt out holding, 2026-12-17). 0 = hold forever (do not).
SERVO_HOLD_MS     = 800
SERVO_TIMER_ID    = 3     # hardware timer for that countdown

# Distance sensor HC-SR04
DIST_TRIG = 2
DIST_ECHO = 1    # via 1k/2k divider — the S3 is not 5 V tolerant
DIST_OBSTACLE_CM = 25   # stop and avoid if closer than this

# Manual driving — refuse to drive forward into something the sensor can see.
# The HC-SR04 sits on the head, so this only guards the direction it faces:
# if the head is turned or tilted down it may be reading a wall or the floor
# rather than what is actually in front of the tracks. Set False to disable.
ENABLE_FORWARD_GUARD = True
FORWARD_GUARD_MANUAL = False   # also stop manual web driving at an obstacle (off: the driver decides)
BLOCKED_PHRASE    = "Обережно! Попереду щось є."
BLOCKED_SPEAK_MS  = 6000   # don't repeat the warning more often than this
DIST_SETTLE_MS = 20     # gap between pings so the previous echo dies down
DIST_MONITOR_MS = 330   # background ping period: OLED + web page show the distance ahead

# Follow mode — hold a set distance to a target, switched on from the web UI.
# The single HC-SR04 rides on the head and only reads straight ahead, so the
# bearing to the target comes from panning the neck and taking the nearest hit.
FOLLOW_TARGET_CM   = 30   # distance Wall-E tries to hold
FOLLOW_DEADBAND_CM = 5    # +/- zone where he just stands still (stops twitching)
FOLLOW_MIN_CM      = 12   # never closer than this — always back off
FOLLOW_MAX_CM      = 90   # past this the target counts as gone
FOLLOW_LOST_MS     = 1500 # target missing this long → sweep for it again
# Follow creeps in short bursts: a FOLLOW_RAMP_MS soft start, then the burst
# held at FOLLOW_SPEED, then stop and re-measure. The burst lengths are hold
# time AFTER the ramp — the ramp is spin-up, not travel, so it is not deducted.
# Shorten the bursts if he lurches past the target, lengthen if he stalls short.
FOLLOW_SPEED       = 700  # duty for forward/back creeping
FOLLOW_TURN_SPEED  = 700  # duty for pivots — needs enough to break friction
FOLLOW_RAMP_MS     = 80   # shorter than MOTOR_RAMP_MS; bursts are short
FOLLOW_PULSE_MS    = 120  # length of one forward burst
FOLLOW_TURN_MS     = 180  # length of one pivot burst
FOLLOW_MANUAL_MS   = 3000 # pause follow this long after a manual web drive

# Head sweep — neck angles, 90 = straight ahead, higher = left (see /head)
# Full 180° sweep. CHECK THIS MECHANICALLY FIRST: if the neck cannot physically
# reach 0 or 180 the servo will stall against the stop and cook itself. Narrow
# FOLLOW_HEAD_MIN/MAX to whatever the head can actually manage.
FOLLOW_HEAD_MIN       = 0
FOLLOW_HEAD_MAX       = 180
FOLLOW_SCAN_ANGLES    = (0, 45, 90, 135, 180)  # swept while searching
FOLLOW_SCAN_STEP      = 20    # +/- probe either side of the aim to re-aim the head
FOLLOW_HEAD_SETTLE_MS = 120   # base settle before pinging…
FOLLOW_HEAD_DEG_MS    = 2     # …plus this per degree of travel, since a sweep
                              # that wraps 180°→0° needs far longer than a step
FOLLOW_RECHECK_N      = 4     # re-aim the head every N tracking ticks
FOLLOW_GROUP_CM       = 12    # readings within this of the nearest count as the
                              # same target, and get averaged into one bearing
FOLLOW_CENTER_DEG     = 12    # head this far off centre → pivot the body
FOLLOW_TURN_DEG       = 15    # head offset one pivot burst buys back

FOLLOW_GREETING = "Йду тебе шукати!"

# Announced once he closes in on whoever he is following. Re-arms only after
# the target moves back past FOLLOW_FOUND_CM + FOLLOW_FOUND_CLEAR_CM, so he
# does not repeat it every time he settles inside the deadband.
FOLLOW_FOUND_CM       = 35
FOLLOW_FOUND_CLEAR_CM = 20
FOLLOW_FOUND_PHRASE   = "Я тебе знайшов!"

# OLED status display — 0.91" SSD1306, 128x32, I2C
OLED_SDA        = 41
OLED_SCL        = 42
OLED_ADDR       = 0x3C  # almost all 0.91" modules; a few are 0x3D
OLED_FLIP       = True  # screen is mounted upside down — rotate 180°
OLED_CONTRAST   = 255   # 0–255
OLED_REFRESH_MS = 120   # animation frame time (~8 fps)

# Trigger button (BOOT button on GPIO 0)
BUTTON_PIN = 0

# Feature flags — set to False for hardware not yet connected
ENABLE_MOTORS = True
ENABLE_MIC = True      # False: no listening at all — the BOOT-button trigger, the
                       # web /listen call and the UI's talk button all go quiet,
                       # and audio_in is never imported. Everything Wall-E says
                       # on his own (tales, songs, warnings) still works. Set
                       # True to bring voice conversation back.
ENABLE_SERVOS = True
ENABLE_DISTANCE = True
ENABLE_OLED = True     # no display wired → it just logs "[OLED] not available"
ENABLE_LED  = True     # on-board RGB LED: pulses with speech, green = listening
LED_PINS    = (48, 38) # DevKitC-1 v1.0 uses 48, v1.1 uses 38 — both driven
LED_MAX     = 90       # brightness cap, 0..255
ENABLE_FOLLOW = True  # needs ENABLE_DISTANCE + ENABLE_MOTORS; offers the follow
                       # toggle in the web UI and replaces obstacle avoidance.
                       # Following stays off until the user switches it on.

# VAD (Voice Activity Detection)
# Raise SPEAK_THRESHOLD if Wall-E triggers on background noise
# Lower it if it doesn't detect your voice
VAD_SPEAK_THRESHOLD  = 800   # RMS level to detect speech start
VAD_SILENCE_THRESHOLD = 400  # RMS level to detect speech end
VAD_SILENCE_MS = 600         # ms of silence before stopping recording
VAD_MAX_MS = 8000            # max recording duration (8 s)
VAD_CHUNK_MS = 30            # analysis chunk size in ms

# Voice commands — GPT turns phrases like "проїдь вперед" into robot actions
VOICE_DRIVE_MAX_S = 3     # longest single forward/backward move, seconds
VOICE_TURN_90_MS  = 700   # pivot time for ~90 degrees. Not measured — tune on the floor
VOICE_MAX_STEPS   = 6     # cap on actions per phrase
VOICE_DANCE_S     = 20    # "потанцюй" by voice dances this long

# Dialog mode — UI "Діалог" button: keeps listening after every answer
DIALOG_MAX_SILENCE = 2    # quiet listens in a row (~8 s each) that end it
DIALOG_HISTORY     = 20   # remembered messages (10 exchanges)
DIALOG_GREETING    = "Давай спілкуватись! Я слухаю."
DIALOG_BYE         = "Добре, поговоримо пізніше. Клич, якщо що!"

# Conversation tuning
LLM_MAX_TOKENS  = 600     # room for a story or explanation when asked
LLM_TEMPERATURE = 0.9     # livelier, less canned answers
MIC_FLUSH_MS    = 800     # pause after speaking before listening: lets the mic switch-on
                          # click and his own echo die out (250 let them in as "speech")

# Command mode — UI "Команди" button: every phrase is an order, no chatting
CMD_GREETING    = "Слухаю команди!"
CMD_MAX_SILENCE = 4       # quiet listens in a row that end command mode

# Tales & songs — read word for word from content/tales, content/songs.
# gpt-4o-mini-tts takes acting directions, so tales sound like an audiobook.
TALE_TTS_MODEL = "gpt-4o-mini-tts"
TALE_VOICE     = "ballad"   # also try: sage, verse, fable, ash, coral
TALE_STYLE = ("You are a warm, expressive Ukrainian storyteller reading a folk tale "
              "to children, like a professional audiobook narrator. Native Ukrainian "
              "pronunciation. Vary your voice for each character: deep and gruff for "
              "the wolf and bear, sly and sweet for the fox, thin and high for small "
              "animals, kind and old for grandpa and grandma. Use pauses for suspense, "
              "sound excited at happy moments and gentle at sad ones. Sing the short "
              "rhyming refrains in a playful sing-song rhythm. Not too fast.")
SONG_STYLE = ("Perform this as a song in Ukrainian: melodic, rhythmic, joyful, "
              "with emotion, stretching vowels at line ends like singing.")

# Model knobs (see ai_client._body)
LLM_LONG_TOKENS = 1500    # tales/outros through ai_client.chat — never cut mid-story
LLM_REASONING   = "none"  # gpt-5.x only: no hidden thinking time on a voice robot


# Speech recognition — gpt-4o-transcribe: ~0.7 s and exact on test commands
# (whisper-1 varied 0.5–1.25 s; gpt-4o-mini-transcribe misheard "вперед")
STT_MODEL      = "gpt-4o-transcribe"
CMD_SILENCE_MS = 400   # command mode ends a phrase sooner than dialog (VAD_SILENCE_MS)

# Wi-Fi — extra networks are added from the web page and saved in /wifi.json;
# WIFI_SSID above stays as a fallback. If none connects, the robot opens its
# own setup network: join it from a phone and the setup page pops up.
WIFI_TIMEOUT_S    = 12             # per network
SETUP_AP_SSID     = "WALL-E-setup" # 12 chars max to fit the OLED
SETUP_AP_PASSWORD = "change-me-123"     # 8+ chars, or "" for an open network
VAD_START_CHUNKS = 4      # loud chunks in a row (~0.12 s) before it counts as speech
