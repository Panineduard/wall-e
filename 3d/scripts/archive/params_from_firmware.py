import FreeCAD as App
doc = App.getDocument("WallE_LowerBody"); sh = doc.getObject("Params")
known = {"Driver_L":43.0,"Driver_W":43.0,"Driver_H":27.0,"Amp_L":23.0,"Amp_W":18.0}
for a,v in known.items():
    c = sh.getCellFromAlias(a)
    if c:
        sh.set(c, f"={v}mm"); r = c[1:]; sh.set(f"D{r}", sh.getContents(f"D{r}").replace("MEASURE","typical, VERIFY"))
notes = {"Driver_L":"L298N module","Amp_L":"MAX98357","TTGO_L":"LILYGO TTGO T8 V1.7","Bat_L":"2S LiPo 7.4V or 6xAA"}
for a,n in notes.items():
    c = sh.getCellFromAlias(a); r = c[1:]; sh.set(f"D{r}", n + " — " + sh.getContents(f"D{r}"))
doc.recompute(); doc.save(); print("OK")
