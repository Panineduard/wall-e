# Layout study: placeholder blocks for every lower-body component (x = front->rear, y = left->right, z = up).
import FreeCAD as App, FreeCADGui as Gui, Part
from FreeCAD import Vector as V
doc = App.getDocument("WallE_LowerBody")
T = 2.5
TT = dict(L=70.0, T=18.8, H=22.5, shaft_x=11.0)          # TT: shaft axis along T (=y)
BAT = (70.0, 37.0, 37.0)    # 2S2P 18650 ASSUMED  (x, y, z)
DRV = (43.0, 43.0, 27.0)    # L298N
SPK = (31.0, 15.0, 28.0)    # side-firing: face on side wall
LED = (7.0, 60.0, 20.0)     # board behind front wall, LEDs through
SW  = (20.0, 12.0, 20.0)    # rocker on rear wall (body depth ASSUMED 20)
CAP = (35.0, 19.0, 19.0)    # lying
W_in = 2*TT["T"] + BAT[1] + 2*3          # motors + battery + 3 mm gaps
x_bat0 = T + LED[0] + 1                  # battery behind LED board (it is taller than motors)
L_in = x_bat0 + BAT[0] + 2 + DRV[0] + 1 - T
H_in = 47.5
L, W, H = L_in + 2*T, W_in + 2*T, H_in + T
grp = doc.getObject("LayoutStudy") or doc.addObject("App::DocumentObjectGroup", "LayoutStudy")
for o in list(grp.Group): doc.removeObject(o.Name)
def blk(name, size, pos, color, transp=0):
    o = doc.addObject("Part::Feature", name); o.Shape = Part.makeBox(*size, V(*pos)); grp.addObject(o)
    o.ViewObject.ShapeColor = color; o.ViewObject.Transparency = transp; return o
shell = Part.makeBox(L, W, H).cut(Part.makeBox(L-2*T, W-2*T, H, V(T, T, T)))
o = doc.addObject("Part::Feature", "LS_Box"); o.Shape = shell; grp.addObject(o)
o.ViewObject.ShapeColor = (0.95, 0.75, 0.2); o.ViewObject.Transparency = 75
yc = W/2
blk("LS_TT_L", (TT["L"], TT["T"], TT["H"]), (T, T, T), (1.0, 0.85, 0.0))
blk("LS_TT_R", (TT["L"], TT["T"], TT["H"]), (T, W-T-TT["T"], T), (1.0, 0.85, 0.0))
blk("LS_Battery", BAT, (x_bat0, yc-BAT[1]/2, T), (0.2, 0.4, 0.9))
xd = x_bat0 + BAT[0] + 2
blk("LS_L298N", DRV, (xd, yc-DRV[1]/2, T), (0.8, 0.1, 0.1))
blk("LS_Cap", CAP, (xd+4, yc-DRV[1]/2+2, T+DRV[2]+0.5), (0.3, 0.3, 0.3))
blk("LS_Speaker", SPK, (xd+4, T, T+TT["H"]+1), (0.1, 0.1, 0.1))   # rear-left, above motor end
blk("LS_LED", LED, (T, yc-LED[1]/2, H-T-LED[2]-1), (0.1, 0.6, 0.2))
blk("LS_Switch", SW, (L-T-SW[0], W-T-SW[1]-3, H-T-SW[2]-2), (0.5, 0.5, 0.5))
doc.recompute()
# fit / clash check
objs = [x for x in grp.Group if x.Name != "LS_Box"]
clash = []
for i, a in enumerate(objs):
    for b in objs[i+1:]:
        v = a.Shape.common(b.Shape).Volume
        if v > 1e-3: clash.append(f"{a.Name}x{b.Name}:{v:.0f}")
    if a.Shape.common(shell).Volume > 1e-3: clash.append(f"{a.Name}xWALL")
print(f"BOX outer L={L:.1f} W={W:.1f} H={H:.1f}  shaft x={T+TT['shaft_x']:.1f} z={T+TT['H']/2:.1f}")
print("CLASH", clash or "none")
for o in doc.Objects:
    if o.Name.startswith("Ref_"): o.ViewObject.Visibility = False
doc.save()
Gui.ActiveDocument.ActiveView.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
