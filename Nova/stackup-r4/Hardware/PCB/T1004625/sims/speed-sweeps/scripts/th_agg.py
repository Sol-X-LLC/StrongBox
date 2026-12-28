#!/usr/bin/env python3
"""Merge th_sweep.py shard outputs. usage: th_agg.py INDIR OUTDIR (INDIR searched recursively)."""
import csv
import glob
import json
import os
import sys


def find(indir, pat):
    return sorted(glob.glob(os.path.join(indir, "**", pat), recursive=True))


def read_csvs(paths):
    rows = []
    for p in paths:
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                r["source_file"] = os.path.basename(p)
                rows.append(r)
    return rows


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, f"{pre}{k}_"))
        elif isinstance(v, (list, tuple)):
            out[pre + k] = json.dumps(v)
        else:
            out[pre + k] = v
    return out


def read_jsons(paths, need=None):
    rows = []
    for p in paths:
        with open(p) as f:
            d = json.load(f)
        if need and need not in d:
            continue
        r = flat(d)
        r["source_file"] = os.path.basename(p)
        rows.append(r)
    return rows


def write(path, rows):
    name = os.path.basename(path)
    if not rows:
        print(f"{name}: no inputs found")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    indir, outdir = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(outdir, exist_ok=True)
    for pat, out in (("main_*.csv", "sweep.csv"), ("rmax_*.csv", "rmax.csv"),
                     ("keff_*.csv", "keff.csv"), ("tim_*.csv", "tim.csv"),
                     ("rad_*.csv", "radiation.csv"), ("conv_*.csv", "convergence.csv")):
        write(os.path.join(outdir, out), read_csvs(find(indir, pat)))
    write(os.path.join(outdir, "ccx.csv"), read_jsons(find(indir, "ccx_*.json"), need="hubA"))
    write(os.path.join(outdir, "timing.csv"), read_jsons(find(indir, "timing_*.json"), need="wall_s"))
    solves = []
    for p in find(indir, "summary_*.json"):
        with open(p) as f:
            d = json.load(f)
        for s in d.get("R_solves", []):
            solves.append({"shard": d.get("shard", ""), **s, "source_file": os.path.basename(p)})
    write(os.path.join(outdir, "solve_timing.csv"), solves)


if __name__ == "__main__":
    main()
