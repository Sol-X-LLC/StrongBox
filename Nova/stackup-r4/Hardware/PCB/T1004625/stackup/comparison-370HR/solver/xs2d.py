#!/usr/bin/env python3
"""Independent 2D quasi-static cross-section solver (Fable lane, written from scratch; does not import fd2d.py).
Full cross-section with BOTH traces (no symmetry wall), node-potential finite volume on a graded tensor grid,
capacitance from Gauss charge on each conductor (fd2d.py uses energy on a half domain with an electric wall).
Gives the 2x2 C matrix with and without dielectric -> Zodd, Zeven, Zdiff, Zcomm, eps_eff per mode.
Supports trapezoidal etch (top narrower than base by 2*etch), conformal mask, asymmetric stripline,
and a slot (missing copper) in the near reference plane.  Units mm.  CALCULATED/SIMULATED only."""
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
C0 = 299792458.0; E0 = 8.8541878128e-12


def grade(breaks, lo, hi, hmin, hmax, fine, ratio=1.2):
    pts = sorted(set([round(b, 7) for b in breaks if lo < b < hi] + [lo, hi]))
    size = lambda x: min(hmax, min(hmin + (ratio - 1) * abs(x - f) for f in fine))
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        xs = [a]
        while xs[-1] < b - 1e-9:
            xs.append(xs[-1] + size(xs[-1]))
        xs = np.array(xs); xs = a + (xs - a) * (b - a) / (xs[-1] - a)
        out.extend(xs[1:])
    return np.array(out)


def cmatrix(x, y, eps, cond_masks, gnd_mask):
    """cond_masks: list of bool node arrays (ny,nx); returns C matrix F/m via Gauss charge."""
    nx, ny = len(x), len(y); dx, dy = np.diff(x), np.diff(y)
    idx = np.arange(nx * ny).reshape(ny, nx)
    gx = np.zeros((ny, nx - 1)); gy = np.zeros((ny - 1, nx))
    a = eps * dy[:, None] / 2 / dx[None, :]; gx[:-1] += a; gx[1:] += a
    b = eps * dx[None, :] / 2 / dy[:, None]; gy[:, :-1] += b; gy[:, 1:] += b
    i = np.r_[idx[:, :-1].ravel(), idx[:-1].ravel()]; j = np.r_[idx[:, 1:].ravel(), idx[1:].ravel()]
    g = np.r_[gx.ravel(), gy.ravel()]
    A = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(nx * ny,) * 2).tocsr()
    fixed = gnd_mask.copy()
    for m in cond_masks: fixed |= m
    fixed = fixed.ravel(); free = ~fixed
    Aff = A[free][:, free].tocsc(); Afx = A[free][:, fixed]
    n = len(cond_masks); C = np.zeros((n, n))
    for k, m in enumerate(cond_masks):
        v = m.ravel().astype(float)
        v[free] = spsolve(Aff, -Afx @ v[fixed])
        q = A @ v                                   # net flux out of each node
        for l, m2 in enumerate(cond_masks):
            C[l, k] = E0 * q[m2.ravel()].sum()
    return C


def modes(C, Ca):
    """2-conductor symmetric-ish: odd/even from averaged matrices."""
    co = (C[0, 0] + C[1, 1]) / 2 - (C[0, 1] + C[1, 0]) / 2
    ce = (C[0, 0] + C[1, 1]) / 2 + (C[0, 1] + C[1, 0]) / 2
    cao = (Ca[0, 0] + Ca[1, 1]) / 2 - (Ca[0, 1] + Ca[1, 0]) / 2
    cae = (Ca[0, 0] + Ca[1, 1]) / 2 + (Ca[0, 1] + Ca[1, 0]) / 2
    zo = 1 / (C0 * np.sqrt(co * cao)); ze = 1 / (C0 * np.sqrt(ce * cae))
    return dict(zodd=zo, zeven=ze, zdiff=2 * zo, zcomm=ze / 2, eeff_odd=co / cao, eeff_even=ce / cae,
                z_se=1 / (C0 * np.sqrt(C[0, 0] * Ca[0, 0])), eeff_se=C[0, 0] / Ca[0, 0],
                kc=(ze - zo) / (ze + zo))


def trap_mask(X, Y, x0, x1, y0, y1, etch, base_at_bottom=True):
    """conductor nodes for a trapezoid: full width at base, narrower by `etch` each side at the far face."""
    t = y1 - y0
    f = (Y - y0) / t if base_at_bottom else (y1 - Y) / t
    e = 1e-7
    return (Y >= y0 - e) & (Y <= y1 + e) & (X >= x0 + etch * f - e) & (X <= x1 - etch * f + e)


