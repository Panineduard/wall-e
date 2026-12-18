# -*- coding: utf-8 -*-
# WALL-E lower body - ONE monolithic printed chassis: both side plates (all drive / idler / TT
# features of scripts/parts/side-plate.py), deck with bosses / L298N posts / battery cradle /
# TTGO rails, full-width front wall (LED holder) and full-width rear wall (switch cut-out).
# No gaps: plate tops = deck top along the full length, walls fused to plates and deck.
# Bottom stays OPEN between the plates (motors, L298N, capacitor go in from below).
#
# Run headless:  "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" lower-body.py
# Frame = layout_v6 assembly frame: x front->rear, y left->right, z up, z=0 ground.
# FCStd / STEP in ASSEMBLY coordinates; STL / 3MF in PRINT orientation: UPSIDE DOWN, the flat deck top
# (z 42.02) on the bed (rotated 180 deg about x), support-free. Print 'up' = assembly -z, so:
#  - horizontal HOLES get their teardrop point toward assembly -z (their print ceiling is the assembly-bottom side),
#  - horizontal BOSSES/PADS get their teardrop toward assembly +z (their print underside faces the deck/bed).
import math, os
import FreeCAD as App
import Part, Mesh, MeshPart
from FreeCAD import Vector as V

OUT = "D:/Arduino/wall-e/3d/output/lower-body"
SIDE_STEP = "D:/Arduino/wall-e/3d/output/side-plate/side-plate-left.step"   # reference only
NAME = "lower-body"

# =====================================================================================
# layout (calc, identical formulas to scripts/layout_v6.py and scripts/parts/side-plate.py)
# =====================================================================================
PL, W_IN = 3.0, 92.0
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
TT_L, TT_T, TT_H, TT_SX = 70.0, 18.8, 22.5, 11.0
GEAR_C = 31.1
XS, ZS = XD + GEAR_C, ZD
DECK_T = 3.0
DECK_RAISE = 4.0                       # user: L298N hung 3 mm below the body bottom -> deck + 4 (L298N bottom z 10)
DECK_Z = ZS + TT_H / 2 + 1.5 + DECK_RAISE   # deck underside 43.02 (calc)
ZT = DECK_Z + DECK_T                   # deck top 42.02 (calc) = plate top now
GX = XS - (TT_L - TT_SX)               # TT can front x -27.9
TT_X1 = GX + TT_L
X0_LAYOUT = min(XD - PD1 / 2 - 2.0, GX - 3.0)   # -30.9 layout_v6 deck front (absolute refs keep this)
LED_GAP_CAN, LED_DEPTH, FW_T = 1.0, 8.0, 2.5     # can gap 1, LEDs 7 + PCB 1, front wall 2.5 (coordinator)
X0 = round(GX - LED_GAP_CAN - LED_DEPTH - FW_T, 3)  # -39.4 new front (user change: longer at the front)
X1 = XI + PD2 / 2 + 2.0                # 85.47
YC = PL + W_IN / 2                     # 49
Y_TOT = 2 * PL + W_IN                  # 98

# reference boxes (layout_v6)
DRV = (43.0, 43.0, 27.0)               # L298N
CAP = (35.0, 19.0, 19.0)
SW = (20.0, 12.0, 20.0)                # rocker switch (y, z, x depth)
BAT = (73.0, 45.0, 45.0)
TTGO = (60.0, 26.0, 12.0)

# =====================================================================================
# side plate (copied from side-plate.py - SAME feature values; only outline top changed)
# =====================================================================================
Z_BOT = 9.0                            # flat bottom edge = print bed (side-plate.py)
CHAMFER = 6.0                          # 45-deg bottom chamfer, rear AND front corners (side-plate.py), full width
AXLE_D = 4.4
SHAFT_D = 8.0                                  # clears the raised shaft collar (~7) of the gearbox
TT_HOLE_D, TT_HOLE_ALONG, TT_HOLE_ACROSS = 3.4, 20.6, 8.75   # issue4.png: real shaft 1.5 further from the holes than 19.1   # motor photos: holes 19.1 from the shaft (toward the can), 17.5 apart
TT_CSK_D = 6.8
TT_CB_D, TT_CB_DEPTH = 6.4, 1.8                # counterbore for the motor M3 pan heads on the plate outer face (user)
TT_COUNTERSINK = False                         # holes at r 19 clear the small gear (r 10.7); pan heads <= 3 mm clear the big gear (d 3.37)
TT_RELIEF_ALONG, TT_RELIEF_L, TT_RELIEF_W = 19.12, 5.93, 7.0
TT_RELIEF = True
TT_STUD_ALONG, TT_STUD_HOLE_D = 12.0, 6.3       # 10.5 + 1.5 (issue4.png)          # locating stud d~4.5 between shaft and holes (motor1/3.jpg)
SLOT_TRAVEL, SLOT_W = 4.0, 4.4
NUT_AF, NUT_DEPTH = 7.2, 3.4
DRV_NUT_DEPTH = 1.8                            # (unused: inner nut trap replaced by a countersink)
DRV_NUT_POCKET, DRV_NUT_POCKET_D = True, 2.4   # full 3 mm plate: low nut 2.2 flush, 0.6 floor clamped against the big washer
DRV_WASHER_D = 20.0                            # load-spreading washer outside (clamped: bushing -> washer -> plate -> nut)
AXLE_CAP = (10.0, 6.0)                         # axle below the motor: bolt ~35.5 -> cap 5 so the nut (inside, on the plate) is fully engaged
AXLE_DROP = 16.26                              # user: drive axle BELOW the motor (bolt/nut clear of the can): axle and idler
                                               # dropped 16.26 on the plates, drive axle moved +x along the 31.1 gear circle
PLATE_DX = 0.0                                 # (axle/slot shift not used: user prefers moving the motor bolt holes)
_OLD_DX = 1.5                                 # issue4.png: the real TT shaft sits 1.5 toward the rear of the printed d8 hole
                                               # (screws + stud fit) -> on the PLATES shift shaft hole, drive axle and idler slot +1.5
DOUBLER = None   # was (-36.0, 7.2, 12.0, 44.5, 3.0, 4.0): not needed with the axle below the motor
_OLD_DOUBLER = (-36.0, 7.2, 12.0, 44.5, 3.0, 4.0)    # outer doubler plate x0, x1, z0, z1, thickness, corner r (user: not strong enough):
                                               # replaces the d20 washer; under the big gear (d 3.37); clamped by the axle bolt +
                                               # the rail screws at x -33 / -5 (the -5 head sunk in a counterbore: inside the gear radius) + glue
DOUBLER_LOW = (-31.05, 21.0, 5.4)              # extra self-tap 3.0x10 at the doubler's lower front: boss d5.4 y 3..10 on the plate
                                               # (x -33.75..-28.35: between the mic tube -33.9 and the TT can -27.9), merges with the post
WASHER_NUT_D = 1.8                             # hex recess in the washer's plate side: low nut 2.2 sits y -1.2..1.0 (clip at 1.5)   # low M4 nut 2.2: pocket 1.4 below the 1 mm seat relief -> 0.2 under the motor face, 0.6 floor
DRV_CSK_D = 8.4                                # M4 countersunk head d8 -> 0.2 below the inner face, cone depth 2.0
PAD_T, PAD_R = 3.0, 8.2
DRV_BOSS_D, DRV_BOSS_H = 12.0, 3.0
DRV_CB_D = 7.2
TEARDROP = False                                # user: no teardrop shapes anywhere (bosses/pads round)
# lightening: ONE plain rectangular window per plate like original BODY LEFT (user change; replaces diamond)
WIN_L, WIN_H, WIN_R = 12.4, 23.4, 1.0  # original body cut-out 23.4 x 12.4, R1 - turned UPRIGHT so its print
                                       # ceiling is a 12.4 bridge (23.4 would exceed the 20 mm bridge limit)
PLATE_WINDOW = False                   # user: no purpose -> solid side plates (window only saved ~1 g)
WIN_C = (-21.0, 25.5)                  # under the TT can: x -27.2..-14.8, z 13.8..37.2 (>=4.8 to every edge/hole)
HOLE_TEAR = False                      # user: all holes ROUND (was teardrop points (assembly -z) on axle d4.4, CB d7.2, shaft d7, idler slot
U_BELT = V(XI - XD, 0, ZI - ZD).normalize()

# =====================================================================================
# deck (layout_v6)
# =====================================================================================
BOSS_IN = 4.0                                  # upper-part screw positions y = 7 / 91 (layout_v6)
M3_CLR = 3.4                                   # M3 clearance through the flat deck
NUT_M3_AF, NUT_M3_DEPTH = 5.7, 2.6             # M3 hex nut trap from the boss underside (coordinator)
NB_D, NB_H = 10.0, 3.0                         # nut boss d10 hanging 3 mm under the deck
MOTOR_CL = 0.4                                 # nut bosses trimmed to keep 0.4 mm from the TT motor / capacitor boxes
GROOVE_W, GROOVE_D, GROOVE_L = 0.8, 0.6, 8.0   # battery footprint corner marks on the deck top (bed face)
DRV_HOLE, DRV_POST_H, DRV_POST_D, DRV_POST_HOLE_D = 37.0, 6.0, 7.0, 2.5   # L298N on 4 self-tap 3.0 x 10 pan-head screws
DRV_PCB_T, DRV_SCREW_L = 1.6, 10.0
DRV_PILOT = DRV_SCREW_L - DRV_PCB_T + 0.2      # 8.6 blind: post 6 + 2.6 into the 3 mm deck (0.4 skin on top)
X_DRV = GX + 6                                 # L298N front x (layout)
BAT_X, BAT_Y, BAT_CL, BAT_WALL, BAT_WALL_H = X0_LAYOUT + 22, PL + 7, 0.6, 2.0, 8.0
ZIP_W, ZIP_T, ZIP_FX = 5.0, 2.5, (0.15, 0.40)   # 0.40 (was 0.48): clear of the TTGO clip base (coordinator)
TT_X, TT_Y = X1 - 1.0 - TTGO[0], BAT_Y + BAT[1] + 5.5
TTGO_CLIP = [(TT_X + 10, TT_Y + 11), (TT_X + 25, TT_Y + 11)]   # y +11 (not +13): boss clears cap (y<=66.5) and TT_R
                                                                # (y>=76.2); 2nd at +25 (not +45): clears speaker column

