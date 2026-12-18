"""Flatten Bambu Studio system profiles (inherits chain) + apply overrides -> full JSON presets for the CLI.
Usage: python resolve_profiles.py <out_dir> <overrides.json>"""
import json, os, sys
BBL = r"C:/Program Files/Bambu Studio/resources/profiles/BBL"

def load(kind, name):
    p = os.path.join(BBL, kind, name + ".json")
    d = json.load(open(p, encoding="utf-8"))
    base = d.get("inherits")
    full = load(kind, base) if base else {}
    full.update({k: v for k, v in d.items() if k != "inherits"})
    return full

out, ov = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
os.makedirs(out, exist_ok=True)
for kind, name in (("machine", "Bambu Lab A1 mini 0.4 nozzle"), ("process", ov["process_base"]),
                   ("filament", ov.get("filament_name", "Bambu PLA Basic @BBL A1M"))):
    d = load(kind, name)
    if kind == "process":
        d["curr_bed_type"] = ov.get("bed_type", "Textured PEI Plate")   # A1 mini stock plate; default "Cool Plate" = 35 C bed -> no adhesion
        d.update(ov["process"]); d["name"] = ov["process_name"]
        d["inherits"] = ""; d["from"] = "User"; d["compatible_printers"] = ["Bambu Lab A1 mini 0.4 nozzle"]
    else:
        d["from"] = "system"
        if kind == "filament":   # optional per-profile filament overrides
            d.update(ov.get("filament", {}))
    d["instantiation"] = "true"
    json.dump(d, open(os.path.join(out, kind + ".json"), "w", encoding="utf-8"), indent=1)
    print("WROTE", kind, d.get("name"), len(d), "keys")
