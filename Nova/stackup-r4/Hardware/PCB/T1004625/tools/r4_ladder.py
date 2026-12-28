#!/usr/bin/env python3
"""Solve the differential impedance of every pair geometry the board may carry on the rows of stackup/STACKUP.json
and write stackup/pair-ladder.json (read by stackup/apply_stackup.py into si-geometry.json).

usage: r4_ladder.py --outer W,G[;W,G..] --inner W,G[;W,G..] [--neck-outer W,G] [--neck-inner W,G]
The first geometry of a layer is the target, the next ones are compact pairs for tight places, the neck is the
routed geometry left where nothing else fits. Solver: stackup/solver/xs2d.py (2D quasi-static, needs numpy).
CALCULATED, nominal only: tolerance corners are solved for the target geometry only (stackup/rogers-R4/); for every
other rung they are UNMEASURED. Nothing built or measured.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "stackup", "solver"))
import xs2d as X

two = lambda s: [tuple(float(v) for v in x.split(",")) for x in s.split(";") if x]
ap = argparse.ArgumentParser()
ap.add_argument("--outer", type=two, default=[(0.30, 0.17)])
ap.add_argument("--inner", type=two, default=[(0.16, 0.125)])
ap.add_argument("--neck-outer", dest="neck_outer", type=two, default=[(0.14, 0.11)])
ap.add_argument("--neck-inner", dest="neck_inner", type=two, default=[(0.11, 0.13)])
ap.add_argument("--stackup", default=os.path.join(HERE, "stackup", "STACKUP.json"))
ap.add_argument("--out", default=os.path.join(HERE, "stackup", "pair-ladder.json"))
ap.add_argument("--hmin", type=float, default=0.004)
a = ap.parse_args()
J = json.load(open(a.stackup))
L = {l["name"]: l for l in J["layers"]}
ms = dict(h=L["dielectric 1"]["t_mm"], t=L["F.Cu"]["t_mm"], er=L["dielectric 1"]["er"], tm=L["F.Mask"]["t_mm"], erm=L["F.Mask"]["er"], etch=0.0)
# In2 sits on the In1/In2 core (below) and faces In3 through the bondply opening (above)
sl = dict(below=L["dielectric 2"]["t_mm"], above=L["dielectric 3"]["t_mm"], t=L["In2.Cu"]["t_mm"],
          er_below=L["dielectric 2"]["er"], er_above=L["dielectric 3"]["er"], etch=0.0)
lo, hi = J["geometry_90ohm"]["window_ohm"]


def rungs(kind, ladder, neck):
    out = []
    for k, (w, g) in enumerate(list(ladder) + list(neck)):
        r = (X.microstrip if kind == "ms" else X.stripline)(hmin=a.hmin, w=w, s=g, **(ms if kind == "ms" else sl))
        z = round(float(r["zdiff"]), 2)
        role = "target" if k == 0 else "routed neck" if k >= len(ladder) else "compact"
        out.append({"role": role, "width_mm": w, "gap_mm": g, "zdiff_ohm": z, "inside_window_nominal": lo <= z <= hi,
                    "tolerance_corners": "stackup lane solve of the target geometry (STACKUP.json geometry_90ohm)" if k == 0 else "UNMEASURED"})
        print(kind, role, w, g, z, flush=True)
    return out


res = {"rows_sha256": J["rows_sha256"], "construction": J["id"], "window_ohm": [lo, hi],
       "evidence_class": "CALCULATED (2D quasi-static, one solver, one mesh); nominal only; nothing built or measured",
       "solver": "stackup/solver/xs2d.py, hmin %.3f mm" % a.hmin,
       "use": "tools/r4_widen.py takes the first rung that keeps clearance, both legs of a pair the same rung; per-pair lengths per rung: r4-widen-report.json",
       "outer": {"layers": ["F.Cu", "B.Cu"], "rungs": rungs("ms", a.outer, a.neck_outer)},
       "inner": {"layers": ["In2.Cu"], "rungs": rungs("sl", a.inner, a.neck_inner)}}
json.dump(res, open(a.out, "w"), indent=1)
print("wrote", a.out)