# =====================================================================================
# walls (spec)
# =====================================================================================
LED_HOLDER = False                             # user: only the LED holes in the front wall, no board ribs / snap arms
LED_N, LED_PITCH, LED_D = 10, 5.5, 3.2   # 3 mm LEDs (5.5 pitch rules out 5 mm LEDs)
LED_PCB = (60.0, 20.0, 1.0)                    # y, z, thickness
LED_PCB_Z0 = 14.0                              # board z 14..34 in the front skirt (coordinator)
LED_Z = LED_PCB_Z0 + LED_PCB[1] - 4.0          # z 30: LED row 4 mm below the board TOP edge (photo IMG_2575)
LED_BODY = 7.0                                 # LED height above PCB incl. body (spec)
LED_INSERT = 1.0                               # assumed: LED tips enter the d3.2 holes 1 mm (centring)
PCB_FRONT = X0 + FW_T + LED_BODY - LED_INSERT  # PCB LED-side face x -30.9, rear face -29.9 (cans at -27.9)
CLIP_CL = 0.15                                 # per side -> 0.3 fit for the PCB
CLIP_OV = 2.0                                  # rib / ledge reach 2.0 mm in from the board end (assumed free edge)
RIB_GAP = 0.4                                  # rib/ledge stop 0.4 short of the board end -> 0.55 slot to the arm
ARM_T = 1.2                                    # snap arm thickness (y), flexes outward in y
HOOK_OV = 0.6                                  # hook nose overlap on the PCB rear face (strain ~1.4 % PLA)
HOOK_X = 1.2                                   # nose length along x (ramp 0.6 over 1.2 -> lead-in)
RIB_Z0 = LED_PCB_Z0                            # front ribs (LED side) z 12..deck underside
ARM_X0 = -32.5                                 # snap arm hangs from the deck underside, x -32.5..-28.55, free of the wall
ARM_Z0 = 13.0                                  # arm free (lower) end
RW_T, RW_Z0 = 2.5, 20.0                        # rear wall x X1-2.5..X1, z 20..deck                        # rear wall x X1-2.5..X1, z 20..deck
SW_TOP_GAP = 3.0                               # switch cut-out top edge below deck underside
CHG_YC, CHG_ZC, CHG_D = 11.5, 30.0, 8.0           # charging jack hole (panel DC jack, M8) in the rear wall, left of the OLED
CHG_KEEP_R, CHG_KEEP_L = 5.8, 16.0             # jack nut / body keep-out inside the wall
SW_YC = 74.0                                   # rocker switch cut-out centre y (coordinator: y 64..84)
# ---- 0.91" I2C OLED (SSD1306 128x32) on the rear wall inner face (coordinator)
OLED_YC, OLED_ZC = 41.0, 33.0                  # OLED strip (user: PCB 38 x 11.5) centre: between DC jack and switch
# OLED sits in a separate COVER outside the rear wall (oled-cover.py): bottom lip hooks under the wall edge (z 20),
# 2 self-tap 3.0x10 screws at the top into bosses that merge with the deck (user: old snap mount unclear)
OLED_COVER = True
# bottom cover (bottom-cover.py, user): 2 mm plate under z 9, 4 x self-tap 3.0x10 from below into posts on the
# side-plate inner faces (front pair between the mic tube and the TT cans, rear pair behind the TT gearbox tab)
BOTTOM_COVER = True
# ---- SPLIT (user): centre (deck + front/rear walls, printed deck-down) + 2 side plates (printed flat on the outer
# face) + drive washer (the old outer boss). Each plate screws to a rail under the deck edge of the centre with
# self-tap 3.0x10 pan-head screws from outside (heads <= 3 mm clear the big gear at d 3.37).
SPLIT = True
RAIL_W, RAIL_Z0 = 8.0, 38.5                    # rail y PL..PL+8 under the deck, z 38.5..deck (TT top 37.5)
RAIL_SCREWS_X = [-33.0, -5.0, 25.0, 52.0, 78.0]
RAIL_SCREW_Z = 40.75
RAIL_PILOT_D, RAIL_PILOT_L = 2.5, 7.5
# motor seat relief on the plate inner face (user: motor would not sit flat): 1 mm pocket under the TT can and the
# gearbox screw head; the gearbox face only touches around the shaft / stud / mounting holes
TT_SEAT_RELIEF, TT_SEAT_DEPTH = True, 1.0
TT_CLIP_RELIEF = True                          # motor4.png: the clear can holder stands 1.5 proud of the gearbox face from
TT_CLIP_FROM_END, TT_CLIP_D = 43.0, 2.3         # 43 mm from the gearbox end -> 1.8 pocket (0.3 clear), plate 1.2 there
TT_CAN_RELIEF = False                          # big pocket under the can dropped: it thinned the plate at the drive axle
                                               # (the 'not flat' cause was the axle nut, now in its pocket)
TT_SEAT_X1 = XS - TT_HOLE_ALONG - 3.5          # pocket from the can end to 3.5 before the mounting holes
TT_SCREW_RELIEF = [(XS - 24.0, ZS + s * 5.2) for s in (1, -1)]   # moved with the motor (+1.5)   # gearbox screw head (photo motor3), d6
BC_POST_X = [(-33.4, -28.4), (46.5, 53.5)]     # x ranges of the posts
BC_POST_D, BC_POST_H, BC_PILOT_D, BC_PILOT_L = 7.0, 9.0, 2.5, 8.5   # depth from the plate face, height above z 9
OLED_OPEN = (37.0, 9.5)                        # wall opening y x z: 0.5 end rims, 1 mm z rims hold the PCB back;
                                               # both ends open nearly to the PCB ends -> the header pins pass on either side
OLED_OPEN_Z = (OLED_ZC - OLED_OPEN[1] / 2, OLED_ZC + OLED_OPEN[1] / 2)
OLED_SCREWS = [(OLED_YC - 19.0, 42.5), (OLED_YC + 19.0, 42.5)]   # (y, z); right boss clears the wire slot end
OLED_BOSS_D, OLED_BOSS_L, OLED_PILOT_D, OLED_PILOT_L = 7.0, 3.9, 2.5, 6.4
OLED_WIN = (25.0, 8.0)                         # window y x z through the wall, 0.5 x 45 outside chamfer
OLED_POCKET = (39.5, 12.6)                     # PCB pocket y x z (PCB 38 x 12, vendors 35.8..39)
OLED_HDR = 3.0                                 # extra pocket length on the LEFT (-y) end for the 4-pin header
OLED_RECESS = 0.8                              # locating recess depth into the rear wall
OLED_T = 2.7                                   # glass + PCB
# ---- INMP441 I2S mic on the front wall inner face (coordinator)
# round module d14 x 1.0 in a snap-in TUBE on the wall inner face (user: "kruhlyi tunel")
MIC_YC, MIC_ZC, MIC_PCB_D, MIC_T = 12.0, 22.0, 14.0, 1.0   # y = 3 + 8.6 + 0.4 -> tube y 3.4..20.6
MIC_TUBE_ID, MIC_TUBE_WALL, MIC_TUBE_L = 14.4, 1.4, 3.0   # 0.2 radial clearance, outer d17.2, 3 deep
MIC_BUMP = (0.4, 1.5, 1.0, 1.6)                # radial, tangential width, axial from..to (from wall face)
MIC_BUMP_ANG = (90.0, 210.0, 330.0)            # deg in the yz plane (90 = +z)
MIC_SLOT_W, MIC_SLOT_L = 0.6, 2.5              # relief slots from the open end, between the bumps
MIC_SLOT_ANG = (30.0, 150.0, 270.0)
MIC_HOLE, MIC_CH = 2.0, 1.0                    # sound hole d2 + 1 x 45 outside chamfer
MIC_CUP_D, MIC_CUP_DEPTH = 6.0, 0.5            # acoustic cup on the wall inner face around the port
# ---- MAX98357 I2S amp under the deck (old capacitor spot, behind the L298N); slides in from the rear
AMP_PCB = (20.0, 18.0, 1.6)                    # x (long incl. protruding connector), y (user: 18 wide), thickness; components face DOWN
AMP_RAIL_LEN = 14.0                            # user: connector protrudes -> only the front 14 mm can sit in the rails
AMP_X0, AMP_YC = 24.5, 49.0                    # PCB x 24.5..44.5 (L298N ends x 21.1), y 40..58
AMP_GAP = 3.5                                  # PCB top 3.5 below the deck underside
AMP_CL, AMP_RAIL_T, AMP_LIP = 0.3, 1.6, 0.8    # side clearance, rail thickness, lip under the PCB edge
# ---- backup LiPo 1S 320 mAh (25 x 35 x 4) under the deck, behind the amp: pushed up from below between 4 corner
# stops, held by 2 snap arms on its long (x) sides; 5 mm air gap to the deck so amp/speaker wires pass over it
LIPO = (25.0, 35.0, 4.0)                       # x, y, z
LIPO_X0, LIPO_Y0, LIPO_TOP = 46.0, 19.0, 34.0  # x 46..71 (amp PCB <= 44.5, wire slot >= 71.5), y 19..54 (jack <= 17.3)
LIPO_CL, LIPO_ARM_T, LIPO_ARM_W, LIPO_HOOK = 0.4, 1.2, 8.0, 0.8
LIPO_ARM_YC = 29.0                             # arms off-centre (clear of the wire slot y >= 39)
AMP_WIRE = (12.8, 61.7, 5.0)                   # speaker-wire hole: off the battery cradle (y<=58.2) and its tabs,
                                               # TTGO clip base (x>=22.47), bracket (y>=68.3), zip slots
