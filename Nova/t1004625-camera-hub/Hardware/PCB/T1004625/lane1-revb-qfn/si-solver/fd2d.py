#!/usr/bin/env python3
"""fd2d.py - 2D quasi-static finite-difference Laplace field solver for (coupled) transmission-line
cross-sections with piecewise-constant dielectrics and finite-thickness rectangular conductors.

Method: node-based 5-point FD on a non-uniform tensor grid; permittivity is assigned per CELL
(cell-centre lookup), edge conductances = eps-weighted half-cell areas / edge length (the standard
box-integration / finite-volume discretisation, exact for layered dielectric interfaces on grid
lines). Conductors are Dirichlet node sets. Outer box = grounded (Dirichlet 0) except where a
ground plane is given explicitly. Capacitance per unit length from the discrete Dirichlet energy
C = 2W/V^2 (identical to the discrete charge on the driven conductor). Each mode is solved twice:
with dielectrics (C) and with vacuum everywhere (C0, gives L = mu0 eps0 / C0).
    Z = 1 / (c0 * sqrt(C * C0)),   eps_eff = C / C0
Odd mode  (+1 V, -1 V): per-line C_odd  = W_odd  (since W = 1/2 * 2 * C_odd * 1^2)
Even mode (+1 V, +1 V): per-line C_even = W_even
Zdiff = 2 Zodd, Zcomm = Zeven / 2.

Units: mm in, ohms out.  Pure numpy/scipy.
"""
import math

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

C0 = 299792458.0
EPS0 = 8.8541878128e-12


def graded_axis(lo, hi, keypts, hmin, hmax, ratio=1.12):
    """Non-uniform 1D grid: cell size hmin at every key point, growing geometrically (<= ratio)
    away from them, capped at hmax. All key points lie exactly on grid lines."""
    pts = sorted(set([lo, hi] + [p for p in keypts if lo <= p <= hi]))
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        L = b - a
        if L <= 0:
            continue
        # build symmetric graded spacing from both ends
        left, right = [], []
        s = hmin
        rem = L
        while True:
            if rem <= 2 * s:
                break
            left.append(s)
            right.append(s)
            rem -= 2 * s
            s = min(s * ratio, hmax)
        # fill the middle uniformly with cells <= s
        n = max(1, int(math.ceil(rem / s)))
        mid = [rem / n] * n
        steps = left + mid + right[::-1]
        x = a
        for d in steps[:-1]:
            x += d
            out.append(x)
        out.append(b)
    return np.array(out)


