# Axle bushing (both wheels) + idler spacer washer. Headless: freecadcmd bushing-spacer.py
# Stack-up: docs/stackup.md. d = outward from the side plate's outer face.
import os, Part, Mesh, MeshPart, FreeCAD as App

OUT = r"D:/Arduino/wall-e/3d/output/"

BUSH_OD, BUSH_ID, BUSH_L = 7.0, 4.4, 23.4       # length from stack-up (belt 12 mm)
SPACER_OD, SPACER_ID, SPACER_T = 12.0, 7.3, 5.9  # idler: plate face -> idler boss face  # idler: plate face -> idler boss face


def tube(od, idd, h):
    return Part.makeCylinder(od / 2, h).cut(Part.makeCylinder(idd / 2, h + 2, App.Vector(0, 0, -1)))


def export(name, shape):
    assert shape.isValid() and len(shape.Solids) == 1, name
    folder = os.path.join(OUT, name)
    os.makedirs(folder, exist_ok=True)
    doc = App.newDocument(name.replace("-", "_"))
    obj = doc.addObject("Part::Feature", name.replace("-", "_"))
    obj.Shape = shape
    doc.recompute()
    doc.saveAs(os.path.join(folder, name + ".FCStd"))
    Part.export([obj], os.path.join(folder, name + ".step"))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1)
    mesh.write(os.path.join(folder, name + ".stl"))
    try:
        Mesh.export([obj], os.path.join(folder, name + ".3mf"))
    except Exception as e:
        print("3mf skipped:", e)
    bb = shape.BoundBox
    print("RESULT %s bbox %.2f x %.2f x %.2f vol %.1f" % (name, bb.XLength, bb.YLength, bb.ZLength, shape.Volume))
    App.closeDocument(doc.Name)


export("axle-bushing", tube(BUSH_OD, BUSH_ID, BUSH_L))                       # idler wheels
export("axle-bushing-drive", tube(BUSH_OD, BUSH_ID, BUSH_L - 3.0))       # drive wheels: seats on the 3 mm washer (d 3..23.4)
export("idler-spacer", tube(SPACER_OD, SPACER_ID, SPACER_T))
export("drive-spacer", tube(SPACER_OD, SPACER_ID, 3.2))   # drive wheel: plate face -> big gear (d 3.37), axle below the motor, 0.17 play
