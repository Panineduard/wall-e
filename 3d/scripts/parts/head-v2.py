# WALL-E head v2 (user 2026-12-01): HC-SR04 eyes (as the original) + ESP32-CAM (lens between the eyes at the top,
# board lying flat behind the sonar) + 2 small laser diodes (6 mm tubes) in side pods on the outer eye walls.
# Mount (user 2026-12-01: no neck, head lower): head-hub = disc pressed on the MG995 25T spline (like neck-rotor,
# stock M3 horn screw from the top) + dovetail rail along x. The head body slides onto the rail from the back and is
# locked by one 3.0x10 self-tap screw through the back of the floor into the rail end. Back cover closes the back.
# Print: head body on its BACK (open back down) -> everything is an extrusion along x, no supports.
# Head-local coords: origin = shaft axis at the spline top, x = FRONT, z up.
# Assembly offset (neck-mg995.py): shaft (60.2, 49), spline top z 134.015 (servo body top is 6 below).
import math, Part
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/head-v2/"
ASM = V(60.2, 49.0, 134.015)

# ---- components (typical datasheet values; measure + correct) ----
HC_W, HC_H, HC_T = 45.0, 20.0, 1.6          # HC-SR04 PCB
HC_PITCH, HC_CAN_D, HC_CAN_L = 26.0, 16.0, 12.0
HC_PIN_DOWN = 2.5 + 14.0                    # header pins + dupont plug below the PCB edge
CAM_PCB = (40.0, 22.0, 1.6)                 # camera board (user 2026-12-01: 22 x 40): length (x), width (y), PCB
CAM_MOD_T = 3.3                             # ESP32-S shield height on top
CAM_PIN_DOWN = 8.5 + 14.0                   # pins + dupont below the PCB
CAM_ROW = 22.0 - 2.54                       # header rows (assumed 1.27 from the long edges; verify)
OV_SQ, OV_BASE, OV_LENS_D, OV_LENS_L = 9.0, 2.5, 8.0, 5.0   # camera block 9 x 9 (user)   # OV2640 module: square base + lens barrel
LZ_D, LZ_L = 6.0, 10.5                      # laser diode tube

