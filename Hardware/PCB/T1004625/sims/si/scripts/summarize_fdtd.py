#!/usr/bin/env python3
"""Tabulate direct openEMS (fdtd_msl.py) results. Usage: summarize_fdtd.py <runs_dir> <out_dir>

Only reads JSON numbers written by fdtd_msl.py. Zdiff = 2*Z_odd (per-conductor odd-mode Z, two lines),
single-ended for val_single. Writes all_runs.csv, sweep_zdiff.csv, mesh_convergence.csv.
"""
import csv
import glob
import json
import os
import sys

from si_common import hj_single, hj_diff, ipc2141_diff  # noqa: E402  (run from the si/ directory)

runs_dir, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
recs = []
for p in sorted(glob.glob(os.path.join(runs_dir, "*.json"))):
    d = json.load(open(p))
    d.pop("freq_Hz", None), d.pop("Z_re", None), d.pop("Z_im", None), d.pop("eeff", None)
    d["Zdiff_2p5G"] = d["Z_2p5G"] * (1 if d["mode"] == "single" else 2)
    d["Zdiff_5G"] = d["Z_5G"] * (1 if d["mode"] == "single" else 2)
    d["Zdiff_1G"] = d["Z_1G"] * (1 if d["mode"] == "single" else 2)
    d["Zdiff_7p5G"] = d["Z_7p5G"] * (1 if d["mode"] == "single" else 2)
    recs.append(d)
with open(os.path.join(out_dir, "all_runs.csv"), "w", newline="") as fh:
    keys = sorted({k for r in recs for k in r})
    w = csv.DictWriter(fh, fieldnames=keys)
    w.writeheader()
    w.writerows(recs)

# analytic reference per case
ref = {}
for r in recs:
    if r["mode"] == "odd" and not r["mask"]:
        ref.setdefault(r["name"], (r["w"], r["gap"]))
rows = []
for name, (w, g) in sorted(ref.items()):
    if name.startswith("val"):
        continue
    rows.append({"name": name, "w": w, "gap": g, "HJ_diff": round(hj_diff(w, g), 2),
                 "IPC2141_diff": round(ipc2141_diff(w, g), 2)})
with open(os.path.join(out_dir, "analytic_reference.csv"), "w", newline="") as fh:
    w_ = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w_.writeheader()
    w_.writerows(rows)

# mesh convergence table
conv = []
for r in recs:
    if r["name"].startswith("val") or r["mode"] == "even":
        continue
    conv.append({"case": r["name"], "mode": r["mode"], "mask": r["mask"], "level": r["level"],
                 "res_mm": r["res"], "cells": r["cells"], "Zdiff_2p5G": round(r["Zdiff_2p5G"], 3),
                 "eeff_2p5G": round(r["eeff_2p5G"], 4)})
conv.sort(key=lambda x: (x["case"], x["mode"], x["mask"], x["level"]))
with open(os.path.join(out_dir, "mesh_convergence.csv"), "w", newline="") as fh:
    w_ = csv.DictWriter(fh, fieldnames=list(conv[0].keys()))
    w_.writeheader()
    w_.writerows(conv)

# sweep grid (bare, L1, odd)
sw = [r for r in recs if r["name"].startswith("w0.") and r["mode"] == "odd"]
with open(os.path.join(out_dir, "sweep_zdiff.csv"), "w", newline="") as fh:
    w_ = csv.DictWriter(fh, fieldnames=["w", "gap", "Zdiff_2p5G", "Zdiff_5G", "Zdiff_1G", "eeff_2p5G", "HJ_diff", "IPC2141_diff"])
    w_.writeheader()
    for r in sorted(sw, key=lambda x: (x["w"], x["gap"])):
        w_.writerow({"w": r["w"], "gap": r["gap"], "Zdiff_2p5G": round(r["Zdiff_2p5G"], 2),
                     "Zdiff_5G": round(r["Zdiff_5G"], 2), "Zdiff_1G": round(r["Zdiff_1G"], 2),
                     "eeff_2p5G": round(r["eeff_2p5G"], 4), "HJ_diff": round(hj_diff(r["w"], r["gap"]), 2),
                     "IPC2141_diff": round(ipc2141_diff(r["w"], r["gap"]), 2)})
print("runs", len(recs), "sweep points", len(sw))
for r in sorted(conv, key=lambda x: (x["case"], x["mode"], x["mask"], x["level"])):
    print(r)