# ---- speaker 28 x 31 x 15, firing DOWN, 2 diagonal ears (photos IMG_2576..2578)
SPK = (31.0, 28.0, 15.0)                       # x (31 side), y (28 side, ears protrude in +-y), depth z
SPK_HOLE_DIAG = 34.5                           # ear hole centre distance (diagonal)
SPK_EAR_DX = 2.0                               # ear hole offset along x (photo: one ear high, one low) - assumed
SPK_EAR_DY = math.sqrt(SPK_HOLE_DIAG ** 2 - (2 * SPK_EAR_DX) ** 2) / 2   # 17.13 -> holes 3.1 outside the 28 side
SPK_C = (60.9, 49.0)                           # centre: between TT ends (42.1) and the OLED arms (79.7), y 49
SPK_GAP = 0.5                                  # magnet back to deck underside
SPK_COL_D, SPK_PILOT_D, SPK_PILOT_L = 6.0, 1.9, 8.0   # columns + M2 self-tap pilots (screws from below)
SPK_CABLE = (76.5, 49.0, 8.0)                  # (unused: speaker moved to the upper part)
SPK_BRACKET_HOLES = [(-10.5, 73.3), (9.5, 73.3)]   # speaker bracket on the deck (heads between L298N y<=70.5 and right TT y>=76.2)
WIRE_SLOT = (71.5, 79.5, 39.0, 57.0)
WIRE_SLOT_MIC = (-30.0, -23.0, 22.0, 40.0)     # 2nd pass-through by the mic / LEDs: under the cradle shelf window
                                               # (x -29.5..-18.5, y 17..59), clear of the L298N post (x >= -22.4)           # x0, x1, y0, y1: wiring pass-through between the levels
CH_DECK_PLATE = 1.2                            # 45-deg inner chamfer deck underside / plate (TT top 37.52 -> 0.3 clear)
CH_REAR = 2.0                                  # rear wall / deck underside and rear wall / plate chamfers
CH_FRONT = 2.0                                 # front wall back face / deck underside + plate corners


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


def stadium_face(c1, c2, r, tear=False, up=False):
    """tear: 45-deg point toward assembly -z (holes, inverted print); up=True: toward +z (bosses/pads)."""
    if up:
        m = stadium_face((c1[0], -c1[1]), (c2[0], -c2[1]), r, tear)
        return m.mirror(V(0, 0, 0), V(0, 0, 1))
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


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def mirror_y(s):
    return s.mirror(V(0, YC, 0), V(0, 1, 0))


I1 = (XI - SLOT_TRAVEL * U_BELT.x, ZI - SLOT_TRAVEL * U_BELT.z)
I2 = (XI + SLOT_TRAVEL * U_BELT.x, ZI + SLOT_TRAVEL * U_BELT.z)
XD0, I1_0, I2_0 = XD, I1, I2                  # unshifted (centre/layout); plates use + PLATE_DX
ZD0 = ZD
AX_DX = XS - math.sqrt(GEAR_C ** 2 - AXLE_DROP ** 2) - XD   # 4.59: drive axle x shift (gear mesh 31.1 kept)
AX_DZ = -AXLE_DROP
SKIRT_Z = I1_0[1] + AX_DZ - PAD_R - 1.5        # plate skirt bottom (idler pad + 1.5)
AXLE_NUT_BOSS = (11.0, 3.0, 14.7, 3.4)         # user: nut trap back - boss d11 x 3 inside, trimmed under the TT (z 15), hex 3.4 deep
AXLE_CAP_LOW = 5.0                             # bolt ~35.5: head-cap-bushing 23.4-plate 3-washer 1-nut 3.2 -> tip flush
TT_HOLES = [(XS - TT_HOLE_ALONG, ZS + s * TT_HOLE_ACROSS) for s in (1, -1)]
TT_RELIEF_C = (XS - TT_RELIEF_ALONG, ZS)


# ------------------------------------------------------------------ side plate (left)
def plate_left_solid():
    """side-plate.py outline with the top raised to the deck top along the full length,
    no tab, no inward flange/ribs, square front-bottom corner (front wall sits there)."""
    c = CHAMFER
    XD, ZD, I1, I2 = XD0 + AX_DX, ZD0 + AX_DZ, (I1_0[0] + AX_DX, I1_0[1] + AX_DZ), (I2_0[0] + AX_DX, I2_0[1] + AX_DZ)
    body = prism(poly_face([(X0, Z_BOT), (X1 - c, Z_BOT), (X1, Z_BOT + c), (X1, ZT), (X0, ZT)]), 0, PL)
    if AXLE_DROP:   # skirt under the dropped axles
        zb = SKIRT_Z
        bd, bh, bz, _ = AXLE_NUT_BOSS
        body = body.fuse(y_cyl(bd / 2, XD, ZD, PL - 0.01, bh + 0.01).common(Part.makeBox(40, 20, bz - (ZD - bd), V(XD - 20, 0, ZD - bd))))
        body = body.fuse(prism(poly_face([(-14.0, Z_BOT + 1.0), (-14.0, zb + 6.0), (-8.0, zb), (X1 - 6.0, zb), (X1, zb + 6.0),
                                          (X1, Z_BOT + 1.0)]), 0, PL))
    # outer drive boss + inner idler pad: teardrop toward +z (their print underside faces the deck/bed)
    if not SPLIT:   # split: the outer boss becomes a separate drive washer (flat outer face for printing)
        body = body.fuse(prism(stadium_face((XD, ZD), (XD, ZD), DRV_BOSS_D / 2, TEARDROP, up=True), -DRV_BOSS_H, DRV_BOSS_H))
    body = body.fuse(prism(stadium_face(I1, I2, PAD_R, TEARDROP, up=True), PL, PAD_T))
    # the stadium teardrop leaves a ~flat roof (line between the two tips) 3 mm proud of the plate: add a
    # 45-deg gusset from the plate face over it so it is not a 3 mm cantilever in the inverted print
    k = PAD_R * (math.sqrt(2) if TEARDROP else 1.0)   # roof = pad top (round) or tip line (teardrop)
    t1, t2 = V(I1[0], 0, I1[1] + k), V(I2[0], 0, I2[1] + k)
    gus = Part.Face(Part.makePolygon([V(0, PL - 0.2, 0), V(0, PL + PAD_T, 0), V(0, PL - 0.2, PAD_T + 0.4),
                                      V(0, PL - 0.2, 0)]))
    gus = gus.extrude(t2 - t1)
    gus.translate(t1)
    body = body.fuse(gus)
    body = body.common(Part.makeBox(400, 100, ZT + 40, V(-100, -50, min(Z_BOT, SKIRT_Z))))
    return body.removeSplitter()


