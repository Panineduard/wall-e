import FreeCAD as App, FreeCADGui as Gui, Part
from FreeCAD import Vector as V, Rotation as R, Placement as P
ROOT = r"D:/Arduino/wall-e/3d/output/"
doc = App.getDocument("WallE_LowerBody"); g = doc.getObject("LayoutV6")
for n in ("V6_PlateL", "V6_PlateR", "V6_Deck", "V6_SkirtRear", "V6_LEDholder", "Real_SidePlate_left", "Real_SidePlate_right"):
    o = doc.getObject(n)
    if o: o.ViewObject.Visibility = False
def put(name, path, pl, color):
    o = doc.getObject(name) or doc.addObject("Part::Feature", name)
    s = Part.read(ROOT + path); s.Placement = pl; o.Shape = s
    o.ViewObject.ShapeColor = color; o.ViewObject.Visibility = True; return o
RAISE = 4.0                                  # lower-body DECK_RAISE
DECK_TOP = 42.015 + RAISE
body = put("LowerBody_Print", "lower-body/lower-body.step", P(), (1.0, 0.55, 0.1))
body.ViewObject.Transparency = 55   # see the parts inside (mic, LED board, OLED, L298N)
TT_ANG, XS, ZS = 0.0, 31.1, 26.2648                # TT motors horizontal (printed centre fixes the deck at 43)
for n_, y_ in (("V6_TT_L", 3.0), ("V6_TT_R", 76.2)):
    b_ = Part.makeBox(70.0, 18.8, 22.5, V(-27.9, y_, ZS - 11.25)).fuse(Part.makeBox(3.0, 18.8, 5.0, V(42.1, y_, ZS - 2.5)))
    b_.rotate(V(XS, 0, ZS), V(0, 1, 0), TT_ANG); doc.getObject(n_).Shape = b_
drv_ = doc.getObject("V6_L298N"); bb_ = drv_.Shape.BoundBox; drv_.Placement.Base.z -= bb_.ZMax - (39.015 + RAISE - 6.0)
plL = put("SidePlate_L", "side-plate-left/side-plate-left.step", P(), (0.95, 0.5, 0.1)); plL.ViewObject.Transparency = 55
plR = put("SidePlate_R", "side-plate-right/side-plate-right.step", P(), (0.95, 0.5, 0.1)); plR.ViewObject.Transparency = 55
for n_ in ("DriveWasher_L", "DriveWasher_R"):                 # doubler dropped (axle below the motor)
    if doc.getObject(n_): doc.removeObject(n_)
AXD, AXZ = 4.59, -16.26                            # lower-body AX_DX / AX_DZ: axles dropped on the plates
import math
XDn, ZDn, XIn, ZIn = AXD, 26.265 + AXZ, 64.373 + AXD, 19.899 + AXZ
doc.getObject("V6_GearBig_L").Placement.Base = V(XDn, -6.4, ZDn); doc.getObject("V6_GearBig_R").Placement.Base = V(XDn, 104.4, ZDn)
for n_, pl_ in (("V6_IdlerSpacer_L", P(V(XIn, 0, ZIn), R(V(1, 0, 0), 90))), ("V6_IdlerSpacer_R", P(V(XIn, 98, ZIn), R(V(1, 0, 0), -90)))):
    sp_ = Part.read(ROOT + "idler-spacer/idler-spacer.step"); o_ = doc.getObject(n_); o_.Placement = P(); sp_.Placement = pl_; o_.Shape = sp_
def hull_(r1, r2):
    c1, c2 = V(XDn, 0, ZDn), V(XIn, 0, ZIn); dd = c2 - c1
    a_ = math.atan2(dd.z, dd.x); b_ = math.acos((r1 - r2) / dd.Length)
    q = lambda c, r, sg: c + V(r * math.cos(a_ + sg * b_), 0, r * math.sin(a_ + sg * b_))
    f = Part.Face(Part.makePolygon([q(c1, r1, 1), q(c2, r2, 1), q(c2, r2, -1), q(c1, r1, -1), q(c1, r1, 1)]))
    for c, r in ((c1, r1), (c2, r2)): f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(r, c, V(0, 1, 0)))))
    return f.removeSplitter()
PD1_, PD2_, BACK_ = 32 * 5 / math.pi, 24 * 5 / math.pi, 26.265 - 16 * 5 / math.pi
for n_, y0_ in (("V6_Belt_L", -21.37), ("V6_Belt_R", 107.37)):
    bl_ = hull_(PD1_ / 2 + BACK_, PD2_ / 2 + BACK_).cut(hull_(PD1_ / 2 - 2.06, PD2_ / 2 - 2.06)).extrude(V(0, 12.0, 0))
    bl_.translate(V(0, y0_, 0)); o_ = doc.getObject(n_); o_.Placement = P(); o_.Shape = bl_
