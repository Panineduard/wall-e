# OLED cover: holds the I2C OLED strip (user: PCB 38 x 11.5, glass + PCB ~2.7) on the OUTSIDE of the rear
# wall. The module lies in a recess on the cover's back; the cover's bottom lip hooks under the rear wall's bottom
# edge (z 20), then 2 self-tap 3.0 x 10 pan-head screws at the top go into the wall bosses (lower-body OLED_SCREWS).
# The PCB back + header wires pass through the wall opening. Print: front face on the bed, no supports.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/3d-models/freecad-intro/wall-e/output/oled-cover/"
X1, RW_T, RW_Z0, ZT = 85.47, 2.5, 20.0, 46.015           # rear wall outer face, thickness, bottom edge; deck top
YC, ZC = 41.0, 33.0
SCREWS = [(YC - 19.0, 42.5), (YC + 19.0, 42.5)]                # = lower-body OLED_SCREWS
PCB = (38.0, 11.5, 2.9)                                    # y, z, PCB + glass + 0.2 (pocket depth)
CL, FRONT_T, WIN, CH = 0.25, 1.2, (24.5, 9.5), 0.5         # user: screen (glass) 26 x 11.5 -> window 24.5 x 9.5
Y0, Y1 = YC - 22.5, YC + 22.5
LIP_T, LIP_GAP, LIP_IN = 1.5, 0.2, 2.2                     # lip under the wall edge, reaching 2.2 in
T = PCB[2] + FRONT_T                                       # 4.1

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

zl1 = RW_Z0 - LIP_GAP; zl0 = zl1 - LIP_T
body = box(X1, X1 + T, Y0, Y1, 15.0, ZT - 0.5)                                  # down to the bottom cover's rear flap
body = body.fuse(box(X1 - LIP_IN, X1 + 0.01, Y0 + 4, Y1 - 4, zl0, zl1))            # lip
body = body.cut(box(X1 - 1, X1 + PCB[2], YC - PCB[0] / 2 - CL, YC + PCB[0] / 2 + CL, ZC - PCB[1] / 2 - CL, ZC + PCB[1] / 2 + CL))
wy, wz = WIN
WZ = ZC                                                    # window centred on the PCB
body = body.cut(box(X1, X1 + T + 1, YC - wy / 2, YC + wy / 2, WZ - wz / 2, WZ + wz / 2))
r1 = Part.makePolygon([V(X1 + T - CH, YC + sy * wy / 2, WZ + sz * wz / 2) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
r2 = Part.makePolygon([V(X1 + T + 0.01, YC + sy * (wy / 2 + CH + 0.01), WZ + sz * (wz / 2 + CH + 0.01)) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
body = body.cut(Part.makeLoft([r1, r2], True))
for sy, sz in SCREWS:
    body = body.cut(Part.makeCylinder(1.7, T + 2, V(X1 - 1, sy, sz), V(1, 0, 0)))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("oled_cover"); o = doc.addObject("Part::Feature", "oled_cover"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "oled-cover.FCStd"); Part.export([o], OUT + "oled-cover.step")
pr = body.copy(); pr.rotate(V(0, 0, 0), V(0, 1, 0), 90)       # front face (+x) -> bed (-z)
bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "oled-cover.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "oled-cover.3mf")
b = body.BoundBox
print("RESULT oled-cover x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f vol %.1f | print h %.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume, pr.BoundBox.ZLength))
