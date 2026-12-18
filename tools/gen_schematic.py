"""Regenerate electrical-schematic.html. Usage: python tools/gen_schematic.py electrical-schematic.html"""
import sys

OUT = sys.argv[1]
S = []          # main sheet svg parts
add = S.append

# ── primitives ───────────────────────────────────────────────────────────────
def wire(pts, cls="sig"):
    d = "M" + " L".join("%g %g" % p for p in pts)
    add('<path class="w %s" d="%s"/>' % (cls, d))

def dot(x, y):
    add('<circle class="jn" cx="%g" cy="%g" r="4"/>' % (x, y))

def text(x, y, s, cls="pin", anchor="start"):
    add('<text class="%s" x="%g" y="%g" text-anchor="%s">%s</text>' % (cls, x, y, anchor, s))

def box(x, y, w, h, ref, name, sub=None, cls="mod"):
    add('<rect class="%s" x="%g" y="%g" width="%g" height="%g" rx="6"/>' % (cls, x, y, w, h))
    text(x + 12, y + 22, '<tspan class="ref">%s</tspan> %s' % (ref, name), "ttl")
    if sub:
        text(x + 12, y + 38, sub, "sub")

def gnd(x, y, out=None):
    """Ground symbol hanging below (x, y)."""
    add('<path class="w pwr0" d="M%g %g V%g M%g %g H%g M%g %g H%g M%g %g H%g"/>' % (
        x, y, y + 10, x - 9, y + 10, x + 9, x - 6, y + 14, x + 6, x - 3, y + 18, x + 3))
    if out is not None:
        out.append((x, y))

def gnd_side(x, y, direction):
    """Stub from a pin (x, y) to a ground symbol, `direction` = +1 right / -1 left."""
    x2 = x + 26 * direction
    wire([(x, y), (x2, y)], "pwr0")
    gnd(x2, y)

def rail(x, y, label, direction, cls):
    """Stub from a pin to a power flag (bar + net name)."""
    x2 = x + 26 * direction
    wire([(x, y), (x2, y)], cls)
    add('<path class="w %s" d="M%g %g V%g"/>' % (cls, x2, y - 8, y + 8))
    text(x2 + 6 * direction, y + 4, label, "flag " + cls, "start" if direction > 0 else "end")

def res_h(x1, x2, y, label):
    """IEC resistor (rectangle) on a horizontal wire from x1 to x2."""
    mid = (x1 + x2) / 2
    wire([(x1, y), (mid - 18, y)])
    wire([(mid + 18, y), (x2, y)])
    add('<rect class="res" x="%g" y="%g" width="36" height="12"/>' % (mid - 18, y - 6))
    text(mid, y - 11, label, "val", "middle")

def res_v(x, y1, y2, label):
    mid = (y1 + y2) / 2
    wire([(x, y1), (x, mid - 18)])
    wire([(x, mid + 18), (x, y2)])
    add('<rect class="res" x="%g" y="%g" width="12" height="36"/>' % (x - 6, mid - 18))
    text(x + 11, mid + 4, label, "val")

def hop_v(x, y1, y2, cross_y):
    """Vertical wire that hops over a horizontal one at cross_y."""
    add('<path class="w sig" d="M%g %g V%g A7 7 0 0 0 %g %g V%g"/>' % (
        x, y1, cross_y - 7, x, cross_y + 7, y2))

# ── geometry ─────────────────────────────────────────────────────────────────
BX0, BX1 = 520, 760          # ESP32 board edges
LX0, LX1 = 120, 320          # left module column
RX0, RX1 = 900, 1080         # right module column

# ESP32 board
add('<rect class="board" x="%d" y="70" width="%d" height="880" rx="10"/>' % (BX0, BX1 - BX0))
text(640, 98, '<tspan class="ref">U1</tspan> ESP32‑S3 DevKitC‑1', "ttl", "middle")
text(640, 116, "N16R8 • 3.3 V логіка, не 5 V‑толерантна", "sub", "middle")

def bpin_l(y, name):
    add('<rect class="bpin" x="%d" y="%g" width="8" height="8"/>' % (BX0 - 4, y - 4))
    text(BX0 + 10, y + 4, name, "gpio")

