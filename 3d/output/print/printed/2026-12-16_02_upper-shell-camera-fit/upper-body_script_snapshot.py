# WALL-E upper body: a shell (4 walls) screwed to the printed deck plus a lid that carries the ORIGINAL neck/head.
# FRONT = +x (the small idler wheels and the ESP32 USB-C end, user 2026-11-14). The shell is as LOW as possible:
# battery top = deck + 47, and the neck screw heads under the lid need 2.2 -> H 50.
# - Shell: 4 foot tabs. 3 on the existing deck bosses (BOSSES in lower-body.py); the 4th deck boss (77.47, 91) can't be
#   used (a screw head there hits the printed ESP32 holder's snap arm), so the 4th ear (2026-12-16, user) sits at
#   (82.5, 92) on solid deck (7.5 mm deep): drill a 2.5 pilot ~7 deep through the ear hole. Self-tap 3.0x10 from above.
#   Already-made parts are NEVER changed.
# - 2026-12-16 CAMERA BAY (user): the printed ESP32-CAM platform (camera-mount.py, 52.8 x 39.5 x 2.2 plate, board
#   vertical, lens end up) drops into a pocket in a raised front panel, glue face against a 1.6 skin with the lens hole.
#   Lens centre y 42, not 49: at y > ~42 the platform body hits the printed ESP32-S3 holder / board / Dupont wires.
#   The platform hangs 3.1 below the shell, in front of the OLED cover and its 2 pan heads (cover unchanged), so
#   the shell keeps H 50; the panel stands 5 mm proud of the front. Lid holds it down; tape to the skin. The front lid post moved y 30 -> 16 (out of the bay).
# - Lid: 4 x 3.0x10 into posts on the 4 walls. Original NECK (60 x 34 base) on a 50 x 27 hole pattern, 50 x 20 wire
#   opening; the neck is turned so it leans to the front (+x).
# - Arms are NOT servo-driven (user): rail, shoulder, forearm and claw are relief on both side walls.
#   All relief is a sheared extrusion (outward + up at 45 deg), so the shell prints upright without supports.
# - Front (+x): WALL-E solar-charge meter with a sun, hatch outline with rivets, top band; USB-C port notch at the bottom.
# - Rear (-x): vents. Right wall (+y): speaker grille (the speaker fires to +y).
# Assembly coords as in the lower body (x towards the idler = front), z up. Deck top ZD.
import os, math, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/3d-models/freecad-intro/wall-e/output/"
ROOT = OUT
ZD = 46.015
X0, X1 = -39.4, 91.0              # rear face (deck end), front face (deck edge 85.47 + 5.5 covers the ESP32 end)
Y0, Y1 = 0.0, 98.0                # over the side plates
H = 50.0                          # shell height above the deck (minimum: battery top 47 + neck screw heads)
WALL = 2.0
CHAMF = 3.0                       # vertical outer edges
LID_T, LIP_H, LIP_T, LIP_CL = 3.0, 2.5, 1.6, 0.3
BOSSES = [(-31.4, 7.0), (-31.4, 91.0), (77.47, 7.0), (82.5, 92.0)]   # last: new ear, drill pilot
TAB_T, TAB_R = 3.0, 5.0
CLR_D, PILOT_D = 3.4, 2.5
POST_W, POST_D, POST_H = 9.0, 7.0, 11.0
NECK_C = (50.0, 49.0)             # neck hole-pattern centre, moved to the front for the centre of mass (user); top leans +10 in x
NECK_DX, NECK_DY = 50.0, 27.0     # original TOP COVER / NECK pattern
NECK_OPEN = (50.0, 21.0)          # 2026-11-14: the MG995 (19.7 wide) sinks 8 mm through it (neck-mg995.py)
SPK = (-0.5, 70.0)                # speaker centre x, z (speaker-bracket CX, CZ)
PORT = (65.0, 85.0, 10.0)         # USB-C port notch y0, y1, height above the deck

