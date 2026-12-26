#!/usr/bin/env python3
"""Parameter study: conduction sweep (superposition of hub + buck-loss unit solves), sink limits,
radiation sensitivity, thetaJA comparison. Writes CSV/JSON + PNG."""
import csv
import itertools
import json
from multiprocessing import Pool
import numpy as np
import scipy.sparse as sp
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
import thermal_fv as tf

DX, NZD = 0.5, 2
THJC, ETA = 12.0, 0.85
POWERS = (0.644, 0.720, 1.0)
SINKS = (25, 60, 85, 125)
RS = (0.01, 0.1, 0.3, 1, 3, 10, 30, 100)
CONFIGS = list(itertools.product((3.0, 8.0), (False, True), ("holes", "edge", "backside"),
                                 (0.5, 1.0, 2.0)))


def regloss(P):
    """Loss in one buck feeding one hub."""
    return P * (1 / ETA - 1)


def run_config(cfg):
    size, via, bc, ks = cfg
    b = tf.Board(dx=DX, nz_diel=NZD, via=via, kscale=ks)
    qh = b.top_source(tf.HUBS, size, 1.0)
    qr = b.top_source(tf.REGS, 3.0, 1.0)
    out = []
    for R in RS:
        h, A = b.contact_h(bc, R)
        M, idx, sink = b.assemble(h)
        ml = None
        fields = []
        for q in (qh, qr):
            rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0][b.active]] = q[b.active]
            x, ml = tf.solve(M, rhs, ml=ml)
            assert abs((sink[0] * x).sum() / q.sum() - 1) < 1e-6
            fields.append(tf.surface_T(b, tf.field(b, idx, x), q))
        for P, reg in itertools.product(POWERS, (False, True)):
            Ts = P * fields[0] + (regloss(P) * fields[1] if reg else 0)
            mets = [tf.hub_metrics(b, Ts, size, c) for c in tf.HUBS]
            dT = max(m[0] for m in mets)
            out.append({"footprint_mm": size, "vias": int(via), "bc": bc, "k_scale": ks,
                        "R_sink_KW": R, "contact_area_mm2": round(A * 1e6, 1), "P_hub_W": P,
                        "buck_loss": int(reg), "Q_total_W": 2 * P + (2 * regloss(P) if reg else 0),
                        "dT_hubA_max_K": mets[0][0], "dT_hubB_max_K": mets[1][0],
                        "dT_hub_max_K": dT, "dT_board_max_K": float(np.nanmax(np.where(b.active, Ts, np.nan)))})
    return out


def limits(rows):
    """Required sink temperature and max sink resistance per config/power (buck loss included)."""
    groups = {}
    for r in rows:
        if r["buck_loss"]:
            groups.setdefault((r["footprint_mm"], r["vias"], r["bc"], r["k_scale"], r["P_hub_W"]), {})[
                r["R_sink_KW"]] = r
    out = []
    for (size, via, bc, ks, P), g in groups.items():
        R_pts = np.array(RS, float)
        dT_pts = np.array([g[R]["dT_hub_max_K"] for R in RS])
        assert (np.diff(dT_pts) > 0).all()
        dT_of_R = PchipInterpolator(R_pts, dT_pts)

        def rmax(allow):
            """Largest R_sink with dT <= allow; None if infeasible even at R=0.01 K/W."""
            if allow < dT_pts[0]:
                return None
            if allow >= dT_pts[-1]:
                return 100.0      # capped at the largest R solved
            return float(brentq(lambda R: dT_of_R(R) - allow, R_pts[0], R_pts[-1]))

        rec = {"footprint_mm": size, "vias": via, "bc": bc, "k_scale": ks, "P_hub_W": P}
        for R in RS:
            dT = g[R]["dT_hub_max_K"]
            rec[f"Tsink_max_TJ125_R{R}"] = 125 - P * THJC - dT
            rec[f"Tsink_max_TJ110_R{R}"] = 110 - P * THJC - dT
            rec[f"Tsink_max_Tboard85_R{R}"] = 85 - dT
        for Tj, Ts in itertools.product((125, 110), SINKS):
            rec[f"Rmax_TJ{Tj}_Tsink{Ts}"] = rmax(Tj - Ts - P * THJC)
        for Ts in SINKS:
            rec[f"Rmax_Tboard85_Tsink{Ts}"] = rmax(85 - Ts)
        out.append(rec)
    return out


