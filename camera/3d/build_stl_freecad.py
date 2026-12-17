# Builds camera_mount.stl with FreeCAD (OpenSCAD is not installed).
# Mirrors camera_mount.scad 1:1 - if you change a value, change it in both.
# Run:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" build_stl_freecad.py
import os, Part, Mesh
from FreeCAD import Vector as V

pcb_w, pcb_l, pcb_t = 27.2, 40.5, 1.6
lens_from_top, lens_x, lens_protrude = 9.0, 0.0, 6.0
clr_x, clr_y, lens_hole_d = 0.25, 0.20, 8.6
plate_t, flange, plate_r, wall_t = 1.6, 4.0, 3.0, 1.6
standoff = lens_protrude - plate_t
pad_len, pad_w = 3.0, 1.2
arm_w, arm_t, arm_slot, arm_root_z = 8.0, 1.2, 0.6, 0.8
hook_over, hook_h, hook_play = 0.7, 1.4, 0.1
led_window, led_from_bottom, led_from_side, led_win = True, 10.0, 1.6, 4.0

in_x, in_y = pcb_w + 2*clr_x, pcb_l + 2*clr_y
out_x, out_y = in_x + 2*wall_t, in_y + 2*wall_t
pl_x, pl_y = out_x + 2*flange, out_y + 2*flange
z_face = plate_t + standoff
z_back = z_face + pcb_t
z_wall = z_back - 0.3
z_hook = z_back + hook_play
z_arm = z_hook + hook_h
lens_y = pcb_l/2 - lens_from_top

def box(x0, y0, z0, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x0, y0, z0))

def rrect(x, y, h, r, z0=0):
    b = box(-x/2, -y/2, z0, x, y, h)
    edges = [e for e in b.Edges
             if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, edges) if r > 0 else b

def mirror_y(s):
    return s.mirror(V(0, 0, 0), V(0, 1, 0))

plate = rrect(pl_x, pl_y, plate_t, plate_r)
walls = rrect(out_x, out_y, z_wall, 1.0).cut(rrect(in_x, in_y, 50, 0.3, -1))
endw = box(-out_x/2, in_y/2, 0, out_x, wall_t, z_arm)
pad = box(in_x/2 - pad_w, in_y/2 - pad_len, 0, pad_w, pad_len, z_face)
body = plate.fuse([walls, endw, mirror_y(endw)])
for sx in (1, -1):
    for sy in (1, -1):
        p = pad.mirror(V(0,0,0), V(1,0,0)) if sx < 0 else pad
        p = mirror_y(p) if sy < 0 else p
        body = body.fuse(p)

trench = box(-(arm_w/2 + arm_slot), in_y/2 - arm_slot, arm_root_z,
             arm_w + 2*arm_slot, wall_t + arm_slot + 0.01, 50)
lens = Part.makeCylinder(lens_hole_d/2, plate_t + 2, V(lens_x, lens_y, -1))
cuts = [trench, mirror_y(trench), lens]
if led_window:
    cuts.append(box(-(pcb_w/2 - led_from_side) - led_win/2,
                    -pcb_l/2 + led_from_bottom - led_win/2, -1, led_win, led_win, plate_t + 2))
body = body.cut(Part.makeCompound(cuts))

arm = box(-arm_w/2, in_y/2, arm_root_z, arm_w, arm_t, z_arm - arm_root_z)
tri = Part.Face(Part.makePolygon([V(-arm_w/2, in_y/2, z_hook), V(-arm_w/2, in_y/2 - hook_over, z_hook),
                                  V(-arm_w/2, in_y/2, z_arm), V(-arm_w/2, in_y/2, z_hook)]))
hook = tri.extrude(V(arm_w, 0, 0))
a = arm.fuse(hook)
body = body.fuse([a, mirror_y(a)]).removeSplitter()

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "camera_mount.stl")
m = Mesh.Mesh(); m.addFacets(body.tessellate(0.02))
m.write(out)
print("solid valid:", body.isValid(), "solids:", len(body.Solids), "volume mm3: %.1f" % body.Volume)
bb = body.BoundBox
print("bbox: %.2f x %.2f x %.2f" % (bb.XLength, bb.YLength, bb.ZLength))
print("wrote", out)