ZT = ZD + H
# camera bay (assembly coords). Platform: glue face at x CAM_XF, centre y CAM_Y, bottom z CAM_Z0.
CAM_PL, CAM_PW, CAM_T = 52.8, 39.5, 2.2      # printed platform (z along the 40 mm board side) - never changed
CAM_Y = 42.0
CAM_CL = 0.25
CAM_XF = 94.3                                # glue face; back face 92.1 clears the OLED cover's pan heads (x 91.8)
SKIN = 1.6
CAM_Z0 = ZT - 0.3 - CAM_PL                   # 42.9: 3.1 below the shell, top 0.3 under the lid
LENS_Z = CAM_Z0 + CAM_PL / 2 + 11.25         # lens 9 mm from the board's top edge (camera-mount LENS_X)
LENS_HOLE = 8.6
PAN_SIDE = 2.2
LIP_OVER = 2.5                               # back lips over the platform flange (guides start 4.4 in)
PY0, PY1 = CAM_Y - CAM_PW / 2 - CAM_CL, CAM_Y + CAM_PW / 2 + CAM_CL
PX0, PX1 = CAM_XF - CAM_T - CAM_CL, CAM_XF + 0.2  # pocket in x
PAN = (PY0 - PAN_SIDE, PY1 + PAN_SIDE, PX1 + SKIN)  # panel y0, y1, outer face x
xi0, xi1, yi0, yi1 = X0 + WALL, X1 - WALL, Y0 + WALL, Y1 - WALL
# lid posts: (x, y) on the inner wall face, inward unit direction
POSTS = [((35.0, yi0), (0, 1)), ((50.0, yi1), (0, -1)), ((xi0, 49.0), (1, 0)), ((xi1, 15.5), (-1, 0))]   # front post was y 30
zr = lambda z: ZD + z

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def outline(x0, x1, y0, y1, c):
    pts = [V(x0 + c, y0, 0), V(x1 - c, y0, 0), V(x1, y0 + c, 0), V(x1, y1 - c, 0), V(x1 - c, y1, 0), V(x0 + c, y1, 0), V(x0, y1 - c, 0), V(x0, y0 + c, 0)]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))

def poly_face(pts3):
    return Part.Face(Part.makePolygon(pts3 + [pts3[0]]))

def rect_xz(x0, x1, z0, z1, y):
    return poly_face([V(x0, y, z0), V(x1, y, z0), V(x1, y, z1), V(x0, y, z1)])

def rect_yz(y0, y1, z0, z1, x):
    return poly_face([V(x, y0, z0), V(x, y1, z0), V(x, y1, z1), V(x, y0, z1)])

def disc_xz(x, z, r, y):
    return Part.Face(Part.Wire(Part.makeCircle(r, V(x, y, z), V(0, 1, 0))))

def disc_yz(y, z, r, x):
    return Part.Face(Part.Wire(Part.makeCircle(r, V(x, y, z), V(1, 0, 0))))

def bar_xz(p, q, w, y):
    (a, b), (c, d) = p, q
    L = math.hypot(c - a, d - b); nx, nz = -(d - b) / L * w / 2, (c - a) / L * w / 2
    return poly_face([V(a + nx, y, b + nz), V(c + nx, y, d + nz), V(c - nx, y, d - nz), V(a - nx, y, b - nz)])

def shear(face, out, d):
    """relief: extrude outward by d and up by d (45 deg undersides -> no supports)"""
    return face.extrude(out * d + V(0, 0, d))

def post(p, n):
    """lid post on a wall: block POST_W wide, POST_D deep, POST_H tall + 45 deg chamfer below"""
    (px, py), (nx, ny) = p, n
    tx, ty = -ny, nx                                 # along the wall
    a = V(px - tx * POST_W / 2, py - ty * POST_W / 2, 0)
    pts = [a + V(0, 0, ZT), a + V(nx * POST_D, ny * POST_D, ZT), a + V(nx * POST_D, ny * POST_D, ZT - POST_H), a + V(0, 0, ZT - POST_H - POST_D)]
    return poly_face(pts).extrude(V(tx * POST_W, ty * POST_W, 0))

def lid_screws():
    return [(px + nx * POST_D / 2, py + ny * POST_D / 2) for (px, py), (nx, ny) in POSTS]

