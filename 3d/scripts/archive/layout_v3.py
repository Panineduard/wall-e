# Layout v2: original-style chassis — two side plates hanging below a RAISED floor,
# TT motors under the floor on the plates, belt tracks outside. x front->rear, y left->right, z up, z=0 ground.
import FreeCAD as App, FreeCADGui as Gui, Part, math
from FreeCAD import Vector as V, Rotation as R, Placement as P
ROOT = r"D:/3d-models/freecad-intro/wall-e/output/"
doc = App.getDocument("WallE_LowerBody")
for g in ("LayoutStudy", "Drive"):
    G = doc.getObject(g)
    if G:
        for o in G.Group: o.ViewObject.Visibility = False
for g in ("LayoutV2",):
    G = doc.getObject(g)
    if G:
        for o in list(G.Group): doc.removeObject(o.Name)
        doc.removeObject(g)
grp = doc.getObject("LayoutV3") or doc.addObject("App::DocumentObjectGroup", "LayoutV3")
for o in list(grp.Group): doc.removeObject(o.Name)
# ---- parameters ----
PL = 3.0                       # side plate thickness
W_IN = 92.0                    # between plates (original body inner width)
TT = dict(L=70.0, T=18.8, H=22.5, sx=11.0)
PD1, PD2, C, BACK = 15*5/math.pi, 24*5/math.pi, 86.0, 2.0
XD = 16.0                      # drive axle x
ZD = PD1/2 + BACK              # belt bottom on ground
ZI = PD2/2 + BACK
XI = XD + math.sqrt(C**2 - (ZI-ZD)**2)
TRAY_Z = 6.0                   # battery tray underside = ground clearance
TRAY_T = 2.5
FL_T = 3.0
BAT = (73.0, 45.0, 45.0); SPK = (31.0, 15.0, 28.0); LED = (7.0, 60.0, 20.0)
SW = (20.0, 12.0, 20.0); CAP = (35.0, 19.0, 19.0)
X0 = XD - TT["sx"] - 3.0 - 2.5  # front wall just ahead of the motors
H_TOP = TRAY_Z + TRAY_T + BAT[2] + 1 + FL_T   # top deck (upper part screws on)
FL_Z = H_TOP - FL_T
X1 = X0 + 2.5 + LED[0] + 2 + BAT[0] + 2 + 2.5
yL, yR = 0.0, PL + W_IN        # plate inner faces at PL and PL+W_IN
def add(name, shape, color, tr=0):
    o = doc.addObject("Part::Feature", name); o.Shape = shape; grp.addObject(o)
    o.ViewObject.ShapeColor = color; o.ViewObject.Transparency = tr; return o
# side plates: rounded front around drive, slot boss around idler
def plate(y0):
    prof = Part.makeBox(XI - XD, PL, H_TOP - 4, V(XD, y0, 4))
    prof = prof.fuse(Part.makeCylinder(PD2/2 + 4, PL, V(XI, y0, ZI), V(0, 1, 0))).fuse(Part.makeBox(PD2/2 + 4, PL, H_TOP - ZI, V(XI, y0, ZI)))
    prof = prof.fuse(Part.makeCylinder(PD1/2 + 6, PL, V(XD, y0, ZD), V(0, 1, 0)))
    prof = prof.fuse(Part.makeBox(XD, PL, H_TOP - ZD, V(XD - PD1/2 - 6 + 0.01, y0, ZD))) .common(Part.makeBox(500, PL, 500, V(XD - PD1/2 - 6, y0, 0)))
    slot = Part.makeBox(10, PL + 2, 4.4, V(XI - 5, y0 - 1, ZI - 2.2))
    for dx in (-5, 5): slot = slot.fuse(Part.makeCylinder(2.2, PL + 2, V(XI + dx, y0 - 1, ZI), V(0, 1, 0)))
    shaft = Part.makeCylinder(4.0, PL + 2, V(XD, y0 - 1, ZD), V(0, 1, 0))
    return prof.cut(slot).cut(shaft).removeSplitter()
