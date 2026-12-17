# python shot2.py <png> <ex ey ez> [hide,objs] [transparent,objs]
import sys, time, xmlrpc.client
s = xmlrpc.client.ServerProxy("http://127.0.0.1:9875", allow_none=True)
png, eye = sys.argv[1], tuple(float(v) for v in sys.argv[2:5])
hide = sys.argv[5].split(",") if len(sys.argv) > 5 and sys.argv[5] else []
tr = sys.argv[6].split(",") if len(sys.argv) > 6 else []
s.execute_code("import FreeCAD as App\nd=App.ActiveDocument\nfor n in %r: d.getObject(n).Visibility=False\nfor n in %r: d.getObject(n).ViewObject.Transparency=60\n" % (hide, tr))
s.execute_code("""
import FreeCAD as App, FreeCADGui as Gui
def _n(v): v = App.Vector(v); v.normalize(); return v
Z = _n(%r); X = _n(App.Vector(0, 0, 1).cross(Z)); Y = Z.cross(X)
m = App.Matrix(X.x, Y.x, Z.x, 0, X.y, Y.y, Z.y, 0, X.z, Y.z, Z.z, 0)
Gui.ActiveDocument.ActiveView.setCameraOrientation(App.Rotation(m))
""" % (eye,)); time.sleep(1.5)
s.execute_code("""
import FreeCAD as App, FreeCADGui as Gui
d = App.ActiveDocument; Gui.Selection.clearSelection()
for o in d.Objects:
    if o.Visibility and not o.Name.startswith("ctx_"): Gui.Selection.addSelection(o)
Gui.SendMsgToActiveView("ViewSelection"); Gui.Selection.clearSelection()
"""); time.sleep(1.0)
s.execute_code("import FreeCADGui as Gui\nGui.ActiveDocument.ActiveView.saveImage(%r, 1100, 800, 'White')\n" % png)
s.execute_code("import FreeCAD as App\nd=App.ActiveDocument\nfor n in %r: d.getObject(n).Visibility=True\nfor n in %r: d.getObject(n).ViewObject.Transparency=0\n" % (hide, tr))
print(png)