# ------------------------------------------------------------------ shell
def shell(stage=9):
    s = outline(X0, X1, Y0, Y1, CHAMF).extrude(V(0, 0, H)); s.translate(V(0, 0, ZD))
    s = s.cut(box(xi0, xi1, yi0, yi1, ZD - 1, ZT + 1))
    for bx, by in BOSSES:                            # foot tabs (circle + bridge to the side wall)
        ya, yb = (yi0 - 0.5, by) if by < 49 else (by, yi1 + 0.5)
        s = s.fuse(Part.makeCylinder(TAB_R, TAB_T, V(bx, by, ZD)).fuse(box(bx - TAB_R, bx + TAB_R, ya, yb, ZD, ZD + TAB_T)))
    for p, n in POSTS:
        s = s.fuse(post(p, n))
    py0, py1, pxo = PAN
    s = s.fuse(box(X1 - WALL, pxo, py0, py1, ZD, ZT))                         # raised camera panel
    if stage < 2:
        return s
    # ---- arms (relief on both sides), claw at the front (+x)
    for y, out in ((Y0, V(0, -1, 0)), (Y1, V(0, 1, 0))):
        for r in (shear(rect_xz(-30, 80, zr(36), zr(40), y), out, 3.0),           # arm rail
                  shear(disc_xz(30, zr(34), 9.0, y), out, 5.0),                   # shoulder
                  shear(bar_xz((30, zr(34)), (74, zr(24)), 9.0, y), out, 6.0),    # forearm
                  shear(disc_xz(74, zr(24), 6.0, y), out, 6.0),                   # elbow
                  shear(rect_xz(72, 89, zr(6), zr(26), y), out, 7.0),             # claw plate
                  shear(disc_xz(30, zr(34), 4.0, y), out, 8.0)):                  # shoulder hub
            s = s.fuse(r)
        s = s.cut(rect_xz(78, 89.5, zr(14.5), zr(17.5), y + out.y * 2.5).extrude(out * 6 + V(0, 0, 6)))   # claw slot
    # ---- front (x = X1): features extrude to +x and up
    fo = V(1, 0, 0)
    fr = [shear(rect_yz(Y0 + CHAMF + 1, Y1 - CHAMF - 1, zr(43), zr(47), X1), fo, 2.0)]                       # top band
    fr.append(shear(rect_yz(66, 94, zr(12), zr(42), X1).cut(rect_yz(69, 91, zr(15), zr(39), X1)), fo, 2.0))  # charge frame
    for i in range(4):
        fr.append(shear(rect_yz(72, 88, zr(17 + i * 3.4), zr(19 + i * 3.4), X1), fo, 1.0))                  # charge bars
    sy, sz = 80.0, zr(34.5)
    fr.append(shear(disc_yz(sy, sz, 2.0, X1), fo, 1.2))                                                     # sun
    for k in range(8):
        a = k * math.pi / 4; cy, cz = sy + 3.2 * math.cos(a), sz + 3.2 * math.sin(a)
        fr.append(shear(rect_yz(cy - 0.45, cy + 0.45, cz - 0.45, cz + 0.45, X1), fo, 1.2))                  # rays
    for r in fr: s = s.fuse(r)
    xo = PAN[2]
    for yy in (PAN[0] + 3.2, PAN[1] - 3.2):                                   # rivets on the camera panel
        for zz in (6, 44):
            s = s.fuse(Part.makeSphere(1.2, V(xo, yy, zr(zz))).common(box(xo, xo + 2, yy - 2, yy + 2, zr(zz) - 2, zr(zz) + 2)))
    # ---- camera bay: pocket, open back between the lips, lens hole with an outward 45 deg chamfer
    s = s.cut(box(PX0, PX1, PY0, PY1, ZD - 1, ZT + 1))
    s = s.cut(box(X1 - WALL - 3, PX0 + 0.01, PY0 + LIP_OVER, PY1 - LIP_OVER, ZD - 1, ZT + 1))
    for ya, yb in ((PY0 - 0.5, PY0 + LIP_OVER), (PY1 - LIP_OVER, PY1 + 0.5)):  # lips 0.8 proud inside, under the lid lip
        s = s.fuse(box(xi1 - 0.8, PX0, ya, yb, ZD, ZT - LIP_H - 0.3))
    s = s.cut(Part.makeCylinder(LENS_HOLE / 2, 10, V(PX1 - 1, CAM_Y, LENS_Z), V(1, 0, 0)))
    s = s.cut(Part.makeCone(LENS_HOLE / 2, LENS_HOLE / 2 + SKIN + 0.01, SKIN + 0.01, V(PX1, CAM_Y, LENS_Z), V(1, 0, 0)))
    # ---- rear (x = X0): vents
    for z_ in (14, 20, 26, 32):
        s = s.fuse(shear(rect_yz(30, 68, zr(z_), zr(z_ + 2.5), X0), V(-1, 0, 0), 1.5))
    # ---- right wall: speaker grille
    sx, sz = SPK
    for r, n in ((0, 1), (4.5, 6), (8.5, 12)):
        for k in range(n):
            s = s.cut(Part.makeCylinder(1.5, 10, V(sx + r * math.cos(k * 2 * math.pi / n), Y1 - 5, sz + r * math.sin(k * 2 * math.pi / n)), V(0, 1, 0)))
    # ---- front: USB-C port notch
    s = s.cut(box(X1 - WALL - 1, X1 + 3, PORT[0], PORT[1], ZD - 1, ZD + PORT[2]))
    for bx, by in BOSSES:
        s = s.cut(Part.makeCylinder(CLR_D / 2, TAB_T + 2, V(bx, by, ZD - 1)))
    for px, py in lid_screws():
        s = s.cut(Part.makeCylinder(PILOT_D / 2, POST_H - 1, V(px, py, ZT - POST_H + 1)))
    return s

