#!/usr/bin/env python3
"""Vacuum-conduction thermal sweep shards over thermal_fv.py (unchanged) and ccx_crosscheck.py (unchanged).

usage: th_sweep.py SHARD OUTDIR
  main:<config>:<size>   keff:<config>   tim:<config>   rad:<config>
  conv:<config>:<size>   ccx:<config>:<size>:<P>:<R>
config in holes_novia | holes_via | edge_via | backside_via ; size 3 | 8 (mm hub footprint).
Buck loss P*(1/0.85-1) per buck at tf.REGS (3x3 mm) is ALWAYS included. TJ = T_sink + hub rise + 12*P.
conv output is conv_<config>_<size>.csv (size in the name so the two sizes never overwrite each other).
"""
import csv
import itertools
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np
import scipy.sparse as sp
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

import ccx_crosscheck as cx
import thermal_fv as tf

DX, NZD = 0.5, 2
THJC, ETA = 12.0, 0.85
REG_SIZE = 3.0
POWERS = (0.644, 0.720, 1.0)
R_MAIN = (0.25, 0.5, 1.0, 2.0, 5.0)
R_EXTRA = (0.01, 10.0, 30.0, 100.0)
R_ALL = sorted(R_MAIN + R_EXTRA)
SINKS = (25, 60, 85)
TJ_LIMITS = (125, 110)
EB_TOL = 1e-6
RAD_TOL = 1e-4
RAD_MAXIT = 100
CONFIGS = {"holes_novia": ("holes", False), "holes_via": ("holes", True),
           "edge_via": ("edge", True), "backside_via": ("backside", True)}


def regloss(P):
    return P * (1 / ETA - 1)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


def dump(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)


def head(config, size, dx=DX, nzd=NZD):
    bc, via = CONFIGS[config]
    return {"config": config, "bc": bc, "vias": int(via), "footprint_mm": size,
            "dx_mm": dx, "nz_diel": nzd, "buck_loss": 1}


def unit_sources(b, size):
    return (b.top_source(tf.HUBS, size, 1.0), b.top_source(tf.REGS, REG_SIZE, 1.0))


def unit_solves(b, bc, R, qs):
    """Unit hub + unit reg solves at one R; energy balance verified on each."""
    t0 = time.perf_counter()
    h, A = b.contact_h(bc, R)
    M, idx, sink = b.assemble(h)
    t1 = time.perf_counter()
    ml, out, errs = None, [], []
    for q in qs:
        rhs = np.zeros(M.shape[0])
        rhs[idx[:, :, 0][b.active]] = q[b.active]
        x, ml = tf.solve(M, rhs, ml=ml)
        err = abs((sink[0] * x).sum() / q.sum() - 1)
        assert err < EB_TOL, f"energy balance {err} at R={R}"
        F = tf.field(b, idx, x)
        out.append((tf.surface_T(b, F, q), F))
        errs.append(float(err))
    t2 = time.perf_counter()
    info = {"R_sink_KW": R, "unknowns": int(M.shape[0]), "contact_area_mm2": A * 1e6,
            "assemble_s": t1 - t0, "solve_s": t2 - t1, "total_s": t2 - t0,
            "energy_err_hub": errs[0], "energy_err_reg": errs[1]}
    return out, info


def metrics(b, size, P, sol):
    (Sh, Fh), (Sr, Fr) = sol
    L = regloss(P)
    Ts = P * Sh + L * Sr
    mA, mB = (tf.hub_metrics(b, Ts, size, c) for c in tf.HUBS)
    hub = max(mA[0], mB[0])
    bs = float(np.nanmax(np.where(b.active, Ts, np.nan)))
    b3 = float(np.nanmax(P * Fh + L * Fr))
    bm = max(bs, b3)
    r = {"P_hub_W": P, "reg_loss_each_W": L, "Q_total_W": 2 * (P + L),
         "dT_hubA_max_K": mA[0], "dT_hubB_max_K": mB[0], "dT_hub_max_K": hub,
         "dT_hubA_mean_K": mA[1], "dT_hubB_mean_K": mB[1],
         "dT_board_max_surface_K": bs, "dT_board_max_3d_K": b3, "dT_board_max_K": bm}
    for s in SINKS:
        tj, tb = s + hub + P * THJC, s + bm
        r[f"TJ_C_sink{s}"] = tj
        r[f"margin_TJ125_K_sink{s}"] = 125 - tj
        r[f"Tboard_max_C_sink{s}"] = tb
        r[f"margin_board85_K_sink{s}"] = 85 - tb
    for lim in TJ_LIMITS:
        r[f"Tsink_max_TJ{lim}_C"] = lim - hub - P * THJC
    r["Tsink_max_board85_C"] = 85 - bm
    return r