def plate_left_cuts():
    """Exactly the side-plate.py cuts (minus the removed flange holes); inward reach limited to the pad."""
    E = 1.0
    XD, ZD, I1, I2 = XD0 + AX_DX, ZD0 + AX_DZ, (I1_0[0] + AX_DX, I1_0[1] + AX_DZ), (I2_0[0] + AX_DX, I2_0[1] + AX_DZ)
    ymin, ymax = -DRV_BOSS_H - E, PL + PAD_T + E
    cuts = []
    T = HOLE_TEAR
    cuts.append(prism(stadium_face((XD, ZD), (XD, ZD), AXLE_D / 2, T), ymin, ymax - ymin))
    cuts.append(prism(stadium_face((XD, ZD), (XD, ZD), DRV_CB_D / 2, T), -DRV_BOSS_H - E, DRV_BOSS_H + E))
    # drive axle: M4 countersunk (DIN 7991) from INSIDE, head flush with the inner face (the TT can lies over it);
    # washer + nut on the OUTSIDE of the wheel (user: the inner nut hit the motor)
    if AXLE_DROP:        # axle below the motor: regular M4 nut captured in the inner boss
        bd, bh, bz, hd = AXLE_NUT_BOSS
        cuts.append(prism(hex_face(XD, ZD, NUT_AF, 0.0), PL + bh - hd, hd + E))
    elif DRV_NUT_POCKET:   # user: hex pocket for a LOW M4 nut (DIN 439, 2.2) from the inner face; flush under the motor
        if TT_CLIP_RELIEF:   # nut under the clip: hex through the 1.2 floor, continues 1.2 into the glued washer
            cuts.append(prism(hex_face(XD, ZD, NUT_AF, 0.0), -E, PL - TT_CLIP_D + E))
        else:
            top = PL - (TT_SEAT_DEPTH if TT_CAN_RELIEF else 0.0)
            cuts.append(prism(hex_face(XD, ZD, NUT_AF, 0.0), top - DRV_NUT_POCKET_D, DRV_NUT_POCKET_D + E))
    else:
        cuts.append(Part.makeCone(AXLE_D / 2, DRV_CSK_D / 2 + E, (DRV_CSK_D - AXLE_D) / 2 + E, V(XD, PL - (DRV_CSK_D - AXLE_D) / 2, ZD), V(0, 1, 0)))
    cuts.append(prism(stadium_face(I1, I2, SLOT_W / 2, T), ymin, ymax - ymin))
    cuts.append(prism(hex_slot_face(I1, I2, NUT_AF), PL + PAD_T - NUT_DEPTH, NUT_DEPTH + E))
    cuts.append(prism(stadium_face((XS + PLATE_DX, ZS), (XS + PLATE_DX, ZS), SHAFT_D / 2, T), ymin, ymax - ymin))
    csk_h = (TT_CSK_D - TT_HOLE_D) / 2
    for hx, hz in TT_HOLES:
        cuts.append(y_cyl(TT_HOLE_D / 2, hx, hz, -E, PL + 2 * E))
        cuts.append(y_cyl(TT_CB_D / 2, hx, hz, -E, TT_CB_DEPTH + E))   # sunk pan heads: the big gear's M2 screws sweep r 10 over them
        if TT_COUNTERSINK:   # off: user's motor screws have flat low heads (<= 2.4 mm clears the small gear teeth)
            cuts.append(Part.makeCone(TT_CSK_D / 2 + E, TT_HOLE_D / 2, csk_h + E, V(hx, -E, hz), V(0, 1, 0)))
    rx, rz = TT_RELIEF_C
    if TT_RELIEF: cuts.append(y_cyl(TT_STUD_HOLE_D / 2, XS - TT_STUD_ALONG, ZS, -E, PL + 2 * E))
    if TT_SEAT_RELIEF:
        if TT_CAN_RELIEF:
            cuts.append(box(GX - 1.0, TT_SEAT_X1, PL - TT_SEAT_DEPTH, PL + E, ZS - TT_H / 2 - 0.5, ZS + TT_H / 2 + 0.5))
        if TT_CLIP_RELIEF:
            xc = XS - TT_HOLE_ALONG - 3.5                 # user: still crooked -> the gearbox only bears around the shaft /
                                                          # stud / bolt holes; everything toward the can end is 2.3 deep
            cuts.append(box(GX - 1.0, xc, PL - TT_CLIP_D, PL + E, ZS - TT_H / 2 - 0.5, ZS + TT_H / 2 + 0.5))
        for rx_, rz_ in TT_SCREW_RELIEF:
            cuts.append(y_cyl(3.0, rx_, rz_, PL - TT_SEAT_DEPTH, TT_SEAT_DEPTH + E))
    if PLATE_WINDOW:
        wx, wz = WIN_C
        win = Part.makeBox(WIN_L, PL + 2 * E, WIN_H, V(wx - WIN_L / 2, -E, wz - WIN_H / 2))
        win = win.makeFillet(WIN_R, [e for e in win.Edges
                                     if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
                                     and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) < 1e-6])
        cuts.append(win)
    return cuts


# ------------------------------------------------------------------ deck + features
BOSSES = [(X0 + 8, PL + BOSS_IN), (X0 + 8, PL + W_IN - BOSS_IN), (X1 - 8, PL + BOSS_IN), (X1 - 8, PL + W_IN - BOSS_IN)]
DRV_CX, DRV_CY = X_DRV + DRV[0] / 2, YC
DRV_POSTS = [(DRV_CX + sx * DRV_HOLE / 2, DRV_CY + sy * DRV_HOLE / 2) for sx in (-1, 1) for sy in (-1, 1)]
LED_YC = YC + 3.0                              # LED row/board shifted +3 to make room for the mic tube
LED_YS = [LED_YC - (LED_N - 1) / 2 * LED_PITCH + i * LED_PITCH for i in range(LED_N)]
PCB_Y0, PCB_Y1 = LED_YC - LED_PCB[0] / 2, LED_YC + LED_PCB[0] / 2   # 22..82
SW_Z0 = DECK_Z - SW_TOP_GAP - SW[1]


def hex_xy(cx, cy, af, ang_deg, z0, h):
    rc = af / math.sqrt(3)
    a0 = math.radians(ang_deg)
    pts = [V(cx + rc * math.cos(a0 + i * math.pi / 3), cy + rc * math.sin(a0 + i * math.pi / 3), z0) for i in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))


def keepout():
    """TT motor and capacitor boxes grown by MOTOR_CL - the hanging nut bosses are trimmed to them."""
    c = MOTOR_CL
    zs0 = ZS - TT_H / 2
    k = [box(GX - c, GX + TT_L + c, PL - 5, PL + TT_T + c, zs0 - c, zs0 + TT_H + c),
         box(GX - c, GX + TT_L + c, PL + W_IN - TT_T - c, PL + W_IN + 5, zs0 - c, zs0 + TT_H + c)]
    cx0 = X_DRV + DRV[0] + 2
    k.append(box(cx0 - c, cx0 + CAP[1] + c, YC - CAP[0] / 2 - c, YC + CAP[0] / 2 + c, DECK_Z - CAP[2] - c, DECK_Z - 0.01))
    # rocker switch body and the OLED PCB (rear wall)
    k.append(box(X1 - RW_T - SW[2] - c, X1, SW_YC - SW[0] / 2 - c, SW_YC + SW[0] / 2 + c, SW_Z0 - c, SW_Z0 + SW[1] + c))
    if not OLED_COVER:
        k.append(box(OLED_BACK - c, X1, OLED_Y0 - OLED_HDR - c, OLED_Y1 + c, OLED_Z0 - c, OLED_Z1 + c))
    return k


# (x, y, hex angle): front upper pair flats facing x (keeps 0.25 from the TT keep-out), TTGO clip pair flats facing y
# ---- MP1584 buck module (22 x 17, ~5 thick) standing UNDER the deck in the 6 mm slot between the LED board
# solder side (x -28.4) and the L298N (x -21.9): slides UP between 2 grooved posts (middle 10 mm of the 17 mm
# edges -> corner solder pads stay free) against a top stop rib (3.5 mm wire room at the top pads). Friction fit.
POD_HOLES = [(58.0, 14.6), (58.0, 58.4)]       # power pod (LiPo + MP1584): self-tap 3.0x10 from below through the pod
POD_BOSS_D, POD_TOP = 7.4, DECK_Z - 3.0          # posts into d7.4 deck bosses (z 40..43), blind pilots 0.4 under the deck top
SELF_TAP = True                                # user: every screw a 3.0x10 self-tap -> no M3 nut traps in the deck
AMP_HOLES = [(31.0, 35.5), (31.0, 62.5)]       # separate amp mount (amp-mount.py): self-tap 3.0x10 from below, blind pilots
BUCK = (22.0, 17.0, 1.6)                       # y, z, PCB thickness
BUCK_PCB_X1, BUCK_YC, BUCK_TOP_GAP = -23.3, 49.0, 3.5   # PCB back (flat) face x, centre y; components face -x
NUT_PTS = [(x, y, 90.0) for x, y in BOSSES] + [(x, y, 0.0) for x, y in TTGO_CLIP]


def deck_solid():
    d = box(X0, X1, 0, Y_TOT, DECK_Z, ZT)
    nb = []
    for i, (bx, by, _) in enumerate(NUT_PTS):
        if i == 4:      # TTGO clip front hole: rectangular boss between the capacitor and TT_R
            nb.append(box(bx - NB_D / 2, bx + NB_D / 2, by - 4.6, by + 4.3, DECK_Z - NB_H, DECK_Z + 0.01))
        else:
            nb.append(Part.makeCylinder(NB_D / 2, NB_H + 0.01, V(bx, by, DECK_Z - NB_H)))
    nb = nb[0].fuse(nb[1:]).cut(keepout())
    d = d.fuse(nb)
    for px, py in DRV_POSTS:
        d = d.fuse(Part.makeCylinder(DRV_POST_D / 2, DRV_POST_H, V(px, py, DECK_Z - DRV_POST_H)))
    for px, py in POD_HOLES:
        d = d.fuse(Part.makeCylinder(POD_BOSS_D / 2, DECK_Z - POD_TOP + 0.01, V(px, py, POD_TOP)))
    return d


