# -*- coding: utf-8 -*-
# WALL-E drive pulley (track drive wheel) — HTD 5M, 32T, free-spinning on printed BUSHING
# (OD 7.0 / ID 4.3) on an M4 bolt. The ORIGINAL "GEAR BIG NEW" (separate, already printed) is
# screwed onto a raised pad on the wheel's inner face with 2 self-tap screws at r = 10.
# Headless:  "/c/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" scripts/parts/drive-pulley.py
#
# Coordinate system / print orientation (exported as-is):
#   Z = wheel axis. z = 0 is the OUTER face (outer flange) on the bed; then teeth; then the INNER
#   flange with a 45 deg conical underside; then the Ø26 x 0.5 gear pad on top (pad face = inner-most plane).
import math, os
import FreeCAD as App
import Part, MeshPart

PART = "drive-pulley"
PROJ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(PROJ, "output", PART)

# ---------------- Belt (A1/A2/A3 — HTD 5M confirmed by user: Lp 270, outer 275) ----------------
BELT_PITCH   = 5.0      # mm HTD 5M
TEETH        = 32       # parameter: tooth count (original gear reduction kept)
PLD          = 0.5715   # mm HTD 5M pitch-line differential
GROOVE_DEPTH = 2.06     # mm HTD 5M nominal groove depth
GROOVE_R     = 1.49     # mm HTD 5M groove arc radius
PRINT_CLR    = 0.15     # mm added to groove radius & depth (FDM)

# ---------------- Derived tooth geometry (calc) ----------------
PD   = TEETH * BELT_PITCH / math.pi          # 50.930 for 32T
OD   = PD - 2 * PLD                          # 49.787
R_OD = OD / 2
G_R  = GROOVE_R + PRINT_CLR
G_D  = GROOVE_DEPTH + PRINT_CLR
G_CENTER = R_OD - G_D + G_R
R_ROOT = R_OD - G_D

# ---------------- Axial layout / flanges ----------------
FLANGE_T      = 1.2     # mm rim thickness, both flanges
TOOTH_W       = 13.0    # mm toothed width: belt 12 mm (user) + 1
# Belt is the track: flanges stay below the belt back (back is 0.80 mm above pitch line).
FLANGE_OVER_PD = 0.4    # mm, flange OD = PD + 0.4 (user/coordinator)
R_FL          = PD / 2 + FLANGE_OVER_PD / 2          # 0.77 mm above tooth tips
FL_CHAMFER    = 0.5 if (R_FL - 0.5) > R_OD + 0.1 else 0.3   # 45deg inner rim chamfer, bed flange
TOP_CONE      = R_FL - R_OD   # 45deg underside cone of outer flange (support-free)
Z_T0 = FLANGE_T
Z_T1 = Z_T0 + TOOTH_W
Z_TOP = Z_T1 + TOP_CONE + FLANGE_T    # total axial length

# ---------------- Bearing: printed BUSHING OD 7.0 on M4 ----------------
BORE_D = 7.3            # mm straight through (bushing OD 7.0 + 0.3 sliding)
HUB_D  = 13.0           # mm solid hub

# ---------------- Gear interface: ORIGINAL "GEAR BIG NEW" stays a SEPARATE part ----------------
# Measured on input/original-stl/drive/GEAR BIG NEW.obj.stl: Ø44.9 x 3.03, bore Ø7.46,
# 2 x Ø2.3 holes with centres at r = 10.00, 180 deg apart. Screwed onto the pad with 2 self-tappers.
PAD_D        = 26.0     # mm raised gear pad on the inner face (gear sits on it)
PAD_H        = 0.5      # mm -> TT small gear (reaches r = 20.4 in the gear plane) clears inner flange by 0.5
PILOT_R      = 10.0     # mm (measured on gear STL)
PILOT_D      = 1.9      # mm pilot for M2 / M2.2 self-tap (as original WHEEL BACK)
PILOT_DEPTH  = 8.0      # mm from the pad face
PILOT_ANG    = (0.0, 180.0)
PILOT_WALL   = 2.5      # mm min material around pilots

