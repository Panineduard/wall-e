WALL-E camera mount (ESP32-CAM snap-in platform) - print job 2026-12-15 #01
==========================================================================================================
Part: flat platform the AI-Thinker ESP32-CAM (40.5 x 27.2 x 1.6) snaps into, camera face down, lens through
  a D8 hole; the flat bottom is the glue / double-sided tape face (stuck to the inside of the upper front
  partition). Board vertical in the robot: the 40 mm side up.
  camera-mount_print.stl   52.8 x 39.5 x 10.1 mm, plate 2.2 mm, R4 corners, 6 mm tape flange.
                           Lens hole D8 (0.6 chamfer), centre 9.0 mm from the 5V / 3V3-IO16 short edge,
                           13.5 mm from a long edge. Lens tip ends 0.2 mm behind the front face.
                           4 corner snap hooks on the short edges (1.2 thick, 0.6 overhang, 0.3 mm over the PCB),
                           low side guides on the long edges; back open for Dupont wires (5V, GND, IO13, IO2).
  Source: scripts/parts/camera-mount.py (snapshot here), stages in output/camera-mount/stages/.
CHECK BEFORE PRINTING: lens centre to short edge (9 mm used, photo suggests ~10) -> LENS_FROM_EDGE;
  height of the camera holder under the lens (assumed ~4.4 mm from the PCB).
Print settings (baked in): Bambu PLA Basic, 0.20 mm, 3 walls, 25 % gyroid, glue face on the bed,
  no supports, brim 3 mm outer_only gap 0.1, first layer 25 mm/s, Textured PEI 65 C.
  Small part (< 60 mm), rounded corners: normal profile, no anti-warp fan limits. Estimated 16 min, 6.5 g.
Assembly: push the board in camera-first until all 4 hooks click; to remove, flex the two hooks on one
  short edge outward. Stick to the partition with double-sided tape, lens centred on the partition hole.
Files: camera-mount_PROJECT.3mf (editable), camera-mount_SLICED.gcode.3mf, camera-mount_print.stl,
  camera-mount.step, profile_overrides.json, profile/, camera-mount_script_snapshot.py.
Result notes: (fill in after printing)