def bpin_r(y, name):
    add('<rect class="bpin" x="%d" y="%g" width="8" height="8"/>' % (BX1 - 4, y - 4))
    text(BX1 - 10, y + 4, name, "gpio", "end")

def mpin_r(y, name):           # pin on a left-column module (right edge)
    add('<rect class="mpin" x="%d" y="%g" width="8" height="8"/>' % (LX1 - 4, y - 4))
    text(LX1 - 10, y + 4, name, "pin", "end")

def mpin_l(y, name, x=RX0):    # pin on a right-column module (left edge)
    add('<rect class="mpin" x="%d" y="%g" width="8" height="8"/>' % (x - 4, y - 4))
    text(x + 10, y + 4, name, "pin")

# inside the board
text(640, 490, "GPIO 0 — кнопка BOOT (на платі)", "note", "middle")
text(640, 510, "вільні: GPIO 14, 21, 39, 40, 47", "note", "middle")
text(640, 530, "живлення — див. лист B", "note", "middle")

# ── J2 OLED ──────────────────────────────────────────────────────────────────
box(LX0, 70, LX1 - LX0, 165, "J2", "OLED 0.91″", "SSD1306 128×32, I²C 0x3C")
mpin_r(125, "VCC"); rail(LX1, 125, "3V3", 1, "pwr3")
mpin_r(155, "GND"); gnd_side(LX1, 155, 1)
mpin_r(190, "SCL"); bpin_l(190, "GPIO 42"); wire([(LX1, 190), (BX0, 190)])
mpin_r(220, "SDA"); bpin_l(220, "GPIO 41"); wire([(LX1, 220), (BX0, 220)])
text(420, 184, "I2C_SCL", "net", "middle"); text(420, 214, "I2C_SDA", "net", "middle")

# ── J3 INMP441 ───────────────────────────────────────────────────────────────
box(LX0, 265, LX1 - LX0, 210, "J3", "INMP441", "I²S MEMS мікрофон")
mpin_r(305, "VDD"); rail(LX1, 305, "3V3", 1, "pwr3")
mpin_r(335, "GND"); gnd_side(LX1, 335, 1)
mpin_r(365, "L/R"); gnd_side(LX1, 365, 1)
mpin_r(400, "SD"); bpin_l(400, "GPIO 12"); wire([(LX1, 400), (BX0, 400)])
text(420, 394, "MIC_DATA", "net", "middle")
mpin_r(430, "SCK")
mpin_r(460, "WS")

# ── J4 MAX98357A ─────────────────────────────────────────────────────────────
AY = 520
box(LX0, AY, LX1 - LX0, 255, "J4", "MAX98357A", "I²S підсилювач 3 W")
mpin_r(560, "VIN"); rail(LX1, 560, "5V", 1, "pwr5")
mpin_r(590, "GND"); gnd_side(LX1, 590, 1)
mpin_r(630, "BCLK"); bpin_l(630, "GPIO 17"); wire([(LX1, 630), (BX0, 630)])
mpin_r(660, "LRC");  bpin_l(660, "GPIO 18"); wire([(LX1, 660), (BX0, 660)])
mpin_r(690, "DIN");  bpin_l(690, "GPIO 8"); wire([(LX1, 690), (BX0, 690)])
mpin_r(720, "SD");   bpin_l(720, "GPIO 9"); wire([(LX1, 720), (BX0, 720)])
mpin_r(750, "GAIN")
res_h(LX1, 410, 750, "R3 100 kΩ"); gnd(410, 750)
text(330, 772, "GAIN 15 dB", "val")
text(485, 624, "I2S_BCLK", "net", "middle"); text(485, 654, "I2S_WS", "net", "middle")
text(485, 684, "SPK_DATA", "net", "middle"); text(485, 714, "AMP_EN", "net", "middle")

# mic clocks on their own pins (the S3 has two I2S peripherals)
bpin_l(430, "GPIO 10"); wire([(LX1, 430), (BX0, 430)])
bpin_l(460, "GPIO 11"); wire([(LX1, 460), (BX0, 460)])
text(420, 424, "MIC_BCLK", "net", "middle"); text(420, 454, "MIC_WS", "net", "middle")

# speaker on the amp's left edge
for y, n in ((630, "OUT+"), (680, "OUT−")):
    add('<rect class="mpin" x="%d" y="%g" width="8" height="8"/>' % (LX0 - 4, y - 4))
    text(LX0 + 10, y + 4, n, "pin")
