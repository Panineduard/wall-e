# Layout v6 — lower part = platform; tracks OUTSIDE on both sides, big equal wheels (24T/24T),
# deck lower than wheel tops. Under the deck: TT motors on side plates, L298N between them,
# capacitor, LED skirt at the front (10 holes), motor switch in the rear skirt.
# On the deck (upper part, reference only): battery 2S2P 21700, TTGO.
# x front->rear, y left->right, z up, z=0 ground.
import FreeCAD as App, FreeCADGui as Gui, Part, Mesh, math
from FreeCAD import Vector as V, Rotation as R, Placement as P

ROOT = r"D:/Arduino/wall-e/3d/output/"
GEARS = r"D:/Arduino/wall-e/3d/input/original-stl/drive/"
SHOT = r"C:/Users/EDUARD~1/AppData/Local/Temp/claude/fd907b7553ab350d/25c23974-e467-485c-a34a-94274f7449f1/scratchpad/"
doc = App.getDocument("WallE_LowerBody")
for g in ("LayoutStudy", "Drive", "LayoutV3", "LayoutV4", "LayoutV5", "LayoutV6"):
    G = doc.getObject(g)
    if not G:
        continue
    if g.startswith("LayoutV"):
        for o in list(G.Group):
            doc.removeObject(o.Name)
        doc.removeObject(g)
    else:
        for o in G.Group:
            o.ViewObject.Visibility = False
grp = doc.addObject("App::DocumentObjectGroup", "LayoutV6")

# ---------- parameters ----------
PL, W_IN = 3.0, 92.0                 # side plate thickness, width between plates (original body)
TT = dict(L=70.0, T=18.8, H=22.5, sx=11.0)
Z1, Z2 = 32, 24                     # drive (geared, like original WHEEL BACK Ø51), idler
PITCH, BACK, BELT_L = 5.0, 0.8, 270.0
PD1, PD2 = Z1 * PITCH / math.pi, Z2 * PITCH / math.pi
WHEEL_W = 12.0                       # wheel stack width (approx)


def centre_distance():
    lo, hi = 10.0, 200.0
    for _ in range(100):
        c = (lo + hi) / 2
        l = 2 * c + math.pi * (PD1 + PD2) / 2 + (PD2 - PD1) ** 2 / (4 * c)
        lo, hi = (c, hi) if l < BELT_L else (lo, c)
    return c


C = centre_distance()
ZD, ZI = PD1 / 2 + BACK, PD2 / 2 + BACK
XD = 0.0
XI = XD + math.sqrt(C ** 2 - (ZI - ZD) ** 2)
DRV = (43.0, 43.0, 27.0)
CAP = (35.0, 19.0, 19.0)
LED = (7.0, 60.0, 20.0)
SW = (20.0, 12.0, 20.0)
BAT = (73.0, 45.0, 45.0)
TTGO = (60.0, 26.0, 12.0)
GEAR_C = 31.1                        # TT shaft -> wheel axle (original BODY LEFT holes)
G_SMALL, G_BIG = 21.4, 44.9
G_SMALL_T, G_BIG_T = 5.9, 3.03          # original GEAR SMALL NEW / GEAR BIG NEW thickness
D_WHEEL = 0.5 + G_SMALL_T               # gear plane outer limit (6.4)
D_OUTER = 23.07                         # wheel outer face (stack-up, belt 12)
D_BELT = 15.37                          # belt centre
BELT_W = 12.0
XS, ZS = XD + GEAR_C, ZD             # TT shaft straight behind the drive axle
DECK_T = 3.0
DECK_Z = ZS + TT["H"] / 2 + 1.5 + 4.0   # deck underside (raised +4, lower-body DECK_RAISE)
gx = XS - (TT["L"] - TT["sx"])       # motor turned FORWARD: can toward the front, body = track length
X0 = min(XD - PD1 / 2 - 2.0, gx - 3.0)   # deck front ~ front of drive wheel / motor can
X1 = XI + PD2 / 2 + 2.0                 # deck rear ~ back of idler
yc = PL + W_IN / 2
SK_Z = 20.0                          # rear skirt bottom (switch is horizontal -> shorter skirt)


def add(name, shape, color, tr=0):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    grp.addObject(o)
    o.ViewObject.ShapeColor = color
    o.ViewObject.Transparency = tr
    return o


