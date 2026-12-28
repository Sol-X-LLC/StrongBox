"""Zdiff of candidate pair geometries on the R4 rows (xs2d, solver A of the stackup folder). CALCULATED, 2D quasi-static, nominal.
usage: r4_rungs.py STACKUP-ROGERS-R4.json out.json outer|inner W/G [W/G ...]   (PYTHONPATH holds xs2d.py)"""
import json, sys
import xs2d as X
J = json.load(open(sys.argv[1])); L = {l["name"]: l for l in J["layers"]}
kind = sys.argv[3]
if kind == "outer":
    base = dict(h=L["dielectric 1"]["t_mm"], t=L["F.Cu"]["t_mm"], er=L["dielectric 1"]["er"], tm=L["F.Mask"]["t_mm"], erm=L["F.Mask"]["er"], etch=0.0); f = X.microstrip
else:
    base = dict(below=L["dielectric 2"]["t_mm"], above=L["dielectric 3"]["t_mm"], t=L["In2.Cu"]["t_mm"], er_below=L["dielectric 2"]["er"], er_above=L["dielectric 3"]["er"], etch=0.0); f = X.stripline
out = {"rows_sha256": J.get("rows_sha256"), "solver": "xs2d %s hmin 0.004 mm, nominal rows, no tolerance corner" % f.__name__, "layer": kind, "cases": []}
for x in sys.argv[4:]:
    w, s = map(float, x.split("/")); r = f(hmin=0.004, w=w, s=s, **base)
    out["cases"].append({"w_mm": w, "gap_mm": s, "zdiff_ohm": round(float(r["zdiff"]), 2), "envelope_mm": round(2 * w + s, 3)})
    print(kind, w, s, round(float(r["zdiff"]), 2), flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
