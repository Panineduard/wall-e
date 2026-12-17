# Generic print plate builder: freecadcmd print_plate.py <out-name> <rel.stl>:<count> [...]
import FreeCAD as App, Mesh, os, sys
OUT = r"D:/Arduino/wall-e/3d/output/"
args = [a for a in sys.argv[1:] if not a.endswith(".py")]
name, specs = args[0], args[1:]
BED, GAP = 180.0, 8.0
doc = App.newDocument("plate")
objs, x, y, row_h = [], GAP, GAP, 0.0
for spec in specs:
    rel, n = spec.rsplit(":", 1)
    base = Mesh.Mesh(OUT + rel); bb = base.BoundBox
    base.translate(-bb.XMin, -bb.YMin, -bb.ZMin)
    for i in range(int(n)):
        if x + bb.XLength > BED - GAP: x, y, row_h = GAP, y + row_h + GAP, 0.0
        m = base.copy(); m.translate(x, y, 0)
        o = doc.addObject("Mesh::Feature", os.path.basename(rel).split(".")[0].replace("-", "_") + f"_{i+1}"); o.Mesh = m; objs.append(o)
        x += bb.XLength + GAP; row_h = max(row_h, bb.YLength)
assert y + row_h <= BED, "does not fit"
p = os.path.join(OUT, "print-plates", name + ".3mf"); Mesh.export(objs, p)
print("RESULT", p, len(objs), "objects, area %.0f x %.0f" % (max(o.Mesh.BoundBox.XMax for o in objs), max(o.Mesh.BoundBox.YMax for o in objs)))
