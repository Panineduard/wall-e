import FreeCAD as App
doc = App.getDocument("WallE_LowerBody"); sh = doc.getObject("Params")
vals = {  # alias: (value, unit, note)
 "Belt_pitch": (5.0,"mm","HTD5M assumed: 4.6 measured on tooth tips (A2)"),
 "Belt_teeth": (54,"","A1 -> L=270mm"),
 "Belt_width": (7.0,"mm","A3"),
 "Belt_thick": (2.0,"mm","A3 backing"),
 "Belt_tooth_h": (2.5,"mm","A3"),
 "Spk_L": (31.0,"mm","C7 28x31"), "Spk_W": (28.0,"mm","C7"), "Spk_H": (15.0,"mm","C7"),
 "Spk_ear_c2c": (34.5,"mm","C7"), "Spk_ear_hole": (2.5,"mm","C7"),
 "LED_L": (60.0,"mm","C9"), "LED_W": (20.0,"mm","C9"), "LED_pcb_t": (1.0,"mm","C9"),
 "LED_h_parts": (3.0,"mm","C9"), "LED_h_leds": (7.0,"mm","C9"), "LED_pitch": (5.5,"mm","C9"),
 "Sw_L": (20.0,"mm","C5 rocker"), "Sw_W": (12.0,"mm","C5"),
 "TTGO_L": (60.0,"mm","D1 USB access"), "TTGO_W": (26.0,"mm","D1"),
 "Amp_L": (18.0,"mm","D3"), "Amp_W": (12.0,"mm","D3"),
 "Cap_D": (19.0,"mm","D5 4700uF"), "Cap_H": (35.0,"mm","D5"),
 "Box_L": (90.0,"mm","E1 start value"), "Box_W": (90.0,"mm","E1"), "Box_H": (50.0,"mm","E1"),
 "Driver_hole_c2c": (37.0,"mm","L298N web, VERIFY"), "Driver_hole_d": (3.2,"mm","L298N web"),
 "Bat_cfg": (0,"","2S2P (C3) - cell type? 18650 assumed 37x37x70"),
 "Bat_L": (70.0,"mm","ASSUMED 2S2P 18650"), "Bat_W": (37.0,"mm","ASSUMED"), "Bat_H": (37.0,"mm","ASSUMED"),
}
r = 2
while sh.getContents(f"A{r}"): r += 1
for a,(v,u,n) in vals.items():
    c = sh.getCellFromAlias(a)
    if not c:
        c = f"B{r}"; sh.set(f"A{r}", a); sh.setAlias(c, a); r += 1
    row = c[1:]
    sh.set(c, f"={v}{u}" if u else f"={v}"); sh.set(f"C{row}", u); sh.set(f"D{row}", n)
doc.recompute(); doc.save(); print("OK rows", r-1)
