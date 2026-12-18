// =====================================================================
//  WALL-E  -  ESP32-CAM (AI-Thinker) snap-fit mount
//  Flat plate with a lens hole; the board clicks in from the back.
//  The flat front face (Z = 0) is stuck with double-sided tape to the
//  inner side of the robot's upper partition. Board stands VERTICAL:
//  the 40 mm side is vertical, the lens end (5V / GND pins) is on top.
//
//  Coordinates:  X = across board (27 mm), Y = up (40 mm side, +Y = top,
//  lens end), Z = from the partition towards the inside of the robot.
//  Print orientation: exactly as modelled - front face (Z=0) on the bed,
//  snap arms pointing up. No supports needed.
//  Units: mm.  Recommended material: PETG (PLA works, arms flex less).
// =====================================================================

/* ---------------- Board (measure yours!) ---------------- */
pcb_w        = 27.2;  // board width (short side)
pcb_l        = 40.5;  // board length (long side, vertical)
pcb_t        = 1.6;   // PCB thickness
lens_from_top = 9.0;  // lens centre from the top (5V-pin) short edge. Photo suggests 9..10
lens_x       = 0;     // lens offset across the width from centre (0 = centred, 13.5 mm)
lens_protrude = 6.0;  // lens barrel height above the PCB face (camera side)
lens_d       = 7.0;   // lens barrel diameter

/* ---------------- Fit / tolerances ---------------- */
clr_x        = 0.25;  // gap PCB <-> long side walls (each side)
clr_y        = 0.20;  // gap PCB <-> snap arms (each end)
lens_hole_d  = 8.6;   // hole for the lens in the plate (lens_d + ~0.8 per side)

/* ---------------- Plate ---------------- */
plate_t      = 1.6;   // front plate thickness (tape side)
flange       = 4.0;   // extra plate rim around the walls (tape area)
plate_r      = 3.0;   // plate corner radius
wall_t       = 1.6;   // side wall thickness
// Gap between plate and PCB face. Chosen so that the lens tip ends
// flush with the tape face:  plate_t + standoff = lens_protrude.
standoff     = lens_protrude - plate_t;   // = 4.4 mm (clears the metal can + camera block)
pad_len      = 3.0;   // corner support pads: length along Y
pad_w        = 1.2;   // corner support pads: width across X (only touch the PCB rim)

/* ---------------- Snap arms (one at each short edge) ---------------- */
arm_w        = 8.0;   // arm width (along X)
arm_t        = 1.2;   // arm thickness (bending direction, Y)
arm_slot     = 0.6;   // free slot around the arm
arm_root_z   = 0.8;   // arm root height: plate is thinned to this under the arm (longer, softer arm)
hook_over    = 0.7;   // hook protrusion from the arm face (overlap on PCB = hook_over - clr_y)
hook_h       = 1.4;   // hook height (lead-in ramp)
hook_play    = 0.1;   // vertical play between PCB back face and hook

/* ---------------- Options ---------------- */
led_window   = true;  // small window for the white flash LED
led_from_bottom = 10.0;  // LED centre from the bottom short edge
led_from_side   = 1.6;   // LED centre from the long edge (the 3V3/GND pin row side)
led_win      = 4.0;   // window size

$fn = 64;

/* ---------------- Derived ---------------- */
in_x  = pcb_w + 2*clr_x;          // pocket inside size
in_y  = pcb_l + 2*clr_y;
out_x = in_x + 2*wall_t;          // wall outer size
out_y = in_y + 2*wall_t;
pl_x  = out_x + 2*flange;         // plate size
pl_y  = out_y + 2*flange;
z_face = plate_t + standoff;      // PCB camera-side face
z_back = z_face + pcb_t;          // PCB back face (pins side)
z_wall = z_back - 0.3;            // long walls stop just below the PCB back (Dupont plugs clear)
z_hook = z_back + hook_play;      // hook retention face
z_arm  = z_hook + hook_h;         // arm top
lens_y = pcb_l/2 - lens_from_top; // lens centre (board is centred on origin)

module rrect(x, y, h, r) {
    linear_extrude(h) offset(r) square([x - 2*r, y - 2*r], center = true);
}

// one snap arm at +Y end; mirrored for -Y
module arm_cut() {   // trench around the arm
    translate([-(arm_w/2 + arm_slot), in_y/2 - arm_slot, arm_root_z])
        cube([arm_w + 2*arm_slot, wall_t + arm_slot + 0.01, 50]);
}
module arm() {
    translate([-arm_w/2, in_y/2, arm_root_z]) cube([arm_w, arm_t, z_arm - arm_root_z]);
    // hook: flat retention face at z_hook, ramp (lead-in) up to the arm top
    translate([arm_w/2, in_y/2, 0]) rotate([0, -90, 0])
        linear_extrude(arm_w)
            polygon([[z_hook, 0], [z_hook, -hook_over], [z_arm, 0]]);
}

module camera_mount() {
    difference() {
        union() {
            rrect(pl_x, pl_y, plate_t, plate_r);          // tape plate
            difference() {                                  // walls
                rrect(out_x, out_y, z_wall, 1.0);
                translate([0, 0, -1]) rrect(in_x, in_y, 50, 0.3);
            }
            // short-end walls up to the hook level (arms are cut out of them)
            for (s = [-1, 1]) scale([1, s, 1])
                translate([-out_x/2, in_y/2, 0]) cube([out_x, wall_t, z_arm]);
            // corner support pads (touch only the PCB rim, clear of components)
            for (sx = [-1, 1], sy = [-1, 1]) scale([sx, sy, 1])
                translate([in_x/2 - pad_w, in_y/2 - pad_len, 0]) cube([pad_w, pad_len, z_face]);
        }
        // trench around the arms + lens hole + LED window
        for (s = [-1, 1]) scale([1, s, 1]) arm_cut();
        translate([lens_x, lens_y, -1]) cylinder(d = lens_hole_d, h = plate_t + 2);
        if (led_window)
            translate([-(pcb_w/2 - led_from_side), -pcb_l/2 + led_from_bottom, -1])
                linear_extrude(plate_t + 2) square(led_win, center = true);
    }
    for (s = [-1, 1]) scale([1, s, 1]) arm();
}

camera_mount();

// Ghost of the board for checking (not printed): uncomment
// %translate([-pcb_w/2, -pcb_l/2, z_face]) cube([pcb_w, pcb_l, pcb_t]);
// %translate([lens_x, lens_y, z_face - lens_protrude]) cylinder(d = lens_d, h = lens_protrude);
