# headless: build the upper shell at STAGE, cut obstacles, place the camera platform, write BREPs + clash report
import os, Part
from FreeCAD import Vector as V
STAGE = int(os.environ.get("STAGE", "9")); OUTB = os.environ.get("OUTB", "C:/Temp/upper_")
ns = {"__name__": "upperlib"}
exec(open(r"D:/Arduino/wall-e/3d/scripts/parts/upper-body.py", encoding="utf-8").read(), ns)
s = ns["shell"](STAGE); obs = ns["obstacles"](); rep = {}
for n, o in obs.items():
    v0 = s.common(o).Volume
    if v0 > 0.01:
        rep[n] = round(v0, 1)
        for dv in (V(0,0,0), V(0.3,0,0), V(-0.3,0,0), V(0,0.3,0), V(0,-0.3,0)):
            oo = o.copy(); oo.translate(dv); s = s.cut(oo)
s = s.removeSplitter(); s = max(s.Solids, key=lambda q: q.Volume)
print("SHELL valid", s.isValid(), "vol %.0f" % s.Volume, "obstacle cuts", rep)
cm = (ns["CAM_XF"], ns["CAM_Y"], ns["CAM_Z0"] + ns["CAM_PL"] / 2)
def place(x):
    x = x.copy(); x.rotate(V(0,0,0), V(0,1,0), -90); x.translate(V(*cm)); return x
cl = {"__name__": "camlib"}; exec(open(r"D:/Arduino/wall-e/3d/scripts/parts/camera-mount.py", encoding="utf-8").read(), cl)
mount = place(Part.read(r"D:/Arduino/wall-e/3d/output/camera-mount/camera-mount.step"))
pcb, comps = cl["board_dummy"](); pcb, comps = place(pcb), place(comps)
s.exportBrep(OUTB + "shell.brep"); mount.exportBrep(OUTB + "mount.brep"); pcb.exportBrep(OUTB + "pcb.brep"); comps.exportBrep(OUTB + "parts.brep")
lid = ns["lid"]().removeSplitter(); lid.exportBrep(OUTB + "lid.brep")
others = dict(obs)
others["oled_cover"] = Part.read(ns["ROOT"] + "oled-cover/oled-cover.step")
others["oled_heads"] = Part.makeCompound([Part.makeCylinder(2.8, 2.2, V(89.57, yy, 42.5), V(1, 0, 0)) for yy in (22.0, 60.0)])
others["shell"] = s; others["lid"] = lid
for nm, shp in (("mount", mount), ("pcb", pcb), ("parts", comps)):
    print("CLASH", nm, {k: round(shp.common(o).Volume, 2) for k, o in others.items() if shp.common(o).Volume > 0.01})
print("lens z %.2f y %.1f, platform bottom z %.2f, shell-lid %.2f" % (ns["LENS_Z"], ns["CAM_Y"], ns["CAM_Z0"], s.common(lid).Volume))