def obstacles():
    """everything that stands on the deck, in assembly coords (all already made -> never changed)"""
    obs = {}
    cr = Part.read(ROOT + "battery-cradle/battery-cradle.step"); cr.translate(V(-8.9, 10.0, ZD)); obs["cradle"] = cr
    h = Part.read(ROOT + "esp32s3-holder/esp32s3-holder.step"); h.translate(V(0, 0, ZD)); obs["holder"] = h
    b = Part.read(ROOT + "esp32s3-holder/esp32s3-board-dummy.step"); b.translate(V(0, 0, ZD)); obs["board"] = b
    obs["dupont"] = box(30.0, 85.5, 59.5, 87.5, ZD + 10.2, ZD + 30.0)       # pins up + Dupont housings above the board
    obs["usb_plug"] = box(87.0, 101.0, 68.5, 78.5, ZD + 1.05, ZD + 8.05)
    obs["bracket"] = Part.read(ROOT + "speaker-bracket/speaker-bracket.step")
    obs["battery"] = box(-8.9, 64.1, 10.0, 55.0, ZD + 2.0, ZD + 47.0)
    obs["speaker"] = box(-14.5, 13.5, 75.0, 90.0, ZD + 8.5, ZD + 39.5)
    obs["perfboard"] = box(-34.0, -14.0, 10.0, 66.0, ZD + 7.04, ZD + 18.7)
    obs["lid_v1"] = Part.read(ROOT + "upper-lid/upper-lid_printed-v1.step")   # PRINTED lid (2026-11-14): its lip must fit, new post notched
    return obs

