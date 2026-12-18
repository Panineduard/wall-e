"""Load the headless build (C:/Temp/upper_*.brep) into the open FreeCAD, save stage, screenshot.
python load_upper.py <NN-name> [views...]"""
import sys, xmlrpc.client, base64
tag = sys.argv[1]; ST = "D:/Arduino/wall-e/3d/output/stages/"
code = r'''
import FreeCAD as App, FreeCADGui as Gui, Part, MeshPart
d = App.getDocument("WallE_LowerBody"); App.setActiveDocument(d.Name)
for nm, f, col in (("UpperShell", "shell", None), ("UpperLid", "lid", None), ("CameraMount", "mount", (0.2, 0.5, 0.95)), ("ESP32CAM_PCB", "pcb", (0.1, 0.55, 0.15)), ("ESP32CAM_Parts", "parts", (0.15, 0.15, 0.15))):
    s = Part.read("C:/Temp/upper_" + f + ".brep")
    o = d.getObject(nm) or d.addObject("Part::Feature", nm)
    o.Shape = s; o.Visibility = True
    if col: o.ViewObject.ShapeColor = col
d.getObject("UpperShell").ViewObject.ShapeColor = (0.85, 0.65, 0.2)
d.getObject("UpperShell").ViewObject.Transparency = 0
d.getObject("UpperLid").Visibility = False
d.recompute()
d.saveCopy("ST" + "TAG.FCStd")
MeshPart.meshFromShape(Shape=d.getObject("UpperShell").Shape, LinearDeflection=0.05, AngularDeflection=0.2).write("ST" + "TAG-upper-shell.stl")
v = Gui.ActiveDocument.ActiveView; v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
'''.replace("ST", ST).replace("TAG", tag)
srv = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
r = srv.execute_code(code); print(r.get("message", r) if isinstance(r, dict) else r)
for view in sys.argv[2:] or ["Isometric"]:
    img = srv.get_active_screenshot(view)
    if img:
        p = ST + tag + "-" + view.lower() + ".png"; open(p, "wb").write(base64.b64decode(img)); print("png", p)
