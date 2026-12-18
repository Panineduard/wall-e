# ESP32-S3 DevKitC-1 (clone, user-measured PCB 57 x 28) holder - replaces the TTGO clip on the SAME 2 deck holes.
# Board mounted UPSIDE DOWN (user): module + USB-C face the deck, header pins point up (Dupont from above).
# The board rests on its module shield and the USB-C shells on a flat floor. The module antenna overhangs the
# PCB by ~6 mm at the FRONT and floats in air. USB-C at the rear, past the deck edge, so the plugs are free.
# Held by 4 snap arms whose lips press on the header plastic, 2 front stops beside the antenna and 2 rear corner stops.
# Fixing: 2 x self-tap 3.0x10, heads sunk flush in the floor (under the module), into the old TTGO-clip pilots.
# Print: base on the bed, no supports.
# Part coords = assembly coords minus (0, 0, DECK_TOP); x front->rear, y left->right.
import os, Part, Mesh, MeshPart, FreeCAD as App
from FreeCAD import Vector as V

OUT = r"D:/Arduino/wall-e/3d/output/esp32s3-holder/"
PCB_L, PCB_W, PCB_T = 57.0, 28.0, 1.6        # user measurement
ANT = 6.0                                    # antenna overhang beyond the PCB front end (user)
MOD_H = 3.1                                  # module / USB-C height under the PCB (WROOM-1 3.1)
MOD_W = 18.0                                 # module width (antenna in between the front stops)
HDR_H = 2.5                                  # header plastic above the PCB (pins up)
CL = 0.3
FLOOR = 3.0
YC = 73.5                                    # board centreline (old TTGO centre)
PCB_X0 = 29.0                                # PCB front end -> antenna tip 23.0 (speaker bracket ends x 21.75)
PCB_X1 = PCB_X0 + PCB_L                      # 86.0: USB end 0.5 behind the deck rear edge (85.47)
HOLES = [(34.47, 71.5), (49.47, 71.5)]       # deck pilots (old TTGO clip holes), unchanged printed deck
HEAD_D, HEAD_H = 6.0, 2.4                    # pan head 3.0 (5.6 x 2.2) + clearance -> 0.6 skin under the head
ARM_T, ARM_L, LIP = 1.2, 8.0, 0.8
ARM_X = [36.0, 70.0]                         # arm centres along x (x of the arm start)
POST = 2.0

z_pcb0 = FLOOR + MOD_H                       # PCB underside
z_pcb1 = z_pcb0 + PCB_T
z_lip = z_pcb1 + HDR_H + CL                  # lip underside sits just above the header plastic
yi = PCB_W / 2 + CL                          # inner face of the arms (|dy|)
yo = yi + ARM_T
bx0, bx1 = PCB_X0 - CL - POST, PCB_X1 + CL + POST

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

body = box(bx0, bx1, YC - yo, YC + yo, 0, FLOOR)
# front stops: beside the antenna/module, up to the PCB top, against the PCB front end face
for s in (-1, 1):
    ya, yb = sorted((YC + s * (MOD_W / 2 + 0.6), YC + s * yo))
    body = body.fuse(box(bx0, PCB_X0 - CL, ya, yb, 0, z_pcb1))
# rear stops: at the very corners (USB-C connectors sit between them)
for s in (-1, 1):
    ya, yb = sorted((YC + s * (PCB_W / 2 - 1.5), YC + s * yo))
    body = body.fuse(box(PCB_X1 + CL, bx1, ya, yb, 0, z_pcb1))
# snap arms with lips (triangular: flat underside, sloped top for snap-in)
for xa in ARM_X:
    for s in (-1, 1):
        ya, yb = sorted((YC + s * yi, YC + s * yo))
        body = body.fuse(box(xa, xa + ARM_L, ya, yb, 0, z_lip + 1.0))
        p = [V(xa, YC + s * yi, z_lip), V(xa, YC + s * (yi - LIP), z_lip), V(xa, YC + s * yi, z_lip + 1.0 + LIP), V(xa, YC + s * yi, z_lip)]
        body = body.fuse(Part.Face(Part.makePolygon(p)).extrude(V(ARM_L, 0, 0)))
# USB-C plugs: no floor behind the PCB end between the corner stops (plug overmold hangs 3.3 below the jack centre)
body = body.cut(box(PCB_X1 + CL, bx1 + 1, YC - (PCB_W / 2 - 1.5), YC + (PCB_W / 2 - 1.5), -1, FLOOR + 1))
# floor window under the free middle (saves plastic; module and USB shells keep their support)
body = body.cut(box(PCB_X0 + 24.0, PCB_X1 - 10.0, YC - 8.0, YC + 8.0, -1, FLOOR + 1))
# screw holes: clearance + flush counterbore
for hx, hy in HOLES:
    body = body.cut(Part.makeCylinder(1.7, 20, V(hx, hy, -1)))
    body = body.cut(Part.makeCylinder(HEAD_D / 2, 20, V(hx, hy, FLOOR - HEAD_H)))
body = body.removeSplitter()
assert body.isValid() and len(body.Solids) == 1

def board():
    """dummy: PCB + module + antenna + USB-C + header plastic, part coords"""
    b = box(PCB_X0, PCB_X1, YC - PCB_W / 2, YC + PCB_W / 2, z_pcb0, z_pcb1)
    b = b.fuse(box(PCB_X0 - ANT, PCB_X0 + 19.5, YC - MOD_W / 2, YC + MOD_W / 2, FLOOR, z_pcb0))
    b = b.fuse(box(PCB_X1 - 7.5, PCB_X1 + 1.0, YC - 10.5, YC + 10.5, FLOOR, z_pcb0))      # 2 x USB-C
    for s in (-1, 1):
        b = b.fuse(box(PCB_X0 + 0.5, PCB_X1 - 0.5, YC + s * PCB_W / 2 - (2.54 if s > 0 else 0), YC + s * PCB_W / 2 + (0 if s > 0 else 2.54), z_pcb1, z_pcb1 + HDR_H))
    return b

if True:
    os.makedirs(OUT, exist_ok=True)
    doc = App.newDocument("esp32s3_holder"); o = doc.addObject("Part::Feature", "esp32s3_holder"); o.Shape = body; doc.recompute()
    doc.saveAs(OUT + "esp32s3-holder.FCStd"); Part.export([o], OUT + "esp32s3-holder.step")
    MeshPart.meshFromShape(Shape=body, LinearDeflection=0.01, AngularDeflection=0.1).write(OUT + "esp32s3-holder.stl")
    Mesh.export([o], OUT + "esp32s3-holder.3mf")
    board().exportStep(OUT + "esp32s3-board-dummy.step")
    print("CLASH board-holder %.2f" % board().common(body).Volume)
    bb = body.BoundBox
    print("RESULT esp32s3-holder %.1f x %.1f x %.1f vol %.1f  bbox x %.2f..%.2f y %.2f..%.2f" % (bb.XLength, bb.YLength, bb.ZLength, body.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax))
