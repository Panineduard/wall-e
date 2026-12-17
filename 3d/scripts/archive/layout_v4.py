# Layout v4 — lower part = PLATFORM. Under the deck: 2 TT motors (on side plates), L298N, capacitor,
# LED "skirt" at the front, motor switch at the rear. On the deck: battery 2S2P 21700, TTGO (upper part).
# x front->rear, y left->right, z up, z=0 ground.
import FreeCAD as App, FreeCADGui as Gui, Part, math
from FreeCAD import Vector as V, Rotation as R, Placement as P
ROOT = r"D:/3d-models/freecad-intro/wall-e/output/"
doc = App.getDocument("WallE_LowerBody")
for g in ("LayoutStudy", "Drive", "LayoutV3", "LayoutV4"):
    G = doc.getObject(g)
    if not G: continue
    if g in ("LayoutV3", "LayoutV4"):
        for o in list(G.Group): doc.removeObject(o.Name)
        doc.removeObject(g)
    else:
        for o in G.Group: o.ViewObject.Visibility = False
grp = doc.addObject("App::DocumentObjectGroup", "LayoutV4")
# ---------- parameters ----------
PL, W_IN = 3.0, 92.0                       # side plate, inner width (original body)
TT = dict(L=70.0, T=18.8, H=22.5, sx=11.0)
PD1, PD2, C, BACK = 15*5/math.pi, 24*5/math.pi, 86.0, 0.8
XD = 16.0; ZD = PD1/2 + BACK; ZI = PD2/2 + BACK
XI = XD + math.sqrt(C**2 - (ZI - ZD)**2)
DRV = (43.0, 43.0, 27.0); CAP = (19.0, 35.0, 19.0); LED = (7.0, 60.0, 20.0); SW = (20.0, 12.0, 20.0)
BAT = (73.0, 45.0, 45.0); TTGO = (60.0, 26.0, 12.0)
CLEAR = 5.0                                # min ground clearance under L298N
DECK_T = 3.0
DECK_Z = CLEAR + DRV[2] + 1.0              # deck underside
X0, X1 = XD - TT["sx"] - 4.0, XD - TT["sx"] + TT["L"] + 16.0   # deck front/rear
yc = PL + W_IN/2
def add(name, shape, color, tr=0):
    o = doc.addObject("Part::Feature", name); o.Shape = shape; grp.addObject(o)
    o.ViewObject.ShapeColor = color; o.ViewObject.Transparency = tr; return o
# ---------- side plates (track frames) ----------
def plate(y0):
    sh = Part.makeBox(XI - XD, PL, DECK_Z + DECK_T - 4, V(XD, y0, 4))
    sh = sh.fuse(Part.makeCylinder(PD1/2 + 5, PL, V(XD, y0, ZD), V(0, 1, 0)))
    sh = sh.fuse(Part.makeBox(PD1/2 + 5, PL, DECK_Z + DECK_T - ZD, V(XD - PD1/2 - 5, y0, ZD)))
    sh = sh.fuse(Part.makeCylinder(9, PL, V(XI, y0, ZI), V(0, 1, 0))).fuse(Part.makeBox(9, PL, DECK_Z + DECK_T - ZI, V(XI, y0, ZI)))
    slot = Part.makeBox(8, PL + 2, 4.4, V(XI - 4, y0 - 1, ZI - 2.2))
    for dx in (-4, 4): slot = slot.fuse(Part.makeCylinder(2.2, PL + 2, V(XI + dx, y0 - 1, ZI), V(0, 1, 0)))
    return sh.cut(slot).cut(Part.makeCylinder(4.0, PL + 2, V(XD, y0 - 1, ZD), V(0, 1, 0))).removeSplitter()
add("V4_PlateL", plate(0.0), (0.95, 0.75, 0.2)); add("V4_PlateR", plate(PL + W_IN), (0.95, 0.75, 0.2))
# ---------- deck with 4 screw bosses for the upper part ----------
deck = Part.makeBox(X1 - X0, W_IN, DECK_T, V(X0, PL, DECK_Z))
bosses = [(X0 + 7, PL + 7), (X0 + 7, PL + W_IN - 7), (X1 - 7, PL + 7), (X1 - 7, PL + W_IN - 7)]
for bx, by in bosses:
    deck = deck.fuse(Part.makeCylinder(4.0, 6.0, V(bx, by, DECK_Z + DECK_T)))
    deck = deck.cut(Part.makeCylinder(1.35, 8.5, V(bx, by, DECK_Z + 1)))          # M3 self-tap
add("V4_Deck", deck.removeSplitter(), (0.95, 0.75, 0.2))
# front LED skirt with 10 LED holes, rear skirt with switch cut-out
sk_z0 = 8.0
skirt_f = Part.makeBox(2.5, W_IN, DECK_Z - sk_z0, V(X0, PL, sk_z0))
led_z = sk_z0 + 3 + LED[2]/2
for i in range(10):
    skirt_f = skirt_f.cut(Part.makeCylinder(2.6, 5, V(X0 - 1, yc - 4.5*5.5 + i*5.5, led_z), V(1, 0, 0)))