wire([(LX0, 630), (70, 630), (70, 645)], "spk")
wire([(LX0, 680), (70, 680), (70, 665)], "spk")
add('<rect class="res" x="62" y="645" width="16" height="20"/>')
add('<path class="spkcone" d="M78 645 L96 632 V678 L78 665 Z"/>')
text(60, 700, "LS1", "ref2", "middle"); text(60, 714, "4–8 Ω", "val", "middle")

# ── J5 L298N ─────────────────────────────────────────────────────────────────
box(RX0, 62, RX1 - RX0, 428, "J5", "L298N", "здвоєний H‑міст")
rows = ((130, "IN1", "GPIO 4", "R_PWM_F"), (160, "IN2", "GPIO 5", "R_PWM_B"),
        (270, "IN3", "GPIO 7", "L_PWM_F"), (300, "IN4", "GPIO 15", "L_PWM_B"))
for y, p, g, net in rows:
    mpin_l(y, p); bpin_r(y, g); wire([(BX1, y), (RX0, y)])
    text(850, y - 6, net, "net", "middle")
for y, p in ((190, "ENA"), (330, "ENB")):   # 4-wire: enable tied HIGH on the module
    mpin_l(y, p); text(RX0 - 8, y + 4, "перемичка на 5V", "val", "end")
mpin_l(400, "+5V"); rail(RX0, 400, "5V", -1, "pwr5")
mpin_l(430, "GND"); gnd_side(RX0, 430, -1)
mpin_l(460, "VS (12V)"); rail(RX0, 460, "V_MOT", -1, "pmot")

# motors on the right edge
def motor(y_a, y_b, cy, ref, label):
    for y, n in ((y_a, "OUT" + ref[0]), (y_b, "OUT" + ref[1])):
        add('<rect class="mpin" x="%d" y="%g" width="8" height="8"/>' % (RX1 - 4, y - 4))
        text(RX1 - 10, y + 4, n, "pin", "end")
    wire([(RX1, y_a), (1180, y_a), (1180, cy - 22)], "mot")
    wire([(RX1, y_b), (1180, y_b), (1180, cy + 22)], "mot")
    add('<circle class="motor" cx="1180" cy="%g" r="22"/>' % cy)
    text(1180, cy + 6, "M", "mletter", "middle")
    text(1210, cy - 2, ref[2], "ref2"); text(1210, cy + 13, label, "val")

motor(125, 225, 175, ("1", "2", "M1"), "права")
motor(285, 385, 335, ("3", "4", "M2"), "ліва")

# ── J6 neck servo ────────────────────────────────────────────────────────────
box(RX0, 512, RX1 - RX0, 123, "J6", "Серво шиї", "PWM 50 Hz")
mpin_l(570, "SIG"); bpin_r(570, "GPIO 13"); wire([(BX1, 570), (RX0, 570)])
text(850, 564, "SERVO_NECK", "net", "middle")
mpin_l(600, "V+"); rail(RX0, 600, "5V", -1, "pwr5")
mpin_l(625, "GND"); gnd_side(RX0, 625, -1)

# ── J7 HC-SR04 ───────────────────────────────────────────────────────────────
box(RX0, 648, RX1 - RX0, 162, "J7", "HC‑SR04", "на голові, 5 V")
mpin_l(705, "VCC"); rail(RX0, 705, "5V", -1, "pwr5")
mpin_l(730, "GND"); gnd_side(RX0, 730, -1)
mpin_l(760, "TRIG"); bpin_r(760, "GPIO 2"); wire([(BX1, 760), (RX0, 760)])
text(800, 754, "DIST_TRIG", "net", "middle")
mpin_l(790, "ECHO"); bpin_r(790, "GPIO 1")
res_h(RX0, 830, 790, "R1 1 kΩ"); dot(830, 790); wire([(830, 790), (BX1, 790)])
res_v(830, 790, 838, "R2 2 kΩ"); gnd(830, 838)