# ---------------- Lightweight structure: rim + web + hub (print-efficient) ----------------
RIM_T        = 2.0      # mm ring material under the tooth roots (full height)
R_RIM_IN     = R_ROOT - RIM_T
WEB_T        = 2.0      # mm single web disc at the bed side (outer face, z 0..WEB_T)
R_HUB        = PAD_D / 2                # 13.0: hub ring Ø7.3..Ø26 over full height (carries pad + pilots)
SPOKES       = 5
SPOKE_W      = 5.0      # mm min spoke width (parallel-sided)
WIN_FILLET   = 2.0      # mm window corner radii
SPOKE_ANG0   = 90.0     # deg, first spoke direction
HUB_CONED    = True     # True: Ø26 only where needed (pad + pilot zone), 45deg cone down to a
                        #   Ø13 tube at the web; False: Ø26 over full height (coordinator baseline)
HUB_CAVITY   = True     # closed internal void in the hub, all walls >= HUB_WALL
HUB_WALL     = 1.6      # mm min wall to bore, outer hub surface, pad face and around pilots
HUB_TUBE_R   = 6.5      # mm tube radius below the cone (bore wall 2.85)
# Hub hollowing r 5.5..8 rejected: pilot (r=10, Ø1.9) wall would be 1.05 < 1.6 mm -> hub solid.

def V(x, y, z=0): return App.Vector(x, y, z)

def revolve_profile(pts):
    w = Part.makePolygon([V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])])
    return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), 360)

body = revolve_profile([
    (0, 0), (R_FL, 0), (R_FL, Z_T0 - FL_CHAMFER), (R_FL - FL_CHAMFER, Z_T0),
    (R_OD, Z_T0), (R_OD, Z_T1), (R_FL, Z_T1 + TOP_CONE), (R_FL, Z_TOP), (0, Z_TOP)])

grooves = [Part.makeCylinder(G_R, TOOTH_W, V(G_CENTER * math.cos(a), G_CENTER * math.sin(a), Z_T0))
           for a in (2 * math.pi * i / TEETH for i in range(TEETH))]
shape = body.cut(Part.makeCompound(grooves))

# --- gear pad on the inner face (top in print orientation) ---
shape = shape.fuse(Part.makeCylinder(PAD_D / 2, PAD_H, V(0, 0, Z_TOP)))
Z_PAD = Z_TOP + PAD_H                       # pad face = inner-most plane, total length

SOLID_WHEEL = True      # user: belt tension twisted the thin web -> fully solid disc (no windows, annulus, hub cone)
if SOLID_WHEEL:
    HUB_CONED = False
cuts = [Part.makeCylinder(BORE_D / 2, Z_PAD + 1, V(0, 0, -0.5))]
for d in PILOT_ANG:
    a = math.radians(d)
    cuts.append(Part.makeCylinder(PILOT_D / 2, PILOT_DEPTH + 0.5,
                                  V(PILOT_R * math.cos(a), PILOT_R * math.sin(a), Z_PAD - PILOT_DEPTH)))
