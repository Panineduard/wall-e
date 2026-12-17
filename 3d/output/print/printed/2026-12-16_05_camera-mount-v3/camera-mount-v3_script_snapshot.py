# camera-mount: flat platform that an AI-Thinker ESP32-CAM snaps into (camera face down),
# lens pokes into a hole through the platform; the flat back (z=0) is taped/glued to the inside
# of the upper front partition. Board mounted vertically in the robot (40 mm side vertical).
#
# Coordinates (print orientation = use orientation, glue face on the bed):
#   z=0 glue/front face, +z towards the board back (headers, wires).
#   X along the 40 mm board side, Y along the 27 mm side, origin = board/pocket centre.
#   +X = the "5V / 3V3 IO16" short edge (lens end), -X = flash-LED / "ESP32-CAM" end.
# Print: flat, glue face on the bed, no supports (hook lips overhang 0.6 mm only).
#
# Run: "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" camera-mount.py   (env STAGE=1..5, default 5 = all)
import os, sys, math, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/camera-mount/"
STG = OUT + "stages/v3-"           # v1 stages (printed 2026-12-15) are kept as they were

# ---- board (ESP32-CAM) -------------------------------------------------------------
PCB_L, PCB_W = 40.5, 27.2     # measured 40 x 27, nominal per spec
PCB_T = 1.6                   # measured ~1.6
SNAP_CL = 0.3                 # total sliding/snap clearance (spec)
LENS_D = 7.0                  # measured barrel diameter
LENS_FROM_EDGE = 9.0          # measured: lens centre from the +X (5V/3V3) short edge  [photo suggests ~10, confirm]
LENS_H = 6.0                  # measured: lens tip height above the PCB camera face
CAM_BASE = 8.5                # assumed: square camera holder around the lens barrel
SD_H = 3.0                    # assumed: microSD can height on the camera face (tallest part besides camera)

# ---- platform ----------------------------------------------------------------------
PL = PCB_L + SNAP_CL          # pocket length 40.8
PW = PCB_W + SNAP_CL          # pocket width 27.5
BASE_T = 2.2                  # plate thickness (glue face)
STANDOFF = 4.0                # plate top -> PCB camera face (BASE_T+STANDOFF = 6.2 -> lens tip 0.2 mm behind front)
FLANGE = 6.0                  # tape margin around the pocket
CORNER_R = 4.0
OUT_L, OUT_W = PL + 2 * FLANGE, PW + 2 * FLANGE   # 52.8 x 39.5

LEDGE_W = 1.0                 # PCB rest ledge width along the short edges (SD can is ~1.4 mm in from +X edge)
CORNER_LEDGE = 3.0            # ledge also runs 3 mm along the long edges at each corner (pins start 3.3 mm in)

GUIDE_T = 1.6                 # low side guides along the long edges (outside the board, top = PCB back face)

# v3 snap arms LIE along the short edges and flex sideways (in X) in the plane of the layers.
# v1/v2 arms stood upright: bending pulled the layers apart and all four broke at the root (v1, PLA).
# Each arm grows from a rigid corner post (with a small gusset at the root) towards the middle of the edge;
# its underside slopes up from the base so it prints without supports, the catch lip sits at the free tip.
HOOK_T = 1.4                  # arm thickness in X (the bending direction)
ARM_FREE = 6.5                # free arm length along Y, from the corner of the pocket to the tip
LIP_LEN = 3.0                 # catch lip length along Y at the tip (|y| 7.25..10.25, inside the v1 hook zone)
GUSSET = 1.5                  # root gusset ("kosynka") leg along the arm / across the post
POST_X = 1.2                  # corner post sticks out this much beyond the arm's outer face
HOOK_O = 0.45                 # catch overhang over the PCB back face (strain ~2.2 %, in-layer, PETG)
HOOK_PLAY = 0.3               # hook underside above the PCB back face (spec: PCB_T + 0.3)
HOOK_LIP_H = 0.8              # flat part of the lip above the catch face
HOOK_LEAD = 1.2               # 45 deg-ish lead-in chamfer height
LEDGE_GAP = 0.3               # PCB ledges stop this short of the pocket wall so they never touch an arm

