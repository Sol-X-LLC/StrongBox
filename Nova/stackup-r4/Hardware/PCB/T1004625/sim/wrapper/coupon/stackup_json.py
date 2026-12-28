#!/usr/bin/env python3
"""Convert si-geometry.json / STACKUP.json / stackup-used.json to the fab/stackup.json gerber2ems reads.
usage: stackup_json.py <in.json> <fab/stackup.json>"""
import json, sys

g = json.load(open(sys.argv[1]))
lays = g.get("stackup") or g["layers"]
out, n = [], 0
for lay in lays:
    if lay["type"] == "copper":
        out.append({"name": lay["name"], "type": "copper", "thickness": lay["t_mm"], "epsilon": None, "lossTangent": None})
    elif lay["type"] in ("core", "prepreg"):
        n += 1
        out.append({"name": f"dielectric {n}", "type": lay["type"], "thickness": lay["t_mm"], "material": lay.get("material"),
                    "epsilon": lay["er"], "lossTangent": lay["df"]})
json.dump({"layers": out, "format_version": "1.0"}, open(sys.argv[2], "w"), indent=1)
print(len(out), "layers,", n, "dielectrics")
