WALL-E upper shell with CAMERA BAY + 4th ear - print job 2026-12-16 #02 (replaces #01: front post notched for the PRINTED lid lip)   (material: PETG, the only one left)
==========================================================================================================
Part: upper-shell_print.stl  138.2 x 114.0 x 50.0 mm, prints upright (open bottom on the bed), no supports.
  - Raised camera panel on the front (+x, the OLED side), 5 mm proud of the front face, y 19.8..64.2.
    Pocket for the printed ESP32-CAM platform (2026-12-15_01_camera-mount, 52.8 x 39.5 x 2.2): it drops in
    from the top (before the lid), lens end UP, glue face to the front skin (1.6 mm, lens hole D8.6 + 45 deg chamfer).
    Lens centre y 42 (7 mm left of the middle: further right the platform hits the ESP32-S3 holder/board/Dupont).
    The platform hangs 3.1 mm below the shell, in front of the OLED cover's screw heads (cover unchanged).
    Back lips (2.5 mm over the flange) hold it; the lid holds the top; double-sided tape to the skin.
  - 4th foot ear at (82.5, 92): the old deck boss (77.47, 91) is blocked by the ESP32 holder's snap arm.
    DRILL a 2.5 mm pilot ~7 mm deep into the deck through the ear hole, then self-tap 3.0x10.
  - Charge meter moved to the right of the bay; hatch outline dropped; 4 rivets on the camera panel.
  - Front lid post moved (it was inside the bay). LID: no reprint needed - drill a 3.4 mm hole in the old lid
    5.5 mm in from the FRONT edge and 15.5 mm from the LEFT edge (the old front hole was 30 mm from the left edge).
  Height unchanged (H 50), so the neck / MG995 / head stay where they were.
Print settings (baked in): Bambu PETG Basic, 0.20 mm, 3 walls, 15 % gyroid, nozzle 245, Textured PEI 75 C.
  Anti-warp (footprint 138 mm, thin walls on the bed): brim 8 mm outer_and_inner, gap 0.1 (PETG fuses to a 0 gap),
  first layer 20 mm/s, fan off for 3 layers then 10..30 % (overhang 60), elephant-foot 0.15.
  Estimated 2 h 37 min, 68 g.
Fit checked against every printed part in WallE_LowerBody.FCStd + the printed lid v1 + the printed camera platform: 0 overlap.
Files: upper-shell_PROJECT.3mf (editable, open in Bambu Studio), upper-shell_SLICED.gcode.3mf, upper-shell_print.stl,
  upper-shell.step, profile_overrides.json, profile/, upper-body_script_snapshot.py (scripts/parts/upper-body.py).
Result notes: (fill in after printing)

SUPERSEDED by 2026-12-16_03_upper-shell-camera-petg80 (bed 80 C as for the wheels).