RELIEF = CAM_BASE + 1.5       # square relief in plate top around the lens (camera holder base)
RELIEF_D = 1.2
LENS_HOLE = 8.0               # lens Ø7 + clearance
FRONT_CHAMFER = 0.6           # front-face chamfer of the lens hole (radial = height)
# Flash LED (white, GPIO4) on the camera face, at the "ESP32-CAM" (-X) end, on the IO0/IO16/3V3/GND pin-row edge.
# Measured on photo IMG_2721: centre ~10.5 mm from the -X short edge, ~2 mm from the long edge (user: 1.5 to the side).
LED_FROM_SHORT = 9.5          # user, 2026-12-16
LED_FROM_LONG = 2.0
LED_HOLE = 8.0                # user: D8 (at the plate top, board side)
LED_CONE = 1.2                # extra radius at the front face: D10.4 there

LENS_X = PCB_L / 2 - LENS_FROM_EDGE   # 11.25
# Seen from the front (glue face), +X right, the LED pin-row edge is at the bottom = +Y.
LED_X = -(PCB_L / 2 - LED_FROM_SHORT)
LED_Y = PCB_W / 2 - LED_FROM_LONG
PCB_Z = BASE_T + STANDOFF             # camera face of the PCB
BACK_Z = PCB_Z + PCB_T                # header face of the PCB
HOOK_Z = BACK_Z + HOOK_PLAY           # hook catch (underside) height

STAGES = ["outline", "shell", "mounts", "openings", "verify"]


def rbox(l, w, h, r, cx=0, cy=0, z=0):
    b = Part.makeBox(l, w, h, V(cx - l / 2, cy - w / 2, z))
    edges = [e for e in b.Edges if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
             and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-6]
    return b.makeFillet(r, edges)


def hook(sx, sy):
    """Lying snap arm on short edge sx (+1/-1), rooted at corner sy (+1/-1), flexing in X."""
    zt = HOOK_Z + HOOK_LIP_H + HOOK_LEAD  # top of the arm
    zb = HOOK_Z - 0.8                     # underside at the tip
    xi = sx * PL / 2                      # inner face = pocket wall
    xo = sx * (PL / 2 + HOOK_T)           # outer face
    yr = sy * (PW / 2 + GUIDE_T)          # root (outer side of the corner post)
    yt = sy * (PW / 2 - ARM_FREE)         # free tip
    # arm: YZ profile (underside rising from the base at the root to zb at the tip), extruded over X
    prof = Part.makePolygon([V(0, yr, BASE_T), V(0, yt, zb), V(0, yt, zt), V(0, yr, zt), V(0, yr, BASE_T)])
    arm = Part.Face(prof).extrude(V(xo - xi, 0, 0))
    arm.translate(V(xi, 0, 0))
    # rigid corner post next to the side guide
    xa, xb = sorted((xi, sx * (PL / 2 + HOOK_T + POST_X)))
    ya, yb = sorted((sy * PW / 2, yr))
    post = Part.makeBox(xb - xa, yb - ya, zt - BASE_T, V(xa, ya, BASE_T))
    # gusset in the inside corner between the post and the arm's outer face
    g = Part.makePolygon([V(xo, sy * PW / 2, 0), V(sx * (PL / 2 + HOOK_T + POST_X), sy * PW / 2, 0),
                          V(xo, sy * (PW / 2 - GUSSET), 0), V(xo, sy * PW / 2, 0)])
    gus = Part.Face(g).extrude(V(0, 0, zt - BASE_T))
    gus.translate(V(0, 0, BASE_T))
    # catch lip at the tip: XZ profile with a lead-in chamfer, over LIP_LEN of the arm
    lp = [(0, HOOK_Z), (-HOOK_O, HOOK_Z), (-HOOK_O, HOOK_Z + HOOK_LIP_H), (0, zt), (0, HOOK_Z)]
    lw = Part.makePolygon([V(xi + sx * u, 0, z) for u, z in lp])
    ly0, ly1 = sorted((yt, yt + sy * LIP_LEN))
    lip = Part.Face(lw).extrude(V(0, ly1 - ly0, 0))
    lip.translate(V(0, ly0, 0))
    return arm.fuse([post, gus, lip]).removeSplitter()


