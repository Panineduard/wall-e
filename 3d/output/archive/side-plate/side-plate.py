# -*- coding: utf-8 -*-
# WALL-E lower body - side plates (left + mirrored right) carrying drive axle, idler tension
# slot and the TT gear motor, with an inward top flange under the deck.
# Run headless:  "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" side-plate.py
#
# Frame = layout_v6 assembly frame: x front->rear, y left->right, z up, z=0 ground.
# Left plate body y 0..3 (outer face y=0), right plate = mirror across plane y = PL + W_IN/2.
# FCStd / STEP are written in ASSEMBLY coordinates; STL / 3MF in PRINT orientation:
# standing upright on the flat BOTTOM edge (z = Z_BOT on the bed). Flat printing is not
# possible support-free because the plate has protrusions on BOTH faces (outer thrust/spacer
# bosses 3 / 6 mm, inner flange 10 mm + idler nut pad 3 mm). Horizontal bosses/pads therefore
# get a 45-deg "teardrop" point towards -z, the flange is carried by 45-deg ribs.
import math, os
import FreeCAD as App
import Part, Mesh, MeshPart
from FreeCAD import Vector as V

OUT = "D:/3d-models/freecad-intro/wall-e/output/side-plate"
NAME = "side-plate"

# ---------------- layout (calc, same formulas as scripts/layout_v6.py) ----------------
PL, W_IN = 3.0, 92.0                  # plate thickness, width between plates (layout_v6)
Z1, Z2, PITCH, BACK, BELT_L = 32, 24, 5.0, 0.8, 270.0
PD1, PD2 = Z1 * PITCH / math.pi, Z2 * PITCH / math.pi


def centre_distance():
    lo, hi = 10.0, 200.0
    for _ in range(100):
        c = (lo + hi) / 2
        l = 2 * c + math.pi * (PD1 + PD2) / 2 + (PD2 - PD1) ** 2 / (4 * c)
        lo, hi = (c, hi) if l < BELT_L else (lo, c)
    return c


C = centre_distance()
ZD, ZI = PD1 / 2 + BACK, PD2 / 2 + BACK
XD = 0.0
XI = XD + math.sqrt(C ** 2 - (ZI - ZD) ** 2)
TT_L, TT_T, TT_H, TT_SX = 70.0, 18.8, 22.5, 11.0   # TT body box (layout_v6)
GEAR_C = 31.1                          # TT shaft -> drive axle (layout_v6; 18T+40T m~1.07 -> 31.0)
XS, ZS = XD + GEAR_C, ZD               # TT shaft
DECK_Z = ZS + TT_H / 2 + 1.5           # deck underside (layout_v6) = plate top
GX = XS - (TT_L - TT_SX)               # TT front end (motor can) x
TT_X1 = GX + TT_L                      # TT rear end (gearbox) x
X0 = min(XD - PD1 / 2 - 2.0, GX - 3.0) # deck front (layout_v6)
X1 = XI + PD2 / 2 + 2.0                # deck rear (layout_v6)
SKIRT_T = 2.5                          # rear skirt thickness (layout_v6) - flange stops before it

# ---------------- plate outline ----------------
Z_TOP   = DECK_Z                        # plate top edge = deck underside (calc 39.02)
Z_BOT   = 9.0                           # flat bottom edge = print bed (assumed; spec >= z8)
X_FRONT = X0                            # flush with deck front (calc -30.9)
X_REAR  = X1                            # flush with deck rear (calc 85.5) - longer than "~70" to host the flange
CHAMFER = 6.0                           # 45-deg chamfer on the bottom front/rear corners (assumed)
# local raise of the top edge around the upper TT screw: only 1.5 mm plate above the TT top
# would leave 2.3 mm over the hole / 0.6 mm at the countersink. The tab lives in y 0..3,
# BESIDE the deck (deck spans y 3..95 in layout_v6) and stops flush with the deck top.
DECK_T = 3.0                            # layout_v6
TAB_HALF_L = 7.0                        # tab x = TT hole x +- 7 (assumed)
TAB_Z = DECK_Z + DECK_T                 # 42.02 (calc)

# ---------------- holes ----------------
AXLE_D   = 4.4                          # M4 clearance (agent rule)
SHAFT_D  = 7.0                          # TT shaft + gear hub clearance (spec)
SHAFT_KEEP_R = 5.0                      # plate stays exactly PL thick within this radius (coordinator)
# TT mount, from original BODY LEFT (measured): 2 x d3.4 at 9.19 along the motor axis from the
# shaft (towards the motor can) and +-8.75 across; relief 5.93 (along) x 7.0 (across) at 19.12.
TT_HOLE_D, TT_HOLE_ALONG, TT_HOLE_ACROSS = 3.4, 9.19, 8.75
TT_CSK_D = 6.8                          # 90-deg countersink on OUTER face (M3 ISO 10642 head 6.72) - heads flush,
                                        # small gear sweeps d 0.5..6.4 within r 10.7 of the shaft
