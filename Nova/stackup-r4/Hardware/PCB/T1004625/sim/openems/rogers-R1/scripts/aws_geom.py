#!/usr/bin/env python3
"""Outside-review geometries on the R1 outer row (F.Cu over one RO4450F ply), CALCULATED (2D quasi-static).
usage: aws_geom.py <STACKUP-ROGERS.json> <out.json>   (from Hardware/PCB/T1004625; needs numpy, scipy)
Two solvers per geometry: A = stackup/solver/xs2d.py (finite volume), B = stackup/solver/fd2d_ref.py (energy method).
Corners: one parameter at a time, plus root-sum-square of the deviations."""
import json, sys, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "stackup" / "solver"))
import xs2d, fd2d_ref
J = json.load(open(sys.argv[1])); L = {l["name"]: l for l in J["layers"]}
NOM = dict(h=L["dielectric 1"]["t_mm"], t=L["F.Cu"]["t_mm"], er=L["dielectric 1"]["er"], tm=L["F.Mask"]["t_mm"])
ERM = L["F.Mask"]["er"]
GEOM = [("0.30/0.17 (outside review: quoted as the outer pairs)", 0.30, 0.17), ("0.20/0.20 (review seat geometry)", 0.20, 0.20),
        ("0.16/0.17 (review suggested start)", 0.16, 0.17), ("0.14/0.11 (routed on the pinned board)", 0.14, 0.11)]


def za(w, s, hmin=0.001, **k):
    a = dict(NOM, **k)
    return float(xs2d.microstrip(w, s, h=a["h"], t=a["t"], er=a["er"], tm=a["tm"], erm=ERM, hmin=hmin)["zdiff"])


def zb(w, s):
    r = fd2d_ref.microstrip(w, s, 0.001, h=NOM["h"], t=NOM["t"], er=NOM["er"], mask=True, tm=NOM["tm"], erm=ERM)
    return float(r[0])


rows = []
for label, w, s in GEOM:
    nom = za(w, s)
    corners = {"ply 0.081": za(w, s, h=0.081), "ply 0.117": za(w, s, h=0.117), "Dk 3.42": za(w, s, er=3.42), "Dk 3.62": za(w, s, er=3.62),
               "width -10%": za(0.9 * w, s + 0.1 * w), "width +10%": za(1.1 * w, s - 0.1 * w), "copper 0.033": za(w, s, t=0.033),
               "copper 0.050": za(w, s, t=0.050), "no mask": za(w, s, tm=0.0), "mask 0.025": za(w, s, tm=0.025)}
    lo = nom - math.sqrt(sum(min(0, v - nom) ** 2 for v in corners.values()))
    hi = nom + math.sqrt(sum(max(0, v - nom) ** 2 for v in corners.values()))
    b = zb(w, s)
    r = dict(geometry=label, width_mm=w, gap_mm=s, zdiff_nominal_ohm=round(nom, 2), zdiff_solver_B_ohm=round(b, 2),
             solver_difference_pct=round(100 * abs(nom - b) / b, 2), zdiff_h0p101_as_supplied_ohm=round(za(w, s, h=0.101), 2),
             zdiff_hmin_0p5um_ohm=round(za(w, s, hmin=0.0005), 2), corners_ohm={k: round(v, 2) for k, v in corners.items()},
             single_parameter_range_ohm=[round(min(corners.values()), 2), round(max(corners.values()), 2)],
             rss_range_ohm=[round(lo, 2), round(hi, 2)], window_ohm=[81, 99],
             nominal_in_window=81 <= nom <= 99, corners_in_window=81 <= min(lo, *corners.values()) and max(hi, *corners.values()) <= 99)
    rows.append(r); print(label, r["zdiff_nominal_ohm"], r["zdiff_solver_B_ohm"], r["rss_range_ohm"], flush=True)
thk = [l for l in J["layers"] if l["type"] != "soldermask"]
diel = sum(l["t_mm"] for l in thk if l["type"] != "copper"); cu = sum(l["t_mm"] for l in thk if l["type"] == "copper")
supplied = sum(l.get("t_as_supplied_mm", l["t_mm"]) for l in thk if l["type"] != "copper")
mask = sum(l["t_mm"] for l in J["layers"] if l["type"] == "soldermask")
stack = dict(dielectric_pressed_mm=round(diel, 3), dielectric_as_supplied_mm=round(supplied, 3), copper_mm=round(cu, 3), mask_mm=round(mask, 3),
             total_pressed_mm=round(diel + cu + mask, 3), total_as_supplied_no_fill_mm=round(supplied + cu + mask, 3),
             inner_facing_copper_per_ply_max_mm=0.036, fill_limit_mm=0.046, one_oz_facing_copper_mm=0.070)
json.dump(dict(rows_sha256=J["rows_sha256"], evidence="CALCULATED (2D quasi-static); nothing built or measured", geometries=rows, thickness=stack), open(sys.argv[2], "w"), indent=1)
print(stack)