def microstrip(w, s, h=0.102, t=0.035, er=3.52, tm=0.020, erm=3.5, etch=0.0, hmin=0.001, box=3.0, single=False, mask_between=None):
    """two traces (or one if single) on substrate h over ground; conformal mask tm (0 = none)."""
    xl0, xl1, xr0, xr1 = -s / 2 - w, -s / 2, s / 2, s / 2 + w
    xb = [xl0, xl1, xr0, xr1, xl0 - tm, xl1 + tm, xr0 - tm, xr1 + tm, xl0 + etch, xl1 - etch, xr0 + etch, xr1 - etch]
    x = grade(xb, xl0 - box, xr1 + box, hmin, 0.15, [xl0, xl1, xr0, xr1])
    y = grade([h, h + t, h + tm, h + t + tm], 0, h + t + box, hmin, 0.15, [h, h + t])
    xc, yc = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
    XC, YC = np.meshgrid(xc, yc); eps = np.ones_like(XC)
    eps[YC < h] = er
    if tm > 0:
        eps[(YC > h) & (YC < h + tm)] = erm
        for a, b in ((xl0, xl1), (xr0, xr1)):
            eps[(XC > a - tm) & (XC < b + tm) & (YC > h) & (YC < h + t + tm)] = erm
        if mask_between:  # gap between traces fully filled with mask (LPI pooling in a narrow gap)
            eps[(XC > xl1) & (XC < xr0) & (YC > h) & (YC < h + t + tm)] = erm
    X, Y = np.meshgrid(x, y)
    gnd = np.zeros_like(X, bool); gnd[0] = True; gnd[-1] = True; gnd[:, 0] = True; gnd[:, -1] = True
    L = trap_mask(X, Y, xl0, xl1, h, h + t, etch); R = trap_mask(X, Y, xr0, xr1, h, h + t, etch)
    conds = [R] if single else [L, R]
    C = cmatrix(x, y, eps, conds, gnd); Ca = cmatrix(x, y, np.ones_like(eps), conds, gnd)
    if single:
        return dict(z_se=1 / (C0 * np.sqrt(C[0, 0] * Ca[0, 0])), eeff_se=C[0, 0] / Ca[0, 0])
    return modes(C, Ca)


def stripline(w, s, below=0.305, above=0.084, t=0.018, er_below=3.55, er_above=3.52, etch=0.0, hmin=0.001, box=3.0,
              single=False, slot=None, slot_cover=None):
    """offset stripline: trace base sits on the `below` dielectric (core), prepreg resin `above` it (and around it).
    Plane at y=0 (far) and y=below+t+above (near). slot=(x0,x1): copper removed from the NEAR plane over that x-range,
    with prepreg `slot_cover`=(thickness, er) and then a next solid plane beyond it."""
    xl0, xl1, xr0, xr1 = -s / 2 - w, -s / 2, s / 2, s / 2 + w
    H = below + t + above
    top = H if slot is None else H + 0.018 + slot_cover[0]
    xb = [xl0, xl1, xr0, xr1, xl0 + etch, xl1 - etch, xr0 + etch, xr1 - etch] + (list(slot) if slot else [])
    fine_x = [xl0, xl1, xr0, xr1] + (list(slot) if slot else [])
    x = grade(xb, xl0 - box, xr1 + box, hmin, 0.05, fine_x)
    y = grade([below, below + t, H, H + 0.018], 0, top, hmin, 0.03, [below, below + t] + ([H] if slot else []))
    xc, yc = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
    XC, YC = np.meshgrid(xc, yc); eps = np.full_like(XC, er_above)
    eps[YC < below] = er_below
    if slot is not None:
        eps[YC > H] = slot_cover[1]
    X, Y = np.meshgrid(x, y)
    gnd = np.zeros_like(X, bool); gnd[0] = True; gnd[-1] = True; gnd[:, 0] = True; gnd[:, -1] = True
    if slot is not None:
        e = 1e-7
        gnd |= (Y >= H - e) & (Y <= H + 0.018 + e) & ~((X > slot[0] + e) & (X < slot[1] - e))
    L = trap_mask(X, Y, xl0, xl1, below, below + t, etch); R = trap_mask(X, Y, xr0, xr1, below, below + t, etch)
    conds = [R] if single else [L, R]
    C = cmatrix(x, y, eps, conds, gnd); Ca = cmatrix(x, y, np.ones_like(eps), conds, gnd)
    if single:
        return dict(z_se=1 / (C0 * np.sqrt(C[0, 0] * Ca[0, 0])), eeff_se=C[0, 0] / Ca[0, 0])
    return modes(C, Ca)


def rich(f, key='zdiff', hs=(0.002, 0.001, 0.0005)):
    z = [f(h)[key] for h in hs]
    d1, d2 = z[1] - z[0], z[2] - z[1]
    r = d1 / d2 if d2 else 0
    return dict(levels=[round(v, 3) for v in z], extrap=round(z[2] + d2 / (r - 1) if r > 1.2 else z[2], 2))
