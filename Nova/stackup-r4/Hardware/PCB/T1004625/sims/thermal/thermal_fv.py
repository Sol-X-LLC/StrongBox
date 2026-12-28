#!/usr/bin/env python3
"""3D cell-centred finite-volume steady conduction model of the T1004625 board (vacuum, no convection).

Layered stackup, per-layer effective copper coverage, orthotropic k, B-face cold-plate
contact through a lumped-equivalent film conductance (G = 1/R_sink spread by contact area).
Optional linearised-iteration surface radiation. SI units internally; geometry in mm.
"""
import numpy as np
import pyamg
import scipy.sparse as sp

SIGMA = 5.670e-8
LX, LY = 60.0, 45.0
K_CU, K_RO4003C, K_RO4450F = 385.0, 0.71, 0.65
# (name, thickness mm, kind, copper fraction)  top -> bottom; sums to 1.600 mm
STACK = [
    ("F.Cu", .035, "cu", .10), ("RO4003C", .203, "ro", 0), ("In1 GND", .018, "cu", .90),
    ("RO4450F", .102, "bp", 0), ("In2 SIG", .018, "cu", .10), ("RO4003C", .305, "ro", 0),
    ("In3 GND", .018, "cu", .90), ("RO4450Fx2", .202, "bp", 0), ("In4 PWR", .018, "cu", .85),
    ("RO4003C", .305, "ro", 0), ("In5 SIG", .018, "cu", .10), ("RO4450F", .102, "bp", 0),
    ("In6 GND", .018, "cu", .90), ("RO4003C", .203, "ro", 0), ("B.Cu", .035, "cu", .05),
]
K_DIEL = {"ro": K_RO4003C, "bp": K_RO4450F}
HOLES = [(3, 3), (57, 3), (3, 42), (57, 42)]
R_HOLE, R_PAD = 1.6, 3.2
HUBS = [(24, 12), (24, 33)]
REGS = [(32, 42), (40, 6)]          # U5, U6 "Buck 5V->1.2V/3.3V" positions from .kicad_pcb
ZONE_INSET = 1.0                    # plane pull-back from board edge (kicad zone polygon)


def layer_k(cu_frac, kind):
    """(in-plane, through-plane) k of one stackup layer."""
    if kind != "cu":
        return K_DIEL[kind], K_DIEL[kind]
    # Parallel mix of copper and resin in the plane and through this very thin sheet.
    k = cu_frac * K_CU + (1 - cu_frac) * K_RO4450F
    return k, k


def homogenised():
    t = np.array([s[1] for s in STACK]) * 1e-3
    k = np.array([layer_k(s[3], s[2])[0] for s in STACK])
    kz = np.array([layer_k(s[3], s[2])[1] for s in STACK])
    return float((k * t).sum() / t.sum()), float(t.sum() / (t / kz).sum()), float(t.sum())


def axis(length, dx):
    n = int(round(length / dx))
    return np.linspace(0, length, n + 1)


def area_fraction(xe, ye, inside, sub=8):
    """Fraction of every (i,j) cell satisfying inside(x,y), by sub x sub point sampling."""
    u = (np.arange(sub) + .5) / sub
    xs = (xe[:-1, None] + np.diff(xe)[:, None] * u).ravel()
    ys = (ye[:-1, None] + np.diff(ye)[:, None] * u).ravel()
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    m = inside(X, Y).astype(float)
    return m.reshape(len(xe) - 1, sub, len(ye) - 1, sub).mean(axis=(1, 3))


def rect(cx, cy, w):
    return lambda X, Y: (np.abs(X - cx) <= w / 2) & (np.abs(Y - cy) <= w / 2)


def contact_mask(bc):
    def holes(X, Y):
        m = np.zeros(X.shape, bool)
        for hx, hy in HOLES:
            r = np.hypot(X - hx, Y - hy)
            m |= (r >= R_HOLE) & (r <= R_PAD)
        return m

    def edge(X, Y):  # 2 mm perimeter card-guide / frame strip, holes excluded
        m = (X < 2) | (X > LX - 2) | (Y < 2) | (Y > LY - 2)
        for hx, hy in HOLES:
            m &= np.hypot(X - hx, Y - hy) >= R_HOLE
        return m

    def back(X, Y):  # whole B face on a cold plate via TIM
        m = np.ones(X.shape, bool)
        for hx, hy in HOLES:
            m &= np.hypot(X - hx, Y - hy) >= R_HOLE
        return m
    return {"holes": holes, "edge": edge, "backside": back}[bc]


