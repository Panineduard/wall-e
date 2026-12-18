WALL-E camera mount v2 (ESP32-CAM snap-in platform) - print job 2026-12-16 #04
==========================================================================================================
Why v2: all 4 snap hooks of v1 (2026-12-15_01, PLA, 1.2 mm straight arms) broke off; the flash LED had no window.
Changes vs v1 (outline, lens hole and pocket UNCHANGED, so it fits the same bay of the upper shell):
  - hooks tapered ("cone"): 2.2 mm at the root -> 1.4 mm at the top, 7 mm wide (v1 5), catch 0.5 mm (v1 0.6);
  - flash LED window D8 at the board side, widening to D10.4 at the front face (cone, does not shade the light);
    centre 9.5 mm from the "ESP32-CAM" short edge (user), 2 mm from the IO0/IO16/3V3 pin-row long edge
    (photo IMG_2721; the user said 1.5 mm to the side). Parameters LED_FROM_SHORT / LED_FROM_LONG.
  - PETG instead of PLA, 4 walls, 40 % gyroid.
  camera-mount-v2_print.stl   52.8 x 39.5 x 10.1 mm, glue face on the bed, no supports.
NOTE: the upper shell partition needs a matching ~D8 hole in front of the LED (drill it, the shell is printed).
Print settings (baked in): Bambu PETG Basic @BBL A1M 0.4 nozzle, 0.20 mm, 4 walls, 40 % gyroid, Textured PEI 80 C,
  fan 10..30 %, off for the first 3 layers, brim 4 mm outer_only gap 0.1, first layer 20 mm/s.
  Estimated 22 min, 6.3 g (sliced and checked: M190 S80, brim_width 4, fan_max_speed 30).
Files: camera-mount-v2_PROJECT.3mf (editable), camera-mount-v2_SLICED.gcode.3mf, camera-mount-v2_print.stl,
  camera-mount-v2.step, profile_overrides.json, profile/, camera-mount-v2_script_snapshot.py (scripts/parts/camera-mount.py).
  v1 geometry kept as output/camera-mount/camera-mount_printed-v1.step.
Result notes: (fill in after printing)
