# WALL-E head v3 (user 2026-12-01): keep the ORIGINAL look - two separate binocular eyes (big teardrop bezel in front,
# narrower tube, binocular rear plate), tips down-inwards. HC-SR04 cans = pupils. Camera (9x9 block) UNDER the sonar,
# centred between the eye tips in a chin block; its board (22 x 40) lies flat in the chin, long side along x.
# Two 6 mm laser tubes in pods on the outer sides of the bezels. No neck: head-hub on the MG995 spline + dovetail.
# Parts: head-body (open back, prints on its back), back-cover (= binocular rear plate), head-hub, camera-cap.
# Head-local coords: origin = shaft axis at the spline top, x = FRONT, z up. Assembly: shaft (60.2, 49), z 134.015.
import math, Part
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/head-v3/"
ASM = V(60.2, 49.0, 134.015)

# ---- components ----
HC_W, HC_H, HC_T = 45.0, 20.0, 1.6
HC_PITCH, HC_CAN_D, HC_CAN_L = 26.0, 16.0, 12.0
HC_PIN_BACK = 2.5 + 14.0                     # header bent 90 deg backwards + dupont
CAM_PCB = (40.0, 22.0, 1.6)                  # user: 22 x 40
CAM_TOP_T, CAM_BOT_T = 3.5, 4.0              # parts on top / below (pins cut short or soldered wires)
CAM_ROW = 22.0 - 2.54                        # assumed edge pins (verify)
OV_SQ, OV_L, OV_LENS_D = 9.0, 5.0, 7.5       # camera block 9 x 9 (user), depth incl. lens (guess)
LZ_D, LZ_L = 6.0, 10.5                       # 6 mm laser tube (user)