add("V2_PlateL", plate(0.0), (0.95, 0.75, 0.2))
add("V2_PlateR", plate(PL + W_IN), (0.95, 0.75, 0.2))
add("V2_Floor", Part.makeBox(X1 - X0, W_IN, FL_T, V(X0, PL, FL_Z)), (0.95, 0.75, 0.2), 50)
add("V2_Tray", Part.makeBox(X1 - X0, W_IN - 2*TT["T"] - 2, TRAY_T, V(X0, PL + TT["T"] + 1, TRAY_Z)), (0.95, 0.75, 0.2))
walls = Part.makeBox(2.5, W_IN, H_TOP - TRAY_Z, V(X0, PL, TRAY_Z)).fuse(Part.makeBox(2.5, W_IN, H_TOP - TRAY_Z, V(X1 - 2.5, PL, TRAY_Z)))
add("V2_FrontRear", walls, (0.95, 0.75, 0.2), 60)
# motors under the floor, shafts out through plates
gx = XD - TT["sx"]
add("V2_TT_L", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL, ZD - TT["H"]/2)), (1.0, 0.85, 0.0))
add("V2_TT_R", Part.makeBox(TT["L"], TT["T"], TT["H"], V(gx, PL + W_IN - TT["T"], ZD - TT["H"]/2)), (1.0, 0.85, 0.0))
zf = TRAY_Z + TRAY_T; yc = PL + W_IN/2; zm = ZD + TT["H"]/2 + 1   # above motors
xb = X0 + 2.5 + LED[0] + 2
add("V2_Battery", Part.makeBox(*BAT, V(xb, yc - BAT[1]/2, zf)), (0.2, 0.4, 0.9))
add("V2_LED", Part.makeBox(*LED, V(X0 + 2.5, yc - LED[1]/2, FL_Z - LED[2] - 2)), (0.1, 0.6, 0.2))
add("V2_Speaker", Part.makeBox(*SPK, V(xb + 20, PL, zm)), (0.1, 0.1, 0.1))           # above left motor, fires sideways
xr = xb + BAT[0] + 2
add("V2_Switch", Part.makeBox(*SW, V(X1 - 2.5 - SW[0], PL + W_IN - SW[1] - 3, zm)), (0.5, 0.5, 0.5))   # rear wall, above right motor
add("V2_Cap", Part.makeBox(*CAP, V(xb + 8, PL + W_IN - CAP[1] - 1, zm)), (0.3, 0.3, 0.3))   # above right motor
# drive both sides
for side, y_out, rot in (("L", 0.0, R(V(1,0,0), 90)), ("R", 2*PL + W_IN, R(V(1,0,0), -90))):
    sgn = -1 if side == "L" else 1
    for nm, step, cx, cz in (("Pulley", "drive-pulley/drive-pulley.step", XD, ZD), ("Idler", "idler-wheel/idler-wheel.step", XI, ZI)):
        s = Part.read(ROOT + step); s.Placement = P(V(cx, y_out + sgn*1.0, cz), rot)
        add(f"V2_{nm}_{side}", s, (0.85, 0.85, 0.88))
    def hull(r1, r2):
        c1, c2 = V(XD, 0, ZD), V(XI, 0, ZI); d = c2 - c1; a = math.atan2(d.z, d.x); b = math.acos((r1 - r2)/d.Length)
        f = Part.Face(Part.makePolygon([c1 + V(r1*math.cos(a+b),0,r1*math.sin(a+b)), c2 + V(r2*math.cos(a+b),0,r2*math.sin(a+b)),
                                        c2 + V(r2*math.cos(a-b),0,r2*math.sin(a-b)), c1 + V(r1*math.cos(a-b),0,r1*math.sin(a-b)), c1 + V(r1*math.cos(a+b),0,r1*math.sin(a+b))]))
        for c, r in ((c1, r1), (c2, r2)): f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(r, c, V(0,1,0)))))
        return f.removeSplitter()
    belt = hull(PD1/2 + BACK, PD2/2 + BACK).cut(hull(PD1/2 - 2.06, PD2/2 - 2.06)).extrude(V(0, 7, 0))
    belt.translate(V(0, (y_out - 1.0 - 1.7 - 7) if side == "L" else (y_out + 1.0 + 1.7), 0))
    add(f"V2_Belt_{side}", belt, (0.15, 0.15, 0.15))
doc.recompute()
inner = [o for o in grp.Group if o.Name.split("_")[1] in ("Battery","LED","Speaker","Switch","Cap","TT")]
clash = []
for i, a in enumerate(inner):
    for b in inner[i+1:]:
        if a.Shape.common(b.Shape).Volume > 1e-3: clash.append(f"{a.Name}x{b.Name}")
bb = Part.makeCompound([o.Shape for o in grp.Group]).BoundBox
print(f"drive x={XD:.1f} z={ZD:.1f} | idler x={XI:.1f} z={ZI:.1f} | floor underside z={FL_Z:.1f} | motor bottom z={ZD-TT['H']/2:.1f}")
print(f"tray z={TRAY_Z} deck z={FL_Z:.1f}..{H_TOP:.1f}  box x {X0:.1f}..{X1:.1f} (len {X1-X0:.1f})")
print(f"overall L={bb.XLength:.1f} W={bb.YLength:.1f} H={bb.ZLength:.1f} | body box x {X0}..{X1:.1f} top z={H_TOP:.1f}")
print("CLASH", clash or "none")
doc.save()
v = Gui.ActiveDocument.ActiveView
S = r"C:/Users/EDUARD~1/AppData/Local/Temp/claude/fd907b7553ab350d/25c23974-e467-485c-a34a-94274f7449f1/scratchpad/"
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v3_iso.png", 1400, 900, "White")
v.viewFront(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v3_side.png", 1400, 700, "White")
v.viewRear(); v.viewTop(); v.viewIsometric()
v.setCameraOrientation(App.Rotation(V(0,0,1), 180).multiply(App.Rotation(V(1,1,1), 0)))
v.viewRear(); Gui.SendMsgToActiveView("ViewFit"); v.saveImage(S + "v3_front.png", 1200, 900, "White")
v.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