def deck_cuts():
    cuts = []
    for bx, by, ang in NUT_PTS:
        if SELF_TAP:   # d2.5 pilot through deck + boss (upper-part corners, TTGO clip): screws from above
            cuts.append(Part.makeCylinder(1.25, DECK_T + NB_H + 2, V(bx, by, DECK_Z - NB_H - 1)))
        else:
            cuts.append(Part.makeCylinder(M3_CLR / 2, DECK_T + NB_H + 2, V(bx, by, DECK_Z - NB_H - 1)))
            cuts.append(hex_xy(bx, by, NUT_M3_AF, ang, DECK_Z - NB_H - 1, NUT_M3_DEPTH + 1))
    for px, py in DRV_POSTS:
        cuts.append(Part.makeCylinder(DRV_POST_HOLE_D / 2, DRV_PILOT + 0.5, V(px, py, DECK_Z - DRV_POST_H - 0.5)))
    cl = BAT_CL
    for fx in ZIP_FX:
        zx = BAT_X + BAT[0] * fx - ZIP_W / 2
        for zy in (BAT_Y - cl - 2.0 - 0.5 - ZIP_T, BAT_Y + BAT[1] + cl + 2.0 + 0.5):
            cuts.append(Part.makeBox(ZIP_W, ZIP_T, DECK_T + 2, V(zx, zy, DECK_Z - 1)))
    # battery footprint corner marks: L grooves just outside the 73.6 x 45.6 footprint, on the bed face
    xa, xb = BAT_X - cl, BAT_X + BAT[0] + cl
    ya, yb = BAT_Y - cl, BAT_Y + BAT[1] + cl
    w, L, z0 = GROOVE_W, GROOVE_L, ZT - GROOVE_D
    for cx, sx in ((xa, -1), (xb, 1)):
        for cy, sy in ((ya, -1), (yb, 1)):
            ox = cx - w if sx < 0 else cx            # outer corner square of the L
            oy = cy - w if sy < 0 else cy
            lx0, lx1 = (ox, ox + L) if sx < 0 else (ox + w - L, ox + w)   # leg along x runs inward
            ly0, ly1 = (oy, oy + L) if sy < 0 else (oy + w - L, oy + w)
            cuts.append(box(lx0, lx1, oy, oy + w, z0, ZT + 1))
            cuts.append(box(ox, ox + w, ly0, ly1, z0, ZT + 1))
    return cuts


# ------------------------------------------------------------------ walls
def front_wall_solid():
    """Front skirt z 9..deck top, full width. Behind it, at each PCB end: a front rib (LED side, sets the 6 mm
    LED stand-off), a ledge under the board, and a snap arm (cantilever from the wall, flexes in y) whose
    nose hooks the board's rear face; the board is pushed in from behind (-x) before the motors go in.
    Height is located by the 3 mm LEDs in the d3.2 holes (no ledge: a ledge seat would be an unsupported
    overhang in the inverted print)."""
    w = box(X0, X0 + FW_T, 0, Y_TOT, Z_BOT, ZT)
    xw = X0 + FW_T
    x_rear = PCB_FRONT + LED_PCB[2]               # board rear face -29.9
    z_top = LED_PCB_Z0 + LED_PCB[1]
    for sgn, ye in (((-1, PCB_Y0), (1, PCB_Y1)) if LED_HOLDER else ()):
        y_in = ye - sgn * CLIP_OV                 # rib / ledge reach over the board end
        y_c = ye + sgn * CLIP_CL                  # arm inner face (0.15 clear of the board end)
        y_o = y_c + sgn * ARM_T
        ya, yb = sorted((y_in, ye - sgn * RIB_GAP))   # separate from the arm so the arm can flex
        # front rib on the LED side, wall -> 0.15 in front of the board, up to the deck (no overhanging top)
        g = box(xw - 0.5, PCB_FRONT - CLIP_CL, ya, yb, RIB_Z0 - 2.0, DECK_Z + 0.01)
        # snap arm: hangs from the deck underside (grows straight up in the inverted print), free of the wall
        ao0, ao1 = sorted((y_c, y_o))
        arm_x1 = x_rear + CLIP_CL + HOOK_X
        g = g.fuse(box(ARM_X0, arm_x1, ao0, ao1, ARM_Z0, DECK_Z + 0.01))
        # nose: triangle in xy from z 15 up to the deck; catch face at x_rear+CL, ramp toward +x (lead-in)
        yn = y_c - sgn * HOOK_OV
        nose = Part.Face(Part.makePolygon([V(x_rear + CLIP_CL, y_c, 0), V(x_rear + CLIP_CL, yn, 0),
                                           V(arm_x1, y_c, 0), V(x_rear + CLIP_CL, y_c, 0)])
                         ).extrude(V(0, 0, DECK_Z + 0.01 - LED_PCB_Z0 - 1.0))
        nose.translate(V(0, 0, LED_PCB_Z0 + 1.0))
        g = g.fuse(nose)
        w = w.fuse(g)
    return w


def front_wall_cuts():
    return [Part.makeCylinder(LED_D / 2, FW_T + 2, V(X0 - 1, y, LED_Z), V(1, 0, 0)) for y in LED_YS]


def rear_wall_solid():
    if not BOTTOM_COVER:
        return box(X1 - RW_T, X1, 0, Y_TOT, RW_Z0, ZT)
    # down to the 45-deg rear chamfer plane (the bottom cover's rear flap closes it); notch at z < 20 for the
    # OLED cover's hook lip
    zc = lambda x: Z_BOT + (x - (X1 - CHAMFER))
    w = prism(poly_face([(X1 - RW_T, zc(X1 - RW_T)), (X1, zc(X1)), (X1, ZT), (X1 - RW_T, ZT)]), 0, Y_TOT)
    if OLED_COVER:
        w = w.cut(box(X1 - RW_T - 1, X1 + 1, OLED_YC - 18.8, OLED_YC + 18.8, 0, RW_Z0))
    return w


def rear_wall_cuts():
    return [box(X1 - RW_T - 1.5, X1 + 1, SW_YC - SW[0] / 2, SW_YC + SW[0] / 2, SW_Z0, SW_Z0 + SW[1])]


def tri_x(x0, x1, p):
    f = Part.Face(Part.makePolygon([V(0, a, b) for a, b in p] + [V(0, p[0][0], p[0][1])]))
    s = f.extrude(V(x1 - x0, 0, 0))
    s.translate(V(x0, 0, 0))
    return s


def tri_y(y0, y1, p):
    f = Part.Face(Part.makePolygon([V(a, 0, b) for a, b in p] + [V(p[0][0], 0, p[0][1])]))
    s = f.extrude(V(0, y1 - y0, 0))
    s.translate(V(0, y0, 0))
    return s


def tri_z(z0, z1, p):
    f = Part.Face(Part.makePolygon([V(a, b, 0) for a, b in p] + [V(p[0][0], p[0][1], 0)]))
    s = f.extrude(V(0, 0, z1 - z0))
    s.translate(V(0, 0, z0))
    return s


def fillers():
    c, r, f = CH_DECK_PLATE, CH_REAR, CH_FRONT
    xa, xb = X0 + FW_T, X1 - RW_T
    out = []
    # deck underside / plate inner faces (along x)
    out.append(tri_x(xa, xb, [(PL, DECK_Z), (PL + c, DECK_Z), (PL, DECK_Z - c)]))
    out.append(tri_x(xa, xb, [(PL + W_IN, DECK_Z), (PL + W_IN - c, DECK_Z), (PL + W_IN, DECK_Z - c)]))
    # rear wall front face / deck underside (along y)
    out.append(tri_y(PL, PL + W_IN, [(xb, DECK_Z), (xb - r, DECK_Z), (xb, DECK_Z - r)]))
    # rear wall / plate inner faces (vertical corners)
    out.append(tri_z(RW_Z0, DECK_Z, [(xb, PL), (xb - r, PL), (xb, PL + r)]))
    out.append(tri_z(RW_Z0, DECK_Z, [(xb, PL + W_IN), (xb - r, PL + W_IN), (xb, PL + W_IN - r)]))
    # front wall back face / deck underside (along y) and front wall / plate inner faces (vertical)
    out.append(tri_y(PL, PL + W_IN, [(xa, DECK_Z), (xa + f, DECK_Z), (xa, DECK_Z - f)]))
    # (no left front vertical corner chamfer: the INMP441 PCB sits in that corner)
    out.append(tri_z(Z_BOT, DECK_Z, [(xa, PL + W_IN), (xa + f, PL + W_IN), (xa, PL + W_IN - f)]))
    return out


# ------------------------------------------------------------------ OLED / mic / speaker
XWR = X1 - RW_T                                   # rear wall inner face 82.97
OLED_Y0 = OLED_YC - OLED_POCKET[0] / 2            # 18.25 (PCB left end; header space 15.25..18.25)
OLED_Y1 = OLED_YC + OLED_POCKET[0] / 2            # 57.75
OLED_Z0, OLED_Z1 = OLED_ZC - OLED_POCKET[1] / 2, OLED_ZC + OLED_POCKET[1] / 2   # 23.7..36.3
OLED_FRONT = XWR + OLED_RECESS                    # glass face 83.77
OLED_BACK = OLED_FRONT - OLED_T                   # PCB back 81.07
XWF = X0 + FW_T                                   # front wall inner face -36.9
MIC_FRONT = XWF                                   # PCB flat on the wall inner face -36.9
MIC_BACK = MIC_FRONT + MIC_T                      # -35.9
MIC_RI = MIC_TUBE_ID / 2
MIC_RO = MIC_RI + MIC_TUBE_WALL                   # 8.6
SPK_Z1 = DECK_Z - SPK_GAP                         # magnet back 38.52
SPK_Z0 = SPK_Z1 - SPK[2]                          # cone face / ear plane 23.52
# ear holes: viewed from below (+x up, +y right) the photo's upper-left / lower-right ears = (+x,-y) / (-x,+y)
SPK_EARS = [(SPK_C[0] + SPK_EAR_DX, SPK_C[1] - SPK_EAR_DY), (SPK_C[0] - SPK_EAR_DX, SPK_C[1] + SPK_EAR_DY)]


