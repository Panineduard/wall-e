# -*- coding: utf-8 -*-
# WALL-E lower body - rear idler (tension) wheel for HTD 5M belt.
# Run headless:  "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" idler-wheel.py
# Print orientation (as exported): OUTER face on the bed (z=0), inner face + spacer boss up.
import math, os
import FreeCAD as App
import Part, Mesh, MeshPart

OUT = "D:/Arduino/wall-e/3d/output/idler-wheel"
NAME = "idler-wheel"

# ---------------- parameters (mm) ----------------
# Belt (QUESTIONS A2/A3/A4: bought car belt, 4.6 measured on tips -> HTD 5M assumed)
PITCH        = 5.0      # assumed HTD 5M (A2)
TEETH        = 24       # spec (A6: "bigger is better") -> PD 38.20
PLD          = 0.5715   # HTD 5M pitch-line differential (std)
GROOVE_DEPTH = 2.06     # HTD 5M nominal groove depth (std)
GROOVE_R     = 1.53     # HTD 5M groove bottom radius (~belt tooth radius, std)
CLEAR        = 0.15     # print clearance added to groove radius/depth (assumed)
TIP_FILLET   = 0.4      # tooth-tip round (assumed, eases belt entry)
# Wheel body
TOOTH_W      = 13.0     # toothed section width: belt 12 mm (user) + 1
FLANGE_T     = 1.2      # each flange (spec)
FLANGE_OVER_PD = 0.4    # flange OD = PD + 0.4: belt is the track, belt back ~0.8 above pitch
                        # line (HTD5M, pitch L 270 / outer L 275) -> flange ~0.6 below belt back
FLANGE_CH    = 0.3      # 45 deg chamfer on BOTTOM flange belt-side edge (spec); top flange uses cone
# Hub / bearing surface (free-spins on printed bushing OD7.0 ID4.3 L22 on M4)
BORE_D       = 7.3      # spec (bushing 7.0 + 0.3 running clearance)
HUB_D        = 13.0     # spec
BOSS_D       = 10.0     # spacer boss on inner face (spec)
BOSS_H       = 1.0      # spec (user: keep wheel dimensions unchanged)
# Lightweight: thin rim + ONE thin web on the bed side (outer face), open between hub and rim above
RIM_T        = 2.0      # rim radial thickness under tooth roots (spec)
WEB_T        = 2.0      # web disc thickness, z 0..WEB_T (spec, bed side)
N_WIN        = 5        # spec
SPOKE_W      = 5.0      # parallel-sided spokes (spec >= 5)
WIN_CORNER_R = 2.0      # window corner radii (spec)
WIN_LIP_HUB  = 1.0      # web ring left around hub before windows (assumed)
WIN_LIP_RIM  = 1.0      # web ring left inside rim before windows (assumed)

# ---------------- derived ----------------
PD    = TEETH * PITCH / math.pi
OD    = PD - 2 * PLD
R_OD  = OD / 2
DEPTH = GROOVE_DEPTH + CLEAR
RG    = GROOVE_R + CLEAR
R_ROOT = R_OD - DEPTH
R_FL  = (PD + FLANGE_OVER_PD) / 2
TOP_CONE_H = R_FL - R_OD             # 45 deg cone under top flange (calc ~0.771)
WIDTH = 2 * FLANGE_T + TOOTH_W + TOP_CONE_H
R_RIM_IN = R_ROOT - RIM_T           # inner wall of rim
R_WIN_IN = HUB_D / 2 + WIN_LIP_HUB
R_WIN_OUT = R_RIM_IN - WIN_LIP_RIM
Z0, Z1, Z2 = 0.0, FLANGE_T, FLANGE_T + TOOTH_W
print("width %.3f cone %.3f rim inner D %.3f windows r %.2f..%.2f"
      % (WIDTH, TOP_CONE_H, 2 * R_RIM_IN, R_WIN_IN, R_WIN_OUT))
print("PD %.3f OD %.3f root R %.3f flangeOD %.3f" % (PD, OD, R_ROOT, 2 * R_FL))
assert R_WIN_OUT - R_WIN_IN > 2 * WIN_CORNER_R

V = App.Vector
Z = V(0, 0, 1)

def cyl(r, h, z=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z), Z)

# --- toothed section ---
toothed = cyl(R_OD, TOOTH_W, Z1)
gcz = R_OD - DEPTH + RG          # groove circle centre radius (bottom at R_ROOT)
cutters = []
for i in range(TEETH):
    a = 2 * math.pi * i / TEETH
    c = V(gcz * math.cos(a), gcz * math.sin(a), Z1 - 1)
    cutters.append(Part.makeCylinder(RG, TOOTH_W + 2, c, Z))
    # radial slot so the groove opens straight outward above the circle centre
    d = V(math.cos(a), math.sin(a), 0)
    n = V(-math.sin(a), math.cos(a), 0)
    p0 = c - n * RG
    box = Part.makeBox(1, 1, 1)
    pts = [p0, p0 + n * 2 * RG, p0 + n * 2 * RG + d * 3, p0 + d * 3, p0]
    w = Part.makePolygon(pts)
    cutters.append(Part.Face(w).extrude(V(0, 0, TOOTH_W + 2)))