def rmax_fn(Rs, ys, allow):
    """Largest R with rise(R) <= allow (PCHIP + brentq); 'null' if infeasible at R_min."""
    if allow < ys[0]:
        return "null"
    if allow >= ys[-1]:
        return f">={Rs[-1]:g}"
    f = PchipInterpolator(Rs, ys)
    return float(brentq(lambda R: float(f(R)) - allow, Rs[0], Rs[-1], xtol=1e-12, rtol=1e-12))


def shard_main(outdir, shard, config, stok):
    bc, via = CONFIGS[config]
    size = float(stok)
    b = tf.Board(dx=DX, nz_diel=NZD, via=via)
    qs = unit_sources(b, size)
    rows, solves, rise = [], [], {}
    for R in R_ALL:
        sol, info = unit_solves(b, bc, R, qs)
        solves.append(info)
        for P in POWERS:
            m = metrics(b, size, P, sol)
            rise[(P, R)] = (m["dT_hub_max_K"], m["dT_board_max_K"])
            if R in R_MAIN:
                rows.append({**head(config, size), "R_sink_KW": R,
                             "contact_area_mm2": info["contact_area_mm2"], **m})
    write_csv(os.path.join(outdir, f"main_{config}_{stok}.csv"), rows)
    Rs = np.array(R_ALL, float)
    rrows = []
    for P in POWERS:
        hub = np.array([rise[(P, R)][0] for R in R_ALL])
        brd = np.array([rise[(P, R)][1] for R in R_ALL])
        assert (np.diff(hub) > 0).all() and (np.diff(brd) > 0).all(), "rise(R) not monotone"
        rec = {**head(config, size), "P_hub_W": P}
        for R, y in zip(R_ALL, hub):
            rec[f"dT_hub_max_K_R{R:g}"] = float(y)
        for lim, s in itertools.product(TJ_LIMITS, SINKS):
            rec[f"Rmax_TJ{lim}_Tsink{s}"] = rmax_fn(Rs, hub, lim - s - P * THJC)
        for s in SINKS:
            rec[f"Rmax_board85_Tsink{s}"] = rmax_fn(Rs, brd, 85 - s)
        rrows.append(rec)
    write_csv(os.path.join(outdir, f"rmax_{config}_{stok}.csv"), rrows)
    dump(os.path.join(outdir, f"summary_{shard.replace(':', '_')}.json"),
         {"shard": shard, **head(config, size), "R_solves": solves,
          "rmax": [{k: (None if v == "null" else v) for k, v in r.items()} for r in rrows]})


def shard_keff(outdir, shard, config):
    bc, via = CONFIGS[config]
    size = 3.0
    rows, solves = [], []
    for ks in (0.5, 1.0, 2.0):
        b = tf.Board(dx=DX, nz_diel=NZD, via=via, kscale=ks)
        qs = unit_sources(b, size)
        for R in (0.25, 1.0, 5.0):
            sol, info = unit_solves(b, bc, R, qs)
            solves.append({"k_scale": ks, **info})
            for P in POWERS:
                rows.append({**head(config, size), "k_scale": ks, "R_sink_KW": R,
                             **metrics(b, size, P, sol)})
    write_csv(os.path.join(outdir, f"keff_{config}.csv"), rows)
    dump(os.path.join(outdir, f"summary_{shard.replace(':', '_')}.json"),
         {"shard": shard, "R_solves": solves})


def shard_tim(outdir, shard, config):
    bc, via = CONFIGS[config]
    size, P, Rs = 3.0, 0.72, 1.0
    b = tf.Board(dx=DX, nz_diel=NZD, via=via)
    qs = unit_sources(b, size)
    rows, solves = [], []
    for Rt in (0.0, 0.5, 1.0):
        sol, info = unit_solves(b, bc, Rs + Rt, qs)
        solves.append({"R_tim_KW": Rt, **info})
        rows.append({**head(config, size), "R_sink_KW": Rs, "R_tim_KW": Rt, "R_total_KW": Rs + Rt,
                     **metrics(b, size, P, sol),
                     "note": "lumped uniform-film contact: TIM in series is exactly R_total=R_sink+R_tim; "
                             "solved explicitly at R_total"})
    write_csv(os.path.join(outdir, f"tim_{config}.csv"), rows)
    dump(os.path.join(outdir, f"summary_{shard.replace(':', '_')}.json"),
         {"shard": shard, "R_solves": solves})