def plate(y0):
    zb = 8.0
    sh = Part.makeBox(XI - XD, PL, DECK_Z + DECK_T - zb, V(XD, y0, zb))
    for cx, cz in ((XD, ZD), (XI, ZI)):
        sh = sh.fuse(Part.makeCylinder(9.0, PL, V(cx, y0, cz), V(0, 1, 0)))
    sh = sh.fuse(Part.makeBox(X1 - XI, PL, DECK_Z + DECK_T - ZI, V(XI, y0, ZI)))
    sh = sh.fuse(Part.makeBox(XD - X0, PL, DECK_Z + DECK_T - ZD, V(X0, y0, ZD)))
    slot = Part.makeBox(8, PL + 2, 4.4, V(XI - 4, y0 - 1, ZI - 2.2))
    for dx in (-4, 4):
        slot = slot.fuse(Part.makeCylinder(2.2, PL + 2, V(XI + dx, y0 - 1, ZI), V(0, 1, 0)))
    shaft = Part.makeCylinder(4.0, PL + 2, V(XS, y0 - 1, ZS), V(0, 1, 0))
    return sh.cut(slot).cut(shaft).removeSplitter()


add("V6_PlateL", Part.read(ROOT + "archive/side-plate/side-plate-left.step"), (1.0, 0.55, 0.1))
add("V6_PlateR", Part.read(ROOT + "archive/side-plate/side-plate-right.step"), (1.0, 0.55, 0.1))

deck = Part.makeBox(X1 - X0, W_IN, DECK_T, V(X0, PL, DECK_Z))
BOSS_R, BOSS_IN = 3.5, 4.0   # bosses close to the side edges -> rear-right corner free for TTGO USB
for bx, by in ((X0 + 8, PL + BOSS_IN), (X0 + 8, PL + W_IN - BOSS_IN), (X1 - 8, PL + BOSS_IN), (X1 - 8, PL + W_IN - BOSS_IN)):
    deck = deck.fuse(Part.makeCylinder(BOSS_R, 6.0, V(bx, by, DECK_Z + DECK_T)))
    deck = deck.cut(Part.makeCylinder(1.35, 8.5, V(bx, by, DECK_Z + 1)))   # M3 self-tap for upper part
# --- L298N: 4 standoffs under the deck on its 37 x 37 hole pattern (board hangs upside down) ---
DRV_HOLE, DRV_POST_H = 37.0, 6.0
x_drv = gx + 6
drv_cx, drv_cy = x_drv + DRV[0] / 2, yc
for sx in (-1, 1):
    for sy in (-1, 1):
        px, py = drv_cx + sx * DRV_HOLE / 2, drv_cy + sy * DRV_HOLE / 2
        deck = deck.fuse(Part.makeCylinder(3.2, DRV_POST_H, V(px, py, DECK_Z - DRV_POST_H)))
        deck = deck.cut(Part.makeCylinder(1.35, DRV_POST_H + 2.0, V(px, py, DECK_Z - DRV_POST_H - 0.5)))
# --- battery cradle on top: 8 mm walls around 73 x 45, 2 strap slots 20 x 3 ---
zt0 = DECK_Z + DECK_T
BAT_X, BAT_Y = X0 + 22, PL + 7          # 6 mm further from the LED board
cl = 0.6
outer = Part.makeBox(BAT[0] + 2 * cl + 4, BAT[1] + 2 * cl + 4, 8, V(BAT_X - cl - 2, BAT_Y - cl - 2, zt0))
inner = Part.makeBox(BAT[0] + 2 * cl, BAT[1] + 2 * cl, 9, V(BAT_X - cl, BAT_Y - cl, zt0))
deck = deck.fuse(outer.cut(inner))
# 2 zip ties around the battery: a pair of 5 x 2.5 slots per tie, just outside the cradle walls
ZIP_W, ZIP_T = 5.0, 2.5
for fx in (0.15, 0.48):
    zx = BAT_X + BAT[0] * fx - ZIP_W / 2
    for zy in (BAT_Y - cl - 2.0 - 0.5 - ZIP_T, BAT_Y + BAT[1] + cl + 2.0 + 0.5):
        deck = deck.cut(Part.makeBox(ZIP_W, ZIP_T, DECK_T + 12, V(zx, zy, DECK_Z - 1)))
        deck = deck.cut(Part.makeBox(ZIP_W, 4.0, 9.0, V(zx, BAT_Y - cl - 2.0 - 0.1 if zy < BAT_Y else BAT_Y + BAT[1] + cl - 1.9, zt0)))   # notch in the cradle wall
# --- TTGO cradle: side rails with lips + 2 snap tabs, USB end to the rear edge ---
TT_X, TT_Y = X1 - 1.0 - TTGO[0], BAT_Y + BAT[1] + 5.5   # USB end flush with the rear edge
rail_h, pcb_t = 6.0, 1.6
for yy in (TT_Y - 2.0 - cl, TT_Y + TTGO[1] + cl):
    deck = deck.fuse(Part.makeBox(TTGO[0] - 25, 2.0, rail_h, V(TT_X + 5, yy, zt0)))
    lip_y = yy + (2.0 if yy < TT_Y else -1.0)
    deck = deck.fuse(Part.makeBox(TTGO[0] - 25, 1.0, 1.0, V(TT_X + 5, lip_y, zt0 + 3 + pcb_t)))
