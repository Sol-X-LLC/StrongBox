#!/usr/bin/env python3
"""2D reference numbers for the simulation coupons, to judge the gerber2ems / openEMS output against.

Uses xs2d.py (2D quasi-static finite-volume solver written by the fable-si si-solver lane, copy kept by the
stackup lane at ../../stackup/solver/xs2d.py; imported, not modified).  Two cross-sections per line:
  real   : copper thickness and solder mask as in the stackup (what the board is)
  as_fdtd: what gerber2ems actually meshes: zero-thickness copper (2 um here), no mask
  as_fdtd_thick: what patch 0004 (copper_3d) meshes: real copper thickness, no mask (= real for stripline)
plus a closed-form loss estimate at the given frequencies:
  dielectric  a_d = 8.686*pi*f*sqrt(eeff)/c * q*tand,  q = er(eeff-1)/(eeff(er-1)) microstrip, 1 stripline
  conductor   smooth copper, Wheeler incremental inductance on the air-filled xs2d solve (same rule as
              ../../stackup/solver/run_final.py), rho 1.72e-8 ohm m, no roughness
usage: ref2d.py <stackup-used.json> <ms coupon.json> <sl coupon.json> [--freqs 2.5e9 5e9] > ref2d.json
Evidence class: CALCULATED."""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "stackup", "solver"))
sys.path.insert(0, os.environ.get("XS2D_DIR", "."))
import xs2d as X

ap = argparse.ArgumentParser()
ap.add_argument("stackup"); ap.add_argument("ms"); ap.add_argument("sl")
ap.add_argument("--freqs", type=float, nargs="+", default=[2.5e9, 5e9])
ap.add_argument("--mask", type=float, default=0.02); ap.add_argument("--mask-er", type=float, default=3.5)
a = ap.parse_args()
lays = json.load(open(a.stackup))["layers"]
names = [l.get("name") for l in lays]
MU0 = 4e-7 * math.pi; RHO = 1.72e-8; C0 = X.C0
out = {"stackup": json.load(open(a.stackup)).get("stackup_name"), "cases": {}}


def rich(f):
    r = X.rich(f, "zdiff"); m = f(0.0005)
    return r, m


for kind, cj in (("ms", a.ms), ("sl", a.sl)):
    c = json.load(open(cj)); w, s = c["w_mm"], c["gap_mm"]
    i = names.index(c["layer"]); t = lays[i]["t_mm"]
    if kind == "ms":
        d = lays[i + 1]
        real = lambda h, **k: X.microstrip(w, s, h=d["t_mm"], t=t, er=d["er"], tm=a.mask, erm=a.mask_er, hmin=h)
        thin = lambda h, **k: X.microstrip(w, s, h=d["t_mm"], t=0.002, er=d["er"], tm=0.0, hmin=h)
        thick = lambda h, **k: X.microstrip(w, s, h=d["t_mm"], t=t, er=d["er"], tm=0.0, hmin=h)
        air = lambda dd: X.microstrip(w - 2 * dd, s + 2 * dd, h=d["t_mm"] + 2 * dd, t=t - 2 * dd, er=1.0, tm=0.0, hmin=0.0005)
        er, tand = d["er"], d["df"]
    else:
        up, dn = lays[i - 1], lays[i + 1]
        real = lambda h, **k: X.stripline(w, s, below=up["t_mm"], above=dn["t_mm"], t=t, er_below=up["er"], er_above=dn["er"], hmin=h)
        thin = lambda h, **k: X.stripline(w, s, below=up["t_mm"], above=dn["t_mm"] - 0.002, t=0.002, er_below=up["er"], er_above=dn["er"], hmin=h)
        thick = real
        air = lambda dd: X.stripline(w - 2 * dd, s + 2 * dd, below=up["t_mm"] + 2 * dd, above=dn["t_mm"] + 2 * dd, t=t - 2 * dd, er_below=1.0, er_above=1.0, hmin=0.0005)
        er = (up["er"] + dn["er"]) / 2; tand = (up["df"] + dn["df"]) / 2
    res = {"w_mm": w, "gap_mm": s, "layer": c["layer"]}
    for name, f in (("real", real), ("as_fdtd", thin), ("as_fdtd_thick", thick)):
        r, m = rich(f)
        res[name] = {"zdiff_ohm": r["extrap"], "levels": r["levels"], "zodd": round(m["zodd"], 3), "zeven": round(m["zeven"], 3),
                     "zcomm": round(m["zcomm"], 3), "eeff_odd": round(m["eeff_odd"], 4), "eeff_even": round(m["eeff_even"], 4)}
    g = (air(0.002)["zodd"] - air(0.0)["zodd"]) / C0 / 0.002 * 1e3 / MU0
    res["loss"] = {}
    for f in a.freqs:
        row = {}
        for name in ("real", "as_fdtd", "as_fdtd_thick"):
            ee, zo = res[name]["eeff_odd"], res[name]["zodd"]
            q = er * (ee - 1) / (ee * (er - 1)) if kind == "ms" else 1.0
            ad = 8.686 * math.pi * f * math.sqrt(ee) / C0 * q * tand / 100
            rs = math.sqrt(math.pi * f * MU0 * RHO)
            ac = rs * g / (2 * zo) * 8.686 / 100
            row[name] = {"diel_dB_per_cm": round(ad, 4), "cond_smooth_dB_per_cm": round(ac, 4), "total_dB_per_cm": round(ad + ac, 4), "q": round(q, 3)}
        res["loss"]["%.3g GHz" % (f / 1e9)] = row
    out["cases"][kind] = res
json.dump(out, sys.stdout, indent=1)