class Section:
    """Cross-section definition.
    layers: list of (y0, y1, eps) dielectric slabs (default eps=1 elsewhere)
    rects : list of (x0, x1, y0, y1, eps) dielectric rectangles applied AFTER layers (e.g. mask)
    conds : list of (x0, x1, y0, y1, name)  conductors; names 'p','n' (signals) or 'g' (ground)
    box   : (xlo, xhi, ylo, yhi) outer boundary, all Dirichlet 0 (grounded shield).
    """

    def __init__(self, box, layers, conds, rects=(), hmin=0.002, hmax=0.1, ratio=1.12):
        self.box, self.layers, self.conds, self.rects = box, list(layers), list(conds), list(rects)
        xlo, xhi, ylo, yhi = box
        kx = [c[0] for c in conds] + [c[1] for c in conds] + [r[0] for r in rects] + [r[1] for r in rects]
        ky = [c[2] for c in conds] + [c[3] for c in conds] + [l[0] for l in layers] + [l[1] for l in layers]
        ky += [r[2] for r in rects] + [r[3] for r in rects]
        self.x = graded_axis(xlo, xhi, kx, hmin, hmax, ratio)
        self.y = graded_axis(ylo, yhi, ky, hmin, hmax, ratio)

    def eps_cells(self, vacuum=False):
        xc = 0.5 * (self.x[1:] + self.x[:-1])
        yc = 0.5 * (self.y[1:] + self.y[:-1])
        X, Y = np.meshgrid(xc, yc, indexing='ij')
        e = np.ones_like(X)
        if vacuum:
            return e
        for y0, y1, eps in self.layers:
            e[(Y > y0) & (Y < y1)] = eps
        for x0, x1, y0, y1, eps in self.rects:
            e[(X > x0) & (X < x1) & (Y > y0) & (Y < y1)] = eps
        return e

    def _system(self, vacuum):
        """Assemble the FD Laplacian once per dielectric configuration (cached)."""
        key = bool(vacuum)
        if not hasattr(self, '_cache'):
            self._cache = {}
        if key in self._cache:
            return self._cache[key]
        x, y = self.x, self.y
        nx, ny = len(x), len(y)
        dx, dy = np.diff(x), np.diff(y)
        e = self.eps_cells(vacuum)  # (nx-1, ny-1)
        N = nx * ny
        idx = lambda i, j: i * ny + j
        # x-edges (i,j)-(i+1,j): weight = (e[i,j-1]*dy[j-1]/2 + e[i,j]*dy[j]/2)/dx[i]
        ep = np.zeros((nx - 1, ny + 1)); ep[:, 1:-1] = e
        dyp = np.zeros(ny + 1); dyp[1:-1] = dy
        wx = (ep[:, :-1] * dyp[:-1] / 2 + ep[:, 1:] * dyp[1:] / 2) / dx[:, None]
        eq = np.zeros((nx + 1, ny - 1)); eq[1:-1, :] = e
        dxp = np.zeros(nx + 1); dxp[1:-1] = dx
        wy = (eq[:-1, :] * dxp[:-1, None] / 2 + eq[1:, :] * dxp[1:, None] / 2) / dy[None, :]
        I, J = np.meshgrid(np.arange(nx - 1), np.arange(ny), indexing='ij')
        a1, b1, w1 = idx(I, J).ravel(), idx(I + 1, J).ravel(), wx.ravel()
        I, J = np.meshgrid(np.arange(nx), np.arange(ny - 1), indexing='ij')
        a2, b2, w2 = idx(I, J).ravel(), idx(I, J + 1).ravel(), wy.ravel()
        a = np.concatenate([a1, a2]); b = np.concatenate([b1, b2]); w = np.concatenate([w1, w2])
        X, Y = np.meshgrid(x, y, indexing='ij')
        tol = 1e-9
        bnd = ((np.abs(X - x[0]) < tol) | (np.abs(X - x[-1]) < tol) | (np.abs(Y - y[0]) < tol) | (np.abs(Y - y[-1]) < tol)).ravel()
        cmask = {}
        fixed = bnd.copy()
        for x0, x1, y0, y1, name in self.conds:
            m = ((X >= x0 - tol) & (X <= x1 + tol) & (Y >= y0 - tol) & (Y <= y1 + tol)).ravel()
            cmask[name] = cmask.get(name, np.zeros(N, bool)) | m
            fixed |= m
        free = np.where(~fixed)[0]
        L = sp.coo_matrix((np.concatenate([w, w, -w, -w]),
                           (np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a]))), shape=(N, N)).tocsr()
        Lff = L[free][:, free].tocsc()
        Lfx = L[free][:, np.where(fixed)[0]]
        lu = spla.splu(Lff)
        sysd = dict(a=a, b=b, w=w, N=N, nx=nx, ny=ny, fixed=fixed, free=free, Lfx=Lfx, lu=lu, cmask=cmask)
        self._cache[key] = sysd
        return sysd

    def solve_energy(self, volts, vacuum=False):
        """volts: dict name->V. Returns energy per unit length / eps0 (i.e. C/eps0 units)."""
        s = self._system(vacuum)
        V = np.zeros(s['N'])
        for name, m in s['cmask'].items():
            V[m] = volts.get(name, 0.0)
        rhs = -s['Lfx'] @ V[s['fixed']]
        V[s['free']] = s['lu'].solve(rhs)
        W = 0.5 * np.sum(s['w'] * (V[s['a']] - V[s['b']]) ** 2)  # in units of eps0
        return W, V.reshape(s['nx'], s['ny'])

    def modes(self):
        res = {}
        for mode, volts in (('odd', {'p': 1.0, 'n': -1.0}), ('even', {'p': 1.0, 'n': 1.0})):
            We, _ = self.solve_energy(volts, vacuum=False)
            Wv, _ = self.solve_energy(volts, vacuum=True)
            # per-line capacitance (two lines each at |1 V|): W = 1/2 * 2 * C * 1 => C = W
            Cd, Cv = We * EPS0, Wv * EPS0
            Z = 1.0 / (C0 * math.sqrt(Cd * Cv))
            res[mode] = {'Z': Z, 'eeff': Cd / Cv, 'C_pF_per_m': Cd * 1e12}
        res['Zodd'] = res['odd']['Z']
        res['Zeven'] = res['even']['Z']
        res['Zdiff'] = 2 * res['Zodd']
        res['Zcomm'] = res['Zeven'] / 2
        res['nodes'] = len(self.x) * len(self.y)
        return res

    def single(self):
        We, _ = self.solve_energy({'p': 1.0}, vacuum=False)
        Wv, _ = self.solve_energy({'p': 1.0}, vacuum=True)
        Cd, Cv = 2 * We * EPS0, 2 * Wv * EPS0
        return {'Z0': 1.0 / (C0 * math.sqrt(Cd * Cv)), 'eeff': Cd / Cv, 'nodes': len(self.x) * len(self.y)}