for n_, pl_ in (("V6_DriveWheel_L", P(V(AXD, -23.07, 26.265 + AXZ), R(V(1, 0, 0), -90))), ("V6_DriveWheel_R", P(V(AXD, 121.07, 26.265 + AXZ), R(V(1, 0, 0), 90)))):
    sh_ = Part.read(ROOT + "drive-pulley/drive-pulley.step"); sh_.Placement = pl_; doc.getObject(n_).Shape = sh_   # real pulley d 6.4..23.07
for n_, pl_ in (("V6_Idler_L", P(V(64.373 + AXD, -23.07, 19.899 + AXZ), R(V(1, 0, 0), -90))), ("V6_Idler_R", P(V(64.373 + AXD, 121.07, 19.899 + AXZ), R(V(1, 0, 0), 90)))):
    sh_ = Part.read(ROOT + "idler-wheel/idler-wheel.step"); sh_.Placement = pl_; doc.getObject(n_).Shape = sh_     # real idler d 5.9..23.07
for n_, y0_ in (("V6_BushingIdler_L", -23.4), ("V6_BushingIdler_R", 98.0)):                                       # idler bushing 23.4: d 0..23.4
    doc.getObject(n_).Shape = Part.makeCylinder(3.5, 23.4, V(64.373 + AXD, y0_, 19.899 + AXZ), V(0, 1, 0)).cut(Part.makeCylinder(2.2, 23.4, V(64.373 + AXD, y0_, 19.899 + AXZ), V(0, 1, 0)))
for n_, y0_ in (("DriveSpacer_L", -3.2), ("DriveSpacer_R", 98.0)):          # d12 x 3.2 spacer plate -> big gear
    o_ = doc.getObject(n_) or doc.addObject("Part::Feature", n_)
    o_.Shape = Part.makeCylinder(6.0, 3.2, V(AXD, y0_, 26.265 + AXZ), V(0, 1, 0)).cut(Part.makeCylinder(3.65, 3.2, V(AXD, y0_, 26.265 + AXZ), V(0, 1, 0)))
    o_.ViewObject.ShapeColor = (0.2, 0.7, 0.3)
for n_, y0_ in (("V6_BushingDrive_L", -23.4), ("V6_BushingDrive_R", 98.0)):    # drive bushing 23.4 again: d 0..23.4
    t_ = Part.makeCylinder(3.5, 23.4, V(AXD, y0_, 26.265 + AXZ), V(0, 1, 0)).cut(Part.makeCylinder(2.2, 23.4, V(AXD, y0_, 26.265 + AXZ), V(0, 1, 0)))
    doc.getObject(n_).Shape = t_
put("BatteryCradle", "battery-cradle/battery-cradle.step", P(V(-8.9, 10.0, DECK_TOP), R()), (0.3, 0.6, 1.0))
if doc.getObject("TTGO_Clip"): doc.removeObject("TTGO_Clip")
put("ESP32S3_Holder", "esp32s3-holder/esp32s3-holder.step", P(V(0, 0, DECK_TOP), R()), (0.25, 0.25, 0.25))
# component placeholders follow the new layout
bat = doc.getObject("V6_Battery");  bat.Shape = Part.makeBox(73, 45, 45, V(-8.9, 10.0, DECK_TOP + 2.0))
tt = doc.getObject("V6_TTGO");      tt.Shape = Part.read(ROOT + "esp32s3-holder/esp32s3-board-dummy.step"); tt.Placement = P(V(0, 0, DECK_TOP), R()); tt.Label = "ESP32-S3 DevKitC-1 (upside down)"
usb = doc.getObject("V6_USB");      usb.Shape = Part.makeBox(14, 10, 7, V(87.0, 73.5 - 5, DECK_TOP + 3.0 + 1.55 - 3.5))   # USB-C plug overmold
put("SpeakerBracket", "speaker-bracket/speaker-bracket.step", P(), (0.3, 0.3, 0.35))
put("PowerPod", "power-pod/power-pod.step", P(), (0.25, 0.25, 0.25))
put("AmpMount", "amp-mount/amp-mount.step", P(), (0.55, 0.2, 0.75))
put("OLED_Cover", "oled-cover/oled-cover.step", P(), (0.25, 0.25, 0.25))
put("BottomCover", "bottom-cover/bottom-cover.step", P(), (0.35, 0.35, 0.4))
put("UpperShell", "upper-shell/upper-shell.step", P(), (1.0, 0.6, 0.1))          # upper body (scripts/parts/upper-body.py)
put("UpperLid", "upper-lid/upper-lid.step", P(), (1.0, 0.65, 0.15))
put("NeckServoBase", "neck-servo-base/neck-servo-base.step", P(), (0.3, 0.3, 0.32))   # MG995 neck (scripts/parts/neck-mg995.py)
put("MG995", "mg995-dummy/mg995-dummy.step", P(), (0.1, 0.1, 0.1))
put("NeckRotor", "neck-rotor/neck-rotor.step", P(), (1.0, 0.75, 0.2))
spk = doc.getObject("V6_Speaker") or doc.addObject("Part::Feature", "V6_Speaker")   # on the deck, fires right (+y)
spk.Shape = Part.makeBox(28, 15, 31, V(-14.5, 75.0, 50.515 + RAISE)); spk.ViewObject.ShapeColor = (0.1, 0.1, 0.1)
if spk not in g.Group: g.addObject(spk)
# INMP441 mic: PCB 14x14x1 against the front wall recess, MEMS can + header on the inner side
led = doc.getObject("V6_LEDboard")
if led: led.Shape = Part.makeBox(1.0, 60.0, 20.0, V(-30.9, 22.0, 14.0))   # LED board in the skirt, row shifted +3
mic_shape = Part.makeCylinder(7.0, 1.0, V(-36.9, 12.0, 22.0), V(1, 0, 0)).fuse(Part.makeCylinder(5.5, 2.0, V(-35.9, 12.0, 22.0), V(1, 0, 0)))  # round INMP441 + parts
amp_shape = Part.makeBox(18.5, 18, 1.6, V(25.5, 40.0, 34.415)).fuse(Part.makeBox(6, 10, 7.0, V(37.5, 44.0, 27.4)))  # MAX98357 (~18 x 18) on the v2 mount standoffs (holes x 28, y 49 +-6.25), parts down
for nm, box in (("V6_OLED", Part.makeBox(2.7, 38, 11.5, V(85.5, 22.0, 27.25))), ("V6_Mic", mic_shape), ("V6_Amp", amp_shape), ("V6_LiPo", Part.makeBox(25, 35, 4, V(46.0, 19.0, 30.62 + RAISE))), ("V6_Perfboard", Part.makeBox(20, 56, 1.6, V(-34.0, 10.0, 49.05 + RAISE)).fuse(Part.makeBox(14, 48, 10, V(-31.0, 14.0, 50.65 + RAISE)))), ("V6_Buck", Part.makeBox(22, 17, 5, V(46.0, 28.0, 23.72 + RAISE)))):
    o = doc.getObject(nm) or doc.addObject("Part::Feature", nm); o.Shape = box; o.ViewObject.ShapeColor = (0.0, 0.85, 1.0) if nm == "V6_Mic" else ((0.6, 0.1, 0.8) if nm == "V6_Amp" else (0.2, 0.2, 0.6))
    if o not in g.Group: g.addObject(o)
