#!/usr/bin/env python3
"""Generate cost-balanced fdtd_msl.py shard files for the coupled-microstrip SI sweep.

  si_jobs.py grid NSHARDS [--outdir D]           -> shard_grid_<k>.json
  si_jobs.py conv GEOMS NSHARDS [--outdir D]     -> shard_conv_<k>.json   (0.28:0.27 added automatically)
  si_jobs.py corners GEOMS NSHARDS [--outdir D]  -> shard_corner_<k>.json

GEOMS: "w:gap,w:gap" in mm, e.g. "0.32:0.17,0.36:0.24". k runs 0..NSHARDS-1.
Balancing: longest-processing-time greedy on estimated cost ~ 1/res^3.
Every job is masked. Corner jobs carry an extra key "corner_of" (list of "w:gap" nominals),
which fdtd_msl.py copies into its result JSON unchanged. si_agg.py uses it.
"""
import argparse
import glob
import json
import os
import re

RES = {"L0": 0.025, "L1": 0.0167, "L2": 0.0125, "L3": 0.0085}
GRID_W = (0.28, 0.30, 0.32, 0.34, 0.36)
GRID_G = (0.14, 0.17, 0.20, 0.24, 0.28)
REF_GEOM = (0.28, 0.27)
GRID_GEOMS = [(w, g) for w in GRID_W for g in GRID_G] + [REF_GEOM]
CORNER_DELTA = 0.02
MODES = ("odd", "even")


def gkey(w, g):
    return (round(float(w), 3), round(float(g), 3))


GRID_KEYS = {gkey(w, g) for w, g in GRID_GEOMS}


def make_job(w, g, mode, level, **extra):
    w, g = round(float(w), 4), round(float(g), 4)
    job = dict(id=f"w{w:.2f}_g{g:.2f}_{mode}_{level}_mask",
               name=f"{mode} w={w:.2f} gap={g:.2f} {level} mask",
               w=w, gap=g, mode=mode, level=level, res=RES[level], mask=True)
    job.update(extra)
    return job


def cost(job):
    return 1.0 / job["res"] ** 3


def parse_geoms(text):
    geoms = []
    for tok in filter(None, (t.strip() for t in str(text).split(","))):
        try:
            w, g = (float(v) for v in tok.split(":"))
        except ValueError:
            raise SystemExit(f"bad geometry '{tok}' (expected w:gap, e.g. 0.32:0.17)")
        for v in (w, g):
            if v <= 0 or abs(v * 100 - round(v * 100)) > 1e-6:
                raise SystemExit(f"geometry '{tok}': values must be > 0 with at most 2 decimals "
                                 "(job ids use %.2f)")
        if gkey(w, g) not in {gkey(*x) for x in geoms}:
            geoms.append((round(w, 2), round(g, 2)))
    if not geoms:
        raise SystemExit("no geometries given")
    return geoms


def dedup(jobs):
    out = {}
    for j in jobs:
        if j["id"] in out:
            prev = out[j["id"]]
            if "corner_of" in j or "corner_of" in prev:
                prev["corner_of"] = sorted(set(prev.get("corner_of", [])) | set(j.get("corner_of", [])))
        else:
            out[j["id"]] = dict(j)
    return list(out.values())


def write_shards(jobs, n, tag, outdir):
    if n < 1:
        raise SystemExit("NSHARDS must be >= 1")
    jobs = dedup(jobs)
    bins, loads = [[] for _ in range(n)], [0.0] * n
    for j in sorted(jobs, key=lambda j: (-cost(j), j["id"])):  # expensive first, also inside each shard
        k = min(range(n), key=lambda i: (loads[i], len(bins[i]), i))
        bins[k].append(j)
        loads[k] += cost(j)
    os.makedirs(outdir, exist_ok=True)
    unit = RES["L1"] ** 3
    for k, b in enumerate(bins):
        path = os.path.join(outdir, f"shard_{tag}_{k}.json")
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(b, f, indent=1)
        os.replace(tmp, path)
        print(f"{path}: {len(b)} jobs, est. cost {loads[k] * unit:.2f} L1-job units")
    for p in sorted(glob.glob(os.path.join(outdir, f"shard_{tag}_*.json"))):
        m = re.fullmatch(rf"shard_{tag}_(\d+)\.json", os.path.basename(p))
        if m and int(m.group(1)) >= n:
            print(f"WARNING: stale {p} from an earlier run with more shards; remove it before "
                  "running/aggregating (si_agg.py would report its jobs as missing)")
    print(f"{tag}: {len(jobs)} jobs in {n} shards, total est. cost {sum(loads) * unit:.2f} L1-job units")


def cmd_grid(a):
    jobs = [make_job(w, g, m, "L1") for w, g in GRID_GEOMS for m in MODES]
    write_shards(jobs, a.nshards, "grid", a.outdir)


def cmd_conv(a):
    geoms = parse_geoms(a.geoms)
    if gkey(*REF_GEOM) not in {gkey(*x) for x in geoms}:
        geoms.append(REF_GEOM)
    jobs = [make_job(w, g, "odd", lv) for w, g in geoms for lv in ("L0", "L2", "L3")]
    extra = [(w, g) for w, g in geoms if gkey(w, g) not in GRID_KEYS]
    jobs += [make_job(w, g, "odd", "L1") for w, g in extra]  # L1 normally comes from grid
    if extra:
        print("note: not in grid, L1 odd added to conv: " + ", ".join(f"{w:.2f}:{g:.2f}" for w, g in extra))
    write_shards(jobs, a.nshards, "conv", a.outdir)


def cmd_corners(a):
    jobs = []
    for w, g in parse_geoms(a.geoms):
        nom = f"{w:.2f}:{g:.2f}"
        for sw in (-1, 1):
            for sg in (-1, 1):
                cw, cg = round(w + sw * CORNER_DELTA, 4), round(g + sg * CORNER_DELTA, 4)
                if cw <= 0 or cg <= 0:
                    raise SystemExit(f"corner w={cw} gap={cg} of {nom} is non-physical")
                jobs += [make_job(cw, cg, m, "L1", corner_of=[nom]) for m in MODES]
        if gkey(w, g) not in GRID_KEYS:  # nominal reference would otherwise be missing
            print(f"note: nominal {nom} not in grid, L1 odd+even added to corner shards")
            jobs += [make_job(w, g, m, "L1") for m in MODES]
    write_shards(jobs, a.nshards, "corner", a.outdir)


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--outdir", default=".", help="where shard files are written (default .)")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("grid", parents=[common])
    p.add_argument("nshards", type=int)
    p.set_defaults(fn=cmd_grid)
    for name, fn in (("conv", cmd_conv), ("corners", cmd_corners)):
        p = sub.add_parser(name, parents=[common])
        p.add_argument("geoms")
        p.add_argument("nshards", type=int)
        p.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
