#!/usr/bin/env python3
"""2D quasi-TEM multiconductor line solver with loss (lane openems-si, Fable).

Why it exists: gerber2ems/openEMS slices (3D FDTD) are run with perfect-conductor copper and
loss-free laminate (gerber2ems 61136c9 ignores lossTangent), so line LOSS and long uniform runs
come from this 2D solver and are cascaded with the 3D slices (see channel.py).

Method (CALCULATED):
- node-potential finite volume on a graded tensor grid (same discretisation idea as
  bt100fs-si-solver/out/xs2d.py, re-written here for N conductors, complex permittivity, node charges)
- C (complex, F/m) from Gauss charge with eps = er*(1 - j*tand)  ->  C = Re, G = -w*Im
- L = mu0*eps0*inv(C_air)
- R from the perturbation (surface-current) method: Js = c * (air surface charge density),
  P = Rs * sum(Js^2 dl) over signal conductors AND reference planes; R = Minv^T P Minv, M = c*C_air.
  Rs = sqrt(pi f mu0 / sigma) * K_rough, K_rough = 1 + (2/pi)*atan(1.4*(Rq/delta)^2)  (Hammerstad)
  low-frequency floor: DC resistance of each trace.
- S-parameters of a length: matrix exponential of the telegrapher system, 2N ports
  ordered [near_1..near_N, far_1..far_N], reference z0 (default 45 ohm single-ended).
Units: mm for geometry, SI elsewhere.
"""
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.linalg import expm

C0 = 299792458.0; E0 = 8.8541878128e-12; MU0 = 4e-7 * np.pi
SIGMA_CU = 5.8e7


def grade(breaks, lo, hi, hmin, hmax, fine, ratio=1.25):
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