TT_RELIEF_ALONG, TT_RELIEF_L, TT_RELIEF_W = 19.12, 5.93, 7.0
# idler tension slot
SLOT_TRAVEL = 4.0                       # +- along belt direction (spec)
SLOT_W      = 4.4                       # spec
# M4 nut traps (spec)
NUT_AF, NUT_DEPTH = 7.2, 3.4
DRV_NUT_DEPTH = 1.8                     # drive axle: plate is only 3 mm there (TT can on the inner face, bushing
                                        # seat on the outer face) -> 1.2 mm floor, a std M4 nut (3.2) stands
                                        # 1.4 proud into the TT can/gearbox gap (thin DIN439 nut: 0.4) - assumed
PAD_T   = 3.0                           # inner thickening -> 6 mm total (idler only; drive is under the TT can)
PAD_R   = 8.2                           # idler pad stadium radius: >=4 mm around hex corners (calc)
# outer bosses (coordinator update)
DRV_BOSS_D, DRV_BOSS_H = 12.0, 3.0      # final stack-up: d<=3.0 inside big-gear sweep r23
DRV_CB_D = 7.2                          # counterbore through the boss to the plate face: bushing OD7.0 seats at d=0
# idler: NO boss - outer face flat (separate sliding spacer washer d12 x 5.9, >=7 mm clear around slot)
TEARDROP = True                         # 45-deg point to -z on bosses/pad: support-free in print orientation
# top flange (spec: 10 wide x 3 thick, z 36..39)
FL_W, FL_T = 10.0, 3.0
FL_X0 = TT_X1 + 1.9                     # behind the TT gearbox (TT top z 37.55 > flange bottom 36)
FL_X1 = X1 - SKIRT_T                    # stop at the rear skirt front face
FL_HOLE_D = 3.4                         # M3 clearance (spec)
FL_HOLES_X = (56.0, 65.5, 75.0)         # assumed: outside deck strap slots (x31.9..51.9) & deck boss (77.5)
FL_HOLE_Y = 7.0                         # from the outer face: 5.3 mm to outer face, 4.3 to flange edge
FL_RIB_T  = 3.0                         # 45-deg ribs under the flange (print support), between the holes
FL_RIBS_X = (FL_X0, 59.25, 68.75, FL_X1 - FL_RIB_T)   # rib start x: >= 3.25 from every hole (M3 head 5.5)
# lightening
LIGHT_C, LIGHT_HD = (-19.0, 25.5), 7.5  # diamond (45-deg roof prints in any orientation), under the TT can

U_BELT = V(XI - XD, 0, ZI - ZD).normalize()   # tension direction


# ---------------- helpers (profiles drawn in XZ plane, extruded along y) ----------------
def xz(x, z, y=0.0):
    return V(x, y, z)


def prism(face, y0, h):
    f = face.copy()
    f.translate(V(0, y0, 0))
    return f.extrude(V(0, h, 0))


def poly_face(pts):
    return Part.Face(Part.makePolygon([xz(*p) for p in pts] + [xz(*pts[0])]))


def circ_face(cx, cz, r):
    return Part.Face(Part.Wire(Part.makeCircle(r, xz(cx, cz), V(0, 1, 0))))


def stadium_face(c1, c2, r, tear=False):
    """Convex hull of two circles (optionally with a 45-deg tip towards +z)."""
    f = circ_face(c1[0], c1[1], r)
    if c2 != c1:
        f = f.fuse(circ_face(c2[0], c2[1], r))
        dx, dz = c2[0] - c1[0], c2[1] - c1[1]
        L = math.hypot(dx, dz)
        nx, nz = -dz / L * r, dx / L * r
        f = f.fuse(poly_face([(c1[0] + nx, c1[1] + nz), (c2[0] + nx, c2[1] + nz),
                              (c2[0] - nx, c2[1] - nz), (c1[0] - nx, c1[1] - nz)]))
    if tear:
        k = r * math.sqrt(0.5)
        for c in (c1, c2):
            f = f.fuse(poly_face([(c[0] - k, c[1] - k), (c[0], c[1] - r * math.sqrt(2)), (c[0] + k, c[1] - k),
                                  (c[0], c[1])]))
        if c2 != c1:
            t1, t2 = (c1[0], c1[1] - r * math.sqrt(2)), (c2[0], c2[1] - r * math.sqrt(2))
            f = f.fuse(poly_face([c1, c2, t2, t1]))
    return f.removeSplitter()


