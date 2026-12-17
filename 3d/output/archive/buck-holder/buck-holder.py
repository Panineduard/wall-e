# MP1584EN buck module holder (22 x 17 x ~5) standing on edge on the deck top, behind the battery cradle,
# next to the wire slot. Board drops in from above into 2 side grooves; corner solder pads stay free
# (grooves only in the middle 10 mm of each 17 mm edge, bottom rests on a 12 mm middle rib).
# Fixed by 2 x M3x6 self-tap screws from below through the deck into 2 bosses (lower-body BUCK_HOLES).
# Print: base on the bed, no supports (tongue undersides are 45 deg).
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/3d-models/freecad-intro/wall-e/output/buck-holder/"
DECK_TOP = 42.015
PCB_L, PCB_H, PCB_T = 22.0, 17.0, 1.6        # y, z, x
BX0 = 73.7                                   # PCB back face x (components face +x, up to ~4 mm)
BY0 = 13.5                                   # PCB edge y (y 13.5..35.5)
BASE_T, RIB_H, GROOVE = 2.0, 4.0, 1.0        # base, bottom rib height, groove depth (board edge engagement)
CLX, CLY = 0.15, 0.3                         # groove clearance per side (x), at the edge bottom (y)
PAD_FREE = 3.5                               # corner pad zones kept free at each end of the 17 mm edges
HOLES = [(78.8, 16.0), (78.8, 31.0)]         # must match lower-body BUCK_HOLES
BOSS_D, BOSS_H, PILOT_D = 7.0, 2.0, 2.5      # bosses on the base top (component side), self-tap pilots


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


zb = DECK_TOP + BASE_T                       # base top
pz0 = zb + RIB_H - GROOVE                    # PCB bottom edge
pz1 = pz0 + PCB_H
gz0, gz1 = pz0 + PAD_FREE, pz1 - PAD_FREE    # side groove band
by1 = BY0 + PCB_L
xa, xb = BX0 - 2.0, BX0 + PCB_T + 2.0        # post / rib x span

body = box(67.2, 81.0, 10.5, 38.5, DECK_TOP, zb)                       # base
ym = (BY0 + by1) / 2
rib = box(xa, xb, ym - 6.0, ym + 6.0, zb - 0.01, zb + RIB_H)
rib = rib.cut(box(BX0 - CLX, BX0 + PCB_T + CLX, ym - 7, ym + 7, pz0, zb + RIB_H + 1))
body = body.fuse(rib)
for ye, s in ((BY0, 1), (by1, -1)):          # s: +1 -> post at the -y end, the tongue reaches +y
    y_out, y_in = ye - s * 2.5, ye - s * 0.5
    body = body.fuse(box(xa, xb, *sorted((y_out, y_in)), zb - 0.01, gz1))
    y_t = ye + s * GROOVE                    # tongue inner face
    tongue = box(xa, xb, *sorted((y_in, y_t)), gz0, gz1)
    w = abs(y_t - y_in)                      # 45-deg wedge under the tongue
    wedge = Part.Face(Part.makePolygon([V(xa, y_in, gz0), V(xa, y_t, gz0), V(xa, y_in, gz0 - w), V(xa, y_in, gz0)]))
    body = body.fuse(tongue).fuse(wedge.extrude(V(xb - xa, 0, 0)))
    body = body.cut(box(BX0 - CLX, BX0 + PCB_T + CLX, *sorted((ye - s * CLY, y_t + s * 0.01)), gz0 - w - 0.1, gz1 + 1))
for hx, hy in HOLES:
    body = body.fuse(Part.makeCylinder(BOSS_D / 2, BASE_T + BOSS_H, V(hx, hy, DECK_TOP)).common(box(0, 81.0, 0, 99, 0, 99)))
    body = body.cut(Part.makeCylinder(PILOT_D / 2, BASE_T + BOSS_H - 0.6, V(hx, hy, DECK_TOP - 0.1)))   # blind pilot
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("buck_holder"); o = doc.addObject("Part::Feature", "buck_holder"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "buck-holder.FCStd"); Part.export([o], OUT + "buck-holder.step")
pr = body.copy(); bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "buck-holder.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "buck-holder.3mf")
b = body.BoundBox
print("RESULT buck-holder x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f vol %.1f | PCB x %.2f..%.2f y %.1f..%.1f z %.2f..%.2f" % (
    b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume, BX0, BX0 + PCB_T, BY0, by1, pz0, pz1))