class Board:
    def __init__(self, dx=0.5, nz_diel=2, nz_cu=1, via=False, kscale=1.0, via_size=3.0,
                 via_cu_frac=0.06):
        self.xe, self.ye = axis(LX, dx), axis(LY, dx)
        dz, kxy, kz, lay = [], [], [], []
        for li, (_, t, kind, f) in enumerate(STACK):
            n = nz_cu if kind == "cu" else nz_diel
            a, b = layer_k(f, kind)
            dz += [t / n] * n; kxy += [a] * n; kz += [b] * n; lay += [li] * n
        self.dz = np.array(dz)
        nx, ny, nz = len(self.xe) - 1, len(self.ye) - 1, len(dz)
        self.shape = (nx, ny, nz)          # k index 0 = top (F.Cu)
        xc = (self.xe[:-1] + self.xe[1:]) / 2
        yc = (self.ye[:-1] + self.ye[1:]) / 2
        X, Y = np.meshgrid(xc, yc, indexing="ij")
        self.X, self.Y = X, Y
        Kx = np.broadcast_to(np.array(kxy), self.shape).copy()
        Kz = np.broadcast_to(np.array(kz), self.shape).copy()
        rim = (X < ZONE_INSET) | (X > LX - ZONE_INSET) | (Y < ZONE_INSET) | (Y > LY - ZONE_INSET)
        for c, li in enumerate(lay):
            if STACK[li][2] == "cu":
                Kx[:, :, c][rim] = K_RO4450F
                Kz[:, :, c][rim] = K_RO4450F
        if via:  # thermal-via array under each hub, F.Cu..B.Cu, parallel area mix on kz
            for hx, hy in HUBS:
                a = area_fraction(self.xe, self.ye, rect(hx, hy, via_size))
                Kz += a[:, :, None] * via_cu_frac * (K_CU - Kz)
        self.Kx, self.Kz = Kx * kscale, Kz * kscale
        active = np.ones((nx, ny), bool)
        for hx, hy in HOLES:
            active &= np.hypot(X - hx, Y - hy) >= R_HOLE
        self.active = active
        self.area = np.outer(np.diff(self.xe), np.diff(self.ye)) * 1e-6

    def assemble(self, h_bot, h_top=None):
        """h_bot/h_top: (nx,ny) film coefficient W/m2K. Returns matrix on active cells."""
        nx, ny, nz = self.shape
        act = np.broadcast_to(self.active[:, :, None], self.shape)
        idx = -np.ones(self.shape, int)
        idx[act] = np.arange(act.sum())
        d = [np.diff(self.xe) * 1e-3, np.diff(self.ye) * 1e-3, self.dz * 1e-3]
        K = [self.Kx, self.Kx, self.Kz]
        n = int(act.sum())
        rows, cols, vals = [], [], []
        diag = np.zeros(n)
        for ax in range(3):
            s0 = [slice(None)] * 3; s1 = [slice(None)] * 3
            s0[ax] = slice(None, -1); s1[ax] = slice(1, None)
            s0, s1 = tuple(s0), tuple(s1)
            shp = [1, 1, 1]; shp[ax] = -1
            h = np.broadcast_to(d[ax].reshape(shp), self.shape)
            others = [a for a in range(3) if a != ax]
            A = 1.0
            for o in others:
                s = [1, 1, 1]; s[o] = -1
                A = A * d[o].reshape(s)
            A = np.broadcast_to(A, self.shape)
            G = A[s0] / (h[s0] / (2 * K[ax][s0]) + h[s1] / (2 * K[ax][s1]))
            m = (idx[s0] >= 0) & (idx[s1] >= 0)
            i, j, g = idx[s0][m], idx[s1][m], G[m]
            rows += [i, j]; cols += [j, i]; vals += [-g, -g]
            np.add.at(diag, i, g); np.add.at(diag, j, g)
        sink = []
        for k, hf in ((nz - 1, h_bot), (0, h_top)):
            G = np.zeros(n)
            if hf is not None:
                half = self.dz[k] * 1e-3 / (2 * self.Kz[:, :, k])
                with np.errstate(divide="ignore"):
                    g = np.where(hf > 0, self.area / (half + 1 / np.where(hf > 0, hf, 1)), 0)
                m = idx[:, :, k] >= 0
                G[idx[:, :, k][m]] = g[m]
            diag += G
            sink.append(G)
        rows.append(np.arange(n)); cols.append(np.arange(n)); vals.append(diag)
        M = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (n, n))
        return M, idx, sink

    def contact_h(self, bc, R_sink):
        a = area_fraction(self.xe, self.ye, contact_mask(bc)) * self.active
        A = (a * self.area).sum()
        return a / (R_sink * A), float(A)

    def top_source(self, centres, size, P_each):
        """Heat (W) per top cell: P_each uniformly over a size x size footprint per centre."""
        q = np.zeros(self.shape[:2])
        for cx, cy in centres:
            a = area_fraction(self.xe, self.ye, rect(cx, cy, size)) * self.area
            q += P_each * a / a.sum()
        return q


def solve(M, b, tol=1e-10, ml=None, x0=None):
    if ml is None:
        ml = pyamg.ruge_stuben_solver(M)
    res = []
    x = ml.solve(b, tol=tol, accel="cg", maxiter=500, residuals=res, x0=x0)
    rel = np.linalg.norm(b - M @ x) / max(np.linalg.norm(b), 1e-300)
    assert rel < 1e-6, f"linear solve not converged: {rel}"
    return x, ml


def field(board, idx, x):
    T = np.full(board.shape, np.nan)
    T[idx >= 0] = x[idx[idx >= 0]]
    return T


def surface_T(board, T, q):
    """Top-face temperature = top cell centre + half-cell flux correction."""
    half = board.dz[0] * 1e-3 / (2 * board.Kz[:, :, 0])
    return T[:, :, 0] + q / board.area * half


def hub_metrics(board, Ts, size, centre):
    a = area_fraction(board.xe, board.ye, rect(*centre, size))
    m = a > 0.5
    return float(Ts[m].max()), float((np.nan_to_num(Ts) * a).sum() / a.sum())
