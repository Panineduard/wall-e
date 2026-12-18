import FreeCAD as App, FreeCADGui as Gui, Part
from PySide import QtCore
F = r"D:/3d-models/freecad-intro/wall-e/WallE_LowerBody.FCStd"
doc = App.getDocument("WallE_LowerBody") if "WallE_LowerBody" in App.listDocuments() else App.openDocument(F)
App.setActiveDocument(doc.Name); Gui.ActiveDocument = Gui.getDocument(doc.Name)
grp = doc.getObject("LayoutV6")
for n in ("V6_PlateL", "V6_PlateR"):
    o = doc.getObject(n)
    if o: o.ViewObject.Visibility = False
for side in ("left", "right"):
    name = "Real_SidePlate_" + side
    o = doc.getObject(name) or doc.addObject("Part::Feature", name)
    o.Shape = Part.read(rf"D:/3d-models/freecad-intro/wall-e/output/archive/side-plate/side-plate-{side}.step")
    o.ViewObject.ShapeColor = (1.0, 0.55, 0.1); o.ViewObject.Visibility = True
    if o not in grp.Group: grp.addObject(o)
doc.recompute()
# clash check of real plates vs motors / gears zones
chk = []
for p in ("Real_SidePlate_left", "Real_SidePlate_right"):
    for n in ("V6_TT_L", "V6_TT_R", "V6_Deck", "V6_L298N", "V6_Cap"):
        a, b = doc.getObject(p), doc.getObject(n)
        if b and a.Shape.common(b.Shape).Volume > 1e-2: chk.append(p + "x" + n)
print("CLASH", chk or "none")
doc.save()
mw = Gui.getMainWindow()
v = Gui.ActiveDocument.ActiveView; v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
v.saveImage(r"D:/3d-models/freecad-intro/wall-e/docs/layout-v6-iso.png", 1400, 900, "White")
mw.showMaximized(); mw.raise_(); mw.activateWindow()
print("open:", list(App.listDocuments().keys()))