# ---- layout ----
XF, XB = 30.0, -28.0                         # bezel front, body back
BZ_D, BZ_CH = 18.0, 3.0                      # bezel depth (like the original cups), 45 deg chamfer into the tube
WALL, FRONT_T = 2.0, 2.0
ZE = 34.0                                    # pupil axis
EYE_C, R_EYE, R_TUBE = 16.0, 15.0, 12.0      # eye centre |y|, bezel radius, tube radius
TIP_C, TIP_R = (10.0, ZE - 17.0), 3.5        # teardrop tip (inner-bottom, WALL-E)
PUPIL_D = HC_CAN_D + 0.4
HC_X1 = XF - HC_CAN_L                        # HC PCB front face (cans flush with the bezel)
FLOOR_Z0, FLOOR_Z1 = 3.0, 10.5
CHIN_Y, CHIN_XF = 13.0, XF - 4.0             # chin block half width, its front face (recessed under the eyes)
CB = FLOOR_Z1 + CAM_BOT_T + 0.5              # camera board underside
CAM_Z = CB + CAM_PCB[2] + OV_SQ / 2 + 0.5    # lens axis
CAM_BOARD_X1 = CHIN_XF - FRONT_T - OV_L - 2.0   # board front edge (flex makes the 90 deg turn up to the camera)
LZ_Y, LZ_R, LZ_LEN = EYE_C + R_EYE + 3.5, 5.5, BZ_D
RAIL_X0, RAIL_X1 = XB, 18.0
RAIL_WB, RAIL_WT, RAIL_H, DT_CL = 12.0, 16.0, 6.0, 0.25
SPL_HOLE, SPL_DEPTH, SPL_SCREW = 5.9, 3.5, 3.3
HUB_R, HUB_Z0 = 16.0, -3.5
COVER_T = 4.0
LZ_BORE, LZ_DEPTH, LZ_WIRE = 6.2, 12.0, 4.0   # laser bore, its depth (tube 10.5 + 1.5 for the solder joints), wire channel
COVER_BOSSES = [(sy * 21.0, ZE - 5.0) for sy in (-1, 1)]
BOSS_R, PILOT_D, CLR_D, BOSS_L = 3.5, 2.5, 3.4, 10.0
LOCK_Z = FLOOR_Z0 + RAIL_H / 2


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def xcyl(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def hull2(c1, r1, c2, r2):
    (y1, z1), (y2, z2) = c1, c2
    L = math.hypot(y2 - y1, z2 - z1); a = math.atan2(z2 - z1, y2 - y1); b = math.acos((r1 - r2) / L)
    def p(c, r, ang): return V(0, c[0] + r * math.cos(ang), c[1] + r * math.sin(ang))
    pa, pb = a + b, a - b
    e = [Part.Arc(p(c1, r1, pa), p(c1, r1, a + math.pi), p(c1, r1, pb)).toShape(),
         Part.LineSegment(p(c1, r1, pb), p(c2, r2, pb)).toShape(),
         Part.Arc(p(c2, r2, pb), p(c2, r2, a), p(c2, r2, pa)).toShape(),
         Part.LineSegment(p(c2, r2, pa), p(c1, r1, pa)).toShape()]
    return Part.Face(Part.Wire(e))


def tear(sy, r, x0, x1):
    """teardrop prism; r = big radius, tip radius shrinks by the same amount"""
    tr = max(TIP_R - (R_EYE - r), 0.4)
    f = hull2((sy * EYE_C, ZE), r, (sy * TIP_C[0], TIP_C[1]), tr)
    f.translate(V(x0, 0, 0))
    return f.extrude(V(x1 - x0, 0, 0))


def tear_loft(sy, r0, r1, x0, x1):
    def fc(r, x):
        tr = max(TIP_R - (R_EYE - r), 0.4)
        f = hull2((sy * EYE_C, ZE), r, (sy * TIP_C[0], TIP_C[1]), tr); f.translate(V(x, 0, 0)); return f.OuterWire
    return Part.makeLoft([fc(r0, x0), fc(r1, x1)], True)


def eye_outer(sy):
    e = tear(sy, R_TUBE, XB, XF - BZ_D + 0.01)
    e = e.fuse(tear_loft(sy, R_TUBE, R_EYE, XF - BZ_D, XF - BZ_D + BZ_CH))      # 45 deg: printable on the back
    e = e.fuse(tear(sy, R_EYE, XF - BZ_D + BZ_CH - 0.01, XF))
    return e


def chin_outer():
    c = box(XB, CHIN_XF, -CHIN_Y, CHIN_Y, FLOOR_Z0, ZE - 6.0)
    return c.makeFillet(3.0, [e for e in c.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1
                             and e.Vertexes[0].Point.x > CHIN_XF - 0.1])


def outer_volume():
    o = eye_outer(1).fuse(eye_outer(-1)).fuse(chin_outer())
    o = o.fuse(box(XF - BZ_D, XF - 3.0, -9.0, 9.0, ZE - 12.0, ZE + 11.0))      # hidden bridge behind the gap between the bezels
    o = o.fuse(box(SPINE[0], SPINE[1], -SPINE[2], SPINE[2], ZE - 12.0, SPINE[3]))   # spine: carries the vertical camera board
    for sy in (-1, 1):
        o = o.fuse(xcyl(LZ_R, XF - LZ_LEN, XF, sy * LZ_Y, ZE))
        o = o.fuse(Part.makeCone(LZ_R, 0.5, LZ_R - 0.5, V(XF - LZ_LEN, sy * LZ_Y, ZE), V(-1, 0, 0)))   # 45 deg tail: no overhang
    return o.removeSplitter()


def cavity(e=0.0):
    c = None
    for sy in (-1, 1):
        t = tear(sy, R_TUBE - WALL - e, XB - 1, XF - BZ_D + BZ_CH)
        t = t.fuse(tear(sy, R_EYE - WALL - e, XF - BZ_D + BZ_CH, XF - FRONT_T))
        c = t if c is None else c.fuse(t)
    c = c.fuse(box(XF - BZ_D + 1, XF - 3.0 - 1.5, -9.0 + 1.2, 9.0 - 1.2, ZE - 12.0 + 1.2, ZE + 10.3))
    c = c.fuse(box(XB - 1, CHIN_XF - FRONT_T, -CHIN_Y + WALL + e, CHIN_Y - WALL - e, FLOOR_Z1 + e, ZE - 6.0 - WALL))
    c = c.fuse(box(XB - 1, XF - BZ_D + 1, -CHIN_Y + WALL + e, CHIN_Y - WALL - e, ZE - 11.5, ZE - 5.0))   # chin <-> eyes passage
    c = c.common(box(XB - 2, XF, -60, 60, FLOOR_Z1 + e, 80))
    return c.removeSplitter()


def rail_face(x, wb, wt, z0, h):
    return Part.Face(Part.makePolygon([V(x, -wb / 2, z0), V(x, wb / 2, z0), V(x, wt / 2, z0 + h), V(x, -wt / 2, z0 + h), V(x, -wb / 2, z0)]))


def hub_volume():
    h = Part.makeCylinder(HUB_R, FLOOR_Z0 - HUB_Z0, V(0, 0, HUB_Z0))
    h = h.fuse(box(RAIL_X0, RAIL_X1, -8.0, 8.0, HUB_Z0, FLOOR_Z0))
    h = h.fuse(rail_face(RAIL_X0, RAIL_WB, RAIL_WT, FLOOR_Z0, RAIL_H).extrude(V(RAIL_X1 - RAIL_X0, 0, 0)))
    return h.removeSplitter()


def hub_full():
    h = hub_volume()
    h = h.cut(Part.makeCylinder(SPL_HOLE / 2, SPL_DEPTH + 0.01, V(0, 0, HUB_Z0 - 0.01)))
    h = h.cut(Part.makeCone(SPL_HOLE / 2 + 0.6, SPL_HOLE / 2, 0.6, V(0, 0, HUB_Z0 - 0.01)))
    h = h.cut(Part.makeCone(SPL_HOLE / 2, SPL_SCREW / 2, (SPL_HOLE - SPL_SCREW) / 2, V(0, 0, 0)))
    h = h.cut(Part.makeCylinder(SPL_SCREW / 2, 5.0, V(0, 0, -0.5)))
    h = h.cut(Part.makeCylinder(3.25, 20.0, V(0, 0, 2.0)))
    h = h.cut(xcyl(PILOT_D / 2, RAIL_X0 - 1, RAIL_X0 + 9.0, 0, LOCK_Z))
    return h.removeSplitter()


def back_cover(t=COVER_T, lip=3.0):
    """binocular rear plate (like the original base): bezel-size teardrops + chin, lip into the body"""
    pl = None
    for sy in (-1, 1):
        f = tear(sy, R_EYE, XB - t, XB)
        pl = f if pl is None else pl.fuse(f)
    pl = pl.fuse(box(XB - t, XB, -CHIN_Y, CHIN_Y, FLOOR_Z0, ZE - 6.0))
    slab = lambda x0, x1: box(x0, x1, -60, 60, -10, 80)
    lp = cavity(0.3).common(slab(XB, XB + lip)).cut(cavity(1.9).common(slab(XB - 1, XB + lip + 1)))
    return pl.fuse(lp).removeSplitter()


def dummies():
    d = {}
    hc = box(HC_X1 - HC_T, HC_X1, -HC_W / 2, HC_W / 2, ZE - HC_H / 2, ZE + HC_H / 2)
    for sy in (-1, 1):
        hc = hc.fuse(xcyl(HC_CAN_D / 2, HC_X1, HC_X1 + HC_CAN_L, sy * HC_PITCH / 2, ZE))
    hc = hc.fuse(box(HC_X1, HC_X1 + 3.5, -5.5, 5.5, ZE + 5.0, ZE + 9.5))
    d["hc-sr04"] = hc
    d["hc-dupont"] = box(HC_X1 - HC_T - 0.5, HC_X1 - HC_T + 2.0, -5.1, 5.1, ZE - HC_H / 2 - 6.0, ZE - HC_H / 2)   # pins down, soldered wires
    bx1 = VB_X0 + CAM_PCB[2]
    cam = box(VB_X0, bx1, -CAM_PCB[1] / 2, CAM_PCB[1] / 2, VB_Z0, VB_Z1)
    cam = cam.fuse(box(VB_X0 - CAM_TOP_T, VB_X0, -8, 8, VB_Z0 + 2, VB_Z0 + 27.5))   # parts on the back side
    d["cam-board"] = cam
    d["camera"] = box(bx1, bx1 + OV_L - 2.0, -OV_SQ / 2, OV_SQ / 2, VCAM_Z - OV_SQ / 2, VCAM_Z + OV_SQ / 2).fuse(
        xcyl(OV_LENS_D / 2, bx1 + OV_L - 2.0, bx1 + OV_L, 0, VCAM_Z))
    lz = [xcyl(LZ_D / 2, XF - 0.5 - LZ_L, XF - 0.5, sy * LZ_Y, ZE) for sy in (-1, 1)]
    d["lasers"] = lz[0].fuse(lz[1])
    return d


CAM_HOLD = (CHIN_XF - FRONT_T - OV_L - 0.5, CHIN_XF - FRONT_T)
# 2026-12-01 user: camera board VERTICAL right behind the sonar board, camera glued onto the board, looking out of a
# small removable "hat" (camera-cap) on top between the eyes. HC-SR04 header pins straight down, wires soldered (no dupont).
VB_X0 = HC_X1 - HC_T - 3.0 - CAM_PCB[2]       # vertical camera board: back face (3 mm behind the sonar PCB for its parts)
VB_Z0 = FLOOR_Z1 + 5.5                        # board bottom edge (camera must clear the sonar PCB top)
VB_Z1 = VB_Z0 + CAM_PCB[0]                    # board top edge (40 tall)
VCAM_Z = VB_Z1 - 2.0 - OV_SQ / 2              # camera centre (glued near the top edge)
SPINE = (VB_X0 - 14.0, XF - 3.0, 13.0, ZE + 11.0)  # x0, x1, half width, top z (reaches back between the tubes: screw post)
HAT_Z1 = VB_Z1 + 4.0                          # hat roof
HAT = (SPINE[0], VB_X0 + CAM_PCB[2] + OV_L + 3.0, SPINE[2])   # x0, x1 (front face), half width
HAT_SCREWS = [(VB_X0 - 9.0, 0.0)]           # one M2 / 2.2 self-tap from the top, rear of the hat


def mounts_body():
    m = []
    for sy in (-1, 1):                                                            # sonar PCB stops
        y0, y1 = sorted((sy * 21.5, sy * 24.5))
        m.append(box(HC_X1, XF - 1, y0, y1, ZE - 9, ZE + 9))
    m.append(box(HC_X1, XF - 1, -2.0, 2.0, ZE - 9.0, ZE - 4.0))
    m.append(box(VB_X0 - 14.0, VB_X0 - CAM_TOP_T - 0.6, -5.0, 5.0, ZE + 1.0, SPINE[3]))   # screw post between the tubes
    for y, z in COVER_BOSSES:
        m.append(xcyl(BOSS_R, XB, XB + BOSS_L, y, z))
    return m


def cuts_body():
    c = []
    dt = rail_face(XB - 1, RAIL_WB + 2 * DT_CL, RAIL_WT + 2 * DT_CL, FLOOR_Z0 - 1, RAIL_H + 1 + DT_CL)
    c.append(dt.extrude(V(RAIL_X1 + DT_CL - XB + 1, 0, 0)))
    hw = CAM_PCB[1] / 2 + 0.3                                                     # vertical slot for the camera board (drops in from the top)
    c.append(box(VB_X0 - 0.25, VB_X0 + CAM_PCB[2] + 0.25, -hw, hw, VB_Z0 - 0.5, SPINE[3] + 20))
    c.append(box(VB_X0 - CAM_TOP_T - 0.5, VB_X0, -8.5, 8.5, VB_Z0, SPINE[3] + 20))  # parts on its back side
    c.append(box(VB_X0 + CAM_PCB[2], VB_X0 + CAM_PCB[2] + OV_L + 0.5, -OV_SQ / 2 - 0.5, OV_SQ / 2 + 0.5, VCAM_Z - OV_SQ / 2 - 0.5, SPINE[3] + 20))
    for x, y in HAT_SCREWS:
        c.append(Part.makeCylinder(1.0, 9.0, V(x, y, SPINE[3] - 8.5)))               # M2 / 2.2 self-tap pilots
    for y, z in COVER_BOSSES:
        c.append(xcyl(PILOT_D / 2, XB - 1, XB + BOSS_L - 1, y, z))
    return c


def stage_body(level):
    body = outer_volume()
    if level >= 2:
        body = body.cut(cavity())
    if level >= 3:
        for m in mounts_body():
            body = body.fuse(m)
        for c in cuts_body():
            body = body.cut(c)
    cov = back_cover() if level >= 2 else None
    if level >= 3:
        for m in mounts_body():
            bb = m.BoundBox
            if bb.XMin < XB + 4:
                cov = cov.cut(box(bb.XMin - 0.3, bb.XMax + 0.3, bb.YMin - 0.3, bb.YMax + 0.3, bb.ZMin - 0.3, bb.ZMax + 0.3))
    if level >= 4:
        for sy in (-1, 1):
            body = body.fuse(xcyl(11.0, XF, XF + 1.2, sy * HC_PITCH / 2, ZE))            # lens bezel rings
            body = body.fuse(xcyl(LZ_R, XF, XF + 1.2, sy * LZ_Y, ZE))
            body = body.cut(xcyl(PUPIL_D / 2, HC_X1 - 1, XF + 5, sy * HC_PITCH / 2, ZE))
            body = body.cut(xcyl(LZ_BORE / 2, XF - LZ_DEPTH, XF + 5, sy * LZ_Y, ZE))        # 6 mm laser, pushed in from the FRONT to the stop
            a = V(XF - LZ_DEPTH + 1.0, sy * LZ_Y, ZE)                                        # straight slanted wire channel into the eye tube
            b = V(XF - LZ_DEPTH - 11.0, sy * (EYE_C + R_TUBE - WALL - 4.0), ZE)
            body = body.cut(Part.makeCylinder(LZ_WIRE / 2, (b - a).Length, a, b - a))

        for y, z in COVER_BOSSES:
            cov = cov.cut(xcyl(CLR_D / 2, XB - 10, XB + 5, y, z))
        cov = cov.cut(xcyl(CLR_D / 2, XB - 10, XB + 5, 0, LOCK_Z))
        cov = cov.cut(box(XB - 10, XB + 5, -4.0, 4.0, FLOOR_Z1, FLOOR_Z1 + 5.0))            # wire exit
    r = {"head-body": body.removeSplitter(), "head-hub": hub_full() if level >= 3 else hub_volume()}
    r["camera-cap"] = hat(level)
    if cov is not None:
        r["back-cover"] = cov.removeSplitter()
    return r


def hat(level):
    """removable hat over the camera; screws down into the spine (2 x M2 / 2.2 self-tap)"""
    x0, x1, hy = HAT
    h = box(x0, x1, -hy, hy, SPINE[3], HAT_Z1)
    h = h.makeFillet(4.0, [e for e in h.Edges if e.Vertexes[0].Point.z > HAT_Z1 - 0.1 and e.Vertexes[-1].Point.z > HAT_Z1 - 0.1
                           and abs(e.Vertexes[0].Point.x - e.Vertexes[-1].Point.x) > 1])
    if level < 2:
        return h
    hw = CAM_PCB[1] / 2 + 0.3
    h = h.cut(box(VB_X0 - CAM_TOP_T - 0.5, VB_X0 + CAM_PCB[2] + OV_L + 0.5, -hw, hw, SPINE[3] - 1, VB_Z1 + 0.5))
    if level >= 4:
        h = h.cut(xcyl(OV_LENS_D / 2 + 0.4, x1 - 5, x1 + 2, 0, VCAM_Z))
        h = h.fuse(xcyl(OV_LENS_D / 2 + 2.0, x1 - 0.5, x1 + 1.0, 0, VCAM_Z).cut(xcyl(OV_LENS_D / 2 + 0.4, x1 - 1, x1 + 2, 0, VCAM_Z)))
        for x, y in HAT_SCREWS:
            h = h.cut(Part.makeCylinder(1.2, 20, V(x, y, SPINE[3] - 1)))
            h = h.cut(Part.makeCylinder(2.3, 30, V(x, y, SPINE[3] + 4.0)))
    return h.removeSplitter()


def outline():  return stage_body(1)
def shell():    return stage_body(2)
def mounts():   return stage_body(3)
def openings(): return stage_body(4)


def place(shapes):
    out = {}
    for n, s in shapes.items():
        s = s.copy(); s.translate(ASM); out[n] = s
    return out
