# Print plate: everything for the two tracks except the (already printed) original gears.
# Bambu A1 mini 180 x 180. Parts keep their verified print orientation (flat face on z = 0).
import FreeCAD as App, Mesh, os
OUT = r"D:/3d-models/freecad-intro/wall-e/output/"
items = [  # (name, stl, count)
    ("drive-wheel", "drive-pulley/drive-pulley.stl", 2),
    ("idler-wheel", "idler-wheel/idler-wheel.stl", 2),
    ("axle-bushing", "axle-bushing/axle-bushing.stl", 4),
    ("idler-spacer", "idler-spacer/idler-spacer.stl", 2),
]
BED, GAP = 180.0, 6.0
doc = App.newDocument("PlateWheels")
objs, x, y, row_h = [], GAP, GAP, 0.0
for name, rel, n in items:
    base = Mesh.Mesh(OUT + rel)
    bb = base.BoundBox
    base.translate(-bb.XMin, -bb.YMin, -bb.ZMin)            # bottom on the bed
    w, d = bb.XLength, bb.YLength
    for i in range(n):
        if x + w > BED - GAP:
            x, y, row_h = GAP, y + row_h + GAP, 0.0
        m = base.copy(); m.translate(x, y, 0)
        o = doc.addObject("Mesh::Feature", f"{name}_{i+1}"); o.Mesh = m; objs.append(o)
        x += w + GAP; row_h = max(row_h, d)
assert y + row_h <= BED - GAP + 1e-6, "does not fit on the bed"
for o in objs:
    b = o.Mesh.BoundBox
    assert b.ZMin > -1e-6 and o.Mesh.isSolid(), o.Name
path = os.path.join(OUT, "print-plates", "wheels-plate.3mf")
Mesh.export(objs, path)
Mesh.export(objs, path.replace(".3mf", ".stl"))
print("RESULT", path, "objects", len(objs), "used area x<=%.1f y<=%.1f" % (max(o.Mesh.BoundBox.XMax for o in objs), max(o.Mesh.BoundBox.YMax for o in objs)))
for o in objs:
    b = o.Mesh.BoundBox; print("RESULT", o.Name, "x %.1f-%.1f y %.1f-%.1f h %.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMax))