class XSection:
    """diel: list of (y0, y1, er, tand) slabs (anything else is air).
    traces: list of (x0, x1, y0, y1) signal conductors.
    top_plane: y of an upper reference plane or None (open, microstrip).
    mask: (thickness, er, tand) conformal coat over traces and the surface they sit on, or None.
    extra_gnd: list of rectangles (x0,x1,y0,y1) held at reference potential (pours, plane pieces)."""

    def __init__(self, diel, traces, top_plane=None, mask=None, extra_gnd=(), hmin=0.002, box=2.5):
        self.diel, self.traces, self.top, self.mask, self.extra = diel, traces, top_plane, mask, list(extra_gnd)
        self.hmin, self.box = hmin, box
        self._build()

    def _build(self):
        tr = self.traces; xs = [v for t in tr for v in t[:2]]; ys = [v for t in tr for v in t[2:]]
        for g in self.extra: xs += list(g[:2]); ys += list(g[2:])
        tm = self.mask[0] if self.mask else 0
        xb = xs + [x + d for x in xs for d in (-tm, tm)] if tm else xs
        yb = ys + [d[0] for d in self.diel] + [d[1] for d in self.diel] + ([y + tm for y in ys] if tm else [])
        ytop = self.top if self.top is not None else max(ys) + self.box
        x = grade(xb, min(xs) - self.box, max(xs) + self.box, self.hmin, 0.12, xs)
        y = grade(yb, 0, ytop, self.hmin, 0.12 if self.top is None else 0.03, ys)
        self.x, self.y = x, y
        xc, yc = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
        XC, YC = np.meshgrid(xc, yc); eps = np.ones_like(XC, dtype=complex)
        for (y0, y1, er, td) in self.diel:
            eps[(YC > y0) & (YC < y1)] = er * (1 - 1j * td)
        if self.mask:
            tmk, erm, tdm = self.mask; em = erm * (1 - 1j * tdm)
            ysurf = min(t[2] for t in tr)
            eps[(YC > ysurf) & (YC < ysurf + tmk) & (eps.real == 1)] = em
            for (x0, x1, y0, y1) in tr:
                eps[(XC > x0 - tmk) & (XC < x1 + tmk) & (YC > y0) & (YC < y1 + tmk)] = em
        self.eps = eps
        X, Y = np.meshgrid(x, y); e = 1e-7
        gnd = np.zeros_like(X, bool); gnd[0] = True; gnd[:, 0] = True; gnd[:, -1] = True; gnd[-1] = True
        for (x0, x1, y0, y1) in self.extra:
            gnd |= (X >= x0 - e) & (X <= x1 + e) & (Y >= y0 - e) & (Y <= y1 + e)
        self.gnd = gnd
        self.cond = [(X >= x0 - e) & (X <= x1 + e) & (Y >= y0 - e) & (Y <= y1 + e) for (x0, x1, y0, y1) in tr]

    def _matrix(self, eps):
        x, y = self.x, self.y; nx, ny = len(x), len(y); dx, dy = np.diff(x), np.diff(y)
        idx = np.arange(nx * ny).reshape(ny, nx)
        gx = np.zeros((ny, nx - 1), dtype=eps.dtype); gy = np.zeros((ny - 1, nx), dtype=eps.dtype)
        a = eps * dy[:, None] / 2 / dx[None, :]; gx[:-1] += a; gx[1:] += a
        b = eps * dx[None, :] / 2 / dy[:, None]; gy[:, :-1] += b; gy[:, 1:] += b
        i = np.r_[idx[:, :-1].ravel(), idx[:-1].ravel()]; j = np.r_[idx[:, 1:].ravel(), idx[1:].ravel()]
        g = np.r_[gx.ravel(), gy.ravel()]
        return sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(nx * ny,) * 2).tocsr()

    def _solve(self, eps):
        A = self._matrix(eps); fixed = self.gnd.copy()
        for m in self.cond: fixed |= m
        fixed = fixed.ravel(); free = ~fixed
        lu = splu(A[free][:, free].tocsc()); Afx = A[free][:, fixed]
        n = len(self.cond); C = np.zeros((n, n), dtype=eps.dtype); Q = []
        for k, m in enumerate(self.cond):
            v = m.ravel().astype(eps.dtype)
            v[free] = lu.solve(-(Afx @ v[fixed]))
            q = A @ v; Q.append(q)
            for l, m2 in enumerate(self.cond):
                C[l, k] = E0 * q[m2.ravel()].sum()
        return C, Q, fixed

    def _surface_len(self):
        """surface length (m) attached to every fixed node (see module docstring)."""
        x, y = self.x * 1e-3, self.y * 1e-3; nx, ny = len(x), len(y); dx, dy = np.diff(x), np.diff(y)
        allc = self.gnd.copy()
        for m in self.cond: allc |= m
        inside = allc[:-1, :-1] & allc[1:, :-1] & allc[:-1, 1:] & allc[1:, 1:]      # cell fully in metal
        dl = np.zeros((ny, nx))
        # horizontal edges (iy, ix)-(iy, ix+1): adjacent cells (iy-1, ix) and (iy, ix)
        both = allc[:, :-1] & allc[:, 1:]
        below = np.zeros((ny, nx - 1), bool); below[1:] = inside; above = np.zeros((ny, nx - 1), bool); above[:-1] = inside
        surf = both & ~(below & above)
        dl[:, :-1] += surf * dx[None, :] / 2; dl[:, 1:] += surf * dx[None, :] / 2
        both = allc[:-1, :] & allc[1:, :]
        left = np.zeros((ny - 1, nx), bool); left[:, 1:] = inside; right = np.zeros((ny - 1, nx), bool); right[:, :-1] = inside
        surf = both & ~(left & right)
        dl[:-1, :] += surf * dy[:, None] / 2; dl[1:, :] += surf * dy[:, None] / 2
        return dl.ravel()

    def rlgc(self, rq_um=1.0):
        """returns function f -> (R, L, G, C) per metre (N x N arrays)."""
        Cc, _, _ = self._solve(self.eps)
        Ca, Qa, fixed = self._solve(np.ones_like(self.eps.real))
        Ca = (Ca + Ca.T) / 2; Cc = (Cc + Cc.T) / 2
        L = MU0 * E0 * np.linalg.inv(Ca)
        dl = self._surface_len(); ok = fixed & (dl > 0)
        n = len(self.cond); P = np.zeros((n, n))
        for k in range(n):
            for l in range(n):
                P[k, l] = np.sum((C0 * E0 * Qa[k][ok]) * (C0 * E0 * Qa[l][ok]) / dl[ok])
        Minv = np.linalg.inv(C0 * Ca); Rgeo = Minv.T @ P @ Minv          # multiply by Rs
        rdc = np.array([1 / (SIGMA_CU * (t[1] - t[0]) * (t[3] - t[2]) * 1e-6) for t in self.traces])
        self.Cc, self.Ca, self.L, self.Rgeo, self.rdc = Cc, Ca, L, Rgeo, rdc

        def at(f):
            w = 2 * np.pi * f; delta = np.sqrt(1 / (np.pi * f * MU0 * SIGMA_CU))
            k = 1 + (2 / np.pi) * np.arctan(1.4 * (rq_um * 1e-6 / delta) ** 2)
            Rac = Rgeo * np.sqrt(np.pi * f * MU0 / SIGMA_CU) * k
            R = Rac.copy(); d = np.sqrt(np.diag(Rac) ** 2 + rdc ** 2); R[np.diag_indices(n)] = d
            return R, L + Rac / w, -w * Cc.imag, Cc.real
        return at

    def modes2(self):
        """odd/even numbers for a 2-trace section (after rlgc())."""
        C, Ca = self.Cc.real, self.Ca
        co = (C[0, 0] + C[1, 1]) / 2 - C[0, 1]; ce = (C[0, 0] + C[1, 1]) / 2 + C[0, 1]
        cao = (Ca[0, 0] + Ca[1, 1]) / 2 - Ca[0, 1]; cae = (Ca[0, 0] + Ca[1, 1]) / 2 + Ca[0, 1]
        zo, ze = 1 / (C0 * np.sqrt(co * cao)), 1 / (C0 * np.sqrt(ce * cae))
        return dict(zodd=zo, zeven=ze, zdiff=2 * zo, zcomm=ze / 2, eeff_odd=co / cao, eeff_even=ce / cae,
                    z_se=1 / (C0 * np.sqrt(C[0, 0] * Ca[0, 0])), eeff_se=C[0, 0] / Ca[0, 0])


