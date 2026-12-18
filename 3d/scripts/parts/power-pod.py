# Power pod: one separate cassette under the deck (behind the amp) for the backup LiPo 1S 320 mAh (25 x 35 x 4)
# and the MP1584EN buck module (22 x 17, ~5 thick incl. parts).
#   bottom level: MP1584 lying on the floor, parts up, between 2 guide ribs (corner pads free at the x ends)
#   top level:    LiPo on a shelf, held by 2 side lips
# Both slide in from the rear (+x) end on the bench, over 0.6 mm detent bumps, against front corner stops.
# Then the pod is screwed UNDER the deck by 2 self-tap 3.0x10 from below: heads in counterbores in the 2 posts,
# 4.4 mm of post above them, then into the deck bosses (lower-body POD_HOLES). 3 mm gap above the pod for the amp / speaker wires.
# Print: floor on the bed, no supports (the shelf is a 36 mm bridge between the walls, lips 1 mm).
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/power-pod/"
DECK_Z = 43.015                              # deck underside (lower-body, raised +4)
LIPO = (25.0, 35.0, 4.0)                     # x, y, z
BUCK = (22.0, 17.0, 5.0)                     # x, y, z (PCB + parts)
X0, Y0 = 46.0, 18.6                          # LiPo corner (inner cavity y 18.6..54.4 incl. 0.4 clearance)
CL, WALL, FLOOR, SHELF, LIP = 0.4, 1.6, 1.5, 1.5, 1.0
TOP_GAP = 3.0                                # wires between pod top and deck
POST, HOLES = 5.4, [(58.0, 14.6), (58.0, 58.4)]   # post d7.4; must match lower-body POD_HOLES
CB_D, CLAMP = 6.0, 4.4                       # counterbore for the pan head, solid post under the screw head

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

yi0, yi1 = Y0, Y0 + LIPO[1] + 2 * CL         # cavity 18.6..54.4
xa, xb = X0 - 1.0, X0 + LIPO[0] + 1.0        # pod x 45..72
z_top = DECK_Z - TOP_GAP                     # 36.0
z_lip = z_top - LIP
z_lipo0 = z_lip - CL - LIPO[2]               # LiPo bottom
z_sh0 = z_lipo0 - SHELF
z_fl1 = z_sh0 - CL - BUCK[2]                 # floor top
z_fl0 = z_fl1 - FLOOR
body = box(xa, xb, yi0 - WALL, yi1 + WALL, z_fl0, z_fl1)                      # floor
for y0_, y1_ in ((yi0 - WALL, yi0), (yi1, yi1 + WALL)):
    body = body.fuse(box(xa, xb, y0_, y1_, z_fl0, z_top))                      # side walls
body = body.fuse(box(xa, xb, yi0 - 0.01, yi1 + 0.01, z_sh0, z_lipo0))          # shelf
for y0_, y1_ in ((yi0 - 0.01, yi0 + LIP), (yi1 - LIP, yi1 + 0.01)):
    body = body.fuse(box(xa, xb, y0_, y1_, z_lip, z_top))                      # LiPo lips
# front corner stops (wires can still leave at the front centre) + rear detent bumps
for z0_, z1_ in ((z_fl1, z_fl1 + 1.5), (z_lipo0, z_lipo0 + 1.5)):
    for y0_, y1_ in ((yi0, yi0 + 4.0), (yi1 - 4.0, yi1)):
        body = body.fuse(box(xa, X0 - 0.2, y0_, y1_, z0_, z1_))
by0 = (yi0 + yi1) / 2 - BUCK[1] / 2          # MP1584 y
for y0_, y1_ in ((by0 - CL - 1.2, by0 - CL), (by0 + BUCK[1] + CL, by0 + BUCK[1] + CL + 1.2)):
    body = body.fuse(box(X0, X0 + BUCK[0], y0_, y1_, z_fl1, z_fl1 + 1.5))      # MP1584 guide ribs
body = body.fuse(box(X0 + BUCK[0] + 0.3, X0 + BUCK[0] + 0.9, by0 + 4, by0 + BUCK[1] - 4, z_fl1, z_fl1 + 0.6))
body = body.fuse(box(X0 + LIPO[0] + 0.2, X0 + LIPO[0] + 0.8, yi0 + 8, yi1 - 8, z_lipo0, z_lipo0 + 0.6))
for hx, hy in HOLES:                         # screw posts (outside the walls) floor..deck
    body = body.fuse(box(hx - POST / 2 - 1, hx + POST / 2 + 1, *sorted((hy, yi0 - WALL + 0.01 if hy < yi0 else yi1 + WALL - 0.01)),
                         z_fl0, z_top))
    body = body.fuse(Part.makeCylinder(POST / 2 + 1, z_top - z_fl0, V(hx, hy, z_fl0)))
    body = body.cut(Part.makeCylinder(1.7, 40, V(hx, hy, z_fl0 - 1)))
    body = body.cut(Part.makeCylinder(CB_D / 2, z_top - CLAMP - z_fl0 + 1, V(hx, hy, z_fl0 - 1)))
# notch for the left TT gearbox end tab (at shaft height ZS 26.26, sticks ~3 mm out of the gearbox end x 42.1)
TT_TAB_Z, TT_TAB_HALF, TT_TAB_X1, TT_Y1 = 26.26, 3.0, 46.6, 21.8
body = body.cut(box(xa - 1, TT_TAB_X1, yi0 - WALL - 1, TT_Y1 + 0.6, TT_TAB_Z - TT_TAB_HALF, TT_TAB_Z + TT_TAB_HALF))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("power_pod"); o = doc.addObject("Part::Feature", "power_pod"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "power-pod.FCStd"); Part.export([o], OUT + "power-pod.step")
pr = body.copy(); bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "power-pod.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "power-pod.3mf")
b = body.BoundBox
print("RESULT power-pod x %.1f..%.1f y %.1f..%.1f z %.2f..%.2f vol %.1f | LiPo (%.1f, %.1f, %.2f) MP1584 (%.1f, %.1f, %.2f)" % (
    b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume, X0, Y0 + CL, z_lipo0, X0, by0, z_fl1))