def face_G(b, idx, hf, k):
    """Face film conductance per unknown, identical formula to Board.assemble."""
    G = np.zeros(int((idx >= 0).sum()))
    half = b.dz[k] * 1e-3 / (2 * b.Kz[:, :, k])
    with np.errstate(divide="ignore"):
        g = np.where(hf > 0, b.area / (half + 1 / np.where(hf > 0, hf, 1)), 0)
    m = idx[:, :, k] >= 0
    G[idx[:, :, k][m]] = g[m]
    return G


def shard_rad(outdir, shard, config):
    bc, via = CONFIGS[config]
    size, P = 3.0, 0.72
    b = tf.Board(dx=DX, nz_diel=NZD, via=via)
    q = b.top_source(tf.HUBS, size, P) + b.top_source(tf.REGS, REG_SIZE, regloss(P))
    contact = tf.area_fraction(b.xe, b.ye, tf.contact_mask(bc)) * b.active
    rows = []
    for R in (1.0, 5.0):
        h, _ = b.contact_h(bc, R)
        M, idx, sink = b.assemble(h)
        for Tref in (25, 60, 85):
            base = None
            for eps in (0.0, 0.8):
                t0 = time.perf_counter()
                Te = Tref + 273.15
                T = np.full(M.shape[0], Te + 30)
                d = np.inf
                for it in range(RAD_MAXIT):
                    F = tf.field(b, idx, T)
                    hr, amb = [], []
                    for k in (-1, 0):
                        Tc = np.nan_to_num(F[:, :, k], nan=Te)
                        hn = 4 * eps * tf.SIGMA * Tc ** 3
                        with np.errstate(divide="ignore", invalid="ignore"):
                            amb.append(np.where(hn > 0, Tc - eps * tf.SIGMA * (Tc ** 4 - Te ** 4) / hn, Te))
                        hr.append(hn)
                    hr[0] = hr[0] * (1 - contact)
                    gs = [face_G(b, idx, hr[0], -1), face_G(b, idx, hr[1], 0)]
                    g = gs[0] + gs[1]
                    rhs = sink[0] * Te
                    for gk, k, av in zip(gs, (-1, 0), amb):
                        m = idx[:, :, k] >= 0
                        rhs[idx[:, :, k][m]] += gk[idx[:, :, k][m]] * av[m]
                    rhs[idx[:, :, 0][b.active]] += q[b.active]
                    new, _ = tf.solve(M + sp.diags(g), rhs, tol=1e-12, x0=T)
                    d = float(np.abs(new - T).max())
                    T = new
                    if d < RAD_TOL:
                        break
                assert d < RAD_TOL, f"radiation not converged: dT={d}"
                F = tf.field(b, idx, T)
                qc = float((sink[0] * (T - Te)).sum())
                qr = []
                for k, frac in ((-1, 1 - contact), (0, 1.0)):
                    qr.append(float(np.nansum(eps * tf.SIGMA * (F[:, :, k] ** 4 - Te ** 4)
                                              * b.area * frac * b.active)))
                bal = (qc + qr[0] + qr[1]) / q.sum() - 1
                Ts = tf.surface_T(b, F, q)
                Th = max(tf.hub_metrics(b, Ts, size, c)[0] for c in tf.HUBS) - 273.15
                tj = Th + P * THJC
                if eps == 0.0:
                    base = tj
                rows.append({**head(config, size), "P_hub_W": P, "R_sink_KW": R, "emissivity": eps,
                             "T_sink_and_env_C": Tref, "T_hub_max_C": float(Th), "TJ_C": float(tj),
                             "margin_TJ125_K": float(125 - tj), "dTJ_vs_eps0_K": float(tj - base),
                             "T_board_max_surface_C": float(np.nanmax(np.where(b.active, Ts, np.nan)) - 273.15),
                             "T_board_max_3d_C": float(np.nanmax(F) - 273.15),
                             "Q_in_W": float(q.sum()), "Q_conducted_W": qc,
                             "Q_rad_bottom_W": qr[0], "Q_rad_top_W": qr[1],
                             "iterations": it + 1, "final_dT_K": d, "energy_residual": float(bal),
                             "wall_s": time.perf_counter() - t0})
    write_csv(os.path.join(outdir, f"rad_{config}.csv"), rows)


