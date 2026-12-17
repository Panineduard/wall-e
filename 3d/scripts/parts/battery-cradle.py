# Battery cradle for 2S2P 21700 pack (73 x 45 x 45). Separate part so the lower body prints flat-top-down.
# Held by the SAME two zip ties that hold the battery: its tabs carry slots aligned with the deck slots.
# Print: floor on the bed, no supports.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/battery-cradle/"
BAT_L, BAT_W = 73.0, 45.0
CL, WALL, WALL_H, FLOOR = 0.6, 2.0, 8.0, 2.0
ZIP_W, ZIP_T = 5.0, 2.5
FX = (0.15, 0.40)            # zip-tie positions along the battery (must match lower-body deck slots)
TAB_X, TAB_OUT = 8.0, 7.5    # tab width along x, reach beyond the wall
WINDOW_BORDER = 8.0          # floor window to save material

ix0, iy0 = -CL, -CL                      # cavity corner in battery coords
ix1, iy1 = BAT_L + CL, BAT_W + CL
ox0, oy0, ox1, oy1 = ix0 - WALL, iy0 - WALL, ix1 + WALL, iy1 + WALL
floor = Part.makeBox(ox1 - ox0, oy1 - oy0, FLOOR, V(ox0, oy0, 0))
floor = floor.cut(Part.makeBox(ix1 - ix0 - 2 * WINDOW_BORDER, iy1 - iy0 - 2 * WINDOW_BORDER, FLOOR + 2,
                               V(ix0 + WINDOW_BORDER, iy0 + WINDOW_BORDER, -1)))
walls = Part.makeBox(ox1 - ox0, oy1 - oy0, FLOOR + WALL_H, V(ox0, oy0, 0)).cut(
    Part.makeBox(ix1 - ix0, iy1 - iy0, FLOOR + WALL_H + 2, V(ix0, iy0, FLOOR)))
body = floor.fuse(walls)
for fx in FX:
    cx = BAT_L * fx
    # slot rectangles exactly as in the deck: 0.5 outside the wall, ZIP_T wide
    for y_lo, tab_y in ((oy0 - 0.5 - ZIP_T, oy0 - TAB_OUT), (oy1 + 0.5, oy1)):
        body = body.fuse(Part.makeBox(TAB_X, TAB_OUT, FLOOR, V(cx - TAB_X / 2, tab_y, 0)))
        body = body.cut(Part.makeBox(ZIP_W, ZIP_T, FLOOR + 2, V(cx - ZIP_W / 2, y_lo, -1)))
    # notch in the wall top so the tie does not ride on the wall edge
    for y in (oy0, iy1):
        body = body.cut(Part.makeBox(ZIP_W + 1, WALL, 2.0, V(cx - (ZIP_W + 1) / 2, y, FLOOR + WALL_H - 2.0)))
# rear-right tab: trim at the TTGO clip front stop (assembly x 22.47 -> battery x 31.37), keep 0.3 gap
body = body.cut(Part.makeBox(20.0, TAB_OUT + 2, FLOOR + 2, V(31.07, oy1 + 0.01, -1)))
# ---- front shelf for the peripheral perfboard (shortened to 20 x 56, 4 x d2 holes 15 x 51), lying on the deck
# in front of the cradle; board screwed with 4 x M2x6 self-tap into bosses (5 mm room for solder joints)
PERF = (20.0, 56.0)                           # x, y (board)
PERF_X0, PERF_Y0 = -34.0 + 8.9, 10.0 - 10.0   # board corner in battery coords (assembly x -34, y 10)
PERF_HOLES = [(PERF_X0 + 2.5, PERF_Y0 + 2.5), (PERF_X0 + 17.5, PERF_Y0 + 2.5),
              (PERF_X0 + 2.5, PERF_Y0 + 53.5), (PERF_X0 + 17.5, PERF_Y0 + 53.5)]
SHELF_X0, SHELF_Y0, SHELF_Y1, BOSS_H = PERF_X0 - 1.0, PERF_Y0 - 0.5, PERF_Y0 + PERF[1] + 0.5, 5.0
shelf = Part.makeBox(ox0 + 0.01 - SHELF_X0, SHELF_Y1 - SHELF_Y0, FLOOR, V(SHELF_X0, SHELF_Y0, 0))
shelf = shelf.cut(Part.makeBox(PERF[0] - 9.0, PERF[1] - 14.0, FLOOR + 2, V(PERF_X0 + 4.5, PERF_Y0 + 7.0, -1)))   # wire window
body = body.fuse(shelf)
for hx, hy in PERF_HOLES:
    body = body.fuse(Part.makeCylinder(2.5, FLOOR + BOSS_H, V(hx, hy, 0)))
    body = body.cut(Part.makeCylinder(0.85, BOSS_H, V(hx, hy, FLOOR + 0.01)))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("battery_cradle"); o = doc.addObject("Part::Feature", "battery_cradle"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "battery-cradle.FCStd"); Part.export([o], OUT + "battery-cradle.step")
MeshPart.meshFromShape(Shape=body, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "battery-cradle.stl")
Mesh.export([o], OUT + "battery-cradle.3mf")
bb = body.BoundBox
print("RESULT battery-cradle %.1f x %.1f x %.1f vol %.1f  (battery coords: x %.1f..%.1f y %.1f..%.1f)" % (
    bb.XLength, bb.YLength, bb.ZLength, body.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax))