def hex_face(cx, cz, af, ang_deg):
    """Hexagon, across-flats af, one VERTEX along ang (so two flats are parallel to ang)."""
    rc = af / math.sqrt(3)
    a0 = math.radians(ang_deg)
    return poly_face([(cx + rc * math.cos(a0 + i * math.pi / 3), cz + rc * math.sin(a0 + i * math.pi / 3))
                      for i in range(6)])


def hex_slot_face(c1, c2, af):
    ang = math.degrees(math.atan2(c2[1] - c1[1], c2[0] - c1[0]))
    f = hex_face(c1[0], c1[1], af, ang).fuse(hex_face(c2[0], c2[1], af, ang))
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * af / 2, dx / L * af / 2
    f = f.fuse(poly_face([(c1[0] + nx, c1[1] + nz), (c2[0] + nx, c2[1] + nz),
                          (c2[0] - nx, c2[1] - nz), (c1[0] - nx, c1[1] - nz)]))
    return f.removeSplitter()


def y_cyl(r, cx, cz, y0, h):
    return Part.makeCylinder(r, h, V(cx, y0, cz), V(0, 1, 0))


# ---------------- derived positions ----------------
I1 = (XI - SLOT_TRAVEL * U_BELT.x, ZI - SLOT_TRAVEL * U_BELT.z)
I2 = (XI + SLOT_TRAVEL * U_BELT.x, ZI + SLOT_TRAVEL * U_BELT.z)
# TT motor axis points to the FRONT (-x) from the shaft; holes symmetric across it (+-z)
TT_HOLES = [(XS - TT_HOLE_ALONG, ZS + s * TT_HOLE_ACROSS) for s in (1, -1)]
TT_RELIEF_C = (XS - TT_RELIEF_ALONG, ZS)


def build_left():
    # outline
    tx = TT_HOLES[0][0]
    c = CHAMFER
    body = prism(poly_face([(X_FRONT + c, Z_BOT), (X_REAR - c, Z_BOT), (X_REAR, Z_BOT + c), (X_REAR, Z_TOP),
                            (tx + TAB_HALF_L, Z_TOP), (tx + TAB_HALF_L - 1, TAB_Z), (tx - TAB_HALF_L + 1, TAB_Z),
                            (tx - TAB_HALF_L, Z_TOP), (X_FRONT, Z_TOP), (X_FRONT, Z_BOT + c)]), 0, PL)
    # top flange (inward = +y) + 45-deg ribs under it
    body = body.fuse(Part.makeBox(FL_X1 - FL_X0, PL + FL_W, FL_T, V(FL_X0, 0, Z_TOP - FL_T)))
    zf = Z_TOP - FL_T
    rib = Part.Face(Part.makePolygon([V(0, PL - 0.5, zf), V(0, PL + FL_W, zf), V(0, PL - 0.5, zf - FL_W - 0.5),
                                      V(0, PL - 0.5, zf)])).extrude(V(FL_RIB_T, 0, 0))
    for rx in FL_RIBS_X:
        r = rib.copy()
        r.translate(V(rx, 0, 0))
        body = body.fuse(r)
    # outer bosses (-y)
    body = body.fuse(prism(stadium_face((XD, ZD), (XD, ZD), DRV_BOSS_D / 2, TEARDROP), -DRV_BOSS_H, DRV_BOSS_H))
    # inner idler nut pad (+y)
    body = body.fuse(prism(stadium_face(I1, I2, PAD_R, TEARDROP), PL, PAD_T))
    # flat print bed: trim everything below Z_BOT (truncates the pad teardrop tip)
    body = body.common(Part.makeBox(400, 100, Z_TOP + 20, V(-100, -50, Z_BOT)))
    body = body.removeSplitter()

    E = 1.0
    ymin, ymax = -DRV_BOSS_H - E, PL + PAD_T + FL_W + E
    cuts = []
    # drive axle + nut pocket from the inner face (through the 3 mm plate, 0.4 into the boss)
    cuts.append(y_cyl(AXLE_D / 2, XD, ZD, ymin, ymax - ymin))
    cuts.append(y_cyl(DRV_CB_D / 2, XD, ZD, -DRV_BOSS_H - E, DRV_BOSS_H + E))
    cuts.append(prism(hex_face(XD, ZD, NUT_AF, 0.0), PL - DRV_NUT_DEPTH, DRV_NUT_DEPTH + E))
    # idler slot + elongated hex nut slot in the pad
    cuts.append(prism(stadium_face(I1, I2, SLOT_W / 2), ymin, ymax - ymin))
    cuts.append(prism(hex_slot_face(I1, I2, NUT_AF), PL + PAD_T - NUT_DEPTH, NUT_DEPTH + E))
    # TT shaft
    cuts.append(y_cyl(SHAFT_D / 2, XS, ZS, ymin, ymax - ymin))
    # TT screws: d3.4 through + 90-deg countersink on the outer face
    csk_h = (TT_CSK_D - TT_HOLE_D) / 2
    for hx, hz in TT_HOLES:
        cuts.append(y_cyl(TT_HOLE_D / 2, hx, hz, -E, PL + 2 * E))
        cuts.append(Part.makeCone(TT_CSK_D / 2 + E, TT_HOLE_D / 2, csk_h + E, V(hx, -E, hz), V(0, 1, 0)))
    # TT relief (clip / locating feature of the gearbox)
    rx, rz = TT_RELIEF_C
    cuts.append(Part.makeBox(TT_RELIEF_L, PL + 2 * E, TT_RELIEF_W,
                             V(rx - TT_RELIEF_L / 2, -E, rz - TT_RELIEF_W / 2)))
    # flange holes
    for fx in FL_HOLES_X:
        cuts.append(Part.makeCylinder(FL_HOLE_D / 2, FL_T + 2 * E, V(fx, FL_HOLE_Y, Z_TOP - FL_T - E)))
    # lightening diamond
    lx, lz = LIGHT_C
    cuts.append(prism(poly_face([(lx - LIGHT_HD, lz), (lx, lz - LIGHT_HD), (lx + LIGHT_HD, lz), (lx, lz + LIGHT_HD)]),
                      -E, PL + 2 * E))
    for c in cuts:
        body = body.cut(c)
    body = body.removeSplitter()
    return body