def snap_arm(catch_x, w, y_face, sgn, x_far, z0, z1, nz0, nz1, nose_top_chamfer=False):
    """Snap arm hanging from the deck (flexes in y). w = +1 if the wall is at +x of the PCB (rear), -1 (front).
    catch_x: nose catch face (0.15 behind the PCB back); the nose ramps away from the wall over HOOK_X.
    y_face: arm inner face; sgn: +1 if the arm is at +y of the PCB end. Arm spans x between the ramp end and x_far."""
    ramp_x = catch_x - w * HOOK_X
    xa, xb = min(catch_x, ramp_x, x_far), max(catch_x, ramp_x, x_far)   # arm backs the whole nose
    ya, yb = sorted((y_face, y_face + sgn * ARM_T))
    arm = box(xa, xb, ya, yb, z0, z1)
    yn = y_face - sgn * HOOK_OV
    nose = Part.Face(Part.makePolygon([V(catch_x, y_face, 0), V(catch_x, yn, 0), V(ramp_x, y_face, 0),
                                       V(catch_x, y_face, 0)])).extrude(V(0, 0, nz1 - nz0))
    nose.translate(V(0, 0, nz0))
    if nose_top_chamfer:      # 45-deg top so the nose top is not a flat overhang in the inverted print
        yo = y_face - sgn * (HOOK_OV + 0.2)
        wedge = Part.Face(Part.makePolygon([V(0, y_face, nz0 - 1), V(0, yo, nz0 - 1), V(0, yo, nz1 - HOOK_OV - 0.2),
                                            V(0, y_face, nz1), V(0, y_face, nz0 - 1)])).extrude(V(400, 0, 0))
        wedge.translate(V(-200, 0, 0))
        nose = nose.common(wedge)
    return arm.fuse(nose)


def yz_face(pts, x):
    return Part.Face(Part.makePolygon([V(x, y, z) for y, z in pts] + [V(x, pts[0][0], pts[0][1])]))


def mic_tube():
    """Round snap-in socket for the INMP441: tube on the front wall inner face, outer teardrop toward +z
    (its print underside), 3 inner snap bumps with 45-deg lead-in, 3 relief slots between them."""
    x0, L = XWF - 0.01, MIC_TUBE_L + 0.01
    yc, zc = MIC_YC, MIC_ZC
    outer = Part.Face(Part.Wire(Part.makeCircle(MIC_RO, V(x0, yc, zc), V(1, 0, 0))))
    k = MIC_RO * math.sqrt(0.5)
    tip = yz_face([(yc - k, zc + k), (yc, zc + MIC_RO * math.sqrt(2)), (yc + k, zc + k), (yc, zc)], x0)
    outer = (outer.fuse(tip).removeSplitter() if TEARDROP else outer).extrude(V(L, 0, 0))
    t = outer.cut(Part.makeCylinder(MIC_RI, L + 1, V(x0 - 0.5, yc, zc), V(1, 0, 0)))
    # relief slots (from the open end, MIC_SLOT_L deep, through the wall incl. teardrop)
    xs = XWF + MIC_TUBE_L - MIC_SLOT_L
    for a in MIC_SLOT_ANG:
        sl = Part.makeBox(MIC_SLOT_L + 1, MIC_RO * 2, MIC_SLOT_W, V(xs, 0, -MIC_SLOT_W / 2))
        sl.rotate(V(0, 0, 0), V(1, 0, 0), a)
        sl.translate(V(0, yc, zc))
        t = t.cut(sl)
    # snap bumps: axial profile catch face at depth 1.0 (just behind the PCB), flat 0.2, 45-deg ramp to 1.6
    hr, bw, d0, d1 = MIC_BUMP
    prof = Part.Face(Part.makePolygon([V(XWF + d0, 0, MIC_RI + 0.3), V(XWF + d0, 0, MIC_RI - hr),
                                       V(XWF + d1 - hr, 0, MIC_RI - hr), V(XWF + d1, 0, MIC_RI),
                                       V(XWF + d1, 0, MIC_RI + 0.3), V(XWF + d0, 0, MIC_RI + 0.3)]))
    bump = prof.extrude(V(0, bw, 0))
    bump.translate(V(0, -bw / 2, 0))                    # bump at +z, centred on y=0
    for a in MIC_BUMP_ANG:
        b = bump.copy()
        b.rotate(V(0, 0, 0), V(1, 0, 0), a - 90.0)
        b.translate(V(0, yc, zc))
        t = t.fuse(b)
    return t.removeSplitter()


def amp_rails():
    """Two rails hanging from the deck along the amp PCB long sides + front end stop. Each rail has a 45-deg
    V-lip under the PCB edge (PCB rests on its edge, 0.8 engagement) and a shoulder 0.2 above the PCB top;
    all faces are 45 deg or steeper in the inverted print."""
    L, Wd, T = AMP_PCB
    z_top = DECK_Z - AMP_GAP                       # PCB top 35.515
    z_bot = z_top - T                              # PCB bottom 33.915
    xs0, xs1 = AMP_X0 - AMP_CL - 1.2, AMP_X0 + AMP_RAIL_LEN   # rails only along the connector-free 14 mm
    y_lo, y_hi = AMP_YC - Wd / 2 - AMP_CL, AMP_YC + Wd / 2 + AMP_CL   # channel faces 42.7 / 55.3
    zr0 = z_bot - 1.3
    parts = [box(AMP_X0 - AMP_CL - 1.2, AMP_X0 - AMP_CL, y_lo - AMP_RAIL_T, y_hi + AMP_RAIL_T, zr0, DECK_Z + 0.01)]
    u = AMP_CL + AMP_LIP                           # lip reach from the rail face (1.1)
    for yf, sg in ((y_lo, 1), (y_hi, -1)):
        ya, yb = sorted((yf, yf - sg * AMP_RAIL_T))
        parts.append(box(xs0, xs1, ya, yb, zr0, DECK_Z + 0.01))                       # rail
        ya, yb = sorted((yf, yf + sg * AMP_LIP))
        parts.append(box(xs0, xs1, ya, yb, z_top + 0.2, DECK_Z + 0.01))               # shoulder above the PCB
        zc = z_bot + AMP_CL * 1.05                 # slope passes the PCB bottom edge 0.3 from the rail face
        lip = yz_face([(yf - sg * 0.01, zc), (yf + sg * u, zc - u * 1.05), (yf + sg * u, zr0),
                       (yf - sg * 0.01, zr0)], xs0).extrude(V(xs1 - xs0, 0, 0))
        parts.append(lip)
    return parts[0].fuse(parts[1:]).removeSplitter()


def lipo_holder():
    """4 corner stops (battery top rests on them), 4 corner locating ribs, 2 snap arms with 45-deg lead-in."""
    L, W, T = LIPO
    x0, x1, y0, y1 = LIPO_X0, LIPO_X0 + L, LIPO_Y0, LIPO_Y0 + W
    zt, zb = LIPO_TOP, LIPO_TOP - T
    c, a = LIPO_CL, 3.0
    parts = []
    for cx, sx in ((x0, 1), (x1, -1)):
        for cy, sy in ((y0, 1), (y1, -1)):
            xa, xb = sorted((cx, cx + sx * a)); ya, yb = sorted((cy, cy + sy * a))
            parts.append(box(xa, xb, ya, yb, zt, DECK_Z + 0.01))                       # stop
            ya, yb = sorted((cy - sy * (c + 1.2), cy - sy * c))
            xa, xb = sorted((cx, cx + sx * 5.0))
            parts.append(box(xa, xb, ya, yb, zb + 1.0, DECK_Z + 0.01))                 # y-end locating rib
    for xf, sg in ((x0 - c, -1), (x1 + c, 1)):       # arm inner face, sg = outward
        xa, xb = sorted((xf, xf + sg * LIPO_ARM_T))
        ya, yb = LIPO_ARM_YC - LIPO_ARM_W / 2, LIPO_ARM_YC + LIPO_ARM_W / 2
        zc = zb - 0.2                                  # catch face 0.2 under the battery
        zn = zc - (LIPO_HOOK + c) * 1.0                # 45-deg lead-in
        parts.append(box(xa, xb, ya, yb, zn, DECK_Z + 0.01))
        nose = Part.Face(Part.makePolygon([V(xf + sg * 0.01, ya, zc), V(xf - sg * (LIPO_HOOK + c), ya, zc),
                                           V(xf + sg * 0.01, ya, zn), V(xf + sg * 0.01, ya, zc)])).extrude(V(0, yb - ya, 0))
        parts.append(nose)
    return parts[0].fuse(parts[1:]).removeSplitter()


def buck_holder():
    L, H, T = BUCK
    x1 = BUCK_PCB_X1; x0 = x1 - T                       # PCB x -24.9..-23.3
    cl = 0.1
    ztop = DECK_Z - BUCK_TOP_GAP; zbot = ztop - H       # PCB z 18.5..35.5
    gz0, gz1 = zbot + 3.5, ztop - 3.5                   # groove band (corner pads free)
    fa, fb = x0 - cl - 1.0, x0 - cl                     # front lip (component side)
    ba, bb = x1 + cl, x1 + cl + 0.9                     # back lip (flat side), 0.5 to the L298N
    ya, yb = BUCK_YC - L / 2, BUCK_YC + L / 2
    parts = []
    for ye, s in ((ya, -1), (yb, 1)):                   # s: outward
        po = sorted((ye + s * 0.5, ye + s * 2.0))
        parts.append(box(fa, bb, po[0], po[1], gz0 - 1.0, DECK_Z + 0.01))          # post
        ti = sorted((ye + s * 0.5, ye - s * 1.0))                                  # tongues over the PCB edge
        w = 1.5
        for xa_, xb_ in ((fa, fb), (ba, bb)):
            parts.append(box(xa_, xb_, ti[0], ti[1], gz0, gz1))
            wedge = yz_face([(ye + s * 0.5, gz1), (ye - s * 1.0, gz1), (ye + s * 0.5, gz1 + w)], xa_)
            parts.append(wedge.extrude(V(xb_ - xa_, 0, 0)))                         # 45-deg roof (inverted print)
    parts.append(box(x0 - 0.3, x1 + 0.3, BUCK_YC - 6.0, BUCK_YC + 6.0, ztop, DECK_Z + 0.01))   # top stop rib
    return parts[0].fuse(parts[1:]).removeSplitter()