def build(stage):
    n = STAGES.index(stage) + 1
    s = rbox(OUT_L, OUT_W, BASE_T, CORNER_R)                                   # 1 outline
    if n >= 2:                                                                 # 2 shell: ledges + side guides
        # ledges must not touch the hook arms/trenches (else the arms cannot flex)
        ymid = PW / 2 - ARM_FREE - 0.5                              # middle short-edge ledge half-width
        xin = PL / 2 - LEDGE_GAP                                    # corner ledges stop short of the arms
        for sx in (1, -1):
            x = sx * (PL / 2 - LEDGE_GAP - LEDGE_W / 2)
            s = s.fuse(Part.makeBox(LEDGE_W, 2 * ymid, STANDOFF, V(x - LEDGE_W / 2, -ymid, BASE_T)))
            for sy in (1, -1):
                x0, x1 = PL / 2 - CORNER_LEDGE - 0.3, xin
                xa = min(sx * x0, sx * x1)
                yc = sy * (PW / 2 - LEDGE_W / 2)
                s = s.fuse(Part.makeBox(x1 - x0, LEDGE_W, STANDOFF, V(xa, yc - LEDGE_W / 2, BASE_T)))
        for sy in (1, -1):
            y = sy * (PW / 2 + GUIDE_T / 2)
            s = s.fuse(Part.makeBox(PL, GUIDE_T, BACK_Z - BASE_T, V(-PL / 2, y - GUIDE_T / 2, BASE_T)))
    if n >= 3:                                                                 # 3 mounts: snap hooks
        for sx in (1, -1):
            for sy in (1, -1):
                s = s.fuse(hook(sx, sy))
    if n >= 4:                                                                 # 4 openings
        s = s.cut(Part.makeBox(RELIEF, RELIEF, 20, V(LENS_X - RELIEF / 2, -RELIEF / 2, BASE_T - RELIEF_D)))
        s = s.cut(Part.makeCylinder(LENS_HOLE / 2, 20, V(LENS_X, 0, -1)))
        s = s.cut(Part.makeCone(LENS_HOLE / 2 + FRONT_CHAMFER + 0.5, LENS_HOLE / 2, FRONT_CHAMFER + 0.5,
                                V(LENS_X, 0, -0.5)))
        s = s.cut(Part.makeCylinder(LED_HOLE / 2, 20, V(LED_X, LED_Y, -1)))       # flash LED window
        # cone: widens towards the front face so the plate edge does not shade the light
        s = s.cut(Part.makeCone(LED_HOLE / 2 + LED_CONE, LED_HOLE / 2, BASE_T + 0.01, V(LED_X, LED_Y, -0.005)))
    s = s.removeSplitter()
    assert s.isValid(), "invalid shape"
    assert len(s.Solids) == 1, "solids=%d" % len(s.Solids)
    return s


def board_dummy():
    pcb = Part.makeBox(PCB_L, PCB_W, PCB_T, V(-PCB_L / 2, -PCB_W / 2, PCB_Z))
    lens = Part.makeCylinder(LENS_D / 2, LENS_H, V(LENS_X, 0, PCB_Z - LENS_H))
    cam = Part.makeBox(CAM_BASE, CAM_BASE, LENS_H * 0.74,
                       V(LENS_X - CAM_BASE / 2, -CAM_BASE / 2, PCB_Z - LENS_H * 0.74))
    sd = Part.makeBox(14, 14, SD_H, V(PCB_L / 2 - 1.4 - 14, -7, PCB_Z - SD_H))
    led = Part.makeBox(3.0, 3.0, 0.8, V(LED_X - 1.5, LED_Y - 1.5, PCB_Z - 0.8))
    hdr = [Part.makeBox(20.3, 2.5, 8.5, V(PCB_L / 2 - 3.3 - 20.3, sy * (PCB_W / 2 - 2.07) - 1.25, BACK_Z))
           for sy in (1, -1)]
    return pcb, Part.makeCompound([lens, cam, sd, led] + hdr)