assert PILOT_R + PILOT_D / 2 + 1.6 <= R_HUB
if HUB_CONED:
    z_full = Z_PAD - PILOT_DEPTH - 0.5          # Ø26 section starts 0.5 below pilot bottoms
    z_cone0 = max(WEB_T, z_full - (R_HUB - HUB_TUBE_R))   # 45deg cone from tube to Ø26
    r_tube = R_HUB - (z_full - z_cone0)
    assert r_tube - BORE_D / 2 >= 2.0, "hub tube wall < 2 mm"
    # remove hub material outside the cone/tube profile, between web top and z_full
    cuts.append(revolve_profile([(r_tube, WEB_T), (R_HUB + 0.01, WEB_T), (R_HUB + 0.01, z_full),
                                 (R_HUB, z_full), (r_tube, z_cone0)]))
    if HUB_CAVITY:
        r_i = BORE_D / 2 + HUB_WALL                 # 5.25
        r_o = R_HUB - HUB_WALL                      # 11.4
        z_c = Z_PAD - HUB_WALL                      # ceiling (bridge under pad, width r_o-r_i)
        off = HUB_WALL * math.sqrt(2)               # 45deg cone offset (vertical)
        z_at = lambda r: r - r_tube + z_cone0 + off # inner offset of the outer 45deg cone
        z_lo = max(z_at(r_i), WEB_T + HUB_WALL)
        r_lo = r_i + (z_lo - z_at(r_i))             # where the floor plane meets the 45deg floor cone
        cav = revolve_profile([(r_i, z_lo), (r_i, z_c), (r_o, z_c), (r_o, z_at(r_o)), (r_lo, z_lo)])
        for d in PILOT_ANG:                         # keep solid bosses around the pilot holes
            a = math.radians(d)
            cav = cav.cut(Part.makeCylinder(PILOT_D / 2 + HUB_WALL, Z_PAD,
                                            V(PILOT_R * math.cos(a), PILOT_R * math.sin(a), 0)))
        cuts.append(cav)
        print(f"hub cavity r {r_i:.2f}..{r_o:.2f}, z {z_lo:.2f}..{z_c:.2f}, vol {cav.Volume:.0f} mm3")
    print(f"coned hub: tube R{r_tube:.2f} at z {WEB_T}..{z_cone0:.2f}, 45deg cone to R{R_HUB} at z {z_full:.2f}")

# open annulus between hub and rim above the web
if not SOLID_WHEEL:
  cuts.append(Part.makeCylinder(R_RIM_IN, Z_TOP + 1, V(0, 0, WEB_T)).cut(
            Part.makeCylinder(R_HUB, Z_TOP + 2, V(0, 0, WEB_T - 0.5))))

# 5 windows through the web: annulus minus parallel-sided spokes, vertical corners filleted
SPOKES = 0 if SOLID_WHEEL else SPOKES
win_h = WEB_T + 1.0
ann = Part.makeCylinder(R_RIM_IN, win_h, V(0, 0, -0.5)).cut(Part.makeCylinder(R_HUB, win_h + 1, V(0, 0, -1)))
spokes = []
for k in range(max(SPOKES, 1)):
    b = Part.makeBox(R_RIM_IN + 5, SPOKE_W, win_h + 2, V(0, -SPOKE_W / 2, -1))
    b.rotate(V(0, 0, 0), V(0, 0, 1), SPOKE_ANG0 + 360.0 * k / max(SPOKES, 1))
    spokes.append(b)
wins = ann.cut(Part.makeCompound(spokes))
for w in (wins.Solids if SPOKES else []):
    vert = [e for e in w.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > win_h - 1e-3]
    cuts.append(w.makeFillet(WIN_FILLET, vert))
assert SOLID_WHEEL or len(wins.Solids) == SPOKES
shape = shape.cut(Part.makeCompound(cuts))

shape = shape.removeSplitter()
assert len(shape.Solids) == 1, f"expected 1 solid, got {len(shape.Solids)}"
shape = shape.Solids[0]
assert shape.isValid(), "shape invalid"

os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("DrivePulley")
obj = doc.addObject("Part::Feature", "DrivePulley")
obj.Shape = shape
doc.recompute()
for o in doc.Objects:
    if hasattr(o, "Visibility"): o.Visibility = True
doc.saveAs(os.path.join(OUT, PART + ".FCStd"))
Part.export([obj], os.path.join(OUT, PART + ".step"))
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.2, Relative=False)
mesh.write(os.path.join(OUT, PART + ".stl"))
try:
    mesh.write(os.path.join(OUT, PART + ".3mf")); print("3MF OK")
except Exception as e:
    print("3MF export failed:", e)
print(f"total L={Z_PAD:.3f}; pad face -> belt centre = {Z_PAD - (Z_T0 + TOOTH_W/2):.3f}")
print(f"PD={PD:.3f} OD={OD:.3f} R_root={R_ROOT:.3f} flangeOD={2*R_FL:.3f} rim_in_D={2*R_RIM_IN:.3f} hubD={2*R_HUB}")
print("bbox", shape.BoundBox, "vol", round(shape.Volume, 2))