def line_s(at, length_m, freqs, z0=45.0):
    """2N-port S of a uniform section. ports [near 1..N, far 1..N]."""
    n = at(1e9)[0].shape[0]; S = np.zeros((len(freqs), 2 * n, 2 * n), dtype=complex); I = np.eye(n)
    for i, f in enumerate(freqs):
        R, L, G, C = at(f); w = 2 * np.pi * f
        Z = R + 1j * w * L; Y = G + 1j * w * C
        M = np.block([[np.zeros((n, n)), -Z], [-Y, np.zeros((n, n))]])
        T = expm(-M * length_m)                       # [V1;I1] = T [V2;I2], I2 leaving the far end
        S[i] = abcd_to_s(T, z0)
    return S


def abcd_to_s(T, z0):
    n = T.shape[0] // 2; I = np.eye(n); r = np.sqrt(z0)
    P = r * np.block([[I, I], [I / z0, -I / z0]]); Q = r * np.block([[I, I], [-I / z0, I / z0]])
    W = np.linalg.solve(P, T @ Q)                    # [a1;b1] = W [a2;b2]
    return w_to_s(W)


def w_to_s(W):
    n = W.shape[0] // 2; W11, W12, W21, W22 = W[:n, :n], W[:n, n:], W[n:, :n], W[n:, n:]
    S21 = np.linalg.inv(W12); S = np.zeros_like(W)
    S[:n, :n] = W22 @ S21; S[n:, :n] = S21; S[n:, n:] = -S21 @ W11; S[:n, n:] = W21 - W22 @ S21 @ W11
    return S


def s_to_w(S):
    n = S.shape[0] // 2; S11, S12, S21, S22 = S[:n, :n], S[:n, n:], S[n:, :n], S[n:, n:]
    i21 = np.linalg.inv(S21); W = np.zeros_like(S)
    W[:n, :n] = -i21 @ S22; W[:n, n:] = i21; W[n:, :n] = S12 - S11 @ i21 @ S22; W[n:, n:] = S11 @ i21
    return W


def cascade(*blocks):
    """cascade 2N-port S arrays (nf, 2N, 2N), each ordered [near..., far...]."""
    nf, m, _ = blocks[0].shape; n = m // 2
    J = np.block([[np.zeros((n, n)), np.eye(n)], [np.eye(n), np.zeros((n, n))]])
    out = np.zeros_like(blocks[0])
    for i in range(nf):
        W = s_to_w(blocks[0][i])
        for b in blocks[1:]:
            W = W @ J @ s_to_w(b[i])
        out[i] = w_to_s(W)
    return out


def mixed_mode(S):
    """4-port single-ended [P_near, N_near, P_far, N_far] -> dict of mixed-mode 2-port arrays (nf,2,2).
    dd, dc, cd, cc ; index 0 = near, 1 = far."""
    r = 1 / np.sqrt(2)
    M = np.array([[r, -r, 0, 0], [0, 0, r, -r], [r, r, 0, 0], [0, 0, r, r]])
    Smm = M @ S @ M.T
    return dict(dd=Smm[:, :2, :2], dc=Smm[:, :2, 2:], cd=Smm[:, 2:, :2], cc=Smm[:, 2:, 2:])


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


def tdt_delay(f, s21, rise_2080=50e-12, df=10e6):
    """50 % crossing time (s) of the transmitted step (TDT), gaussian edge; the standard intra-pair skew measurement."""
    fu = np.arange(0, f[-1] + df, df)
    mag = np.interp(fu, np.r_[0, f], np.r_[abs(s21[0]), np.abs(s21)]); ph = np.interp(fu, np.r_[0, f], np.r_[0, np.unwrap(np.angle(s21))])
    sig = rise_2080 / 1.683; H = mag * np.exp(1j * ph) * np.exp(-0.5 * (2 * np.pi * fu * sig) ** 2)
    n = 2 * (len(fu) - 1) * 8; h = np.fft.irfft(H, n=n); step = np.cumsum(h); t = np.arange(n) / (n * df)
    half = 0.5 * step[int(0.6 * n)]; i = int(np.argmax(step >= half))
    if i == 0: return float("nan")
    return float(t[i - 1] + (half - step[i - 1]) / (step[i] - step[i - 1]) * (t[i] - t[i - 1]))
