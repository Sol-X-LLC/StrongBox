#!/usr/bin/env python3
"""Check that every copper layer height of a gerber2ems slice is a z mesh line of the openEMS model.

usage: mesh_check.py <slice_dir> <out.json>
A plane whose height is not a mesh line is silently dropped from an FDTD model (clean log, wrong answer).
gerber2ems models copper with zero thickness, so the copper heights are the cumulative dielectric thicknesses of
fab/stackup.json; they are compared with <ZLines> of ems/geometry/geometry.xml (tolerance 0.5 um).  Exit 2 on a miss.
"""
import re, sys, json, pathlib
d = pathlib.Path(sys.argv[1]); xml = (d / "ems/geometry/geometry.xml").read_text(); st = json.load(open(d / "fab/stackup.json"))["layers"]
unit = float(re.search(r'<RectilinearGrid[^>]*DeltaUnit="([^"]+)"', xml).group(1))
z_um = sorted(float(x) * unit * 1e6 for x in re.search(r"<ZLines[^>]*>([^<]*)", xml).group(1).split(","))
nx = len(re.search(r"<XLines[^>]*>([^<]*)", xml).group(1).split(",")); ny = len(re.search(r"<YLines[^>]*>([^<]*)", xml).group(1).split(","))
rows = []; depth = 0.0; first = True
for l in st:
    if l["type"] == "copper":
        near = min(z_um, key=lambda z: abs(abs(z) - depth)) if z_um else None
        rows.append(dict(layer=l["name"], expected_depth_um=round(depth, 2), nearest_mesh_line_um=round(near, 2), miss_um=round(abs(abs(near) - depth), 3)))
    elif l["type"] in ("core", "prepreg"):
        depth += l["thickness"] * 1000.0
ok = all(r["miss_um"] <= 0.5 for r in rows)
res = dict(slice=d.name, copper_layers=len(rows), all_copper_heights_are_mesh_lines=ok, tolerance_um=0.5, z_lines=len(z_um), x_lines=nx, y_lines=ny,
           z_lines_inside_board=sum(1 for z in z_um if -depth - 0.01 <= z <= 0.01), rows=rows)
json.dump(res, open(sys.argv[2], "w"), indent=1); print(json.dumps(res)[:400]); sys.exit(0 if ok else 2)
