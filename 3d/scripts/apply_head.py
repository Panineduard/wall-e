# Push a head-v2 stage into the OPEN FreeCAD (addon RPC :9875), save it as output/stages/<NN>-<stage>.FCStd (+png +stl).
#   python apply_head.py <stage_fn> <NN> [view...]      stage_fn = function in parts/head-v2.py returning {name: shape}
import base64, os, sys, time, xmlrpc.client
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
STAGE, NN = sys.argv[1], sys.argv[2]
VIEWS = sys.argv[3:] or ["iso", "front"]
CODE = r'''
import os, Part, Mesh, FreeCAD as App, FreeCADGui as Gui
SCRIPT = HERE + "/parts/" + HEADSCRIPT
ns = {"__name__": "live_build"}
exec(compile(open(SCRIPT, encoding="utf-8").read(), SCRIPT, "exec"), ns)
doc = App.listDocuments().get("WallE_Head") or App.openDocument(ns["OUT"] + "WallE_Head.FCStd")
for nm in ("HEAD_original", "ctx_neck_rotor"):
    o = doc.getObject(nm)
    if o: o.Visibility = False
ctx = {"ctx_neck_servo_base": "neck-servo-base", "ctx_mg995": "mg995-dummy", "ctx_upper_lid": "upper-lid"}
OUTW = ns["OUT"].rsplit("/head-v2/", 1)[0] + "/"
for on, f in ctx.items():
    if not doc.getObject(on):
        p = OUTW + f + "/" + f + ".step"
        if os.path.exists(p):
            c = doc.addObject("Part::Feature", on); c.Shape = Part.read(p)
            c.ViewObject.ShapeColor = (0.95, 0.55, 0.15) if "lid" in on else (0.75, 0.75, 0.75)
            c.ViewObject.Transparency = 60 if "lid" in on else 30
parts = ns[STAGE]()
dm = ns["dummies"]()
cols = {"head-body": (0.86, 0.86, 0.82), "head-hub": (0.95, 0.55, 0.15), "back-cover": (0.7, 0.7, 0.66),
        "hc-sr04": (0.1, 0.35, 0.8), "hc-dupont": (0.1, 0.1, 0.1), "esp32-cam": (0.1, 0.1, 0.1),
        "cam-dupont": (0.3, 0.3, 0.3), "ov2640": (0.85, 0.7, 0.1), "cam-board": (0.1, 0.1, 0.1), "cam-pins": (0.35, 0.35, 0.35), "camera": (0.85, 0.7, 0.1), "camera-cap": (0.95, 0.95, 0.9), "lasers": (0.85, 0.1, 0.1)}
allp = dict(ns["place"](parts)); allp.update(ns["place"](dm))
keep = set(n.replace("-", "_") for n in allp)
for ob in doc.Objects:
    if ob.Name.startswith("ctx_") or ob.Name == "HEAD_original": continue
    if ob.Name not in keep: ob.Visibility = False
for n, sh in allp.items():
    on = n.replace("-", "_")
    ob = doc.getObject(on) or doc.addObject("Part::Feature", on)
    ob.Shape = sh; ob.Visibility = True
    ob.ViewObject.ShapeColor = cols.get(n, (0.7, 0.7, 0.7))
    ob.ViewObject.Transparency = 45 if n == "head-body" and STAGE in ("outline",) else (0 if n in parts else 0)
doc.recompute(); doc.save()
sd = OUTW + "stages/"; os.makedirs(sd, exist_ok=True)
doc.saveCopy(sd + NN + "-" + STAGE + ".FCStd")
for n, sh in parts.items():
    Mesh.Mesh(sh.tessellate(0.05)).write(sd + NN + "-" + STAGE + "-" + n + ".stl")
Gui.setActiveDocument(doc.Name)
v = Gui.ActiveDocument.ActiveView
print("stage", STAGE, {n: (s.isValid(), round(s.Volume)) for n, s in parts.items()})
'''
s = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
r = s.execute_code("HERE = %r\nSTAGE = %r\nNN = %r\nHEADSCRIPT = %r\n" % (HERE, STAGE, NN, os.environ.get("HEAD", "head-v3.py")) + CODE)
print(r)
stg = os.path.abspath(os.path.join(HERE, "..", "output", "stages")).replace("\\", "/")
EYES = {"iso": (1.0, -0.9, 0.7), "front": (1.0, 0, 0), "side": (0, -1.0, 0), "top": (0.001, 0, 1.0),
        "rear": (-1.0, 0.6, 0.5), "under": (0.8, -0.6, -0.6)}
SHOT = r"""
import FreeCAD as App, FreeCADGui as Gui
def _n(v): v = App.Vector(v); v.normalize(); return v
Z = _n(EYE); X = _n(App.Vector(0, 0, 1).cross(Z)); Y = Z.cross(X)
m = App.Matrix(X.x, Y.x, Z.x, 0, X.y, Y.y, Z.y, 0, X.z, Y.z, Z.z, 0)
v = Gui.ActiveDocument.ActiveView
v.setCameraType("Orthographic"); v.setCameraOrientation(App.Rotation(m))
"""
FIT = r"""
import FreeCAD as App, FreeCADGui as Gui
d = App.ActiveDocument; Gui.Selection.clearSelection()
for o in d.Objects:
    if o.Visibility and not o.Name.startswith("ctx_"): Gui.Selection.addSelection(o)
Gui.SendMsgToActiveView("ViewSelection"); Gui.Selection.clearSelection()
"""
for vw in VIEWS:
    p = "%s/%s-%s-%s.png" % (stg, NN, STAGE, vw)
    s.execute_code("EYE = %r\n" % (EYES[vw],) + SHOT); time.sleep(1.5)
    s.execute_code(FIT); time.sleep(1.0)
    s.execute_code("import FreeCADGui as Gui\nGui.ActiveDocument.ActiveView.saveImage(%r, 1100, 800, 'White')\n" % p)
    print("png", p)
