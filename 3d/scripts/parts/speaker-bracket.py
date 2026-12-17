# Speaker bracket on the lower-body deck. Speaker 28 x 31 x 15 stands vertically, fires to the RIGHT (+y),
# screwed by its 2 side ears (left/right, centre height) (M2 self-tap). Bracket is screwed to the deck by 2 x M3 from below.
# Assembly coords (x front->rear, y left->right, z up). Print: lying on its outer (+y) wall face, no supports.
import os, math, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V, Rotation as R, Placement as P

OUT = r"D:/Arduino/wall-e/3d/output/speaker-bracket/"
DECK_TOP = 46.015
SPK_W_X, SPK_H_Z, SPK_D = 28.0, 31.0, 15.0     # face 28 (x) x 31 (z), depth 15 (along -y from the face)
EAR_C2C_X = 34.5                                # ear hole centres 34.5 apart horizontally (user, C7)
EAR_DX = EAR_C2C_X / 2                          # 17.25
EAR_DZ = 0.0                                    # ears left/right on the horizontal centreline (photo IMG_2577), not diagonal
CX, FACE_Y = -0.5, 93.0                         # speaker centre x (moved 4.5 mm back: TTGO clip front stop at x 22.47), face plane y
WALL_T = 2.5
FOOT_T = 3.0
SPK_LIFT = 5.5                                  # speaker bottom above the foot: clears the M3 deck bosses (top at foot + 5)
CZ = DECK_TOP + FOOT_T + SPK_LIFT + SPK_H_Z / 2  # speaker centre z
CONE_D = 26.0
X0, X1 = CX - EAR_DX - 5.0, CX + EAR_DX + 5.0
Z1 = CZ + SPK_H_Z / 2 + 3.0
HOLES = [(-10.5, 73.3), (9.5, 73.3)]            # must match lower-body SPK_BRACKET_HOLES

wall = Part.makeBox(X1 - X0, WALL_T, Z1 - DECK_TOP, V(X0, FACE_Y, DECK_TOP))
foot = Part.makeBox(X1 - X0, FACE_Y + WALL_T - (HOLES[0][1] - 5.0), FOOT_T, V(X0, HOLES[0][1] - 5.0, DECK_TOP))
body = wall.fuse(foot)
for hx, hy in HOLES:                             # bosses for M3 self-tap from below
    body = body.fuse(Part.makeCylinder(4.5, FOOT_T + 5.0, V(hx, hy, DECK_TOP)))
    body = body.cut(Part.makeCylinder(1.25, FOOT_T + 4.5, V(hx, hy, DECK_TOP - 0.1)))   # self-tap 3.0x10 from below
for gx in (X0, X1 - 2.5):                        # side gussets wall <-> foot
    tri = Part.makePolygon([V(gx, FACE_Y, DECK_TOP + FOOT_T), V(gx, FACE_Y - 14.0, DECK_TOP + FOOT_T),
                            V(gx, FACE_Y, DECK_TOP + FOOT_T + 14.0), V(gx, FACE_Y, DECK_TOP + FOOT_T)])
    body = body.fuse(Part.Face(tri).extrude(V(2.5, 0, 0)))
# cone opening + ear pilots
GRILLE_D, GRILLE_P = 2.5, 3.5                   # grille holes over the cone (hex pattern inside CONE_D)
rows = int(CONE_D / (GRILLE_P * 0.866)) + 2
for j in range(-rows, rows + 1):
    zz = j * GRILLE_P * 0.866
    off = GRILLE_P / 2 if j % 2 else 0.0
    for i in range(-rows, rows + 1):
        xx = i * GRILLE_P + off
        if math.hypot(xx, zz) + GRILLE_D / 2 <= CONE_D / 2:
            body = body.cut(Part.makeCylinder(GRILLE_D / 2, WALL_T + 2, V(CX + xx, FACE_Y - 1, CZ + zz), V(0, 1, 0)))
