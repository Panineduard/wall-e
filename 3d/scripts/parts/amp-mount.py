# Amp mount v2 (user, amp1/amp2.jpg): MAX98357 breakout with 2 mounting holes 12.5 apart on one edge.
# A flat 20 x 22.2 x 2 base with 2 side walls (board edges), stuck to the deck underside with double-sided tape (no screw ears) + 2 standoffs
# d5 x 5 (pilot d2.0 for M2 / M2.5 self-tap) that the board screws onto; 5 mm room for solder joints.
# Assembly position: under the deck, x 24.5..48.5, y 36..62 (old amp spot). Print: base on the bed.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/amp-mount/"
DECK_Z = 43.015
BASE = (20.0, 22.2, 2.0)                      # x, y, thickness (x <= 44.5: clear of the power pod)
HOLE_PITCH, POST_D, POST_H, PILOT_D = 12.5, 5.0, 5.0, 2.0
EDGE = 3.5                                     # post centre from the base edge (board holes ~2.5 from its edge)
X0, Y0 = 24.5, 37.9                          # board centre y 49 (old amp spot)
PCB_W, PCB_T, CL, WALL_T = 18.0, 1.6, 0.3, 1.6   # user: keep side walls along the board's long edges
WALL_OVER = 1.0                                # walls 1 mm above the PCB top
LEDGE = 0.8 + 0.3                              # 0.8 mm under each long PCB edge (+0.3 side clearance)

def build():
    bx, by, bt = BASE
    b = Part.makeBox(bx, by, bt)
    b = b.makeFillet(2.0, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1.0])
    yc = by / 2
    for s in (-1, 1):
        p = V(EDGE, yc + s * HOLE_PITCH / 2, 0)
        b = b.fuse(Part.makeCylinder(POST_D / 2, bt + POST_H, p))
        b = b.cut(Part.makeCylinder(PILOT_D / 2, bt + POST_H + 1, p + V(0, 0, 1.0)))   # 1 mm floor under the pilot
    wh = bt + POST_H + PCB_T + WALL_OVER
    for y_in, sg in ((yc - PCB_W / 2 - CL, -1), (yc + PCB_W / 2 + CL, 1)):
        y0 = y_in if sg > 0 else y_in - WALL_T
        b = b.fuse(Part.makeBox(bx, WALL_T, wh, V(0, y0, 0)))
        ly = y_in - LEDGE if sg > 0 else y_in            # ledge inside the wall: the board edge rests on it
        b = b.fuse(Part.makeBox(bx, LEDGE + 0.01, bt + POST_H, V(0, ly - (0.01 if sg < 0 else 0), 0)))
    return b.removeSplitter()

body = build()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
asm = body.copy(); asm.rotate(V(0, 0, 0), V(1, 0, 0), 180); asm.translate(V(X0, Y0 + BASE[1], DECK_Z))   # hangs under the deck
doc = App.newDocument("amp_mount"); o = doc.addObject("Part::Feature", "amp_mount"); o.Shape = asm; doc.recompute()
doc.saveAs(OUT + "amp-mount.FCStd"); Part.export([o], OUT + "amp-mount.step")
MeshPart.meshFromShape(Shape=body, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "amp-mount.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = body; Mesh.export([po], OUT + "amp-mount.3mf")
b = asm.BoundBox
print("RESULT amp-mount v2 x %.1f..%.1f y %.1f..%.1f z %.2f..%.2f vol %.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume))