def periph_solid():
    parts = []
    cl = CLIP_CL
    # OLED: snap arms at both PCB ends (pushed in toward the wall); left nose only at the bottom corner
    # (z 23..25.4, below the 4-pin header), right nose full height up to the deck
    catch = OLED_BACK - cl
    x_far = XWR - 0.45
    if OLED_COVER:   # 2 screw bosses on the rear wall inner face (merge into the deck above: printable inverted)
        for oy, oz in OLED_SCREWS:
            parts.append(Part.makeCylinder(OLED_BOSS_D / 2, OLED_BOSS_L + 0.01, V(XWR - OLED_BOSS_L, oy, oz), V(1, 0, 0)))
            parts.append(box(XWR - OLED_BOSS_L, XWR + 0.01, oy - OLED_BOSS_D / 2, oy + OLED_BOSS_D / 2, oz, DECK_Z + 0.01))
    else:
        parts.append(snap_arm(catch, 1, OLED_Y1 + cl, 1, x_far, OLED_Z0 - 0.7, DECK_Z + 0.01, OLED_Z0 - 0.7, DECK_Z + 0.01))
        parts.append(snap_arm(catch, 1, OLED_Y0 - cl, -1, x_far, OLED_Z0 - 0.7, DECK_Z + 0.01, OLED_Z0 - 0.7,
                              OLED_Z0 + 1.7, nose_top_chamfer=True))
    parts.append(mic_tube())
    if BOTTOM_COVER and not SPLIT:
        for xa, xb in BC_POST_X:
            prof = [(PL - 0.01, Z_BOT), (PL + BC_POST_D, Z_BOT), (PL + BC_POST_D, Z_BOT + BC_POST_H),
                    (PL - 0.01, Z_BOT + BC_POST_H + BC_POST_D + 0.01)]          # 45-deg top: printable inverted
            post = Part.Face(Part.makePolygon([V(xa, y, z) for y, z in prof + prof[:1]])).extrude(V(xb - xa, 0, 0))
            parts += [post, mirror_y(post)]
    # amp rails moved to a separate amp mount (scripts/parts/amp-mount.py, user: 18 mm PCB, old rails cut off)
    # LiPo + MP1584 moved to a separate power pod (scripts/parts/power-pod.py) screwed under the deck
    # speaker moved to the upper part (user) -> no speaker columns here
    return parts


