# Creates/updates WallE_LowerBody document: parameter sheet + reference parts.
import FreeCAD as App, Mesh, os
ROOT = r"D:/3d-models/freecad-intro/wall-e"
DOC = "WallE_LowerBody"
doc = App.getDocument(DOC) if DOC in App.listDocuments() else App.newDocument(DOC)

sh = doc.getObject("Params") or doc.addObject("Spreadsheet::Sheet", "Params")
rows = [  # alias, value, unit, note
 ("T", 2.5, "mm", "wall thickness"),
 ("TT_L", 64.0, "mm", "TT gearbox+motor length (MEASURE)"),
 ("TT_W", 22.5, "mm", "TT width (MEASURE)"),
 ("TT_H", 18.8, "mm", "TT height (MEASURE)"),
 ("TT_shaft_x", 11.0, "mm", "shaft from gearbox front end (MEASURE)"),
 ("Pulley_d", 24.0, "mm", "drive pulley pitch dia (docs/drive-calc.md)"),
 ("Belt_pitch", 0.0, "mm", "MEASURE"),
 ("Belt_teeth", 0.0, "", "COUNT"),
 ("Belt_width", 0.0, "mm", "MEASURE"),
 ("Driver_L", 0.0, "mm", "MEASURE"), ("Driver_W", 0.0, "mm", "MEASURE"), ("Driver_H", 0.0, "mm", "MEASURE"),
 ("Spk_L", 0.0, "mm", "speaker body square (MEASURE)"), ("Spk_H", 0.0, "mm", "MEASURE"), ("Spk_ear_c2c", 0.0, "mm", "ear hole spacing (MEASURE)"),
 ("LED_L", 0.0, "mm", "LED board (MEASURE)"), ("LED_W", 0.0, "mm", "MEASURE"), ("LED_pitch", 0.0, "mm", "LED spacing (MEASURE)"),
 ("TTGO_L", 0.0, "mm", "MEASURE"), ("TTGO_W", 0.0, "mm", "MEASURE"),
 ("ESC_L", 0.0, "mm", "MEASURE"), ("ESC_W", 0.0, "mm", "MEASURE"),
 ("Amp_L", 0.0, "mm", "MEASURE"), ("Amp_W", 0.0, "mm", "MEASURE"),
]
sh.set("A1", "Name"); sh.set("B1", "Value"); sh.set("C1", "Unit"); sh.set("D1", "Note")
for i, (a, v, u, n) in enumerate(rows, start=2):
    sh.set(f"A{i}", a); sh.set(f"B{i}", f"={v}{u}" if u else f"={v}"); sh.set(f"C{i}", u); sh.set(f"D{i}", n)
    try: sh.setAlias(f"B{i}", a)
    except Exception: pass

grp = doc.getObject("Reference") or doc.addObject("App::DocumentObjectGroup", "Reference")
for name, path in [("Ref_BodyLeft", "input/original-stl/body/BODY LEFT.obj.stl"),
                   ("Ref_BodyRight", "input/original-stl/body/BODY RIGHT.obj.stl")]:
    if not doc.getObject(name):
        m = doc.addObject("Mesh::Feature", name); m.Mesh = Mesh.Mesh(os.path.join(ROOT, path)); grp.addObject(m)
for g in ("LowerBody", "Drive", "Electronics"):
    if not doc.getObject(g): doc.addObject("App::DocumentObjectGroup", g)
doc.recompute()
doc.saveAs(os.path.join(ROOT, "WallE_LowerBody.FCStd"))
try:
    import FreeCADGui as Gui
    for o in doc.Objects: 
        if hasattr(o, "ViewObject") and o.ViewObject: o.ViewObject.Visibility = True
    Gui.SendMsgToActiveView("ViewFit")
except Exception: pass
print("OK", [o.Name for o in doc.Objects])
