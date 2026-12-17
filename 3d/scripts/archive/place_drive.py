# Place drive pulley + idler + belt loop on the LEFT side of the layout box (live doc).
import FreeCAD as App, FreeCADGui as Gui, Part, math
from FreeCAD import Vector as V, Rotation as R, Placement as P
ROOT = r"D:/3d-models/freecad-intro/wall-e/output/"
doc = App.getDocument("WallE_LowerBody")
grp = doc.getObject("Drive")
for o in list(grp.Group): doc.removeObject(o.Name)
T, GAP = 2.5, 1.0
SHAFT = V(T + 11.0, 0, T + 22.5/2)            # TT shaft centre (x, -, z) from layout
PD1, PD2, C = 15*5/math.pi, 24*5/math.pi, 86.0
z2 = SHAFT.z + (PD2 - PD1)/2                   # idler raised so lower belt run is flat
IDL = V(SHAFT.x + math.sqrt(C**2 - (z2-SHAFT.z)**2), 0, z2)
rot = R(V(1,0,0), 90)                          # part z-axis -> -y (motor-side face toward body)
def load(name, step, ctr, color):
    s = Part.read(ROOT + step); s.Placement = P(V(ctr.x, -GAP, ctr.z), rot)
    o = doc.addObject("Part::Feature", name); o.Shape = s; grp.addObject(o)
    o.ViewObject.ShapeColor = color; return o
load("DrivePulley_L", "drive-pulley/drive-pulley.step", SHAFT, (0.9, 0.9, 0.9))
load("IdlerWheel_L", "idler-wheel/idler-wheel.step", IDL, (0.7, 0.7, 0.75))
# belt: hull of two circles at pitch line (+backing outside), width 7, centred on toothed zone
def hull(c1, r1, c2, r2):
    d = c2 - c1; L = d.Length; a = math.atan2(d.z, d.x); b = math.acos((r1 - r2)/L)
    pts = []
    for s in (1, -1):
        pts.append((c1 + V(r1*math.cos(a+s*b), 0, r1*math.sin(a+s*b)), c2 + V(r2*math.cos(a+s*b), 0, r2*math.sin(a+s*b))))
    poly = Part.makePolygon([pts[0][0], pts[0][1], pts[1][1], pts[1][0], pts[0][0]])
    f = Part.Face(poly)
    for c, r in ((c1, r1), (c2, r2)):
        f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(r, c, V(0,1,0)))))
    return f.removeSplitter()
yb = -GAP - 1.2 - 0.5                           # belt starts 0.5 inside the toothed zone
outer = hull(SHAFT, PD1/2 + 2.0, IDL, PD2/2 + 2.0); inner = hull(SHAFT, PD1/2 - 2.06, IDL, PD2/2 - 2.06)
belt = outer.cut(inner).extrude(V(0, -7, 0)); belt.translate(V(0, yb + 0.0, 0))
o = doc.addObject("Part::Feature", "Belt_L"); o.Shape = belt; grp.addObject(o); o.ViewObject.ShapeColor = (0.15,0.15,0.15)
L = 2*C + math.pi*(PD1+PD2)/2 + (PD2-PD1)**2/(4*C)
box = doc.getObject("LS_Box").Shape.BoundBox
print(f"idler centre x={IDL.x:.1f} z={IDL.z:.1f}  belt pitch length={L:.1f} (target 270)  belt bottom z={SHAFT.z-PD1/2-2:.1f}  box len={box.XLength:.0f}")
print(f"track overall x {SHAFT.x-PD1/2-2:.1f} .. {IDL.x+PD2/2+2:.1f}")
doc.recompute(); doc.save()
v = Gui.ActiveDocument.ActiveView; v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
