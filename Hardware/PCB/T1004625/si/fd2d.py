#!/usr/bin/env python3
"""2D quasi-static finite-volume (finite-difference) odd-mode impedance solver.
Own code, NOT a full-wave solver. Half domain: electric wall (V=0) at x=0, one
strip, so Zdiff = 2*Zodd. Z = 1/(c*sqrt(C*C_air)). Needs numpy, scipy.
Usage: fd2d.py validate | sweep | final   (JSON written to ../results)"""
import json, sys, os
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.special import ellipk
from scipy.optimize import brentq
import stack as S

C0 = 299792458.0; EPS0 = 8.8541878128e-12
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')

def graded(breaks, lo, hi, hmin, hmax, fine, ratio=1.15):
    """1D mesh with nodes on all breakpoints; cell ~hmin at the `fine` points, growing."""
    pts = sorted(set(round(b, 7) for b in list(breaks) + [lo, hi] if lo <= b <= hi))
    size = lambda x: min(hmax, min(hmin + (ratio - 1) * abs(x - f) for f in fine))
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        xs = [a]
        while xs[-1] < b - 1e-9:
            xs.append(xs[-1] + size(xs[-1]))
        xs = np.array(xs); xs = a + (xs - a) * (b - a) / (xs[-1] - a)
        out.extend(xs[1:])
    return np.array(out)

def cap(x, y, eps, cond):
    """capacitance per metre (strip at 1 V, rest of conductors + walls at 0 V)."""
    nx, ny = len(x), len(y); dx = np.diff(x); dy = np.diff(y)
    idx = np.arange(nx * ny).reshape(ny, nx)
    gx = np.zeros((ny, nx - 1)); gy = np.zeros((ny - 1, nx))
    a = eps * dy[:, None] / 2 / dx[None, :]
    gx[:-1] += a; gx[1:] += a
    b = eps * dx[None, :] / 2 / dy[:, None]
    gy[:, :-1] += b; gy[:, 1:] += b
    i = np.r_[idx[:, :-1].ravel(), idx[:-1].ravel()]
    j = np.r_[idx[:, 1:].ravel(), idx[1:].ravel()]
    g = np.r_[gx.ravel(), gy.ravel()]
    A = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])),
                      shape=(nx * ny,) * 2).tocsr()
    X, Y = np.meshgrid(x, y)
    e = 1e-7
    strip = (X >= cond[0] - e) & (X <= cond[1] + e) & (Y >= cond[2] - e) & (Y <= cond[3] + e)
    wall = np.zeros_like(strip); wall[0] = wall[-1] = True; wall[:, 0] = wall[:, -1] = True
    fixed = (strip | wall).ravel(); v = strip.ravel().astype(float); free = ~fixed
    v[free] = spsolve(A[free][:, free].tocsc(), -A[free][:, fixed] @ v[fixed], permc_spec='COLAMD')
    return EPS0 * float(np.sum(g * (v[i] - v[j]) ** 2))

def solve(x, y, boxes, cond):
    """boxes: list of (x0,x1,y0,y1,er), later override earlier; background er=1."""
    xc = (x[1:] + x[:-1]) / 2; yc = (y[1:] + y[:-1]) / 2
    X, Y = np.meshgrid(xc, yc); eps = np.ones_like(X)
    for x0, x1, y0, y1, er in boxes:
        eps[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = er
    c = cap(x, y, eps, cond); ca = cap(x, y, np.ones_like(eps), cond)
    z = 1 / (C0 * np.sqrt(c * ca))
    return float(2 * z), float(c / ca)

def microstrip(w, s, hmin, h=S.MS_H, t=S.T_OUT, er=S.ER_CORE, mask=True,
               tm=S.T_MASK, erm=S.ER_MASK, box=3.0):
    a, b = s / 2, s / 2 + w
    xb = [a, b, max(a - tm, 0), b + tm]; yb = [h, h + t, h + tm, h + t + tm]
    x = graded(xb, 0, b + box, hmin, 0.15, [a, b, 0])
    y = graded(yb, 0, h + t + box, hmin, 0.15, [h, h + t])
    boxes = [(0, 99, 0, h, er)]
    if mask:
        boxes += [(0, 99, h, h + tm, erm), (max(a - tm, 0), b + tm, h, h + t + tm, erm)]
    return solve(x, y, boxes, (a, b, h, h + t))

def stripline(w, s, hmin, below=S.SL_BELOW, above=S.SL_ABOVE, t=S.T_IN,
              er1=S.ER_CORE, er2=S.ER_PLY, box=3.0):
    a, b = s / 2, s / 2 + w; H = below + t + above
    x = graded([a, b], 0, b + box, hmin, 0.05, [a, b, 0])
    y = graded([below, below + t], 0, H, hmin, 0.03, [below, below + t])
    return solve(x, y, [(0, 99, 0, below, er1), (0, 99, below, H, er2)], (a, b, below, below + t))

def richardson(f, hs=(0.002, 0.001, 0.0005)):
    """three mesh levels; return values and extrapolation using observed order."""
    z = [f(h)[0] for h in hs]
    d1, d2 = z[1] - z[0], z[2] - z[1]
    r = d1 / d2 if d2 else 0
    ext = z[2] + d2 / (r - 1) if r > 1.2 else z[2]
    return {'hmin_um': [h * 1000 for h in hs], 'zdiff': [round(v, 3) for v in z],
            'extrapolated': round(ext, 2), 'eps_eff': round(f(hs[-1])[1], 3)}

def width_for(f, target=90.0):
    return brentq(lambda w: f(w)[0] - target, 0.05, 0.8, xtol=2e-4)

def exact_coupled_stripline(w, s, b, er):
    """Cohn, zero-thickness centred coupled stripline, odd mode (exact)."""
    k = np.tanh(np.pi * w / (2 * b)) / np.tanh(np.pi * (w + s) / (2 * b))
    return 2 * 30 * np.pi / np.sqrt(er) * ellipk(1 - k * k) / ellipk(k * k)

def validate():
    res = []
    for w, s in [(0.15, 0.10), (0.12, 0.15), (0.25, 0.127)]:
        b = 0.4
        def f(h, w=w, s=s):
            a, e = s / 2, s / 2 + w
            x = graded([a, e], 0, e + 3, h, 0.05, [a, e, 0])
            y = graded([b / 2], 0, b, h, 0.03, [b / 2])
            return solve(x, y, [(0, 99, 0, b, 3.55)], (a, e, b / 2, b / 2))
        r = richardson(f); r.update(w=w, s=s, b=b, exact=round(float(exact_coupled_stripline(w, s, b, 3.55)), 3))
        r['error_pct'] = round(100 * (r['extrapolated'] / r['exact'] - 1), 3); res.append(r); print(r)
    json.dump(res, open(f'{OUT}/fd2d_validation.json', 'w'), indent=1)

def sweep():
    res = []
    for s in (0.10, 0.127, 0.15, 0.20):
        r = {'s': s,
             'ms_mask_w90': width_for(lambda w: microstrip(w, s, 0.002)),
             'ms_nomask_w90': width_for(lambda w: microstrip(w, s, 0.002, mask=False)),
             'sl_w90': width_for(lambda w: stripline(w, s, 0.002))}
        res.append(r); print(r)
    json.dump(res, open(f'{OUT}/fd2d_sweep.json', 'w'), indent=1)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    {'validate': validate, 'sweep': sweep}[sys.argv[1]]()
