#!/usr/bin/env python3
"""Aggregate fdtd_msl.py sweep results into CSV tables.

Usage: si_agg.py RUNDIR CHECKPOINT_RUNS_DIR OUTDIR [--corner-geoms w:g,..] [--conv-geoms w:g,..]

Zdiff = 2*Z(odd); Zeven = Z(even) per line; Zcommon = Zeven/2.
Point values are the solver's Z_2p5G (interpolated from the full-precision array); the
in_90pm9 / in_90pm4p5 / abs_err_90 columns use Zdiff at 2.5 GHz.
Nothing is filled in: absent or non-finite data stays blank and is listed in missing.txt.
Non-fatal oddities (duplicates, skipped non-result JSON) go to notes.txt.
"""
import argparse
import csv
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from si_jobs import GRID_GEOMS, REF_GEOM, RES, gkey, parse_geoms  # noqa: E402

MASK_GEOMS = [(0.32, 0.17), (0.36, 0.24), (0.28, 0.17), (0.28, 0.27), (0.32, 0.20)]
OLD_MASK_FACTOR = 0.951
TARGET = 90.0
FINE = ("L1", "L2", "L3")
MISSING, NOTES = [], []


def miss(s):
    if s not in MISSING:
        MISSING.append(s)


def fnum(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def level_of(d):
    lv = d.get("level")
    if lv in RES:
        return lv
    res = fnum(d.get("res"))
    if res is not None:
        for k, v in RES.items():
            if abs(v - res) < 5e-5:
                return k
    return lv


def gstr(geom):
    return f"w={geom[0]:.2f} gap={geom[1]:.2f}"


def load(root, tag):
    results, shards = [], []
    for p in sorted(glob.glob(os.path.join(root, "**", "*.json"), recursive=True)):
        base = os.path.basename(p)
        try:
            with open(p) as f:
                d = json.load(f)
        except (OSError, ValueError) as e:
            miss(f"{tag}: unreadable JSON {p}: {e}")
            continue
        if base.startswith("shard_"):
            shards.append((p, d))
            continue
        if not (isinstance(d, dict) and isinstance(d.get("freq_Hz"), list)
                and isinstance(d.get("Z_re"), list) and "mode" in d):
            NOTES.append(f"{tag}: not a result file, skipped: {p}")
            continue
        w, g = fnum(d.get("w")), fnum(d.get("gap"))
        if w is None or g is None:
            miss(f"{tag}: result {p} lacks w/gap")
            continue
        d.update(_path=p, _geom=gkey(w, g), _level=level_of(d), _mask=bool(d.get("mask", False)))
        results.append(d)
    return results, shards


def index(results, tag):
    idx = {}
    for r in results:
        k = (r["_geom"], r["mode"], r["_level"], r["_mask"])
        if k in idx:
            NOTES.append(f"{tag}: duplicate {r.get('id')}: using {idx[k]['_path']}, ignoring {r['_path']} "
                         f"(Z_2p5G {fnum(idx[k].get('Z_2p5G'))} vs {fnum(r.get('Z_2p5G'))})")
        else:
            idx[k] = r
    return idx


def get(idx, geom, mode, level, mask, why):
    r = idx.get((gkey(*geom), mode, level, mask))
    label = f"{why}: {gstr(geom)} {mode} {level} {'masked' if mask else 'bare'}"
    if r is None:
        miss(f"{label} -> no result")
        return None, None
    z = fnum(r.get("Z_2p5G"))
    if z is None:
        miss(f"{label} -> Z_2p5G missing/non-finite in {r['_path']}")
    return r, z


def band(r, lo, hi):
    try:
        f = np.asarray(r["freq_Hz"], float)
        z = np.asarray(r["Z_re"], float)
    except (TypeError, ValueError):
        return None, None
    if f.shape != z.shape or f.size == 0:
        return None, None
    sel = (f >= lo * (1 - 1e-9)) & (f <= hi * (1 + 1e-9))
    if not sel.any() or not np.isfinite(z[sel]).all():
        return None, None
    return float(z[sel].min()), float(z[sel].max())


def flag(z, tol):
    return None if z is None else abs(z - TARGET) <= tol


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return f"{float(v):.6g}"
    return str(v)


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(header)
        for row in rows:
            wr.writerow([fmt(row.get(h)) for h in header])
    print(f"wrote {path} ({len(rows)} rows)")


def richardson(h, f):
    """Observed order from three levels with non-uniform h; returns (p, f_ext, status)."""
    d12, d23 = f[0] - f[1], f[1] - f[2]
    if d12 == 0 or d23 == 0 or (d12 > 0) != (d23 > 0):
        return None, None, "non-monotonic"
    r = d12 / d23

    def g(p):
        return (h[0] ** p - h[1] ** p) / (h[1] ** p - h[2] ** p) - r

    lo, hi = 0.3, 4.0
    glo, ghi = g(lo), g(hi)
    if not glo * ghi < 0:
        return None, None, "order outside (0.3,4)"
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        gm = g(mid)
        if gm == 0:
            lo = hi = mid
            break
        if (gm < 0) == (glo < 0):
            lo, glo = mid, gm
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    p = 0.5 * (lo + hi)
    return p, f[2] + (f[2] - f[1]) / ((h[1] / h[2]) ** p - 1), "ok"


def parse_nom(s, src):
    try:
        w, g = (float(v) for v in str(s).split(":"))
        return gkey(w, g)
    except ValueError:
        NOTES.append(f"unparseable corner_of '{s}' in {src}")
        return None


def all_row(r, source):
    zmin, zmax = band(r, 1e9, 7.5e9)
    if zmin is None:
        miss(f"results_all: {r.get('id')} Z_re band 1-7.5 GHz unavailable/non-finite ({r['_path']})")
    row = {k: fnum(r.get(k)) for k in ("Z_1G", "Z_2p5G", "Z_5G", "Z_7p5G", "eeff_2p5G",
                                       "delay_ps_per_mm", "wall_s")}
    cells = r.get("cells")
    row.update(id=r.get("id", ""), w=round(float(r["w"]), 4), gap=round(float(r["gap"]), 4),
               mode=r["mode"], level=r["_level"] or "", mask="true" if r["_mask"] else "false",
               cells=int(cells) if isinstance(cells, (int, float)) and not isinstance(cells, bool) else None,
               Z_min=zmin, Z_max=zmax, source=source, file=r["_path"])
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rundir")
    ap.add_argument("checkpoint_runs_dir")
    ap.add_argument("outdir")
    ap.add_argument("--corner-geoms", default="", help="extra corner nominals w:g,.. (else inferred)")
    ap.add_argument("--conv-geoms", default="", help="extra convergence geometries w:g,.. (else inferred)")
    a = ap.parse_args()
    if not os.path.isdir(a.rundir):
        raise SystemExit(f"RUNDIR not found: {a.rundir}")
    os.makedirs(a.outdir, exist_ok=True)

    runs, shards = load(a.rundir, "rundir")
    run = index(runs, "rundir")
    if os.path.isdir(a.checkpoint_runs_dir):
        ck_all, _ = load(a.checkpoint_runs_dir, "checkpoint")
    else:
        miss(f"checkpoint dir not found: {a.checkpoint_runs_dir}")
        ck_all = []
    ck_sel = [r for r in ck_all if r["mode"] == "odd" and r["_level"] == "L1" and not r["_mask"]]
    if len(ck_all) > len(ck_sel):
        NOTES.append(f"checkpoint: {len(ck_all) - len(ck_sel)} results ignored (not bare L1 odd)")
    ck = index(ck_sel, "checkpoint")

    # expected jobs from shard files that have no result
    logs = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(a.rundir, "**", "*.log"), recursive=True)}
    corner_noms, conv_geoms = set(), {gkey(*REF_GEOM)}
    for p, d in shards:
        if not isinstance(d, list):
            miss(f"shard {p} is not a job list")
            continue
        for j in d:
            try:
                k = (gkey(j["w"], j["gap"]), j["mode"], level_of(j), bool(j.get("mask", False)))
            except (KeyError, TypeError, ValueError, AttributeError):
                miss(f"shard {p}: malformed job {j!r}")
                continue
            if k not in run:
                hint = "log present: started but no result" if j.get("id") in logs else "no log: not run yet"
                miss(f"job {j.get('id')} from {os.path.basename(p)} has no result ({hint})")
            for s in j.get("corner_of", []) or []:
                nk = parse_nom(s, p)
                if nk:
                    corner_noms.add(nk)
            if os.path.basename(p).startswith("shard_conv_") and k[1] == "odd" and k[3]:
                conv_geoms.add(k[0])
    for r in runs:
        for s in r.get("corner_of", []) or []:
            nk = parse_nom(s, r["_path"])
            if nk:
                corner_noms.add(nk)
        if r["mode"] == "odd" and r["_mask"] and r["_level"] in ("L0", "L2", "L3"):
            conv_geoms.add(r["_geom"])
    if a.corner_geoms:
        corner_noms |= {gkey(*x) for x in parse_geoms(a.corner_geoms)}
    if a.conv_geoms:
        conv_geoms |= {gkey(*x) for x in parse_geoms(a.conv_geoms)}

    # results_all.csv
    rows = [all_row(r, "run") for r in runs] + [all_row(r, "checkpoint") for r in ck_sel]
    rows.sort(key=lambda x: (x["source"], x["id"], x["file"]))
    write_csv(os.path.join(a.outdir, "results_all.csv"),
              ["id", "w", "gap", "mode", "level", "mask", "Z_1G", "Z_2p5G", "Z_5G", "Z_7p5G", "eeff_2p5G",
               "delay_ps_per_mm", "cells", "wall_s", "Z_min", "Z_max", "source", "file"], rows)

    # grid.csv
    rows = []
    for geom in GRID_GEOMS:
        ro, zo = get(run, geom, "odd", "L1", True, "grid")
        _, ze = get(run, geom, "even", "L1", True, "grid")
        if zo is None:
            continue
        bmin, bmax = band(ro, 0.1e9, 7.5e9)
        if bmin is None:
            miss(f"grid: {gstr(geom)} odd L1 masked band 0.1-7.5 GHz unavailable/non-finite")
        eeff, dly = fnum(ro.get("eeff_2p5G")), fnum(ro.get("delay_ps_per_mm"))
        if eeff is None or dly is None:
            miss(f"grid: {gstr(geom)} odd L1 masked eeff/delay missing/non-finite")
        zd = 2 * zo
        rows.append(dict(w=geom[0], gap=geom[1], Zdiff_2p5G=zd,
                         Zdiff_band_min=None if bmin is None else 2 * bmin,
                         Zdiff_band_max=None if bmax is None else 2 * bmax,
                         Zodd=zo, Zeven=ze, eeff_odd=eeff, delay_ps_per_mm=dly,
                         in_90pm9=flag(zd, 9.0), in_90pm4p5=flag(zd, 4.5), abs_err_90=abs(zd - TARGET),
                         Zcommon=None if ze is None else ze / 2))
    rows.sort(key=lambda x: x["abs_err_90"])
    write_csv(os.path.join(a.outdir, "grid.csv"),
              ["w", "gap", "Zdiff_2p5G", "Zdiff_band_min", "Zdiff_band_max", "Zodd", "Zeven", "eeff_odd",
               "delay_ps_per_mm", "in_90pm9", "in_90pm4p5", "abs_err_90", "Zcommon"], rows)

    # mask_factors.csv
    rows = []
    for geom in MASK_GEOMS:
        _, zb = get(ck, geom, "odd", "L1", False, "mask_factors (bare, checkpoint)")
        _, zm = get(run, geom, "odd", "L1", True, "mask_factors (masked)")
        bare = None if zb is None else 2 * zb
        masked = None if zm is None else 2 * zm
        est = None if bare is None else bare * OLD_MASK_FACTOR
        both = bare is not None and masked is not None
        rows.append(dict(w=geom[0], gap=geom[1], Zdiff_bare=bare, Zdiff_masked=masked,
                         factor_measured=masked / bare if both else None, Zdiff_est_old_0p951=est,
                         est_err_pct=(est - masked) / masked * 100 if both else None))
    write_csv(os.path.join(a.outdir, "mask_factors.csv"),
              ["w", "gap", "Zdiff_bare", "Zdiff_masked", "factor_measured", "Zdiff_est_old_0p951",
               "est_err_pct"], rows)

    # convergence.csv
    rows = []
    for geom in sorted(conv_geoms):
        zd = {}
        for lv in RES:
            _, z = get(run, geom, "odd", lv, True, "convergence")
            zd[lv] = None if z is None else 2 * z
        d23 = None
        if zd["L2"] is not None and zd["L3"] is not None:
            d23 = (zd["L2"] - zd["L3"]) / zd["L3"] * 100
        row = dict(w=geom[0], gap=geom[1], delta_L2_L3_pct=d23,
                   pass_lt_1pct="" if d23 is None else ("pass" if abs(d23) < 1.0 else "fail"),
                   **{f"Zdiff_{lv}": zd[lv] for lv in RES})
        if all(zd[lv] is not None for lv in FINE):
            p, fe, status = richardson([RES[lv] for lv in FINE], [zd[lv] for lv in FINE])
            if status == "ok":
                row.update(richardson_order=p, Zdiff_richardson=fe,
                           L3_vs_richardson_pct=(zd["L3"] - fe) / fe * 100)
            else:
                row.update(richardson_order="invalid", Zdiff_richardson="invalid")
        else:
            status = "missing levels"
        row["richardson_status"] = status
        rows.append(row)
    write_csv(os.path.join(a.outdir, "convergence.csv"),
              ["w", "gap", "Zdiff_L0", "Zdiff_L1", "Zdiff_L2", "Zdiff_L3", "delta_L2_L3_pct", "pass_lt_1pct",
               "richardson_order", "Zdiff_richardson", "L3_vs_richardson_pct", "richardson_status"], rows)

    # corners.csv
    rows = []
    if not corner_noms:
        NOTES.append("no corner nominals found (no shard_corner_*.json, corner_of keys or --corner-geoms)")
    for nom in sorted(corner_noms):
        _, zn = get(run, nom, "odd", "L1", True, "corners (nominal)")
        zdn = None if zn is None else 2 * zn
        for sw in (-1, 1):
            for sg in (-1, 1):
                c = (round(nom[0] + sw * 0.02, 4), round(nom[1] + sg * 0.02, 4))
                _, zc = get(run, c, "odd", "L1", True, f"corners (of {gstr(nom)})")
                zdc = None if zc is None else 2 * zc
                both = zdc is not None and zdn is not None
                rows.append(dict(w_nom=nom[0], gap_nom=nom[1], Zdiff_nom=zdn, w=c[0], gap=c[1], Zdiff=zdc,
                                 delta_Zdiff=zdc - zdn if both else None,
                                 delta_pct=(zdc - zdn) / zdn * 100 if both else None,
                                 in_90pm9=flag(zdc, 9.0), in_90pm4p5=flag(zdc, 4.5)))
    write_csv(os.path.join(a.outdir, "corners.csv"),
              ["w_nom", "gap_nom", "Zdiff_nom", "w", "gap", "Zdiff", "delta_Zdiff", "delta_pct",
               "in_90pm9", "in_90pm4p5"], rows)

    with open(os.path.join(a.outdir, "missing.txt"), "w") as f:
        f.write("\n".join(MISSING) + "\n" if MISSING else "No missing data.\n")
    if NOTES:
        with open(os.path.join(a.outdir, "notes.txt"), "w") as f:
            f.write("\n".join(NOTES) + "\n")
    print(f"{len(runs)} run results, {len(ck_sel)} checkpoint bare L1 odd results, "
          f"{len(MISSING)} missing items (missing.txt), {len(NOTES)} notes")


if __name__ == "__main__":
    main()