def shard_conv(outdir, shard, config, stok):
    assert config in ("holes_novia", "backside_via"), config
    bc, via = CONFIGS[config]
    size, P, R = float(stok), 0.72, 1.0
    rows = []
    for dx, nzd in ((1.0, 1), (0.5, 2), (0.25, 4)):
        t0 = time.perf_counter()
        b = tf.Board(dx=dx, nz_diel=nzd, via=via)
        q = b.top_source(tf.HUBS, size, P) + b.top_source(tf.REGS, REG_SIZE, regloss(P))
        h, _ = b.contact_h(bc, R)
        M, idx, sink = b.assemble(h)
        rhs = np.zeros(M.shape[0])
        rhs[idx[:, :, 0][b.active]] = q[b.active]
        x, _ = tf.solve(M, rhs)
        err = float((sink[0] * x).sum() / q.sum() - 1)
        assert abs(err) < EB_TOL, f"energy balance {err} dx={dx}"
        F = tf.field(b, idx, x)
        Ts = tf.surface_T(b, F, q)
        mA, mB = (tf.hub_metrics(b, Ts, size, c) for c in tf.HUBS)
        bs = float(np.nanmax(np.where(b.active, Ts, np.nan)))
        b3 = float(np.nanmax(F))
        rows.append({**head(config, size, dx, nzd), "P_hub_W": P, "R_sink_KW": R,
                     "unknowns": int(M.shape[0]), "dT_hubA_max_K": mA[0], "dT_hubB_max_K": mB[0],
                     "dT_hub_max_K": max(mA[0], mB[0]), "dT_board_max_surface_K": bs,
                     "dT_board_max_3d_K": b3, "dT_board_max_K": max(bs, b3),
                     "energy_imbalance": err, "wall_s": time.perf_counter() - t0})
        del M, idx, sink, x, F, b
    for i in range(1, len(rows)):
        for key in ("dT_hub_max_K", "dT_board_max_K"):
            rows[i][f"delta_{key}_pct"] = 100 * (rows[i][key] / rows[i - 1][key] - 1)
    write_csv(os.path.join(outdir, f"conv_{config}_{stok}.csv"), rows)


def shard_ccx(outdir, shard, config, stok, ptok, rtok):
    bc, via = CONFIGS[config]
    size = float(stok)
    assert cx.ETA == ETA
    cx.P, cx.R = float(ptok), float(rtok)
    tag = f"{config}_{stok}_{ptok}_{rtok}"
    name = "ccx_" + tag.replace(".", "p")
    work = os.path.join(outdir, name + "_work")
    os.makedirs(work, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(work)
    try:
        t0 = time.perf_counter()
        res = cx.run(name, size, via, bc)
        wall = time.perf_counter() - t0
    finally:
        os.chdir(cwd)
    try:
        p = subprocess.run(["ccx", "-v"], capture_output=True, text=True, timeout=60)
        ver = (p.stdout + p.stderr).strip()
    except Exception as e:  # version string is informational only
        ver = f"unavailable: {e}"
    out = {**res, "shard": shard, "config": config, "bc": bc, "vias": int(via),
           "footprint_mm": size, "P_hub_W": cx.P, "R_sink_KW": cx.R, "dx_mm": DX, "nz_diel": NZD,
           "ccx_version": ver, "wall_s": wall, "work_dir": work,
           "max_abs_hub_max_diff_pct": max(abs(res[n]["max_diff_pct"]) for n in ("hubA", "hubB")),
           "max_abs_hub_mean_diff_pct": max(abs(res[n]["mean_diff_pct"]) for n in ("hubA", "hubB"))}
    dump(os.path.join(outdir, f"ccx_{tag}.json"), out)


SHARDS = {"main": (shard_main, 2), "keff": (shard_keff, 1), "tim": (shard_tim, 1),
          "rad": (shard_rad, 1), "conv": (shard_conv, 2), "ccx": (shard_ccx, 4)}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    shard, outdir = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(outdir, exist_ok=True)
    kind, *args = shard.split(":")
    fn, nargs = SHARDS[kind]
    assert len(args) == nargs, f"{kind} needs {nargs} args: {shard}"
    assert args[0] in CONFIGS, f"unknown config {args[0]}"
    if kind in ("main", "conv", "ccx"):
        assert float(args[1]) in (3.0, 8.0), f"size must be 3 or 8: {args[1]}"
    start, t0 = utc(), time.perf_counter()
    fn(outdir, shard, *args)
    dump(os.path.join(outdir, f"timing_{shard.replace(':', '_')}.json"),
         {"shard": shard, "start_utc": start, "end_utc": utc(), "wall_s": time.perf_counter() - t0})
    print("done", shard, f"{time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
