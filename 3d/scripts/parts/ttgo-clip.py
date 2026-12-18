# TTGO T8 V1.7 holder: screws onto the deck (2 x self-tap 3.0x10 into d2.5 pilots in the deck + boss).
# PCB slides in from the rear between two rails with lips; front stop; USB end stays open.
# Print: base on the bed, no supports (lips overhang 1.0 mm).
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/ttgo-clip/"
PCB_L, PCB_W, PCB_T = 60.0, 26.0, 1.6
CL = 0.4                      # sliding clearance per side
BASE_T = 2.0
RISE = 3.0                    # PCB underside above the base (room for solder joints)
RAIL_W, LIP = 2.0, 1.0
HOLES = [(10.0, 11.0), (25.0, 11.0)]   # deck clip holes (34.47, 71.5), (49.47, 71.5) minus TT origin (24.47, 60.5)

L = PCB_L - 2.0               # base/rails end 2 mm before the USB edge
W = PCB_W + 2 * (CL + RAIL_W)
x0, y0 = -0.0, -(CL + RAIL_W)
base = Part.makeBox(L, W, BASE_T, V(x0, y0, 0))
# PCB support ledges along both sides (so the PCB rests on them, not on the base)
for yy in (y0 + RAIL_W, PCB_W + CL - 1.5 + CL):
    base = base.fuse(Part.makeBox(L, 1.5, BASE_T + RISE, V(x0, yy, 0)))
# rails + lips
top = BASE_T + RISE + PCB_T + 0.3
for yy, lip_y in ((y0, y0 + RAIL_W), (PCB_W + CL, PCB_W + CL - LIP)):
    base = base.fuse(Part.makeBox(L, RAIL_W, top + 1.2, V(x0, yy, 0)))
    base = base.fuse(Part.makeBox(L, LIP, 1.2, V(x0, lip_y, top)))
# front stop
base = base.fuse(Part.makeBox(RAIL_W, W, top + 1.2, V(x0 - RAIL_W, y0, 0)))
# screw holes with counterbore for M3 pan head
for hx, hy in HOLES:
    base = base.cut(Part.makeCylinder(1.7, 20, V(hx, hy, -1)))
    base = base.cut(Part.makeCylinder(3.2, 20, V(hx, hy, BASE_T)))
base = base.removeSplitter()
assert base.isValid() and len(base.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("ttgo_clip"); o = doc.addObject("Part::Feature", "ttgo_clip"); o.Shape = base; doc.recompute()
doc.saveAs(OUT + "ttgo-clip.FCStd"); Part.export([o], OUT + "ttgo-clip.step")
MeshPart.meshFromShape(Shape=base, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "ttgo-clip.stl")
Mesh.export([o], OUT + "ttgo-clip.3mf")
bb = base.BoundBox
print("RESULT ttgo-clip %.1f x %.1f x %.1f vol %.1f" % (bb.XLength, bb.YLength, bb.ZLength, base.Volume))