# ear bosses: the ears sit EAR_SETBACK behind the cone face (photo IMG_2578) -> bosses from the wall to the ear plane,
# M2 self-tap pilot through boss + wall (screw from the speaker's back side through the ear)
EAR_SETBACK, EAR_BOSS_D = 4.0, 6.0              # ear plane 4 mm behind the cone face
EAR_BOSS_H = 7.0                                # user: bosses 7 mm -> cone face stands 3 mm off the wall
SPK_FACE_Y = FACE_Y - EAR_BOSS_H + EAR_SETBACK  # 90.0
for sx, sz in ((1, -1), (-1, 1)):
    ex, ez = CX + sx * EAR_DX, CZ + sz * EAR_DZ
    body = body.fuse(Part.makeCylinder(EAR_BOSS_D / 2, EAR_BOSS_H, V(ex, FACE_Y - EAR_BOSS_H, ez), V(0, 1, 0)))
    body = body.cut(Part.makeCylinder(0.95, EAR_BOSS_H + WALL_T + 2, V(ex, FACE_Y - EAR_BOSS_H - 1, ez), V(0, 1, 0)))
# recess on the inner wall face around the grille: cone excursion room (user)
RECESS_D, RECESS_T = CONE_D + 2.0, 1.0           # d28 x 1.0 deep, wall left 1.5 under the grille
body = body.cut(Part.makeCylinder(RECESS_D / 2, RECESS_T + 0.1, V(CX, FACE_Y - 0.1, CZ), V(0, 1, 0)))
AMP_TRAY = False   # amp moved under the deck (old capacitor spot) -> no tray here
if AMP_TRAY:
    # ---- MAX98357 amp tray on a foot extension (front-left of the speaker), PCB 12 (x) x 18 (y) x 1.6
    AMP_W, AMP_L, AMP_T = 12.0, 18.0, 1.6
    AMP_X0, AMP_Y0 = -35.0, 65.0                   # PCB corner (assembly); slides in along y from the open end
    ACL, RAIL_W, RISE, LIP = 0.4, 1.6, 2.5, 0.8
    ext = Part.makeBox(X0 + 0.5 - (AMP_X0 - ACL - RAIL_W), (AMP_Y0 + AMP_L + 2.0) - (AMP_Y0 - 3.0), FOOT_T,
                       V(AMP_X0 - ACL - RAIL_W, AMP_Y0 - 3.0, DECK_TOP))
    body = body.fuse(ext)
    top = DECK_TOP + FOOT_T + RISE + AMP_T + 0.3
    for rx, lip_x in ((AMP_X0 - ACL - RAIL_W, AMP_X0 - ACL), (AMP_X0 + AMP_W + ACL, AMP_X0 + AMP_W + ACL - LIP)):
        body = body.fuse(Part.makeBox(RAIL_W, AMP_L, top + 1.0 - DECK_TOP, V(rx, AMP_Y0, DECK_TOP)))
        body = body.fuse(Part.makeBox(LIP, AMP_L, 1.0, V(lip_x, AMP_Y0, top)))
        body = body.fuse(Part.makeBox(1.2 if rx < AMP_X0 else 1.2, AMP_L, RISE, V(rx + (RAIL_W if rx < AMP_X0 else -1.2), AMP_Y0, DECK_TOP + FOOT_T)))
    body = body.fuse(Part.makeBox(AMP_W + 2 * (ACL + RAIL_W), 1.6, top + 1.0 - DECK_TOP, V(AMP_X0 - ACL - RAIL_W, AMP_Y0 - 1.6, DECK_TOP)))  # end stop
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1
os.makedirs(OUT, exist_ok=True)
doc = App.newDocument("speaker_bracket"); o = doc.addObject("Part::Feature", "speaker_bracket"); o.Shape = body; doc.recompute()
doc.saveAs(OUT + "speaker-bracket.FCStd"); Part.export([o], OUT + "speaker-bracket.step")
pr = body.copy(); pr.rotate(V(0, 0, 0), V(1, 0, 0), -90)          # outer wall face (+y) down on the bed
bb = pr.BoundBox; pr.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "speaker-bracket.stl")
po = doc.addObject("Part::Feature", "print"); po.Shape = pr; Mesh.export([po], OUT + "speaker-bracket.3mf")
b = body.BoundBox
if AMP_TRAY: print("RESULT amp PCB x %.1f..%.1f y %.1f..%.1f z %.2f" % (AMP_X0, AMP_X0 + AMP_W, AMP_Y0, AMP_Y0 + AMP_L, DECK_TOP + FOOT_T + RISE))
print("RESULT speaker-bracket x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f vol %.1f | speaker centre (%.1f, cone face y %.1f, z %.1f) ears (%.2f,%.2f) (%.2f,%.2f)" % (
    b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax, body.Volume, CX, SPK_FACE_Y, CZ, CX + EAR_DX, CZ - EAR_DZ, CX - EAR_DX, CZ + EAR_DZ))