toothed = toothed.cut(Part.makeCompound(cutters)).removeSplitter()
# round tooth tips: straight axial edges lying on the OD
tip_edges = []
for e in toothed.Edges:
    if isinstance(e.Curve, Part.Line) or e.Curve.TypeId == "Part::GeomLine":
        p = e.Vertexes[0].Point
        if abs(math.hypot(p.x, p.y) - R_OD) < 1e-3 and abs(e.Length - TOOTH_W) < 1e-3:
            tip_edges.append(e)
try:
    toothed = toothed.makeFillet(TIP_FILLET, tip_edges)
    print("tip fillets:", len(tip_edges))
except Exception as ex:
    print("WARN tip fillet failed:", ex, len(tip_edges))

# --- flanges with 45 deg chamfer on the belt side ---
fl_bot = cyl(R_FL, FLANGE_T - FLANGE_CH, Z0).fuse(
    Part.makeCone(R_FL, R_FL - FLANGE_CH, FLANGE_CH, V(0, 0, Z1 - FLANGE_CH), Z))
# top (printed-last) flange: 45 deg support cone from tooth-tip OD out to flange OD,
# then the 1.2 mm flat flange on top (adds TOP_CONE_H of axial width)
fl_top = Part.makeCone(R_OD, R_FL, TOP_CONE_H, V(0, 0, Z2), Z).fuse(
    cyl(R_FL, FLANGE_T, Z2 + TOP_CONE_H))

body = toothed.fuse([fl_bot, fl_top, cyl(R_ROOT, TOOTH_W, Z1)])

SOLID_WHEEL = True      # user: belt tension twisted the thin web -> fully solid disc
# --- hollow out: open air between hub and rim above the web (z > WEB_T) ---
if not SOLID_WHEEL:
    cavity = cyl(R_RIM_IN, WIDTH, WEB_T).cut(cyl(HUB_D / 2, WIDTH + 2, 0))
    body = body.cut(cavity)
body = body.fuse([cyl(HUB_D / 2, WIDTH, 0)] + ([cyl(BOSS_D / 2, BOSS_H, WIDTH)] if BOSS_H > 0 else []))

# --- web windows: annular sectors between parallel-sided spokes, corners R2 ---
ring = cyl(R_WIN_OUT, WEB_T + 2, -1).cut(cyl(R_WIN_IN, WEB_T + 4, -2))
spokes = []
for k in range(N_WIN):
    a = 2 * math.pi * k / N_WIN
    sp = Part.makeBox(R_WIN_OUT + 2, SPOKE_W, WEB_T + 6, V(0, -SPOKE_W / 2, -3))
    sp.rotate(V(0, 0, 0), Z, math.degrees(a))
    spokes.append(sp)
wins = ring.cut(Part.makeCompound(spokes)).removeSplitter()
win_solids = []
for s in wins.Solids:
    ve = [e for e in s.Edges if e.Curve.TypeId == "Part::GeomLine"
          and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1]
    try:
        s = s.makeFillet(WIN_CORNER_R, ve)
    except Exception as ex:
        print("WARN window fillet failed:", ex)
    win_solids.append(s)
assert len(win_solids) == N_WIN, len(win_solids)
if SOLID_WHEEL:
    win_solids = []
body = body.cut(Part.makeCompound(win_solids + [cyl(BORE_D / 2, WIDTH + BOSS_H + 2, -1)]))
body = body.removeSplitter()

if body.ShapeType != "Solid" and len(body.Solids) == 1:
    body = body.Solids[0]
assert body.isValid(), "invalid shape"
assert len(body.Solids) == 1, len(body.Solids)
print("volume %.1f mm3  bbox %s" % (body.Volume, body.BoundBox))

# ---------------- save / export ----------------
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("IdlerWheel")
obj = doc.addObject("Part::Feature", "IdlerWheel")
obj.Shape = body
doc.recompute()
for o in doc.Objects:
    try:
        o.Visibility = True
    except Exception:
        pass
doc.saveAs(OUT + "/" + NAME + ".FCStd")
Part.export([obj], OUT + "/" + NAME + ".step")
mesh = MeshPart.meshFromShape(Shape=body, LinearDeflection=0.01, AngularDeflection=0.2, Relative=False)
mesh.write(OUT + "/" + NAME + ".stl")
try:
    mobj = doc.addObject("Mesh::Feature", "IdlerMesh")
    mobj.Mesh = mesh
    Mesh.export([mobj], OUT + "/" + NAME + ".3mf")
    doc.removeObject("IdlerMesh")
    print("3mf ok")
except Exception as ex:
    print("WARN 3mf export failed:", ex)
print("DONE")
