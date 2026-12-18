# Bottom cover: 2 mm plate closing the open bottom of the lower body (z 7..9). 4 x self-tap 3.0 x 10 pan-head
# screws from below into the side-plate posts (lower-body BC_POST_X). Vent slots under the L298N heatsink.
# 45-deg flaps front and rear lie under the body's chamfer planes and close the bottom completely (user).
# Print: flat, no supports.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/bottom-cover/"
Z_BOT, T, Y_TOT, PL = 9.0, 2.0, 98.0, 3.0
X0, X1 = -33.4, 79.47
POST_X = [(-33.4, -28.4), (46.5, 53.5)]
POST_D = 7.0
VENTS = [(-16.0 + 7.0 * i, 34.0, 64.0) for i in range(5)]     # x0 of 3 mm slots, y range (L298N x -21.9..21.1)
SLOT_W, R = 3.0, 3.0

XF, XR = -39.4, 85.47                                         # body front / rear faces (chamfers 6 x 45 deg)
k = T * 2 ** 0.5
prof = [(XF, Z_BOT + 6), (X0, Z_BOT), (X1, Z_BOT), (XR, Z_BOT + 6), (XR, Z_BOT + 6 - k),
        (X1 + k - T, Z_BOT - T), (X0 - k + T, Z_BOT - T), (XF, Z_BOT + 6 - k)]
body = Part.Face(Part.makePolygon([V(x, 0, z) for x, z in prof + prof[:1]])).extrude(V(0, Y_TOT - 2 * PL - 0.4, 0))
body.translate(V(0, PL + 0.2, 0))                               # between the side plates (their skirts go below z 9)
# notches for the dropped axles' nut / washer / bolt tip on the plate inner faces (lower-body AXLE_DROP)
NOTCH_Y = 13.0
for xa, xb in ((-2.6, 11.8), (55.5, 82.5)):                     # drive axle x 4.59; idler pad / slot x 56.8..81.1
    for ya, yb in ((0.0, NOTCH_Y), (Y_TOT - NOTCH_Y, Y_TOT)):
        body = body.cut(Part.makeBox(xb - xa, yb - ya, 20.0, V(xa, ya, Z_BOT - 10.0)))
for xa, xb in POST_X:
    for py in (PL + POST_D / 2, Y_TOT - PL - POST_D / 2):
        body = body.cut(Part.makeCylinder(1.7, T + 2, V((xa + xb) / 2, py, Z_BOT - T - 1)))
for vx, y0, y1 in VENTS:
    sl = Part.makeBox(SLOT_W, y1 - y0 - SLOT_W, T + 2, V(vx, y0 + SLOT_W / 2, Z_BOT - T - 1))
    for yy in (y0 + SLOT_W / 2, y1 - SLOT_W / 2):
        sl = sl.fuse(Part.makeCylinder(SLOT_W / 2, T + 2, V(vx + SLOT_W / 2, yy, Z_BOT - T - 1)))
    body = body.cut(sl)
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("bottom_cover"); o = doc.addObject("Part::Feature", "bottom_cover"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "bottom-cover.FCStd"); Part.export([o], OUT + "bottom-cover.step")
pr = body.copy(); bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "bottom-cover.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "bottom-cover.3mf")
b = body.BoundBox
print("RESULT bottom-cover x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f vol %.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume))