deck = deck.fuse(Part.makeBox(2.0, TTGO[1] - 6, rail_h, V(TT_X - 2.0 - cl, TT_Y + 3, zt0)))   # front stop
add("V6_Deck", deck.removeSplitter(), (0.95, 0.75, 0.2))

# LED holder on the deck front edge: wall with 10 holes, board clips behind it
zt0 = DECK_Z + DECK_T
led_z = zt0 + 3 + LED[2] / 2
ledwall = Part.makeBox(2.5, LED[1] + 10, LED[2] + 6, V(X0, yc - LED[1] / 2 - 5, zt0))
for i in range(10):
    ledwall = ledwall.cut(Part.makeCylinder(2.6, 5, V(X0 - 1, yc - 4.5 * 5.5 + i * 5.5, led_z), V(1, 0, 0)))
add("V6_LEDholder", ledwall, (0.95, 0.75, 0.2))

sw_y = yc - SW[0] / 2                # switch lies horizontally: 20 along y, 12 tall
skirt_r = Part.makeBox(2.5, W_IN, DECK_Z - SK_Z, V(X1 - 2.5, PL, SK_Z))
skirt_r = skirt_r.cut(Part.makeBox(5, SW[0], SW[1], V(X1 - 4, sw_y, DECK_Z - SW[1] - 3)))
add("V6_SkirtRear", skirt_r, (0.95, 0.75, 0.2), 30)

add("V6_TT_L", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL, ZS - TT["H"] / 2)), (1.0, 0.85, 0.0))
add("V6_TT_R", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL + W_IN - TT["T"], ZS - TT["H"] / 2)), (1.0, 0.85, 0.0))
add("V6_LEDboard", Part.makeBox(*LED, V(X0 + 2.5, yc - LED[1] / 2, zt0 + 3)), (0.1, 0.6, 0.2))
add("V6_L298N", Part.makeBox(*DRV, V(x_drv, yc - DRV[1] / 2, DECK_Z - DRV_POST_H - DRV[2])), (0.8, 0.1, 0.1))
# capacitor removed (user)
add("V6_Switch", Part.makeBox(SW[2], SW[0], SW[1], V(X1 - 2.5 - SW[2], sw_y, DECK_Z - SW[1] - 3)), (0.5, 0.5, 0.5))

zt = DECK_Z + DECK_T
add("V6_Battery", Part.makeBox(*BAT, V(BAT_X, BAT_Y, zt)), (0.2, 0.4, 0.9), 40)
add("V6_TTGO", Part.makeBox(TTGO[0], TTGO[1], pcb_t, V(TT_X, TT_Y, zt + 3)), (0.1, 0.1, 0.1))
add("V6_USB", Part.makeBox(6.0, 8.0, 3.0, V(TT_X + TTGO[0] - 5.0, TT_Y + TTGO[1] / 2 - 4.0, zt + 3 + pcb_t)), (0.85, 0.85, 0.85))


def hull(r1, r2):
    c1, c2 = V(XD, 0, ZD), V(XI, 0, ZI)
    d = c2 - c1
    a = math.atan2(d.z, d.x)
    b = math.acos((r1 - r2) / d.Length)
    q = lambda c, r, s: c + V(r * math.cos(a + s * b), 0, r * math.sin(a + s * b))
    f = Part.Face(Part.makePolygon([q(c1, r1, 1), q(c2, r2, 1), q(c2, r2, -1), q(c1, r1, -1), q(c1, r1, 1)]))
    for c, r in ((c1, r1), (c2, r2)):
        f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(r, c, V(0, 1, 0)))))
    return f.removeSplitter()