def to_print(shape):
    """Upright on the flat bottom edge: drop to z=0, centre on the bed."""
    s = shape.copy()
    bb = s.BoundBox
    s.translate(V(-bb.Center.x + 90, -bb.Center.y + 90, -bb.ZMin))
    return s


def export(shape, side):
    assert shape.isValid(), side
    assert len(shape.Solids) == 1, (side, len(shape.Solids))
    nm = "%s-%s" % (NAME, side)
    doc = App.newDocument(nm.replace("-", "_"))
    obj = doc.addObject("Part::Feature", nm.replace("-", "_"))
    obj.Shape = shape
    doc.recompute()
    for o in doc.Objects:
        o.Visibility = True
    doc.saveAs(OUT + "/" + nm + ".FCStd")
    Part.export([obj], OUT + "/" + nm + ".step")
    ps = to_print(shape)
    mesh = MeshPart.meshFromShape(Shape=ps, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
    mesh.write(OUT + "/" + nm + ".stl")
    try:
        mobj = doc.addObject("Mesh::Feature", "PrintMesh")
        mobj.Mesh = mesh
        Mesh.export([mobj], OUT + "/" + nm + ".3mf")
        doc.removeObject("PrintMesh")
        print("3mf ok", side)
    except Exception as ex:
        print("WARN 3mf export failed:", ex)
    App.closeDocument(doc.Name)
    bb = shape.BoundBox
    pb = ps.BoundBox
    print("%s: valid=%s solids=%d vol=%.1f bbox x%.2f..%.2f y%.2f..%.2f z%.2f..%.2f | print bbox %.1f x %.1f x %.1f"
          % (side, shape.isValid(), len(shape.Solids), shape.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax,
             bb.ZMin, bb.ZMax, pb.XLength, pb.YLength, pb.ZLength))


os.makedirs(OUT, exist_ok=True)
print("C=%.3f XD=%.2f ZD=%.3f XI=%.3f ZI=%.3f XS=%.2f DECK_Z=%.3f GX=%.2f TT_X1=%.2f X0=%.2f X1=%.2f"
      % (C, XD, ZD, XI, ZI, XS, DECK_Z, GX, TT_X1, X0, X1))
print("slot ends", I1, I2, "TT holes", TT_HOLES, "relief", TT_RELIEF_C)
yc = PL + W_IN / 2
left = build_left()
right = left.mirror(V(0, yc, 0), V(0, 1, 0))
export(left, "left")
export(right, "right")
for fx in FL_HOLES_X:
    print("deck flange hole M3 d%.1f: x=%.2f  yL=%.2f  yR=%.2f  (flange top z=%.2f)"
          % (FL_HOLE_D, fx, FL_HOLE_Y, 2 * yc - FL_HOLE_Y, Z_TOP))
