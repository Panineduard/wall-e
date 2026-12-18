# Carrier for the 80 x 20 peripheral / wiring perfboard (holes d2, 76 x 11) lying on TOP of the 2S2P battery.
# Clamped by the SAME two battery zip ties: they run through 2 channels on the carrier underside, so the
# board above stays free. Board on 4 standoffs (M2 self-tap pilots) with room for solder joints underneath.
# Assembly coords (x front->rear, y left->right, z up). Print: underside on the bed (channels are open
# grooves on the bed side), no supports.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/3d-models/freecad-intro/wall-e/output/periph-carrier/"
DECK_TOP, CRADLE_FLOOR, BAT_H = 42.015, 2.0, 45.0
BAT_X0, BAT_Y0, BAT_L, BAT_W = -8.9, 10.0, 73.0, 45.0      # battery footprint (battery-cradle placement)
ZIP_FX, ZIP_W = (0.15, 0.40), 5.0                          # must match battery-cradle / lower-body
PCB_L, PCB_W, PCB_T = 80.0, 20.0, 1.6
HOLE_DX, HOLE_DY, PILOT_D = 76.0, 11.0, 1.7                # M2 self-tap
PLATE_T, CH_W, CH_D = 3.0, 6.0, 1.6                        # plate, tie channel width / depth (ties ~1.3 thick)
SO_D, SO_H = 4.5, 4.0                                      # standoffs: solder joints / wires under the board
XC, YC = BAT_X0 + BAT_L / 2, BAT_Y0 + BAT_W / 2            # board centred on the battery top
Z0 = DECK_TOP + CRADLE_FLOOR + BAT_H                       # battery top 89.0

L, W = PCB_L + 2.0, PCB_W + 6.0
body = Part.makeBox(L, W, PLATE_T, V(XC - L / 2, YC - W / 2, Z0))
for fx in ZIP_FX:                                          # tie channels across the underside
    cx = BAT_X0 + BAT_L * fx
    body = body.cut(Part.makeBox(CH_W, W + 2, CH_D, V(cx - CH_W / 2, YC - W / 2 - 1, Z0 - 0.01)))
for sx in (-1, 1):
    for sy in (-1, 1):
        hx, hy = XC + sx * HOLE_DX / 2, YC + sy * HOLE_DY / 2
        body = body.fuse(Part.makeCylinder(SO_D / 2, SO_H, V(hx, hy, Z0 + PLATE_T - 0.01)))
        body = body.cut(Part.makeCylinder(PILOT_D / 2, SO_H + 1.0, V(hx, hy, Z0 + PLATE_T - 1.0)))
# lightening / wire-pass window in the middle (between the tie channels and the rear standoffs)
body = body.cut(Part.makeBox(30.0, 12.0, PLATE_T + 2, V(XC + 2.0, YC - 6.0, Z0 - 1)))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("periph_carrier"); o = doc.addObject("Part::Feature", "periph_carrier"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "periph-carrier.FCStd"); Part.export([o], OUT + "periph-carrier.step")
pr = body.copy(); bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))   # underside on the bed
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "periph-carrier.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "periph-carrier.3mf")
b = body.BoundBox
print("RESULT periph-carrier x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f vol %.1f | PCB z %.1f..%.1f" % (
    b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume, Z0 + PLATE_T + SO_H, Z0 + PLATE_T + SO_H + PCB_T))