idler = Part.read(ROOT + "idler-wheel/idler-wheel.step")
drive = Part.read(ROOT + "drive-pulley/drive-pulley.step")
for side, y_face, rot, sgn in (("L", 0.0, R(V(1, 0, 0), 90), -1), ("R", 2 * PL + W_IN, R(V(1, 0, 0), -90), 1)):
    for nm, cx, cz in (("DriveWheel", XD, ZD), ("Idler", XI, ZI)):
        s = (drive if nm == "DriveWheel" else idler).copy()
        # both wheels print with the OUTER face at part z=0; that face sits at d = D_OUTER (docs/stackup.md),
        # part +z points back toward the plate
        s.Placement = P(V(cx, y_face + sgn * D_OUTER, cz), R(V(1, 0, 0), -90 if side == "L" else 90))
        add(f"V6_{nm}_{side}", s, (0.85, 0.85, 0.88))
    # offsets measured outward from the plate outer face (d), sgn gives the direction
    def slab(r, d0, d1, cx, cz):
        y0 = y_face + sgn * d0 if side == "R" else y_face + sgn * d1
        return Part.makeCylinder(r, d1 - d0, V(cx, y0, cz), V(0, 1, 0))
    # ORIGINAL gear STLs (input/original-stl/drive), centred and turned so their axis is along y
    for gname, stl, d0, cx, cz, col in (("GearBig", "GEAR BIG NEW", D_WHEEL - G_BIG_T, XD, ZD, (0.6, 0.2, 0.8)),
                                       ("GearSmall", "GEAR SMALL NEW", D_WHEEL - G_SMALL_T, XS, ZS, (0.9, 0.3, 0.9))):
        m = Mesh.Mesh(GEARS + stl + ".obj.stl")
        bb0 = m.BoundBox
        m.translate(-bb0.Center.x, -bb0.Center.y, -bb0.ZMin)          # axis at origin, z from 0
        # flipped: the gear's z=0 face points OUTWARD, its other face toward the motor/plate
        y_out = y_face + sgn * (d0 + bb0.ZLength)
        m.Placement = P(V(cx, y_out, cz), R(V(1, 0, 0), 90 if side == "R" else -90))
        mf = doc.addObject("Mesh::Feature", f"V6_{gname}_{side}")
        mf.Mesh = m
        grp.addObject(mf)
        mf.ViewObject.ShapeColor = col
    belt = hull(PD1 / 2 + BACK, PD2 / 2 + BACK).cut(hull(PD1 / 2 - 2.06, PD2 / 2 - 2.06)).extrude(V(0, BELT_W, 0))
    belt.translate(V(0, (y_face - D_BELT - BELT_W / 2) if side == "L" else (y_face + D_BELT - BELT_W / 2), 0))
    add(f"V6_Belt_{side}", belt, (0.15, 0.15, 0.15))

bush = Part.read(ROOT + "axle-bushing/axle-bushing.step"); spc = Part.read(ROOT + "idler-spacer/idler-spacer.step")
for side, y_face, sg in (("L", 0.0, -1), ("R", 2 * PL + W_IN, 1)):
    for nm, cx, cz in (("Drive", XD, ZD), ("Idler", XI, ZI)):
        b_ = bush.copy(); b_.Placement = P(V(cx, y_face, cz), R(V(1, 0, 0), 90 if side == "L" else -90))
        add(f"V6_Bushing{nm}_{side}", b_, (0.9, 0.9, 0.9))
    s_ = spc.copy(); s_.Placement = P(V(XI, y_face, ZI), R(V(1, 0, 0), 90 if side == "L" else -90))
    add(f"V6_IdlerSpacer_{side}", s_, (0.4, 0.8, 0.4))
doc.recompute()
inside = [o for o in grp.Group if o.Name.split("_")[1] in ("TT", "L298N", "Cap", "Switch", "LEDboard", "Battery", "TTGO")]
frame = [o for o in grp.Group if o.Name.split("_")[1] in ("PlateL", "PlateR", "Deck", "LEDholder", "SkirtRear")]
clash = []
for i, a in enumerate(inside):
    for b in inside[i + 1:] + frame:
        if a.Shape.common(b.Shape).Volume > 1e-2:
            clash.append(a.Name + "x" + b.Name)
bb = Part.makeCompound([o.Shape for o in grp.Group if hasattr(o, "Shape") and o.Name.split("_")[1] not in ("Battery", "TTGO")]).BoundBox
print("C=%.1f  drive x=%.1f z=%.1f  idler x=%.1f  wheel top z=%.1f  deck z=%.1f..%.1f" % (C, XD, ZD, XI, 2 * ZD, DECK_Z, DECK_Z + DECK_T))
print("motor clearance %.1f  L298N clearance %.1f  big gear clearance %.1f" % (ZS - TT["H"] / 2, DECK_Z - DRV_POST_H - DRV[2], ZD - G_BIG / 2))
print("lower part L=%.1f W=%.1f H=%.1f  CLASH %s" % (bb.XLength, bb.YLength, bb.ZLength, clash if clash else "none"))
doc.save()
v = Gui.ActiveDocument.ActiveView
for name, fn, w, h in (("iso", v.viewIsometric, 1400, 900), ("side", v.viewFront, 1400, 700),
                       ("front", v.viewLeft, 1200, 800), ("bottom", v.viewBottom, 1200, 900)):
    fn()
    Gui.SendMsgToActiveView("ViewFit")
    v.saveImage(SHOT + "v6_" + name + ".png", w, h, "White")
v.viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
