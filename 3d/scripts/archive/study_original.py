import FreeCAD as App, FreeCADGui as Gui, Mesh, os, glob
ROOT = r"D:/3d-models/freecad-intro/wall-e/input/original-stl/"
OUT = r"D:/3d-models/freecad-intro/wall-e/docs/original/"
name = "WallE_Original"
doc = App.getDocument(name) if name in App.listDocuments() else App.newDocument(name)
for o in list(doc.Objects): doc.removeObject(o.Name)
parts = ["body/BODY LEFT", "body/BODY RIGHT", "body/BACK COVER", "body/BACK FACE", "body/TOP COVER", "body/FACE", "body/TRAVA",
         "head-arms/SERVO SPACER", "drive/TRACK", "drive/WHEEL SMALL"]
objs = []
for p in parts:
    m = Mesh.Mesh(ROOT + p + ".obj.stl")
    o = doc.addObject("Mesh::Feature", p.split("/")[1].replace(" ", "_")); o.Mesh = m; objs.append(o)
App.setActiveDocument(name); Gui.ActiveDocument = Gui.getDocument(name)
v = Gui.ActiveDocument.ActiveView
info = []
for o in objs:
    for x in objs: x.ViewObject.Visibility = (x is o)
    b = o.Mesh.BoundBox
    info.append(f"{o.Name}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f}")
    for vw in ("Isometric", "Top", "Front"):
        getattr(v, "view" + vw)(); Gui.SendMsgToActiveView("ViewFit")
        v.saveImage(OUT + f"{o.Name}_{vw}.png", 900, 700, "White")
for x in objs: x.ViewObject.Visibility = True
print("\n".join(info))