# ------------------------------------------------------------------ lid
def lid():
    l = outline(X0, X1, Y0, Y1, CHAMF).extrude(V(0, 0, LID_T)); l.translate(V(0, 0, ZT))
    ring = outline(xi0 + LIP_CL, xi1 - LIP_CL, yi0 + LIP_CL, yi1 - LIP_CL, 0.5).cut(
        outline(xi0 + LIP_CL + LIP_T, xi1 - LIP_CL - LIP_T, yi0 + LIP_CL + LIP_T, yi1 - LIP_CL - LIP_T, 0.5)).extrude(V(0, 0, LIP_H))
    ring.translate(V(0, 0, ZT - LIP_H))
    for (px, py), (nx, ny) in POSTS:                    # lip gaps at the posts
        tx, ty = abs(ny), abs(nx)
        ring = ring.cut(box(px - tx * (POST_W / 2 + 0.5) - ty * 12, px + tx * (POST_W / 2 + 0.5) + ty * 12,
                            py - ty * (POST_W / 2 + 0.5) - tx * 12, py + ty * (POST_W / 2 + 0.5) + tx * 12, ZT - LIP_H - 1, ZT))
    l = l.fuse(ring)
    for px, py in lid_screws():
        l = l.cut(Part.makeCylinder(CLR_D / 2, 10, V(px, py, ZT - 5)))
    cx, cy = NECK_C
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            l = l.cut(Part.makeCylinder(CLR_D / 2, 10, V(cx + sx_ * NECK_DX / 2, cy + sy_ * NECK_DY / 2, ZT - 5)))
    l = l.cut(box(cx - NECK_OPEN[0] / 2, cx + NECK_OPEN[0] / 2, cy - NECK_OPEN[1] / 2, cy + NECK_OPEN[1] / 2, ZT - 5, ZT + 10))
    groove = outline(X0 + 8, X0 + 50, Y0 + 10, Y1 - 10, 2).cut(outline(X0 + 9.2, X0 + 48.8, Y0 + 11.2, Y1 - 11.2, 1.5)).extrude(V(0, 0, 1))
    groove.translate(V(0, 0, ZT + LID_T - 0.8)); l = l.cut(groove)       # top hatch line at the rear (neck at the front)
    return l

def neck_heads():
    cx, cy = NECK_C
    return [Part.makeCylinder(2.8, 2.2, V(cx + sx_ * NECK_DX / 2, cy + sy_ * NECK_DY / 2, ZT - 2.2)) for sx_ in (-1, 1) for sy_ in (-1, 1)]

if __name__ != "upperlib":
    obs = obstacles()
    s = shell()
    cut_report = {}
    for n, o in obs.items():
        v0 = s.common(o).Volume
        if v0 > 0.01:
            cut_report[n] = round(v0, 1)
            for d in (V(0, 0, 0), V(0.3, 0, 0), V(-0.3, 0, 0), V(0, 0.3, 0), V(0, -0.3, 0)):
                oo = o.copy(); oo.translate(d); s = s.cut(oo)
    s = s.removeSplitter()
    s = max(s.Solids, key=lambda q: q.Volume)        # drop zero-volume slivers left by the obstacle cuts
    l = lid().removeSplitter()
    print("SHELL valid", s.isValid(), "vol %.0f" % s.Volume, "cuts", cut_report)
    print("LID valid", l.isValid(), "solids", len(l.Solids), "vol %.0f" % l.Volume)
    print("CLASH shell-lid %.2f" % s.common(l).Volume)
    heads = [Part.makeCylinder(2.8, 2.2, V(bx, by, ZD + TAB_T)) for bx, by in BOSSES] + neck_heads()
    for n, o in obs.items():
        hc = [round(h_.common(o).Volume, 2) for h_ in heads]
        print("CHECK", n, "shell %.2f lid %.2f" % (s.common(o).Volume, l.common(o).Volume), "heads", max(hc))
    for name, shp, prn in (("upper-shell", s, None), ("upper-lid", l, "flip")):
        d = OUT + name + "/"; os.makedirs(d, exist_ok=True)
        doc = App.newDocument(name.replace("-", "_")); o = doc.addObject("Part::Feature", name.replace("-", "_")); o.Shape = shp; doc.recompute()
        doc.saveAs(d + name + ".FCStd"); shp.exportStep(d + name + ".step")       # assembly position
        p = shp.copy()
        if prn == "flip": p.rotate(V(0, 0, ZT), V(1, 0, 0), 180)
        pb = p.BoundBox; p.translate(V(-pb.XMin, -pb.YMin, -pb.ZMin))           # print position, on the bed
        MeshPart.meshFromShape(Shape=p, LinearDeflection=0.02, AngularDeflection=0.15).write(d + name + ".stl")
        po = doc.addObject("Part::Feature", "print"); po.Shape = p; Mesh.export([po], d + name + ".3mf")
        print("RESULT", name, "print bbox %.1f x %.1f x %.1f" % (p.BoundBox.XLength, p.BoundBox.YLength, p.BoundBox.ZLength))
