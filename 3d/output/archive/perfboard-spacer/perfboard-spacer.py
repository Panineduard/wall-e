# Spacers ("bosses") for the 80 x 20 peripheral perfboard lying flat IN FRONT of the battery cradle
# (80 along y, 20 along x; holes d2, 76 x 11). The body prints deck-top-down, so bosses on the deck top
# cannot be part of it -> 4 printed tubes + 4 x M2x12 self-tap screws from the top into deck pilots
# (lower-body PERF_HOLES). The rear-right hole lands on the speaker-bracket foot -> shorter tube.
import os, Part, Mesh, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/3d-models/freecad-intro/wall-e/output/perfboard-spacer/"
OD, ID = 5.0, 2.3
H_DECK, H_FOOT = 8.5, 5.5          # board bottom z 50.5 (clears the bracket bosses z 50); foot top z 45.0
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("perfboard_spacer"); objs = []
for i, h in enumerate((H_DECK, H_DECK, H_DECK, H_FOOT)):
    t = Part.makeCylinder(OD / 2, h, V(i * (OD + 4), 0, 0)).cut(Part.makeCylinder(ID / 2, h + 2, V(i * (OD + 4), 0, -1)))
    o = doc.addObject("Part::Feature", "spacer_%d" % (i + 1)); o.Shape = t; objs.append(o)
doc.recompute(); doc.saveAs(OUT + "perfboard-spacer.FCStd")
Mesh.export(objs, OUT + "perfboard-spacer.stl"); Mesh.export(objs, OUT + "perfboard-spacer.3mf")
print("RESULT perfboard-spacer 3 x %.1f + 1 x %.1f mm, d%.1f/%.1f" % (H_DECK, H_FOOT, OD, ID))