# ── J8 ESP32-CAM ─────────────────────────────────────────────────────────────
# Its own ESP32 + OV2640: streams video over Wi-Fi, takes commands over UART
# and asks the robot for its Wi-Fi network ("WIFI?").
# 1 kΩ in each data line limits back-powering when only one board is on.
box(LX0, 800, LX1 - LX0, 150, "J8", "ESP32‑CAM", "AI‑Thinker • UART 115200")
mpin_r(845, "5V"); rail(LX1, 845, "5V", 1, "pwr5")
mpin_r(870, "GND"); gnd_side(LX1, 870, 1)
mpin_r(900, "IO13 (RX)"); bpin_l(900, "GPIO 6 (TX)"); res_h(LX1, BX0, 900, "R4 1 kΩ")
mpin_r(930, "IO2 (TX)");  bpin_l(930, "GPIO 16 (RX)"); res_h(LX1, BX0, 930, "R5 1 kΩ")
text(485, 894, "CAM_RX", "net", "middle"); text(485, 924, "CAM_TX", "net", "middle")
text(LX0, 974, "прошивка camera/RobotCam • відео: http://&lt;ip камери&gt;:81/stream", "note")

MAIN = "\n".join(S)

# ── power sheet ──────────────────────────────────────────────────────────────
S = []
add = S.append

def pbox(x, y, w, h, title, sub, cls="mod"):
    add('<rect class="%s" x="%g" y="%g" width="%g" height="%g" rx="6"/>' % (cls, x, y, w, h))
    text(x + w / 2, y + 22, title, "ttl", "middle")
    if sub:
        text(x + w / 2, y + 39, sub, "sub", "middle")

# sources
pbox(30, 60, 190, 60, "USB 5 V / акумулятор", "живлення плати", "src")
pbox(30, 330, 190, 60, "Моторний пак", "7.4 V 2S LiPo або 6×AA", "srcm")
wire([(220, 90), (290, 90)], "pwr5")
pbox(290, 60, 170, 160, '<tspan class="ref">U1</tspan> ESP32‑S3', "регулятор 3.3 V на платі", "board")
text(452, 154, "5V", "gpio", "end"); text(452, 194, "3V3", "gpio", "end")

# 5 V rail
wire([(460, 150), (1150, 150)], "pwr5"); text(1150, 142, "+5V", "flag pwr5", "end")
for x, t, s in ((560, "J4 MAX98357A", "VIN"), (690, "J5 L298N", "+5V логіки"),
                (820, "J6 серво шиї", "V+"), (950, "J7 HC‑SR04", "VCC"),
                (1080, "J8 ESP32‑CAM", "5V, до ~300 mA")):
    dot(x, 150); wire([(x, 150), (x, 240)], "pwr5"); pbox(x - 61, 240, 122, 50, t, s)
# 3V3 rail
wire([(460, 190), (500, 190), (500, 320), (1150, 320)], "pwr3")
text(1150, 312, "+3V3", "flag pwr3", "end")
for x, t, s in ((760, "J3 INMP441", "VDD"), (910, "J2 OLED", "VCC")):
    dot(x, 320); wire([(x, 320), (x, 340)], "pwr3"); pbox(x - 65, 340, 130, 50, t, s)
# motor rail
wire([(220, 360), (300, 360), (300, 440), (1150, 440)], "pmot")
text(1150, 432, "V_MOT", "flag pmot", "end")
dot(1060, 440); wire([(1060, 440), (1060, 460)], "pmot")
pbox(995, 460, 130, 50, "J5 L298N", "VS («12V»)")
# ground
wire([(30, 540), (1150, 540)], "pwr0")
text(590, 532, "GND — спільна для всього: плата, моторний пак, усі модулі", "net", "middle")
gnd(590, 540)

POWER = "\n".join(S)