sw = doc.getObject("V6_Switch"); sw.Shape = Part.makeBox(20, 20, 12, V(82.97 - 20, 64, 24.015))
for nm_ in ("PeriphCarrier", "BuckHolder"):
    old = doc.getObject(nm_)
    if old: doc.removeObject(old.Name)
cap = doc.getObject("V6_Cap")          # capacitor removed (user)
if cap: doc.removeObject(cap.Name)
doc.recompute()
clash = []
movers = [x for x in g.Group if hasattr(x, "Shape") and x.Name.split("_")[1] in ("TT", "L298N", "Cap", "Switch", "LEDboard", "Battery", "TTGO", "USB", "Speaker", "OLED", "Mic", "Amp", "LiPo", "Buck", "Perfboard")]
extra = [("SidePlate_L", "LowerBody_Print"), ("SidePlate_R", "LowerBody_Print"), ("SidePlate_L", "BottomCover"), ("SidePlate_R", "BottomCover"), ("SpeakerBracket", "BatteryCradle"), ("SpeakerBracket", "ESP32S3_Holder"), ("BatteryCradle", "ESP32S3_Holder"), ("AmpMount", "LowerBody_Print"), ("AmpMount", "PowerPod"), ("OLED_Cover", "LowerBody_Print"), ("BottomCover", "LowerBody_Print")]
for a_, b_ in extra:
    vv = doc.getObject(a_).Shape.common(doc.getObject(b_).Shape).Volume
    if vv > 0.05: print("PARTCLASH", a_, b_, vv)
for x in movers:
    for y in (body, plL, plR, doc.getObject("BatteryCradle"), doc.getObject("ESP32S3_Holder"), doc.getObject("SpeakerBracket"), doc.getObject("PowerPod"), doc.getObject("AmpMount"), doc.getObject("OLED_Cover"), doc.getObject("BottomCover")):
        v = x.Shape.common(y.Shape).Volume
        if v > 0.05: clash.append(f"{x.Name}x{y.Name}:{v:.1f}")
print("CLASH", clash or "none")
doc.save()
v = Gui.ActiveDocument.ActiveView; S = r"D:/Arduino/wall-e/3d/docs/"
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "lower-body-iso.png", 1400, 900, "White")
v.setCameraOrientation(R(V(0, 0, 1), 120).multiply(R(V(1, 0, 0), 70))); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "lower-body-rear.png", 1400, 900, "White")
v.setCameraOrientation(R(V(0, 0, 1), -60).multiply(R(V(1, 0, 0), 70))); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "lower-body-front.png", 1400, 900, "White")
v.viewBottom(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "lower-body-bottom.png", 1400, 900, "White")
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit"); print("ok")