def radiation():
    """Both faces radiate to T_env (view factor 1); R_sink=None means no conductive sink at all."""
    rows = []
    P = 0.720
    for via, R, eps, Tref in itertools.product((False, True), (1, 10, 30, None), (0.0, 0.1, 0.8),
                                               (25, 60, 85)):
        if R is None and eps == 0:
            continue                       # no heat path: no steady state
        b = tf.Board(dx=1.0, nz_diel=1, via=via)
        q = b.top_source(tf.HUBS, 3.0, P) + b.top_source(tf.REGS, 3.0, regloss(P))
        contact = tf.area_fraction(b.xe, b.ye, tf.contact_mask("holes")) * b.active
        h = b.contact_h("holes", R)[0] if R else np.zeros(b.shape[:2])
        M, idx, sink = b.assemble(h)
        T = np.full(M.shape[0], Tref + 273.15 + 30)
        Te = Tref + 273.15
        for it in range(60):
            F = tf.field(b, idx, T)
            # Newton linearisation of eps*sigma*(T^4 - Te^4): film 4*eps*sigma*T^3, shifted ambient
            hr, amb = [], []
            for k in (-1, 0):
                Tc = np.nan_to_num(F[:, :, k], nan=Te)
                hn = 4 * eps * tf.SIGMA * Tc ** 3
                with np.errstate(divide="ignore", invalid="ignore"):
                    amb.append(np.where(hn > 0, Tc - eps * tf.SIGMA * (Tc ** 4 - Te ** 4) / hn, Te))
                hr.append(hn)
            hr[0] = hr[0] * (1 - contact if R else 1)
            gs = [b.assemble(hr[0], None)[2][0], b.assemble(None, hr[1])[2][1]]
            g = gs[0] + gs[1]
            rhs = sink[0] * Te
            for gk, k, av in zip(gs, (-1, 0), amb):
                m = idx[:, :, k] >= 0
                rhs[idx[:, :, k][m]] += gk[idx[:, :, k][m]] * av[m]
            rhs[idx[:, :, 0][b.active]] += q[b.active]
            new, _ = tf.solve(M + sp.diags(g), rhs, tol=1e-12, x0=T)
            d = np.abs(new - T).max(); T = new
            if d < 1e-4:
                break
        assert d < 1e-3
        F = tf.field(b, idx, T)
        lost = (sink[0] * (T - Te)).sum()
        for k, frac in ((-1, 1 - contact if R else 1.0), (0, 1.0)):
            lost += np.nansum(eps * tf.SIGMA * (F[:, :, k] ** 4 - Te ** 4) * b.area * frac * b.active)
        bal = lost / q.sum() - 1
        Ts = tf.surface_T(b, tf.field(b, idx, T), q)
        Th = max(tf.hub_metrics(b, Ts, 3.0, c)[0] for c in tf.HUBS) - 273.15
        rows.append({"vias": int(via), "R_sink_KW": "none" if R is None else R, "emissivity": eps, "T_sink_and_env_C": Tref,
                     "T_hub_max_C": float(Th), "TJ_C": float(Th + P * THJC), "iterations": it + 1,
                     "energy_residual": float(bal)})
    return rows


def write_csv(name, rows):
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(6.5, 9))
    for a, via in zip(ax, (False, True)):
        b = tf.Board(dx=DX, nz_diel=NZD, via=via)
        M, idx, _ = b.assemble(b.contact_h("holes", 1.0)[0])
        q = b.top_source(tf.HUBS, 3.0, .72) + b.top_source(tf.REGS, 3.0, regloss(.72))
        rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0][b.active]] = q[b.active]
        x, _ = tf.solve(M, rhs)
        Ts = tf.surface_T(b, tf.field(b, idx, x), q)
        m = a.pcolormesh(b.xe, b.ye, Ts.T, cmap="inferno", vmin=0, vmax=65)
        a.set_aspect("equal"); a.invert_yaxis()
        a.set_title(f"Top-face rise over sink (K), {'with' if via else 'no'} thermal vias")
        fig.colorbar(m, ax=a, shrink=.8)
    fig.suptitle("0.72 W/hub + buck loss, 3x3 source, 4 holes, R_sink 1 K/W, vacuum")
    fig.tight_layout(); fig.savefig("board_temperature.png", dpi=130)


if __name__ == "__main__":
    with Pool(4) as p:
        rows = [r for chunk in p.map(run_config, CONFIGS) for r in chunk]
    for r in rows:
        for Ts in SINKS:
            r[f"Tboard_hub_C_sink{Ts}"] = Ts + r["dT_hub_max_K"]
            r[f"TJ_C_sink{Ts}"] = Ts + r["dT_hub_max_K"] + r["P_hub_W"] * THJC
            r[f"margin_TJ125_K_sink{Ts}"] = 125 - r[f"TJ_C_sink{Ts}"]
            r[f"margin_local85_K_sink{Ts}"] = 85 - r[f"Tboard_hub_C_sink{Ts}"]
    write_csv("sweep.csv", rows)
    write_csv("sink_limits.csv", limits(rows))
    write_csv("radiation.csv", radiation())
    write_csv("thetaJA_comparison.csv", [
        {"T_air_C": Ta, "P_hub_W": P, "TJ_still_air_C": Ta + 35 * P,
         "valid_in_vacuum": "NO - thetaJA is convective, INVALID in lunar vacuum"}
        for Ta in SINKS for P in POWERS])
    kxy, kz, t = tf.homogenised()
    json.dump({"k_in_plane_W_mK": kxy, "k_through_W_mK": kz, "thickness_m": t,
               "stack": tf.STACK, "k_cu": tf.K_CU, "k_ro4003c": tf.K_RO4003C,
               "k_ro4450f": tf.K_RO4450F, "dx_mm": DX, "nz_per_dielectric": NZD},
              open("model_properties.json", "w"), indent=1)
    plot()
    print("rows", len(rows), "k_eff", kxy, kz)