def periph_cuts():
    cuts = []
    # OLED pocket (with header allowance on the left) + window with 0.5 x 45 outside chamfer
    if OLED_COVER:
        oy, oz = OLED_OPEN
        cuts.append(box(XWR - 1, X1 + 1, OLED_YC - oy / 2, OLED_YC + oy / 2, *OLED_OPEN_Z))
        for sy, sz in OLED_SCREWS:
            cuts.append(Part.makeCylinder(OLED_PILOT_D / 2, OLED_PILOT_L + 0.01, V(X1 - OLED_PILOT_L, sy, sz), V(1, 0, 0)))
    else:
      cuts.append(box(XWR - 0.01, OLED_FRONT, OLED_Y0 - OLED_HDR, OLED_Y1, OLED_Z0, OLED_Z1))
      wy, wz = OLED_WIN
      cuts.append(box(XWR - 1, X1 + 1, OLED_YC - wy / 2, OLED_YC + wy / 2, OLED_ZC - wz / 2, OLED_ZC + wz / 2))
      c = 0.5
      r1 = Part.makePolygon([V(X1 - c, OLED_YC + sy * wy / 2, OLED_ZC + sz * wz / 2) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
      r2 = Part.makePolygon([V(X1 + 0.01, OLED_YC + sy * (wy / 2 + c + 0.01), OLED_ZC + sz * (wz / 2 + c + 0.01))
                             for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
      cuts.append(Part.makeLoft([r1, r2], True))
    if BOTTOM_COVER and not SPLIT:
        for xa, xb in BC_POST_X:
            for py in (PL + BC_POST_D / 2, Y_TOT - PL - BC_POST_D / 2):
                cuts.append(Part.makeCylinder(BC_PILOT_D / 2, BC_PILOT_L + 1, V((xa + xb) / 2, py, Z_BOT - 1)))
    ax, ay, ad = AMP_WIRE
    cuts.append(Part.makeCylinder(ad / 2, DECK_T + 2, V(ax, ay, DECK_Z - 1)))
    # mic: acoustic cup d6 x 0.5 on the wall inner face + sound hole d2 with 1 x 45 outside chamfer
    cuts.append(Part.makeCylinder(MIC_CUP_D / 2, MIC_CUP_DEPTH + 0.01, V(XWF - MIC_CUP_DEPTH, MIC_YC, MIC_ZC), V(1, 0, 0)))
    cuts.append(Part.makeCylinder(MIC_HOLE / 2, FW_T + 2, V(X0 - 1, MIC_YC, MIC_ZC), V(1, 0, 0)))
    cuts.append(Part.makeCone(MIC_HOLE / 2 + MIC_CH + 0.01, MIC_HOLE / 2 - 0.01, MIC_CH + 0.02,
                              V(X0 - 0.01, MIC_YC, MIC_ZC), V(1, 0, 0)))
    # charging jack: plain round d8 through the rear wall (user: round; an 8 mm hole bridges fine without a teardrop)
    cuts.append(Part.makeCylinder(CHG_D / 2, RW_T + 2, V(XWR - 1, CHG_YC, CHG_ZC), V(1, 0, 0)))
    # speaker bracket: 2 x M3 clearance through the deck, screws from below into the bracket bosses
    for px, py in AMP_HOLES:       # amp mount: blind d2.5 pilots 2.6 deep (0.4 skin on the deck top)
        cuts.append(Part.makeCylinder(1.25, 2.6 + 1, V(px, py, DECK_Z - 1)))
    for px, py in POD_HOLES:       # power pod: blind d2.5 pilots in the deck bosses (0.4 skin on the deck top)
        cuts.append(Part.makeCylinder(1.25, ZT - 0.4 - POD_TOP + 1, V(px, py, POD_TOP - 1)))
    for bx, by in SPK_BRACKET_HOLES:
        cuts.append(Part.makeCylinder(1.7, DECK_T + 2, V(bx, by, DECK_Z - 1)))
    # wire pass-through slot (under-deck wiring -> TTGO / battery / speaker on top), rounded 18 x 8
    for sx0, sx1, sy0, sy1 in (WIRE_SLOT, WIRE_SLOT_MIC):
        r = (sx1 - sx0) / 2
        cuts.append(box(sx0, sx1, sy0 + r, sy1 - r, DECK_Z - 1, DECK_Z + DECK_T + 1))
        for yy in (sy0 + r, sy1 - r):
            cuts.append(Part.makeCylinder(r, DECK_T + 2, V((sx0 + sx1) / 2, yy, DECK_Z - 1)))
    return cuts


# ------------------------------------------------------------------ assemble
def build():
    pl = plate_left_solid()
    parts = [pl, mirror_y(pl), deck_solid(), front_wall_solid(), rear_wall_solid()] + fillers() + periph_solid()
    body = parts[0].fuse(parts[1:])
    # 45-deg front-bottom chamfer across the full width (same as the plates' rear chamfer)
    body = body.cut(tri_y(-20, Y_TOT + 20, [(X0 - 1, Z_BOT - 1), (X0 + CHAMFER + 1, Z_BOT - 1), (X0 - 1, Z_BOT + CHAMFER + 1)]))
    cuts = plate_left_cuts()
    cuts = cuts + [mirror_y(s) for s in cuts] + deck_cuts() + front_wall_cuts() + rear_wall_cuts() + periph_cuts()
    body = body.cut(cuts)
    body = body.removeSplitter()
    if len(body.Solids) == 1:
        body = body.Solids[0]
    keep = Part.makeCylinder(CHG_KEEP_R, CHG_KEEP_L, V(XWR - CHG_KEEP_L, CHG_YC, CHG_ZC), V(1, 0, 0))
    print("CHARGE jack keep-out overlap %.2f mm3 (inner face x %.2f, y %.1f..%.1f, z %.1f..%.1f)" % (
        keep.common(body).Volume, XWR, CHG_YC - CHG_KEEP_R, CHG_YC + CHG_KEEP_R, CHG_ZC - CHG_KEEP_R, CHG_ZC + CHG_KEEP_R))
    return body


def bc_post_left():
    out = []
    for xa, xb in BC_POST_X:
        prof = [(PL - 0.01, Z_BOT), (PL + BC_POST_D, Z_BOT), (PL + BC_POST_D, Z_BOT + BC_POST_H),
                (PL - 0.01, Z_BOT + BC_POST_H + BC_POST_D + 0.01)]
        out.append(Part.Face(Part.makePolygon([V(xa, y, z) for y, z in prof + prof[:1]])).extrude(V(xb - xa, 0, 0)))
    return out


def front_chamfer():
    return tri_y(-20, Y_TOT + 20, [(X0 - 1, Z_BOT - 1), (X0 + CHAMFER + 1, Z_BOT - 1), (X0 - 1, Z_BOT + CHAMFER + 1)])


def build_split():
    E = 1.0
    # ---- left plate
    pl = plate_left_solid().fuse(bc_post_left())
    if DOUBLER:
        lx, lz, ld = DOUBLER_LOW
        pl = pl.fuse(y_cyl(ld / 2, lx, lz, PL - 0.01, BC_POST_D + 0.01))
    cuts = plate_left_cuts() + [front_chamfer()]
    for rx in RAIL_SCREWS_X:
        cuts.append(y_cyl(1.7, rx, RAIL_SCREW_Z, -E, PL + 2 * E))
    if DOUBLER:
        cuts.append(y_cyl(1.7, DOUBLER_LOW[0], DOUBLER_LOW[1], -E, PL + 2 * E))                          # clearance in the plate
        cuts.append(y_cyl(1.25, DOUBLER_LOW[0], DOUBLER_LOW[1], PL - 0.5, BC_POST_D - 1.0))              # pilot in the boss
    for xa, xb in BC_POST_X:
        cuts.append(Part.makeCylinder(BC_PILOT_D / 2, BC_PILOT_L + 1, V((xa + xb) / 2, PL + BC_POST_D / 2, Z_BOT - 1)))
    pl = pl.cut(cuts).removeSplitter()
    pr = mirror_y(pl)
    # ---- centre
    rails = [box(XWF - 0.01, XWR + 0.01, PL, PL + RAIL_W, RAIL_Z0, DECK_Z + 0.01)]
    rails.append(mirror_y(rails[0]))
    parts = [deck_solid(), front_wall_solid(), rear_wall_solid()] + fillers() + periph_solid() + rails
    c = parts[0].fuse(parts[1:])
    c = c.common(box(X0 - 5, X1 + 5, PL, PL + W_IN, Z_BOT - 5, ZT + 5))
    cuts = [front_chamfer()] + deck_cuts() + front_wall_cuts() + rear_wall_cuts() + periph_cuts()
    for rx in RAIL_SCREWS_X:
        cuts.append(y_cyl(RAIL_PILOT_D / 2, rx, RAIL_SCREW_Z, PL - E, RAIL_PILOT_L + E))
        cuts.append(mirror_y(y_cyl(RAIL_PILOT_D / 2, rx, RAIL_SCREW_Z, PL - E, RAIL_PILOT_L + E)))
    c = c.cut(cuts).removeSplitter()
    out = []
    for nm, sh in (("centre", c), ("plate-left", pl), ("plate-right", pr)):
        if len(sh.Solids) != 1:
            print("WARN", nm, "solids", len(sh.Solids), [round(x.Volume, 2) for x in sh.Solids])
            sh = max(sh.Solids, key=lambda x: x.Volume)
        out.append(sh)
    washer = Part.makeCylinder(DRV_WASHER_D / 2, DRV_BOSS_H).cut(Part.makeCylinder(AXLE_D / 2, DRV_BOSS_H + 2, V(0, 0, -1)))
    if TT_CLIP_RELIEF:   # z=0 face = plate side (placement R(x,90)): hex recess for the nut
        rc = NUT_AF / math.sqrt(3)
        hp = [V(rc * math.cos(i * math.pi / 3), rc * math.sin(i * math.pi / 3), -1) for i in range(6)]
        washer = washer.cut(Part.Face(Part.makePolygon(hp + [hp[0]])).extrude(V(0, 0, WASHER_NUT_D + 1)))
    if DOUBLER:
        XD = XD0 + PLATE_DX
        dx0, dx1, dz0, dz1, dt, dr = DOUBLER
        f = Part.makeBox(dx1 - dx0, dt, dz1 - dz0, V(dx0, -dt, dz0))
        f = f.makeFillet(dr, [e for e in f.Edges if abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) > 1.0])
        f = f.cut(y_cyl(AXLE_D / 2, XD, ZD, -dt - 1, dt + 2))
        f = f.cut(prism(hex_face(XD, ZD, NUT_AF, 0.0), -WASHER_NUT_D, WASHER_NUT_D + 1))
        for rx in RAIL_SCREWS_X:
            if dx0 < rx < dx1:
                f = f.cut(y_cyl(1.7, rx, RAIL_SCREW_Z, -dt - 1, dt + 2))
                if math.hypot(rx - XD, RAIL_SCREW_Z - ZD) < 25.0:        # inside the big gear: sink the pan head
                    f = f.cut(y_cyl(3.3, rx, RAIL_SCREW_Z, -dt - 1, dt - 0.8 + 1))
        f = f.cut(y_cyl(1.7, DOUBLER_LOW[0], DOUBLER_LOW[1], -dt - 1, dt + 2))
        washer = f.removeSplitter()
    return out + [washer]


def to_print(shape):
    """Upside down: rotate 180 deg about x (deck top -> bed), then centre on the bed, z from 0."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    bb = s.BoundBox
    off = V(-bb.Center.x + 90, -bb.Center.y + 90, -bb.ZMin)
    s.translate(off)
    return s, off


def export(shape):
    assert shape.isValid(), "invalid shape"
    assert len(shape.Solids) == 1, len(shape.Solids)
    doc = App.newDocument(NAME.replace("-", "_"))
    obj = doc.addObject("Part::Feature", NAME.replace("-", "_"))
    obj.Shape = shape
    doc.recompute()
    for o in doc.Objects:
        o.Visibility = True
    doc.saveAs(OUT + "/" + NAME + ".FCStd")
    Part.export([obj], OUT + "/" + NAME + ".step")
    ps, off = to_print(shape)
    mesh = MeshPart.meshFromShape(Shape=ps, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
    mesh.write(OUT + "/" + NAME + ".stl")
    try:
        mobj = doc.addObject("Mesh::Feature", "PrintMesh")
        mobj.Mesh = mesh
        Mesh.export([mobj], OUT + "/" + NAME + ".3mf")
        doc.removeObject("PrintMesh")
        print("3mf ok")
    except Exception as ex:
        print("WARN 3mf export failed:", ex)
    doc.save()
    App.closeDocument(doc.Name)
    print("print offset (assembly -> STL):", tuple(round(v, 3) for v in off))
    return off


if True:   # freecadcmd runs scripts with varying __name__
    os.makedirs(OUT, exist_ok=True)
    print("C=%.3f XD=%.2f ZD=%.3f XI=%.3f ZI=%.3f XS=%.2f DECK_Z=%.3f ZT=%.3f GX=%.2f X0=%.2f X1=%.2f"
          % (C, XD, ZD, XI, ZI, XS, DECK_Z, ZT, GX, X0, X1))
    if not SPLIT:
        body = build()
        bb = body.BoundBox
        print("valid=%s solids=%d vol=%.1f bbox x%.2f..%.2f y%.2f..%.2f z%.2f..%.2f"
              % (body.isValid(), len(body.Solids), body.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        export(body)
    else:
        centre, plL, plR, washer = build_split()
        for nm, sh in (("centre", centre), ("plate-left", plL), ("plate-right", plR)):
            bb = sh.BoundBox
            print("valid=%s %s solids=%d vol=%.1f bbox x%.2f..%.2f y%.2f..%.2f z%.2f..%.2f"
                  % (sh.isValid(), nm, len(sh.Solids), sh.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        print("touch centre/plates %.3f %.3f" % (centre.common(plL).Volume, centre.common(plR).Volume))
        export(centre)                                   # lower-body.* = the centre (deck-down print, as before)
        def save(name, sh, rot):
            d = os.path.join(os.path.dirname(OUT.rstrip("/")), name)
            os.makedirs(d, exist_ok=True)
            doc = App.newDocument(name.replace("-", "_")); o = doc.addObject("Part::Feature", name.replace("-", "_")); o.Shape = sh
            doc.recompute(); doc.saveAs(d + "/" + name + ".FCStd"); Part.export([o], d + "/" + name + ".step")
            p = sh.copy()
            if rot: p.rotate(V(0, 0, 0), V(1, 0, 0), rot)
            b = p.BoundBox; p.translate(V(-b.XMin, -b.YMin, -b.ZMin))
            MeshPart.meshFromShape(Shape=p, LinearDeflection=0.01, AngularDeflection=0.1).write(d + "/" + name + ".stl")
            po = doc.addObject("Part::Feature", "print"); po.Shape = p; Mesh.export([po], d + "/" + name + ".3mf")
            App.closeDocument(doc.Name)
            print("saved", name, "print h %.1f" % p.BoundBox.ZLength)
        save("side-plate-left", plL, 90)                 # outer face (-y) -> bed
        save("side-plate-right", plR, -90)               # outer face (+y) -> bed
        if DOUBLER:
            save("drive-doubler-left", washer, 90)        # outer face on the bed, nut recess up
            save("drive-doubler-right", mirror_y(washer), -90)
        else:
            save("drive-washer", washer, 180)              # recess up in the print
        cap = Part.makeCylinder(AXLE_CAP[0] / 2, AXLE_CAP[1]).cut(Part.makeCylinder(AXLE_D / 2, AXLE_CAP[1] + 2, V(0, 0, -1)))
        save("axle-cap", cap, 0)
