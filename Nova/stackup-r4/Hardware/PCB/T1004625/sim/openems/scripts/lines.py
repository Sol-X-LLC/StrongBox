#!/usr/bin/env python3
"""Per-layer line table for one stackup (CALCULATED, 2D): Zdiff/Zodd/Zeven, eps_eff, delay, loss.

usage: lines.py <board.kicad_pcb | STACKUP.json> <out.json> [--rq 1.0] [--hmin 0.002]
Geometries are the ones actually routed on the board (TOOL: width histogram of the SS/USB2 nets):
outer pairs 0.14/0.11, inner pairs 0.11/0.13, breakout/uncoupled singles 0.10 and 0.14/0.11 wide.
"""
import sys, json, argparse, numpy as np
from mtl2d import line_s, mixed_mode, db, C0
from stackio import load_stackup, section, pair_x
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--rq", type=float, default=1.0); ap.add_argument("--hmin", type=float, default=0.002)
ap.add_argument("--conv", action="store_true")
a = ap.parse_args(); st = load_stackup(a.src)
CASES = [("F.Cu", "pair", 0.14, 0.11), ("B.Cu", "pair", 0.14, 0.11), ("In2.Cu", "pair", 0.11, 0.13), ("In5.Cu", "pair", 0.11, 0.13),
         ("F.Cu", "single", 0.14, 1.5), ("F.Cu", "single", 0.10, 1.5), ("B.Cu", "single", 0.14, 1.5), ("B.Cu", "single", 0.10, 1.5),
         ("In2.Cu", "single", 0.11, 1.5), ("In2.Cu", "single", 0.10, 1.5), ("In5.Cu", "single", 0.10, 1.5)]
F = np.array([0.24e9, 1.25e9, 2.5e9, 5e9, 7.5e9, 10e9]); res = dict(stackup=st["name"], source_sha256=st["sha256"],
    roughness_rq_um=a.rq, hmin_mm=a.hmin, evidence="CALCULATED (2D quasi-TEM, mtl2d.py)", rows=[])
for layer, kind, w, s in CASES:
    X, info = section(st, layer, pair_x(w, s), hmin=a.hmin); at = X.rlgc(a.rq); m = X.modes2()
    z0 = m["zodd"] if kind == "pair" else m["z_se"]
    S = line_s(at, 0.1, F, z0=z0); mm = mixed_mode(S)
    il = -db(mm["dd"][:, 1, 0]) if kind == "pair" else -db(S[:, 2, 0])
    ee = m["eeff_odd"] if kind == "pair" else m["eeff_se"]
    row = dict(layer=layer, kind=kind, w_mm=w, s_mm=s if kind == "pair" else None, geometry=info,
               zdiff_ohm=round(m["zdiff"], 2) if kind == "pair" else None, zodd_ohm=round(m["zodd"], 2), zeven_ohm=round(m["zeven"], 2),
               z_single_ohm=round(m["z_se"], 2), zdiff_if_uncoupled_ohm=round(2 * m["z_se"], 2) if kind == "single" else None,
               eeff=round(ee, 3), tpd_ps_per_mm=round(np.sqrt(ee) / C0 * 1e9, 4),
               loss_db_per_100mm={f"{f/1e9:g}GHz": round(float(v), 3) for f, v in zip(F, il)})
    if a.conv and kind == "pair":
        X2, _ = section(st, layer, pair_x(w, s), hmin=a.hmin / 2); X2.rlgc(a.rq)
        row["zdiff_ohm_half_mesh"] = round(X2.modes2()["zdiff"], 2)
    res["rows"].append(row)
    print(layer, kind, w, s, "Zdiff", row["zdiff_ohm"], "Zse", row["z_single_ohm"], "eeff", row["eeff"], "IL/100mm", row["loss_db_per_100mm"], row.get("zdiff_ohm_half_mesh"))
json.dump(res, open(a.out, "w"), indent=1)