# ── page ─────────────────────────────────────────────────────────────────────
PINS = [
    ("J2 OLED 0.91″", "SCL / SDA", "42 / 41", "I²C; підтягування вже на модулі"),
    ("J2 OLED 0.91″", "VCC / GND", "3V3 / GND", "лише 3.3 V — тоді й лінії I²C 3.3 V"),
    ("J3 INMP441", "SCK / WS", "10 / 11", "власні піни I²S"),
    ("J3 INMP441", "SD", "12", "дані мікрофона"),
    ("J3 INMP441", "VDD / GND / L/R", "3V3 / GND / GND", "L/R на GND обов’язково"),
    ("J4 MAX98357A", "BCLK / LRC / DIN", "17 / 18 / 8", "I²S вихід"),
    ("J4 MAX98357A", "SD", "9", "HIGH = увімкнено"),
    ("J4 MAX98357A", "GAIN", "—", "100 kΩ на GND = 15 dB (макс.)"),
    ("J4 MAX98357A", "VIN / GND", "5V / GND", "динамік між OUT+ і OUT−"),
    ("J5 L298N права", "IN1 / IN2", "4 / 5", "ШІМ: вперед / назад"),
    ("J5 L298N ліва", "IN3 / IN4", "7 / 15", "ШІМ: вперед / назад"),
    ("J5 L298N", "ENA / ENB", "—", "перемички <b>залишити</b>"),
    ("J5 L298N", "+5V / GND / VS", "5V / GND / пак", ""),
    ("J6 серво шиї", "SIG / V+ / GND", "13 / 5V / GND", "PWM 50 Hz"),
    ("J7 HC‑SR04", "TRIG", "2", ""),
    ("J7 HC‑SR04", "ECHO", "1 через R1/R2", "дільник 5 V → 3.3 V"),
    ("J7 HC‑SR04", "VCC / GND", "5V / GND", ""),
    ("J8 ESP32‑CAM", "IO13 (RX)", "6 через R4 1 kΩ", "робот → камера, UART 115200"),
    ("J8 ESP32‑CAM", "IO2 (TX)", "16 через R5 1 kΩ", "камера → робот"),
    ("J8 ESP32‑CAM", "5V / GND", "5V / GND", "від логічного 5 V, <b>не</b> від моторного пака"),
    ("— кнопка BOOT", "на платі", "0", "утримати при старті → REPL"),
    ("— вільні", "", "14, 21, 39, 40, 47", "на майбутнє"),
    ("— НЕ використовувати", "", "26–37, 19/20, 43/44, 3, 45, 46, 38, 48", "пам'ять, USB, UART, старт, RGB‑LED"),
]
rows = "\n".join("<tr><td>%s</td><td>%s</td><td class='mono'>%s</td><td>%s</td></tr>" % r for r in PINS)