# ---- head layout ----
XF, XB = 30.0, -30.0                        # front face, back face of the body
WALL, FRONT_T = 2.0, 2.5
ZE = 30.0                                   # eye (pupil) axis height (HC header bent 90 deg backwards -> no dupont below)
EYE_C = 14.0                                # eye centre |y|
R_EYE = 17.0                                # eye outer radius
TIP_C, TIP_R = (5.0, ZE - 22.0), 4.0        # teardrop tip (inner-bottom, like WALL-E)
PUPIL_D = HC_CAN_D + 0.4
CAM_Z = ZE + 11.0                           # lens axis (between the eye tops)
LZ_Y, LZ_R = EYE_C + R_EYE + 3.5, 5.5       # laser pod axis |y|, pod radius
LZ_LEN = 18.0
NB_Y, NB_XF = 12.0, 22.0                    # neck block half width, its front (recessed)
FLOOR_Z0, FLOOR_Z1 = 3.0, 11.0              # floor of the neck block (sits on the head-mount plate)
# dovetail rail on the head-mount
RAIL_X0, RAIL_X1 = -30.0, 18.0             # rail end flush with the body back -> lock screw through the cover
RAIL_WB, RAIL_WT, RAIL_H = 12.0, 16.0, 6.0  # bottom / top width, height (z 3..9)
DT_CL = 0.25
SPL_HOLE, SPL_DEPTH, SPL_SCREW = 5.9, 3.5, 3.3   # as printed+tested on neck-rotor (2026-11-17)
HUB_R, HUB_Z0 = 16.0, -3.5                 # disc radius, hub bottom (servo top is at -6)
HC_X1 = XF - HC_CAN_L                       # HC PCB front face (cans flush with the eye front)
CAM_BOARD_Z = ZE + 8.0                      # ESP32-CAM PCB underside
CAM_BOARD_X1 = HC_X1 - HC_T - 3.0           # board front edge behind the sonar


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def xcyl(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def hull2(c1, r1, c2, r2):
    """2D hull of two circles in the YZ plane (x = 0) -> Face."""
    (y1, z1), (y2, z2) = c1, c2
    dy, dz = y2 - y1, z2 - z1
    L = math.hypot(dy, dz); a = math.atan2(dz, dy); b = math.acos((r1 - r2) / L)
    def p(c, r, ang): return V(0, c[0] + r * math.cos(ang), c[1] + r * math.sin(ang))
    pa, pb = a + b, a - b
    arc1 = Part.Arc(p(c1, r1, pa), p(c1, r1, a + math.pi), p(c1, r1, pb)).toShape()
    l1 = Part.LineSegment(p(c1, r1, pb), p(c2, r2, pb)).toShape()
    arc2 = Part.Arc(p(c2, r2, pb), p(c2, r2, a), p(c2, r2, pa)).toShape()
    l2 = Part.LineSegment(p(c2, r2, pa), p(c1, r1, pa)).toShape()
    return Part.Face(Part.Wire([arc1, l1, arc2, l2]))


def eye_prism(sy, off, x0, x1):
    f = hull2((sy * EYE_C, ZE), R_EYE - off, (sy * TIP_C[0], TIP_C[1]), TIP_R - off)
    f.translate(V(x0, 0, 0))
    return f.extrude(V(x1 - x0, 0, 0))


def bridge(off, x0, x1):
    """saddle between the eye tops (carries the camera) + neck block under the eyes"""
    b = box(x0, x1, -10.0 + off, 10.0 - off, ZE - 2.0, ZE + 17.0 - off)
    b = b.makeFillet(4.0, [e for e in b.Edges if abs(e.Vertexes[0].Point.x - e.Vertexes[-1].Point.x) > 1
                           and e.Vertexes[0].Point.z > ZE + 10]) if off == 0 else b
    return b


def outer_volume():
    o = eye_prism(1, 0, XB, XF).fuse(eye_prism(-1, 0, XB, XF))
    o = o.fuse(bridge(0, XB, XF))
    o = o.fuse(box(XB, NB_XF, -NB_Y, NB_Y, FLOOR_Z0, ZE))                        # neck block
    for sy in (-1, 1):
        o = o.fuse(xcyl(LZ_R, XF - LZ_LEN, XF, sy * LZ_Y, ZE))                  # laser pods
    return o.removeSplitter()


# ---------------- dummies (coloured, separate) ----------------
def dummies():
    d = {}
    hc = box(HC_X1 - HC_T, HC_X1, -HC_W / 2, HC_W / 2, ZE - HC_H / 2, ZE + HC_H / 2)
    for sy in (-1, 1):
        hc = hc.fuse(xcyl(HC_CAN_D / 2, HC_X1, HC_X1 + HC_CAN_L, sy * HC_PITCH / 2, ZE))
    hc = hc.fuse(box(HC_X1, HC_X1 + 3.5, -5.5, 5.5, ZE + 5.0, ZE + 9.5))          # crystal (front, between cans)
    d["hc-sr04"] = hc
    d["hc-dupont"] = box(HC_X1 - HC_T - HC_PIN_DOWN, HC_X1 - HC_T, -5.1, 5.1, ZE - HC_H / 2 - 0.5, ZE - HC_H / 2 + 2.5)   # header bent back
    x1 = CAM_BOARD_X1; x0 = x1 - CAM_PCB[0]
    cam = box(x0, x1, -CAM_PCB[1] / 2, CAM_PCB[1] / 2, CAM_BOARD_Z, CAM_BOARD_Z + CAM_PCB[2])
    cam = cam.fuse(box(x0 + 2, x0 + 27.5, -8, 8, CAM_BOARD_Z + CAM_PCB[2], CAM_BOARD_Z + CAM_PCB[2] + CAM_MOD_T))
    d["esp32-cam"] = cam
    pins = [box(x0 + 2, x0 + 22.3, sy * CAM_ROW / 2 - 1.3, sy * CAM_ROW / 2 + 1.3, CAM_BOARD_Z - CAM_PIN_DOWN, CAM_BOARD_Z)
            for sy in (-1, 1)]
    d["cam-dupont"] = pins[0].fuse(pins[1])
    xl = XF - 0.3                                       # lens front just inside the face
    ov = xcyl(OV_LENS_D / 2, xl - OV_LENS_L, xl, 0, CAM_Z)
    ov = ov.fuse(box(xl - OV_LENS_L - OV_BASE, xl - OV_LENS_L, -OV_SQ / 2, OV_SQ / 2, CAM_Z - OV_SQ / 2, CAM_Z + OV_SQ / 2))
    d["ov2640"] = ov
    lz = [xcyl(LZ_D / 2, XF - 0.5 - LZ_L, XF - 0.5, sy * LZ_Y, ZE) for sy in (-1, 1)]
    d["lasers"] = lz[0].fuse(lz[1])
    return d


def rail_face(x, wb, wt, z0, h):
    return Part.Face(Part.makePolygon([V(x, -wb / 2, z0), V(x, wb / 2, z0), V(x, wt / 2, z0 + h), V(x, -wt / 2, z0 + h), V(x, -wb / 2, z0)]))


def hub_volume():
    h = Part.makeCylinder(HUB_R, FLOOR_Z0 - HUB_Z0, V(0, 0, HUB_Z0))
    h = h.fuse(box(RAIL_X0, RAIL_X1, -8.0, 8.0, HUB_Z0, FLOOR_Z0))
    h = h.fuse(rail_face(RAIL_X0, RAIL_WB, RAIL_WT, FLOOR_Z0, RAIL_H).extrude(V(RAIL_X1 - RAIL_X0, 0, 0)))
    return h.removeSplitter()


def cavity(e=0.0):
    """inner space; e > 0 shrinks it (back-cover lip)"""
    c = eye_prism(1, WALL + e, XB - 1, XF - FRONT_T).fuse(eye_prism(-1, WALL + e, XB - 1, XF - FRONT_T))
    c = c.fuse(box(XB - 1, XF - FRONT_T, -10.0 + WALL + e, 10.0 - WALL - e, ZE - 12.0, ZE + 17.0 - WALL - e))   # sonar centre + saddle
    c = c.fuse(box(XB - 1, NB_XF - WALL, -NB_Y + WALL + e, NB_Y - WALL - e, FLOOR_Z1 + e, ZE))                # neck block
    c = c.common(box(XB - 2, XF, -60, 60, FLOOR_Z1 + e, 80))                                          # never below the floor
    return c.removeSplitter()


def back_cover(t=2.5, lip=3.0):
    slab = lambda x0, x1: box(x0, x1, -60, 60, -10, 80)
    ws = outer_volume().slice(V(1, 0, 0), XB + 0.05)
    f = Part.Face(max(ws, key=lambda w: Part.Face(w).Area))
    f.translate(V(-0.05 - t, 0, 0))
    pl = f.extrude(V(t, 0, 0))
    lp = cavity(0.3).common(slab(XB, XB + lip)).cut(cavity(1.9).common(slab(XB - 1, XB + lip + 1)))
    return pl.fuse(lp).removeSplitter()


def shell():
    """stage 2: hollow body (open back), back cover, hub"""
    body = outer_volume().cut(cavity())
    return {"head-body": body.removeSplitter(), "back-cover": back_cover(), "head-hub": hub_volume()}


COVER_BOSSES = [(sy * 24.0, ZE - 8.0) for sy in (-1, 1)]   # 3.0x10 self-tap, merge into the eye walls
BOSS_R, PILOT_D, CLR_D, BOSS_L = 3.5, 2.5, 3.4, 10.0
LOCK_Z = FLOOR_Z0 + RAIL_H / 2               # lock screw axis (through the cover into the rail end)
CAM_HOLD = (XF - 8.4, XF - FRONT_T)          # camera holder block x range (clears the HC crystal)


def mounts_body():
    """internal features added to the body (solids)"""
    m = []
    for sy in (-1, 1):                                                            # sonar PCB stops (front of the PCB)
        m.append(box(HC_X1, XF - 1, sy * 21.5, sy * 23.8, ZE - 9, ZE + 9) if sy > 0 else box(HC_X1, XF - 1, -23.8, -21.5, ZE - 9, ZE + 9))
    m.append(box(HC_X1, XF - 1, -2.0, 2.0, ZE - 9.0, ZE - 4.0))
    for sy in (-1, 1):                                                            # ESP32-CAM slide rails (groove = board edge)
        y0, y1 = sorted((sy * (CAM_PCB[1] / 2 - 0.9), sy * 26.0))
        m.append(box(XB, CAM_BOARD_X1 + 0.5, y0, y1, CAM_BOARD_Z, CAM_BOARD_Z + CAM_PCB[2] + 1.5))            # upper jaw, full length
        y0, y1 = sorted((sy * (CAM_PCB[1] / 2 + 0.1), sy * 26.0))
        m.append(box(XB, CAM_BOARD_X1 + 0.5, y0, y1, CAM_BOARD_Z - 1.2, CAM_BOARD_Z + 0.1))                  # lower jaw clear of the pins
        y0, y1 = sorted((sy * (CAM_PCB[1] / 2 - 0.9), sy * 26.0))
        m.append(box(CAM_BOARD_X1 - 16.0, CAM_BOARD_X1 + 0.5, y0, y1, CAM_BOARD_Z - 1.2, CAM_BOARD_Z + 0.1))  # front ledge (no pins there)
    m.append(box(CAM_HOLD[0], CAM_HOLD[1], -6.0, 6.0, CAM_Z - 5.5, ZE + 16.0))     # camera holder block (clears the cans)
    for y, z in COVER_BOSSES:
        m.append(xcyl(BOSS_R, XB, XB + BOSS_L, y, z))
    return m


def cuts_body():
    c = []
    dt = rail_face(XB - 1, RAIL_WB + 2 * DT_CL, RAIL_WT + 2 * DT_CL, FLOOR_Z0 - 1, RAIL_H + 1 + DT_CL)
    c.append(dt.extrude(V(RAIL_X1 + DT_CL - XB + 1, 0, 0)))                       # dovetail channel, open at the back
    for sy in (-1, 1):                                                            # rail grooves for the ESP32-CAM PCB edges
        y0, y1 = sorted((sy * (CAM_PCB[1] / 2 - 1.0), sy * (CAM_PCB[1] / 2 + 0.35)))
        c.append(box(XB - 1, CAM_BOARD_X1 + 0.3, y0, y1, CAM_BOARD_Z - 0.15, CAM_BOARD_Z + CAM_PCB[2] + 0.15))
    hw = CAM_PCB[1] / 2 - 1.0
    c.append(box(XB - 1, CAM_BOARD_X1 + 0.3, -hw, hw, CAM_BOARD_Z - 0.15, ZE + 15.5))         # board + module space
    xl = XF - 0.3                                                                 # camera: square base pocket, open backwards
    c.append(box(CAM_HOLD[0] - 1, xl - OV_LENS_L + 0.2, -OV_SQ / 2 - 0.25, OV_SQ / 2 + 0.25, CAM_Z - OV_SQ / 2 - 0.25, CAM_Z + OV_SQ / 2 + 0.25))
    for y, z in COVER_BOSSES:
        c.append(xcyl(PILOT_D / 2, XB - 1, XB + BOSS_L - 1, y, z))
    return c


def hub_full():
    h = hub_volume()
    h = h.cut(Part.makeCylinder(SPL_HOLE / 2, SPL_DEPTH + 0.01, V(0, 0, HUB_Z0 - 0.01)))            # spline press-fit
    h = h.cut(Part.makeCone(SPL_HOLE / 2 + 0.6, SPL_HOLE / 2, 0.6, V(0, 0, HUB_Z0 - 0.01)))
    hr = (SPL_HOLE - SPL_SCREW) / 2
    h = h.cut(Part.makeCone(SPL_HOLE / 2, SPL_SCREW / 2, hr, V(0, 0, 0)))
    h = h.cut(Part.makeCylinder(SPL_SCREW / 2, 5.0, V(0, 0, -0.5)))                                   # M3 horn screw
    h = h.cut(Part.makeCylinder(3.25, 20.0, V(0, 0, 2.0)))                                             # screw head + screwdriver
    h = h.cut(xcyl(PILOT_D / 2, RAIL_X0 - 1, RAIL_X0 + 9.0, 0, LOCK_Z))                                # lock screw pilot
    return h.removeSplitter()


def mounts():
    """stage 3: shell + internal mounts"""
    body = outer_volume().cut(cavity())
    for m in mounts_body():
        body = body.fuse(m.common(outer_volume()) if False else m)
    for c in cuts_body():
        body = body.cut(c)
    cov = back_cover()
    for m in mounts_body():                                                       # lip notches around internal features
        bb = m.BoundBox
        if bb.XMin < XB + 4:
            cov = cov.cut(box(bb.XMin - 0.3, bb.XMax + 0.3, bb.YMin - 0.3, bb.YMax + 0.3, bb.ZMin - 0.3, bb.ZMax + 0.3))
    return {"head-body": body.removeSplitter(), "back-cover": cov.removeSplitter(), "head-hub": hub_full()}


LZ_BORE, RING_T = 6.2, 1.2


def openings():
    """stage 4: mounts + all holes, decor rings"""
    r = mounts()
    body, cov = r["head-body"], r["back-cover"]
    for sy in (-1, 1):                                                            # decor rings (lens bezels), 1.2 proud
        body = body.fuse(xcyl(11.0, XF, XF + RING_T, sy * HC_PITCH / 2, ZE))
    body = body.fuse(xcyl(6.5, XF, XF + RING_T, 0, CAM_Z))
    for sy in (-1, 1):
        body = body.fuse(xcyl(LZ_R, XF, XF + RING_T, sy * LZ_Y, ZE))
    for sy in (-1, 1):
        body = body.cut(xcyl(PUPIL_D / 2, HC_X1 - 1, XF + 5, sy * HC_PITCH / 2, ZE))           # sonar cans
        body = body.cut(xcyl(LZ_BORE / 2, XF - LZ_L - 1.5, XF + 5, sy * LZ_Y, ZE))               # laser tube (press / glue)
        body = body.cut(xcyl(1.6, XF - LZ_LEN + 1.5, XF - LZ_L - 1.0, sy * LZ_Y, ZE))           # wires
        y0, y1 = sorted((sy * LZ_Y, sy * (EYE_C + R_EYE - WALL - 1.0)))
        body = body.cut(box(XF - LZ_LEN + 1.5, XF - LZ_LEN + 4.5, y0, y1, ZE - 1.5, ZE + 1.5))   # wire passage into the eye
    body = body.cut(xcyl(OV_LENS_D / 2 + 0.2, CAM_HOLD[0], XF + 5, 0, CAM_Z))                    # lens
    for y, z in COVER_BOSSES:
        cov = cov.cut(xcyl(CLR_D / 2, XB - 5, XB + 5, y, z))
    cov = cov.cut(xcyl(CLR_D / 2, XB - 5, XB + 5, 0, LOCK_Z))                                     # lock screw -> rail
    cov = cov.cut(box(XB - 5, XB + 5, -4.0, 4.0, FLOOR_Z1, FLOOR_Z1 + 6.0))                      # wire exit
    r["head-body"], r["back-cover"] = body.removeSplitter(), cov.removeSplitter()
    return r


def outline():
    """stage 1: main volumes only (solid)"""
    return {"head-body": outer_volume(), "head-hub": hub_volume()}


def place(shapes):
    out = {}
    for n, s in shapes.items():
        s = s.copy(); s.translate(ASM); out[n] = s
    return out