# ---- crude PNG render: shaded SVG of mesh facets (iso view) + headless Edge ----------
def render_png(shapes_colors, png, title):
    import subprocess
    az, el = math.radians(-35), math.radians(32)
    def proj(p):
        x1 = p.x * math.cos(az) - p.y * math.sin(az)
        y1 = p.x * math.sin(az) + p.y * math.cos(az)
        return x1, -(p.z * math.cos(el) + y1 * math.sin(el)), -y1 * math.cos(el) + p.z * math.sin(el)
    view = V(math.sin(az) * 0, 0, 0)
    tris = []
    for shp, col in shapes_colors:
        m = MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.1, AngularDeflection=0.3)
        for f in m.Facets:
            P = [V(*p) for p in f.Points]
            nrm = (P[1] - P[0]).cross(P[2] - P[0])
            if nrm.Length < 1e-9:
                continue
            nrm.normalize()
            q = [proj(p) for p in P]
            # facing test in screen space
            a = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0])
            if a >= 0:
                continue
            light = V(-0.4, -0.6, 0.7); light.normalize()
            k = 0.35 + 0.65 * max(0, nrm.dot(light))
            depth = sum(t[2] for t in q) / 3
            tris.append((depth, q, tuple(int(c * k) for c in col)))
    tris.sort(key=lambda t: t[0])
    xs = [p[0] for t in tris for p in t[1]]; ys = [p[1] for t in tris for p in t[1]]
    sc = 760 / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = min(xs), min(ys)
    W = int((max(xs) - ox) * sc) + 40; H = int((max(ys) - oy) * sc) + 70
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><rect width="100%%" height="100%%" fill="#f4f4f4"/>' % (W, H),
           '<text x="10" y="22" font-family="Arial" font-size="16">%s</text>' % title]
    for _, q, c in tris:
        pts = " ".join("%.1f,%.1f" % ((p[0] - ox) * sc + 20, (p[1] - oy) * sc + 50) for p in q)
        out.append('<polygon points="%s" fill="rgb%s" stroke="rgb%s" stroke-width="0.4"/>' % (pts, str(c), str(c)))
    out.append("</svg>")
    svg = png[:-4] + ".svg"
    open(svg, "w").write("\n".join(out))
    edge = r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
    if os.path.exists(edge):
        subprocess.run([edge, "--headless", "--disable-gpu", "--screenshot=" + png.replace("/", "\\"),
                        "--window-size=%d,%d" % (W, H), "file:///" + svg], timeout=60,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def save(shape, stage, with_board=False):
    n = STAGES.index(stage) + 1
    os.makedirs(STG, exist_ok=True)
    doc = App.newDocument("camera_mount")
    o = doc.addObject("Part::Feature", "camera_mount"); o.Shape = shape
    objs = [o]
    if with_board:
        pcb, comps = board_dummy()
        b = doc.addObject("Part::Feature", "esp32cam_pcb_dummy"); b.Shape = pcb
        c = doc.addObject("Part::Feature", "esp32cam_parts_dummy"); c.Shape = comps
        objs += [b, c]
    doc.recompute()
    for ob in doc.Objects:
        ob.Visibility = True
    base = STG + "%02d-%s" % (n, stage)
    doc.saveAs(base + ".FCStd")
    MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.1).write(base + ".stl")
    sc = [(shape, (90, 140, 200))]
    if with_board:
        sc += [(objs[1].Shape, (30, 120, 40)), (objs[2].Shape, (60, 60, 60))]
    render_png(sc, base + ".png", "camera-mount stage %02d %s" % (n, stage))
    if stage == "verify":
        doc.saveAs(OUT + "camera-mount.FCStd")
        Part.export([o], OUT + "camera-mount.step")
        MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.1).write(OUT + "camera-mount.stl")
        try:
            Mesh.export([o], OUT + "camera-mount.3mf")
        except Exception as e:
            print("3mf export failed:", e)
    App.closeDocument(doc.Name)


