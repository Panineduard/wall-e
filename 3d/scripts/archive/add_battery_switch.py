import FreeCAD as App
doc = App.getDocument("WallE_LowerBody"); sh = doc.getObject("Params")
rows = [("Bat_L",0.0,"mm","driver battery pack length (MEASURE)"),("Bat_W",0.0,"mm","MEASURE"),("Bat_H",0.0,"mm","MEASURE"),
        ("Sw_L",0.0,"mm","power switch body (MEASURE)"),("Sw_W",0.0,"mm","MEASURE"),("Sw_hole",0.0,"mm","panel cut-out / thread dia (MEASURE)")]
r = 2
while sh.getContents(f"A{r}"): r += 1
for i,(a,v,u,n) in enumerate(rows, start=r):
    if sh.getCellFromAlias(a): continue
    sh.set(f"A{i}",a); sh.set(f"B{i}",f"={v}{u}"); sh.set(f"C{i}",u); sh.set(f"D{i}",n); sh.setAlias(f"B{i}",a)
doc.recompute(); doc.save(); print("OK rows to", r+len(rows)-1)
