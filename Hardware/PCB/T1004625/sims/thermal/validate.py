#!/usr/bin/env python3
"""Validations: (a) analytic slab(s) and 3D cosine mode, (b) mesh refinement, (c) energy balance."""
import json
import numpy as np
import thermal_fv as tf

out = {}


# (a1) multilayer 1D slab: uniform top flux, film on bottom. Exact for FV.
def slab():
    b = tf.Board(dx=3.0)
    b.active[:] = True
    for c in range(b.shape[2]):            # remove rim so problem is truly 1D
        b.Kx[:, :, c] = b.Kx[10, 7, c]; b.Kz[:, :, c] = b.Kz[10, 7, c]
    h, P = 500.0, 1.3
    M, idx, sink = b.assemble(np.full(b.shape[:2], h))
    q = P * b.area / b.area.sum()
    rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0]] = q
    x, _ = tf.solve(M, rhs)
    Ts = tf.surface_T(b, tf.field(b, idx, x), q)
    flux = P / (tf.LX * tf.LY * 1e-6)
    exact = flux * (sum(dz * 1e-3 / k for dz, k in zip(b.dz, b.Kz[10, 7])) + 1 / h)
    return {"numeric_K": float(Ts.mean()), "analytic_K": float(exact),
            "rel_err": float(abs(Ts.mean() / exact - 1))}


out["a1_multilayer_slab"] = slab()


# (a2) 1D slab, uniform volumetric source, adiabatic top, film bottom: T(top)=q L^2/2k + q L/h
def volumetric():
    rows = []
    L, k, h, qv = 1.6e-3, 0.71, 1000.0, 1e7
    for n in (4, 8, 16, 32):
        b = tf.Board(dx=15.0)
        b.active[:] = True
        b.dz = np.full(n, L * 1e3 / n); b.shape = (4, 3, n)
        b.Kx = np.full(b.shape, k); b.Kz = np.full(b.shape, k)
        M, idx, _ = b.assemble(np.full(b.shape[:2], h))
        rhs = np.zeros(M.shape[0]); rhs[idx] = qv * b.area[:, :, None] * (L / n)
        x, _ = tf.solve(M, rhs, tol=1e-12)
        z = L / n / 2                                    # first cell centre, depth from top
        exact = qv * (L * L - z * z) / (2 * k) + qv * L / h
        rows.append({"n": n, "err_K": float(abs(x[idx[0, 0, 0]] - exact)),
                     "analytic_K": float(exact)})
    for a, c in zip(rows, rows[1:]):
        c["order"] = float(np.log2(a["err_K"] / c["err_K"]))
    return rows


out["a2_slab_volumetric"] = volumetric()


# (a3) 3D lateral+through conduction: top flux q0 cos(pi x/Lx) cos(pi y/Ly), bottom film, adiabatic
# sides. Exact: T = cos cos [C cosh(g z) + D sinh(g z)], orthotropic kx, kz.
def cosine():
    rows = []
    Lx, Ly, t = tf.LX * 1e-3, tf.LY * 1e-3, 1.6e-3
    kx, kz, h, q0 = 30.0, 0.8, 800.0, 1e4
    lam = np.hypot(np.pi / Lx, np.pi / Ly)
    g = lam * np.sqrt(kx / kz)
    # z measured from bottom: kz T' = h T at 0 ; kz T' = q0 at z=t
    C = q0 / (kz * g * (np.sinh(g * t) + h / (kz * g) * np.cosh(g * t)))
    D = h * C / (kz * g)
    exact_top = C * np.cosh(g * t) + D * np.sinh(g * t)
    for dx, n in ((3.0, 4), (1.5, 8), (0.75, 16), (0.375, 32)):
        b = tf.Board(dx=dx)
        b.active[:] = True
        nx, ny = b.shape[:2]
        b.dz = np.full(n, t * 1e3 / n); b.shape = (nx, ny, n)
        b.Kx = np.full(b.shape, kx); b.Kz = np.full(b.shape, kz)
        M, idx, _ = b.assemble(np.full((nx, ny), h))
        mode = np.cos(np.pi * b.X / tf.LX) * np.cos(np.pi * b.Y / tf.LY)
        q = q0 * mode * b.area
        rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0]] = q
        x, _ = tf.solve(M, rhs, tol=1e-12)
        Ts = tf.surface_T(b, tf.field(b, idx, x), q)
        rows.append({"dx_mm": dx, "nz": n, "Linf_err_K": float(np.abs(Ts - exact_top * mode).max()),
                     "analytic_peak_K": float(exact_top)})
    for a, c in zip(rows, rows[1:]):
        c["order"] = float(np.log2(a["Linf_err_K"] / c["Linf_err_K"]))
    return rows


out["a3_3d_cosine_mode"] = cosine()


# (b)+(c) refinement and energy balance on the real board
def real(dx, nzd, via, size=3.0, bc="holes", R=1.0, P=0.72):
    b = tf.Board(dx=dx, nz_diel=nzd, via=via)
    hb, _ = b.contact_h(bc, R)
    M, idx, sink = b.assemble(hb)
    q = b.top_source(tf.HUBS, size, P)
    rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0][b.active]] = q[b.active]
    x, _ = tf.solve(M, rhs)
    Ts = tf.surface_T(b, tf.field(b, idx, x), q)
    mets = [tf.hub_metrics(b, Ts, size, c) for c in tf.HUBS]
    out_w = float((sink[0] * x).sum())
    return {"dx_mm": dx, "nz_per_diel": nzd, "unknowns": int(M.shape[0]),
            "Tmax_hub_K": max(m[0] for m in mets), "Tmean_hub_K": max(m[1] for m in mets),
            "P_in_W": float(q.sum()), "P_out_W": out_w,
            "imbalance_rel": float(abs(out_w - q.sum()) / q.sum())}


for name, via, size in (("novia_3x3", False, 3.0), ("via_3x3", True, 3.0), ("novia_8x8", False, 8.0)):
    rows = [real(dx, n, via, size) for dx, n in ((1.0, 1), (0.5, 2), (0.25, 4))]
    f1, f2, f3 = [r["Tmax_hub_K"] for r in rows]
    d1, d2 = f2 - f1, f3 - f2
    p = float(np.log2(abs(d1 / d2))) if d2 else None
    rich = f3 + d2 / (2 ** p - 1) if p and p > 0 else None
    out["b_refinement_" + name] = {
        "levels": rows, "observed_order": p, "richardson_K": rich,
        "medium_vs_richardson_pct": None if rich is None else 100 * (f2 / rich - 1),
        "medium_vs_fine_pct": 100 * (f2 / f3 - 1)}
    print(name, [round(r["Tmax_hub_K"], 3) for r in rows], p, rich,
          [r["imbalance_rel"] for r in rows], flush=True)

print(json.dumps({k: v for k, v in out.items() if k.startswith("a")}, indent=1))
json.dump(out, open("validation.json", "w"), indent=1)