def verify():
    """Reload the exported STL and check it against the spec."""
    m = Mesh.Mesh(OUT + "camera-mount.stl")
    sh = Part.Shape(); sh.makeShapeFromMesh(m.Topology, 0.05)
    sol = Part.makeSolid(sh).removeSplitter()
    bb = m.BoundBox
    print("VERIFY stl bbox %.2f x %.2f x %.2f  zmin %.3f  vol %.1f  mesh solid %s  components %d  solid valid %s"
          % (bb.XLength, bb.YLength, bb.ZLength, bb.ZMin, m.Volume, m.isSolid(), m.countComponents(), sol.isValid()))
    def probe(x, y, z):
        return sol.isInside(V(x, y, z), 0.01, True)
    # lens hole: free at centre, free at radius 3.9, solid at 4.2 (z = 0.8, in the thin plate under the relief)
    for r, exp in ((0, False), (3.9, False), (4.3, True)):
        print("  lens hole r=%.1f at (LENS_X+r,0,0.8): solid=%s expect %s" % (r, probe(LENS_X + r, 0, 0.8), exp))
    # hole centre vs pocket: find hole edges on the x axis at z=0.8
    xs = [x / 50 for x in range(0, 1200)]
    free = [x for x in xs if not probe(x, 0, 0.8)]
    print("  hole x-span at y=0: %.2f .. %.2f -> centre %.2f (spec %.2f = %.2f from +X board edge)"
          % (min(free), max(free), (min(free) + max(free)) / 2, LENS_X, PCB_L / 2 - (min(free) + max(free)) / 2))
    ys = [y / 50 - 12 for y in range(0, 1200)]
    fy = [y for y in ys if not probe(LENS_X, y, 0.8)]
    print("  hole y-span: %.2f .. %.2f -> centre %.2f (spec 0 = 13.5 from long edge)" % (min(fy), max(fy), (min(fy) + max(fy)) / 2))
    # pocket inner length between hook faces at z = BACK_Z - 0.5 (y in the hook band)
    yh = PW / 2 - ARM_FREE + LIP_LEN / 2          # middle of the lip
    xr = [x / 50 for x in range(800, 1300)]
    hx = min(x for x in xr if probe(x, yh, BACK_Z - 0.5))
    print("  hook inner face at x=%.2f (pocket half %.2f), board half %.2f -> clearance/side %.2f" % (hx, PL / 2, PCB_L / 2, hx - PCB_L / 2))
    # hook catch: solid lip at HOOK_Z+0.1 over the board (x = PL/2-0.3), free under it at BACK_Z..HOOK_Z
    print("  hook lip solid at z=%.2f x=%.2f: %s ; free at z=%.2f: %s" % (HOOK_Z + 0.1, PL / 2 - 0.3, probe(PL / 2 - 0.3, yh, HOOK_Z + 0.1),
          BACK_Z - 0.05, not probe(PL / 2 - 0.3, yh, BACK_Z - 0.05)))
    zs = [z / 100 for z in range(0, 1100)]
    zl = [z for z in zs if probe(PL / 2 - 0.3, yh, z) and z > BASE_T + 1]
    print("  lip z-range %.2f..%.2f ; PCB back face %.2f -> gap %.2f (spec PCB_T+0.3 = %.2f under hook from PCB face)"
          % (min(zl), max(zl), BACK_Z, min(zl) - BACK_Z, min(zl) - PCB_Z))
    # ledge top = PCB camera face
    zt = max(z for z in zs if probe(PL / 2 - 0.5, 0, z))
    print("  ledge top z=%.2f (PCB_Z %.2f); arm free (not fused to ledge) at x=PL/2-0.1,yh,z=5: solid=%s"
          % (zt, PCB_Z, probe(PL / 2 - 0.1, yh, 5.0)))
    # clash: board dummy vs part
    pcb, comps = board_dummy()
    for nm, s in (("pcb", pcb), ("components", comps)):
        print("  clash %s vs mount: %.4f mm3" % (nm, s.common(sol).Volume))
    # component gap to plate: camera base bottom vs relief floor, SD can vs plate top
    print("  camera holder bottom z=%.2f vs relief floor z=%.2f ; SD can bottom z=%.2f vs plate top %.2f ; lens tip z=%.2f (front 0)"
          % (PCB_Z - LENS_H * 0.74, BASE_T - RELIEF_D, PCB_Z - SD_H, BASE_T, PCB_Z - LENS_H))
    print("  LED hole at (%.2f,%.2f): free=%s ; LED %.1f from -X edge, %.1f from +Y edge" % (LED_X, LED_Y,
          not probe(LED_X, LED_Y, 0.8), LED_FROM_SHORT, LED_FROM_LONG))
    L = ARM_FREE - GUSSET / 2
    eps = 1.5 * HOOK_T * HOOK_O / L ** 2
    print("  lying arm free length ~%.2f, in-layer strain at full deflection %.2f %%" % (L, eps * 100))
    # arm must be free of the base under the tip (it flexes) and of the ledge
    print("  free under arm tip (x=PL/2+0.7, y=%.2f, z=%.2f): %s" % (yh, BASE_T + 1, not probe(PL / 2 + HOOK_T / 2, yh, BASE_T + 1)))


if __name__ in ("__main__", "camera-mount"):
    last = int(os.environ.get("STAGE", "5"))
    for i, st in enumerate(STAGES[:last]):
        shp = build(st)
        save(shp, st, with_board=(st == "verify"))
        bb = shp.BoundBox
        print("RESULT stage %d %-8s bbox %.2f x %.2f x %.2f  vol %.1f" % (i + 1, st, bb.XLength, bb.YLength, bb.ZLength, shp.Volume))
    print("LENS_X %.2f  PCB_Z %.2f  BACK_Z %.2f  HOOK_Z %.2f  lens tip z %.2f" % (LENS_X, PCB_Z, BACK_Z, HOOK_Z, PCB_Z - LENS_H))
    if last >= 5:
        verify()
