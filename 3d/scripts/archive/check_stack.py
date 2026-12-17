import FreeCAD as App, Part
doc = App.getDocument("WallE_LowerBody")
def shp(o):
    if hasattr(o, "Shape"): return o.Shape
    s = Part.Shape(); s.makeShapeFromMesh(o.Mesh.Topology, 0.05); return Part.makeSolid(s)
out = []
for side in ("L", "R"):
    pl = doc.getObject("V6_Plate" + side)
    names = {k: doc.getObject(f"V6_{k}_{side}") for k in ("DriveWheel", "Idler", "GearBig", "GearSmall", "BushingDrive", "BushingIdler", "IdlerSpacer", "Belt", "TT")}
    S = {k: shp(o) for k, o in names.items() if o}
    S["Plate"] = pl.Shape
    pairs = [("GearSmall", "DriveWheel"), ("GearSmall", "Plate"), ("GearBig", "Plate"), ("GearBig", "DriveWheel"),
             ("DriveWheel", "Plate"), ("Idler", "Plate"), ("IdlerSpacer", "Plate"), ("Idler", "IdlerSpacer"),
             ("GearSmall", "Belt"), ("GearBig", "Belt"), ("Belt", "Plate"), ("GearSmall", "GearBig")]
    for a, b in pairs:
        if a in S and b in S:
            v = S[a].common(S[b]).Volume; d = S[a].distToShape(S[b])[0]
            out.append(f"{side} {a:11s} x {b:11s} overlap {v:8.2f}  gap {d:5.2f}")
    # axial extents (y) for the stack-up
    for k in ("GearSmall", "GearBig", "DriveWheel", "Idler", "Belt", "BushingDrive", "IdlerSpacer"):
        if k in S:
            bb = S[k].BoundBox; y0 = 0.0 if side == "L" else 98.0
            d0, d1 = sorted((abs(bb.YMin - y0), abs(bb.YMax - y0)))
            out.append(f"{side} d-range {k:12s} {d0:6.2f} .. {d1:6.2f}")
print("\n".join(out))
