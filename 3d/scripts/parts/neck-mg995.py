# WALL-E neck on an MG995 (user 2026-11-14): the whole neck + head pans on one MG995 that stands in a tower on the
# upper lid. The lid is NOT changed: the tower uses the lid's 50 x 27 neck pattern (3.0x10 screws from under the lid)
# and the 50 x 20 opening for the servo cable.
# Parts:
#   neck-servo-base : tower on the lid. MG995 vertical, hanging on its ears (4 x 3.0x10 into the tower), open floor.
#   neck-rotor      : disc on the MG995 round horn (horn sits in a recess, M2 screws through the horn holes,
#                     horn screw reachable through the centre hole) + two WALL-E neck ribs + top platform with an
#                     "SG90 plug": the ORIGINAL HEAD plate (window 12 x 23, 2 holes 28 apart) screws on as before.
# MG995 numbers are typical (no official drawing found) -> all in MG_*; measure and correct.
# Assembly coords as in upper-body.py (FRONT = +x). Run: freecadcmd neck-mg995.py
import os, math, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/"
ZD, H_UP, LID_T = 46.015, 50.0, 3.0
ZL = ZD + H_UP + LID_T            # lid top
NECK_C = (50.0, 49.0)             # lid neck pattern centre (upper-body.py)
NECK_DX, NECK_DY = 50.0, 27.0
PILOT_D, CLR_D = 2.5, 3.4

# MG995 (typical): body L x W, ear underside above the body bottom, ear thickness, ear holes, shaft
MG_L, MG_W = 40.7, 19.7
MG_EAR_Z, MG_EAR_T, MG_EAR_SPAN = 27.0, 2.5, 54.0
MG_HOLES = (48.0, 10.0)           # ear hole pattern (along L, across)
MG_TOP = 39.0                     # body top above the bottom
MG_SHAFT_DX, MG_SHAFT_TOP = 10.2, 45.0   # spline: offset from the body centre (towards +x = front), top above bottom
HORN_D, HORN_T = 25.0, 3.5        # (unused) round disc horn
# 2026-11-14 user: the neck goes straight onto the 25T spline (~5.9): press-fit hole, the spline cuts its own teeth;
# the stock M3 horn screw clamps it from the top through the 6.5 access hole
SPL_HOLE, SPL_DEPTH, SPL_SCREW = 5.9, 3.5, 3.3   # 2026-11-17: 5.6 printed too small (did not go on); +0.6 entry chamfer, 45-deg cone roof      # depth < spline height so the disc never sits on the servo boss
CL = 0.5

SINK = 10.0                       # servo bottom below the lid top; tower 17 high (user 2026-11-16); battery ~10 under the lid underside -> ~3 mm gap
T_H = MG_EAR_Z - SINK              # tower height = where the ears rest
T_X, T_Y = 29.0, 17.0             # tower half sizes (60 x 34 like the original NECK base)

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def cbox(hx, hy, z0, z1, c=0.0):
    b = box(-hx, hx, -hy, hy, z0, z1)
    if c > 0:
        b = b.makeChamfer(c, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1e-6])
    return b