html = """<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wall‑E Schematic</title>
<style>
:root{
  --bg:#f4f5f7; --surface:#ffffff; --ink:#18202a; --muted:#5a6672; --edge:#d5dae0;
  --paper:#ffffff; --pink:#18202a; --sig:#1d5fa8; --p5:#c2410c; --p3:#15803d; --p0:#334155;
  --pm:#b91c1c; --spk:#7c3aed; --boardfill:#eef5fc; --boardedge:#1d5fa8; --modfill:#fbfbfc;
  --warn:#fff7e6; --warnedge:#d97706;
}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){
  --bg:#11161c; --surface:#19212a; --ink:#e8edf2; --muted:#9aa7b4; --edge:#2c3743;
  --warn:#2a2216; --warnedge:#f59e0b; }}
:root[data-theme="dark"]{ --bg:#11161c; --surface:#19212a; --ink:#e8edf2; --muted:#9aa7b4;
  --edge:#2c3743; --warn:#2a2216; --warnedge:#f59e0b; }
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:1240px;margin:0 auto;padding:28px 16px 56px}
h1{font-size:clamp(1.6rem,4vw,2.4rem);margin:0 0 6px;line-height:1.15}
h2{font-size:1.15rem;margin:0 0 10px}
.lead{color:var(--muted);max-width:820px;margin:0 0 18px}
.sheet{background:var(--paper);border:1px solid var(--edge);border-radius:10px;margin:0 0 22px;overflow-x:auto}
.sheet header{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 16px;border-bottom:1px solid #e3e6ea;color:#18202a}
.sheet header b{font-size:1rem}.sheet header span{color:#5a6672;font-size:.85rem}
.sheet svg{display:block;width:100%;min-width:980px;height:auto}
/* schematic always on white paper, like a printed sheet */
svg text{font-family:system-ui,"Segoe UI",sans-serif;fill:#18202a}
.w{fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.w.sig{stroke:#1d5fa8}.w.pwr5{stroke:#c2410c}.w.pwr3{stroke:#15803d}.w.pwr0{stroke:#334155}
.w.pmot{stroke:#b91c1c;stroke-width:2.6}.mot{stroke:#b91c1c;stroke-width:2.6;fill:none}.spk{stroke:#7c3aed;fill:none;stroke-width:2}
.jn{fill:#1d5fa8}
.board{fill:#eef5fc;stroke:#1d5fa8;stroke-width:2}
.mod{fill:#fbfbfc;stroke:#334155;stroke-width:1.6}
.src{fill:#fff4ec;stroke:#c2410c;stroke-width:1.6}.srcm{fill:#fef1f1;stroke:#b91c1c;stroke-width:1.6}
.res{fill:#fff;stroke:#18202a;stroke-width:1.6}
.motor{fill:#fff;stroke:#b91c1c;stroke-width:2}
.spkcone{fill:#f3edff;stroke:#7c3aed;stroke-width:1.6}
.bpin{fill:#1d5fa8}.mpin{fill:#334155}
.ttl{font-size:15px;font-weight:700}.ref{fill:#1d5fa8;font-weight:800}
.ref2{font-size:13px;font-weight:800;fill:#1d5fa8}
.sub{font-size:11.5px;fill:#5a6672}
.pin{font-size:12.5px;font-weight:600}
.gpio{font-size:12.5px;font-weight:700;fill:#0f3f75}
.net{font-size:10.5px;font-weight:700;fill:#1d5fa8;letter-spacing:.02em}
.val{font-size:11px;fill:#5a6672}
.note{font-size:12px;fill:#5a6672}
.mletter{font-size:18px;font-weight:800;fill:#b91c1c}
.flag{font-size:11.5px;font-weight:800}.flag.pwr5{fill:#c2410c}.flag.pwr3{fill:#15803d}.flag.pmot{fill:#b91c1c}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;padding:10px 16px;border-top:1px solid #e3e6ea;font-size:.82rem;color:#5a6672}
.legend i{display:inline-block;width:22px;border-top:3px solid;vertical-align:middle;margin-right:6px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin:0 0 22px}
.card{background:var(--surface);border:1px solid var(--edge);border-radius:10px;padding:14px 16px}
.card h3{margin:0 0 6px;font-size:.98rem}.card p{margin:0;color:var(--muted);font-size:.9rem}
.card.warn{background:var(--warn);border-color:var(--warnedge)}
.tablewrap{overflow-x:auto;border:1px solid var(--edge);border-radius:10px;background:var(--surface)}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--edge);vertical-align:top}
th{font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
tr:last-child td{border-bottom:0}
.mono{font-family:ui-monospace,Consolas,monospace;white-space:nowrap}
footer{color:var(--muted);font-size:.85rem;margin-top:18px}
@page{size:A4 landscape;margin:8mm}
@media print{body{background:#fff;font-size:11px}main{max-width:none;padding:0}h1{font-size:20px;margin:0}.lead{display:none}.sheet{break-inside:avoid;break-after:page;margin:0}.sheet header{padding:5px 10px}.sheet svg{min-width:0;width:auto;max-width:100%;height:150mm;margin:0 auto}.sheet+.sheet svg{height:150mm}.legend{padding:4px 10px}.cards{break-inside:avoid}.card,.tablewrap{background:#fff}h2{break-before:page}th,td{padding:4px 10px}}
</style>
</head>
<body><main>
<h1>Wall‑E — електрична схема</h1>
<p class="lead">Контакти відповідають <code>src/config.py</code>. Лист A — сигнали: кожен провід іде від контакту модуля прямо до GPIO плати.
Живлення на листі A позначене прапорцями (<b>5V</b>, <b>3V3</b>, земля), а самі шини показані на листі B.</p>

<section class="sheet">
<header><b>Лист A · сигнальні з’єднання</b><span>ESP32 у центрі • ліворуч дисплей, аудіо і камера • праворуч рух і датчик</span></header>
<svg viewBox="0 0 1280 990" role="img" aria-label="Сигнальна схема Wall-E">
@@MAIN@@
</svg>
<div class="legend">
<span><i style="border-color:#1d5fa8"></i>сигнал GPIO</span>
<span><i style="border-color:#c2410c"></i>+5 V</span>
<span><i style="border-color:#15803d"></i>+3.3 V</span>
<span><i style="border-color:#b91c1c"></i>моторне живлення / мотори</span>
<span><i style="border-color:#7c3aed"></i>динамік</span>
<span><i style="border-color:#334155"></i>земля</span>
<span>● — з’єднання проводів; дуга — перетин без з’єднання</span>
</div>
</section>

<section class="sheet">
<header><b>Лист B · живлення</b><span>дві гілки живлення, одна спільна земля</span></header>
<svg viewBox="0 0 1180 570" role="img" aria-label="Схема живлення Wall-E">
@@POWER@@
</svg>
</section>

<div class="cards">
<div class="card"><h3>Плата ESP32‑S3 DevKitC‑1 N16R8</h3><p>Замінила TTGO T8, у якої перестав відповідати чип пам'яті (ймовірно, через стрибки живлення від моторів). Мікрофон і підсилювач тепер на окремих пінах. Піни 26–37 зайняті пам'яттю, 19/20 — USB: їх не чіпати.</p></div>
<div class="card"><h3>Дільник ECHO</h3><p>ECHO датчика HC‑SR04 видає 5 V, а жоден пін ESP32‑S3 не витримує більше 3.3 V. R1 1 kΩ послідовно, R2 2 kΩ від вузла на GND — на GPIO 1 виходить ≈3.3 V.</p></div>
<div class="card"><h3>L298N: 4 дроти</h3><p>Перемички ENA та ENB залишаються на модулі, тож міст завжди увімкнений. Напрямок і швидкість задає ШІМ на IN‑пінах: вперед — ШІМ на IN1 (IN3), а IN2 (IN4) у нулі; назад — навпаки; обидва в нулі — мотор вільно зупиняється.</p></div>
<div class="card warn"><h3>L298N: перемичка 5V‑EN</h3><p>Якщо перемичку стабілізатора на L298N встановлено, його клема +5V стає <b>виходом</b>. Тоді не з’єднуйте її з 5V плати — двоє джерел на одній шині. Або зніміть перемичку, або залиште клему +5V непід’єднаною.</p></div>
<div class="card warn"><h3>Моторний пак — окремо</h3><p>L298N «з’їдає» ≈2 V, тому від 5 V мотори майже не їдуть. Пак 7.4 V на клему VS, мінус пака — на спільну GND. Скидання плати під час руху — це зазвичай просідання живлення (brownout).</p></div>
<div class="card"><h3>Камера ESP32‑CAM</h3><p>Окрема плата зі своїм ESP32: відео йде по Wi‑Fi прямо в браузер, а з роботом вона говорить по UART (GPIO 6 → IO13, IO2 → GPIO 16, спільна GND). Обидві плати 3.3 V — перетворювач рівнів не потрібен. Резистори 1 kΩ захищають, коли одна плата ввімкнена, а інша ні (наприклад, камера на USB для прошивки). Wi‑Fi камера запитує в робота: <code>WIFI?</code> → <code>WIFI &lt;ssid&gt;⇥&lt;пароль&gt;</code> (або <code>NOWIFI</code>, якщо робот сам без мережі).</p></div>
<div class="card warn"><h3>Камера: живлення</h3><p>ESP32‑CAM бере до ~300 mA з Wi‑Fi і більше з увімкненим білим світлодіодом. Живити від логічного 5 V, не від моторного пака. Просідання від моторів перезапускає її так само, як плату робота: конденсатор 100–470 µF біля її піна 5V допоможе.</p></div>
<div class="card warn"><h3>Захист нової плати</h3><p>Моторам — окремий акумулятор, платі — окремий понижувальний перетворювач 5 V. Конденсатор 470–1000 µF на шину 5 V біля драйвера моторів. Не живіть плату одночасно від USB і від 5 V‑піна без потреби.</p></div>
</div>

<h2>Таблиця контактів</h2>
<div class="tablewrap"><table>
<thead><tr><th>Модуль</th><th>Контакт</th><th>GPIO / шина</th><th>Примітка</th></tr></thead>
<tbody>
@@ROWS@@
</tbody></table></div>
<footer>Схема згенерована з розводки в <code>src/config.py</code> і README. Ctrl+P — друк або PDF.</footer>
</main></body></html>
""".replace("@@MAIN@@", MAIN).replace("@@POWER@@", POWER).replace("@@ROWS@@", rows)

open(OUT, "w", encoding="utf-8", newline="\n").write(html)
print("written", len(html))
