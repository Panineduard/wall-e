"""Push the upper shell (camera bay) into the open FreeCAD, stage by stage, save each stage.
Usage: python apply_upper.py <stage 1|2|3> <NN-name>   (stage 3 = + camera dummy, clash report)"""
import sys, xmlrpc.client, base64
stage, tag = int(sys.argv[1]), sys.argv[2]
ST = "D:/Arduino/wall-e/3d/output/stages/"
code = r'''
import FreeCAD as App, FreeCADGui as Gui, Part, MeshPart
from FreeCAD import Vector as V
ns = {"__name__": "upperlib"}
exec(open(r"D:/Arduino/wall-e/3d/scripts/parts/upper-body.py", encoding="utf-8").read(), ns)
d = App.getDocument("WallE_LowerBody"); App.setActiveDocument(d.Name)
s = ns["shell"](STAGE)
obs = ns["obstacles"](); rep = {}
for n, o in obs.items():
    v0 = s.common(o).Volume
    if v0 > 0.01:
        rep[n] = round(v0, 1)
        for dv in (V(0,0,0), V(0.3,0,0), V(-0.3,0,0), V(0,0.3,0), V(0,-0.3,0)):
            oo = o.copy(); oo.translate(dv); s = s.cut(oo)
s = s.removeSplitter(); s = max(s.Solids, key=lambda q: q.Volume)
o = d.getObject("UpperShell"); o.Shape = s; o.Visibility = True
print("shell valid", s.isValid(), "vol %.0f" % s.Volume, "obstacle cuts", rep)
# camera platform + board dummy
cm = ns["CAM_XF"], ns["CAM_Y"], ns["CAM_Z0"] + ns["CAM_PL"] / 2
def place(x):
    x = x.copy(); x.rotate(V(0,0,0), V(0,1,0), -90); x.translate(V(*cm)); return x
cl = {"__name__": "camlib"}; exec(open(r"D:/Arduino/wall-e/3d/scripts/parts/camera-mount.py", encoding="utf-8").read(), cl)
mount = place(Part.read(r"D:/Arduino/wall-e/3d/output/camera-mount/camera-mount.step"))
pcb, comps = cl["board_dummy"](); pcb, comps = place(pcb), place(comps)
for nm, shp, col in (("CameraMount", mount, (0.2, 0.5, 0.9)), ("ESP32CAM_PCB", pcb, (0.1, 0.5, 0.15)), ("ESP32CAM_Parts", comps, (0.15, 0.15, 0.15))):
    ob = d.getObject(nm) or d.addObject("Part::Feature", nm)
    ob.Shape = shp; ob.ViewObject.ShapeColor = col; ob.Visibility = STAGE >= 2
if STAGE >= 3:
    lid = d.getObject("UpperLid").Shape
    others = [x for x in d.Objects if hasattr(x, "Shape") and x.Visibility and x.Name not in ("CameraMount", "ESP32CAM_PCB", "ESP32CAM_Parts", "UpperShell") and not x.Shape.isNull() and x.TypeId != "App::DocumentObjectGroup"]
    for nm, shp in (("mount", mount), ("pcb", pcb), ("parts", comps)):
        hits = ["%s %.2f" % (x.Name, shp.common(x.Shape).Volume) for x in others + [o] if shp.BoundBox.intersect(x.Shape.BoundBox) and shp.common(x.Shape).Volume > 0.01]
        print("CLASH", nm, hits)
    print("CLASH dupont", round(s.common(obs["dupont"]).Volume, 2), "| lens z %.2f y %.1f" % (ns["LENS_Z"], ns["CAM_Y"]))
d.recompute()
o.ViewObject.Transparency = 0
d.saveCopy(ST + "TAG.FCStd")
MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.2).write(ST + "TAG-upper-shell.stl")
v = Gui.ActiveDocument.ActiveView
v.viewIsometric(); v.fitAll()
'''.replace("STAGE", str(stage)).replace("TAG", tag)
srv = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
r = srv.execute_code(code)
print(r.get("message", r) if isinstance(r, dict) else r)
for view in sys.argv[3:] or ["Isometric"]:
    img = srv.get_active_screenshot(view)
    if img:
        p = ST + tag + "-" + view.lower() + ".png"; open(p, "wb").write(base64.b64decode(img)); print("png", p)
