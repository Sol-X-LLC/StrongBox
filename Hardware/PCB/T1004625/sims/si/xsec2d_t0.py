#!/usr/bin/env python3
"""2D quasi-static reference for zero-thickness copper (what gerber2ems meshes). -> xsec2d_t0.json"""
import json

from si_common import CASES
from xsec2d import solve

out = {}
for n, (w, g) in CASES.items():
    a, b = (solve(w, g, "odd", d, t=0.0) for d in (0.005, 0.0025))
    out[n] = {"Zodd": 2 * b["Z"] - a["Z"], "Zdiff": 2 * (2 * b["Z"] - a["Z"]), "eeff": b["eeff"]}
json.dump(out, open("xsec2d_t0.json", "w"), indent=1)
print(out)
