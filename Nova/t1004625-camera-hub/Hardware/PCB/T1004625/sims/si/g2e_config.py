#!/usr/bin/env python3
"""Turn si-wrapper slice output into gerber2ems input with MSL ports (run inside the slice dir)."""
import csv
import json
import sys

from si_common import H, T, ER, TAND

w, mesh = float(sys.argv[1]), float(sys.argv[2])
rows = list(csv.reader(open("fab/coupon-top-pos.csv")))
sp = [r for r in rows[1:] if r[0].startswith("SP")]
mid = sum(float(r[3]) for r in sp) / len(sp)
for r in sp:  # MSL port must point along the trace, into the board
    r[5] = "270.000000" if float(r[3]) < mid else "90.000000"
csv.writer(open("fab/coupon-top-pos.csv", "w"), quoting=csv.QUOTE_MINIMAL).writerows(rows[:1] + sp)

lay = lambda n, k, th, er=None, tl=None: {"name": n, "type": k, "color": None, "thickness": th,
                                          "material": "RO4003C" if er else None, "epsilon": er, "lossTangent": tl}
json.dump({"layers": [lay("F.Cu", "copper", T), lay("dielectric 1", "core", H, ER, TAND),
                      lay("B.Cu", "copper", T)], "format_version": "1.0"}, open("fab/stackup.json", "w"), indent=1)

c = json.load(open("simulation.json"))
c["frequency"] = {"start": 1e8, "stop": 7.5e9}
c["pixel_size"] = 2.5
c["grid"] = {"inter_layers": 8, "optimal": mesh, "diagonal": mesh, "perpendicular": 150, "max": 250,
             "margin": {"xy": 1000, "z": 1000}}
for p in c["ports"]:
    p.pop("type", None)
    p.update(type="msl", width=w * 1000, length=1000, plane=1)
json.dump(c, open("simulation.json", "w"), indent=2)