add("V4_SkirtFront", skirt_f, (0.95, 0.75, 0.2), 30)
skirt_r = Part.makeBox(2.5, W_IN, DECK_Z - sk_z0, V(X1 - 2.5, PL, sk_z0))
sw_y = yc + 6
skirt_r = skirt_r.cut(Part.makeBox(5, SW[1], SW[0], V(X1 - 4, sw_y, DECK_Z - SW[0] - 3)))
add("V4_SkirtRear", skirt_r, (0.95, 0.75, 0.2), 30)
# ---------- under the deck ----------
gx = XD - TT["sx"]
add("V4_TT_L", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL, ZD - TT["H"]/2)), (1.0, 0.85, 0.0))
add("V4_TT_R", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL + W_IN - TT["T"], ZD - TT["H"]/2)), (1.0, 0.85, 0.0))
add("V4_L298N", Part.makeBox(*DRV, V(X0 + 2.5 + LED[0] + 4, yc - DRV[1]/2, DECK_Z - DRV[2])), (0.8, 0.1, 0.1))
add("V4_Cap", Part.makeBox(*CAP, V(X0 + 2.5 + LED[0] + 4 + DRV[0] + 3, yc - CAP[1] - 2, DECK_Z - CAP[2])), (0.3, 0.3, 0.3))
add("V4_LEDboard", Part.makeBox(*LED, V(X0 + 2.5, yc - LED[1]/2, sk_z0 + 3)), (0.1, 0.6, 0.2))
add("V4_Switch", Part.makeBox(SW[0], SW[1], SW[0], V(X1 - 2.5 - SW[0], sw_y, DECK_Z - SW[0] - 3)), (0.5, 0.5, 0.5))
# ---------- on the deck (upper part, for reference) ----------
zt = DECK_Z + DECK_T
add("V4_Battery", Part.makeBox(*BAT, V(X0 + 12, yc - BAT[1]/2 - 12, zt)), (0.2, 0.4, 0.9), 40)
add("V4_TTGO", Part.makeBox(*TTGO, V(X0 + 18, yc + BAT[1]/2 - 12 + 3, zt)), (0.1, 0.1, 0.1), 40)
# ---------- tracks (both sides) ----------
def hull(r1, r2):
    c1, c2 = V(XD, 0, ZD), V(XI, 0, ZI); d = c2 - c1; a = math.atan2(d.z, d.x); b = math.acos((r1 - r2)/d.Length)
    q = lambda c, r, s: c + V(r*math.cos(a + s*b), 0, r*math.sin(a + s*b))
    f = Part.Face(Part.makePolygon([q(c1, r1, 1), q(c2, r2, 1), q(c2, r2, -1), q(c1, r1, -1), q(c1, r1, 1)]))
    for c, r in ((c1, r1), (c2, r2)): f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(r, c, V(0, 1, 0)))))
    return f.removeSplitter()
for side, y_out, rot, sgn in (("L", 0.0, R(V(1, 0, 0), 90), -1), ("R", 2*PL + W_IN, R(V(1, 0, 0), -90), 1)):
    for nm, step, cx, cz in (("Pulley", "drive-pulley/drive-pulley.step", XD, ZD), ("Idler", "idler-wheel/idler-wheel.step", XI, ZI)):
        s = Part.read(ROOT + step); s.Placement = P(V(cx, y_out + sgn*1.0, cz), rot)
        add(f"V4_{nm}_{side}", s, (0.85, 0.85, 0.88))
    belt = hull(PD1/2 + BACK, PD2/2 + BACK).cut(hull(PD1/2 - 2.06, PD2/2 - 2.06)).extrude(V(0, 7, 0))
    belt.translate(V(0, (y_out - 1.0 - 1.7 - 7) if side == "L" else (y_out + 1.0 + 1.7), 0))
    add(f"V4_Belt_{side}", belt, (0.15, 0.15, 0.15))
doc.recompute()
under = [o for o in grp.Group if o.Name.split("_")[1] in ("TT", "L298N", "Cap", "LEDboard", "Switch", "Battery", "TTGO")]
frame = [o for o in grp.Group if o.Name.split("_")[1] in ("PlateL", "PlateR", "Deck", "SkirtFront", "SkirtRear")]
clash = []
for i, a in enumerate(under):
    for b in under[i+1:] + frame:
        if a.Shape.common(b.Shape).Volume > 1e-2: clash.append(f"{a.Name}x{b.Name}")
bb = Part.makeCompound([o.Shape for o in grp.Group if "Battery" not in o.Name and "TTGO" not in o.Name]).BoundBox
print(f"deck z {DECK_Z:.1f}..{DECK_Z+DECK_T:.1f} | deck {X1-X0:.1f} x {W_IN:.0f} | L298N bottom z {DECK_Z-DRV[2]:.1f} | motor bottom z {ZD-TT['H']/2:.1f}")
print(f"lower part overall L={bb.XLength:.1f} W={bb.YLength:.1f} H={bb.ZLength:.1f}   CLASH {clash or 'none'}")
doc.save()
S = r"C:/Users/EDUARD~1/AppData/Local/Temp/claude/fd907b7553ab350d/25c23974-e467-485c-a34a-94274f7449f1/scratchpad/"
v = Gui.ActiveDocument.ActiveView
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v4_iso.png", 1400, 900, "White")
v.viewFront(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v4_side.png", 1400, 700, "White")
v.viewLeft(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v4_front.png", 1200, 800, "White")
v.viewBottom(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v4_bottom.png", 1200, 900, "White")
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