def tower():
    """local: origin = neck pattern centre on the lid top, z up"""
    t = cbox(T_X, T_Y, 0, T_H, 3.0)
    t = t.cut(box(-MG_L / 2 - CL, MG_L / 2 + CL, -MG_W / 2 - CL, MG_W / 2 + CL, -1, T_H + 1))      # servo cavity, open floor
    # hollow side pockets (keep 2.4 walls) to save plastic, not under the ears / screw bosses
    for sy in (-1, 1):
        y0, y1 = sorted((sy * (MG_W / 2 + CL + 2.4), sy * (T_Y - 2.4)))
        t = t.cut(box(-MG_L / 2 + 6, MG_L / 2 - 6, y0, y1, 2.5, T_H - 2.5))
    for sx in (-1, 1):                                    # cable slot at the bottom of both ends (either orientation)
        t = t.cut(box(*sorted((sx * (MG_L / 2 - 1), sx * (T_X + 1))), -5, 5, -1, 6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.cut(Part.makeCylinder(PILOT_D / 2, 9.0, V(sx * NECK_DX / 2, sy * NECK_DY / 2, -0.01)))        # lid screws from below
            t = t.cut(Part.makeCylinder(PILOT_D / 2, 9.0, V(sx * MG_HOLES[0] / 2, sy * MG_HOLES[1] / 2, T_H - 9.0 + 0.01)))   # ear screws
    return t.removeSplitter()

def servo():
    s = box(-MG_L / 2, MG_L / 2, -MG_W / 2, MG_W / 2, 0, MG_TOP)
    s = s.fuse(box(-MG_EAR_SPAN / 2, MG_EAR_SPAN / 2, -MG_W / 2, MG_W / 2, MG_EAR_Z, MG_EAR_Z + MG_EAR_T))
    s = s.fuse(Part.makeCylinder(3.0, MG_SHAFT_TOP - MG_TOP, V(MG_SHAFT_DX, 0, MG_TOP)))
    return s

R_DISC, RIB_T, RIB_GAP, NECK_UP, NECK_LEAN = 16.0, 8.0, 0.0, 14.0, 0.0   # disc 21 -> 16: lighter (user)   # 2026-11-17: solid column (no gap -> no bridge with the hole in the air)  # head mount turned 90 deg (user): plate long axis along x;
# no lean: the platform sits right over the shaft so the horn screw is reachable through a 6.5 hole from the top
PLATE_HOLES, PLUG = 28.0, (22.2, 11.7, 3.0)   # original HEAD plate: 2 holes 28 apart, window 12 x 23 (SG90 pattern)
def rotor():
    """local: origin = shaft axis at the spline top, z up. Head plate long axis along x (turned 90 deg, user)."""
    d = Part.makeCylinder(R_DISC, SPL_DEPTH + 3.0, V(0, 0, -SPL_DEPTH))                               # flat disc, prints on its bottom
    d = d.cut(Part.makeCylinder(SPL_HOLE / 2, SPL_DEPTH + 0.01, V(0, 0, -SPL_DEPTH - 0.01)))           # spline press-fit socket
    d = d.cut(Part.makeCone(SPL_HOLE / 2 + 0.6, SPL_HOLE / 2, 0.6, V(0, 0, -SPL_DEPTH - 0.01)))         # entry chamfer (also kills elephant foot)
    hr = (SPL_HOLE - SPL_SCREW) / 2
    d = d.cut(Part.makeCone(SPL_HOLE / 2, SPL_SCREW / 2, hr, V(0, 0, -0.01)))                           # 45-deg roof: no flat bridge over the socket
    d = d.cut(Part.makeCylinder(SPL_SCREW / 2, 3.0, V(0, 0, -0.5)))                                    # M3 screw through the 2 mm floor
    zt = 3.0 + NECK_UP
    for sy in (-1, 1):                                                                                 # WALL-E neck ribs
        y0, y1 = sorted((sy * RIB_GAP / 2, sy * (RIB_GAP / 2 + RIB_T)))
        hx_ = PLATE_HOLES / 2 + 4.0; pr = [V(-13, 0, 2.9), V(13, 0, 2.9), V(NECK_LEAN + hx_, 0, zt), V(NECK_LEAN - hx_, 0, zt)]   # ribs carry the whole platform
        f = Part.Face(Part.makePolygon(pr + [pr[0]])); f.translate(V(0, y0, 0))
        d = d.fuse(f.extrude(V(0, y1 - y0, 0)))
    top = cbox(PLATE_HOLES / 2 + 4.0, 8.0, zt, zt + 4.0, 2.0); top.translate(V(NECK_LEAN, 0, 0))
    plug = box(-PLUG[0] / 2, PLUG[0] / 2, -PLUG[1] / 2, PLUG[1] / 2, zt + 4.0, zt + 4.0 + PLUG[2]); plug.translate(V(NECK_LEAN, 0, 0))
    d = d.fuse(top).fuse(plug)
    for sy in (-1, 1):
        d = d.cut(Part.makeCylinder(1.0, 9.0, V(NECK_LEAN + sy * PLATE_HOLES / 2, 0, zt + 4.0 - 8.0)))        # head plate screws (2.0 pilots, M2 / 2.2 self-tap)
    for sx in (-1, 1):                                    # weight-saving pockets OPEN AT THE TOP (under the head plate): no roof, no bridge
        d = d.cut(box(*sorted((sx * 4.5, sx * 9.9)), -4.5, 4.5, 3.5, zt + 4.0 + PLUG[2] + 1))
    d = d.cut(Part.makeCylinder(3.25, 60, V(0, 0, 2.0)))   # restored (user): screwdriver hole          # axial: screwdriver to the horn screw (M3 head 5.5) + HC-SR04 wires
    return d.removeSplitter()

cx, cy = NECK_C
tw = tower(); tw.translate(V(cx, cy, ZL))
sv = servo(); sv.translate(V(cx, cy, ZL + T_H - MG_EAR_Z))
z_horn_top = ZL + T_H - MG_EAR_Z + MG_SHAFT_TOP          # = spline top now
ro = rotor(); ro.translate(V(cx + MG_SHAFT_DX, cy, z_horn_top))
print("TOWER valid", tw.isValid(), "vol %.0f" % tw.Volume, "| ROTOR valid", ro.isValid(), "vol %.0f" % ro.Volume)
print("CLASH tower-servo %.2f rotor-servo %.2f rotor-tower %.2f" % (tw.common(sv).Volume, ro.common(sv).Volume, ro.common(tw).Volume))
print("HEIGHTS servo bottom %.1f vs lid top, horn top %.1f, head plate seat %.1f over lid" % (T_H - MG_EAR_Z, z_horn_top - ZL, z_horn_top + 3.0 + NECK_UP + 4.0 - ZL))
# swept rotor must not hit the tower
sweep = Part.makeCylinder(max(math.hypot(v.Point.x - cx - MG_SHAFT_DX, v.Point.y - cy) for v in ro.Vertexes) + 0.5, 100, V(cx + MG_SHAFT_DX, cy, z_horn_top - SPL_DEPTH))
print("SWEEP clash with tower %.2f" % sweep.common(tw).Volume)

for name, shp, flip in (("neck-servo-base", tw, False), ("neck-rotor", ro, False), ("mg995-dummy", sv, None)):
    d = OUT + name + "/"; os.makedirs(d, exist_ok=True)
    doc = App.newDocument(name.replace("-", "_")); o = doc.addObject("Part::Feature", name.replace("-", "_")); o.Shape = shp; doc.recompute()
    doc.saveAs(d + name + ".FCStd"); shp.exportStep(d + name + ".step")
    if flip is None: continue
    p = shp.copy()
    if flip: p.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    pb = p.BoundBox; p.translate(V(-pb.XMin, -pb.YMin, -pb.ZMin))
    MeshPart.meshFromShape(Shape=p, LinearDeflection=0.02, AngularDeflection=0.15).write(d + name + ".stl")
    po = doc.addObject("Part::Feature", "print"); po.Shape = p; Mesh.export([po], d + name + ".3mf")
    print("RESULT", name, "print bbox %.1f x %.1f x %.1f" % (p.BoundBox.XLength, p.BoundBox.YLength, p.BoundBox.ZLength))