# ---------------------------------------------------------------- geometry builders
def microstrip(W, S, h, t, er, mask_t=0.0, mask_er=3.8, single=False, hmin=0.0025, span=None, top=None):
    """Edge-coupled microstrip: ground plane at y=0, substrate 0..h, traces on top (h..h+t).
    Optional conformal solder mask of thickness mask_t over traces (top + sidewalls) and substrate."""
    span = span or max(3.0, 15 * h + 2 * W + S)
    top = top or max(3.0, 15 * h)
    if single:
        conds = [(-W / 2, W / 2, h, h + t, 'p')]
        xs = [(-W / 2, W / 2)]
    else:
        conds = [(-S / 2 - W, -S / 2, h, h + t, 'n'), (S / 2, S / 2 + W, h, h + t, 'p')]
        xs = [(-S / 2 - W, -S / 2), (S / 2, S / 2 + W)]
    layers = [(0.0, h, er)]
    rects = []
    if mask_t > 0:
        rects.append((-span, span, h, h + mask_t, mask_er))  # mask on bare substrate
        for x0, x1 in xs:
            rects.append((x0 - mask_t, x1 + mask_t, h, h + t + mask_t, mask_er))  # coat around trace
    return Section((-span, span, 0.0, top), layers, conds, rects, hmin=hmin, hmax=0.08)


def stripline(W, S, b_below, b_above, t, er_below, er_above, single=False, hmin=0.002, span=None):
    """Asymmetric (edge-coupled) stripline: lower plane y=0, trace bottom at y=b_below (on the core),
    trace occupies b_below..b_below+t, upper plane at y=b_below+t+b_above. Dielectric er_below
    from 0..b_below (core); er_above from b_below..top (prepreg, fills between the traces too)."""
    ytop = b_below + t + b_above
    span = span or max(2.5, 12 * ytop + 2 * W + S)
    if single:
        conds = [(-W / 2, W / 2, b_below, b_below + t, 'p')]
    else:
        conds = [(-S / 2 - W, -S / 2, b_below, b_below + t, 'n'), (S / 2, S / 2 + W, b_below, b_below + t, 'p')]
    layers = [(0.0, b_below, er_below), (b_below, ytop, er_above)]
    return Section((-span, span, 0.0, ytop), layers, conds, hmin=hmin, hmax=0.05)


# ---------------------------------------------------------------- analytic references
def ellipk_ratio(k):
    """K(k)/K(k') via scipy (modulus k)."""
    from scipy.special import ellipk
    return ellipk(k * k) / ellipk(1 - k * k)


def cohn_stripline_single(W, b, er):
    """Exact zero-thickness centred stripline (Cohn 1954): Z = 30 pi / sqrt(er) * K(k)/K(k'), k = sech(pi W / 2b)."""
    k = 1 / math.cosh(math.pi * W / (2 * b))
    return 30 * math.pi / math.sqrt(er) * ellipk_ratio(k)


def cohn_stripline_coupled(W, S, b, er):
    """Exact zero-thickness centred edge-coupled stripline (Cohn 1955)."""
    a = math.pi * W / (2 * b)
    c = math.pi * (W + S) / (2 * b)
    ke = math.tanh(a) * math.tanh(c)
    ko = math.tanh(a) / math.tanh(c)
    Ze = 30 * math.pi / math.sqrt(er) / ellipk_ratio(ke)
    Zo = 30 * math.pi / math.sqrt(er) / ellipk_ratio(ko)
    return Ze, Zo


def hammerstad_jensen(W, h, er):
    """Hammerstad & Jensen 1980 zero-thickness microstrip (claimed accuracy <0.01% Z for er<128, u in 0.01..100)."""
    u = W / h
    f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
    Z01 = (376.730313 / (2 * math.pi)) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))  # vacuum impedance (eta0/2pi ~ 60)
    a = 1 + math.log((u ** 4 + (u / 52) ** 2) / (u ** 4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    bb = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * bb)
    return Z01 / math.sqrt(ee), ee


def ipc2141_diff(W, S, h, t, er):
    z0 = 87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * W + t))
    return 2 * z0 * (1 - 0.48 * math.exp(-0.96 * S / h)), z0
