#!/usr/bin/env python3
"""Independent quasi-static 2D finite-volume cross-section solver (not openEMS).

Half domain y>=0, ground at z=0, grounded far box. modes: odd (V=0 at y=0),
even (Neumann at y=0), single (even, strip centred on y=0, width w/2 modelled).
Z = 1/(c*sqrt(C*C_air)), eeff = C/C_air. Run: python3 xsec2d.py -> xsec2d.json
"""
import json
from multiprocessing import Pool

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

from si_common import CASES, SWEEP_G, SWEEP_W, H, T, ER, MASK_ER, MASK_SUB, MASK_CU, C0

EPS0 = 8.8541878128e-12


def graded(breaks, d, fine_to, end, ratio=1.12):
    """Uniform ~d through all breakpoints up to fine_to, then geometric to end."""
    pts = sorted(set([0.0] + [b for b in breaks if 0 <= b <= fine_to] + [fine_to]))
    out = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        if b - a < 1e-9:
            continue
        n = max(1, int(np.ceil((b - a) / d - 1e-9)))
        out += list(np.linspace(a, b, n + 1)[1:])
    step = d
    while out[-1] < end:
        step *= ratio
        out.append(out[-1] + step)
    return np.array(out)


def solve(w, gap, mode, d, mask=False, t=T):
    y0, y1 = (0.0, w / 2) if mode == "single" else (gap / 2, gap / 2 + w)
    yb = [y0, y1, y0 - MASK_CU, y1 + MASK_CU]
    zb = [H, H + t, H + MASK_SUB, H + t + MASK_CU]
    y = graded(yb, d, y1 + 0.3, y1 + 4.0)
    z = graded(zb, d, H + t + 0.25, H + 4.0)
    ny, nz = len(y), len(z)
    yc, zc = (y[1:] + y[:-1]) / 2, (z[1:] + z[:-1]) / 2
    Y, Z = np.meshgrid(yc, zc, indexing="ij")

    def eps_map(air):
        e = np.ones_like(Y)
        if air:
            return e
        e[Z < H] = ER
        if mask:
            e[(Z >= H) & (Z < H + MASK_SUB)] = MASK_ER
            e[(Y > y0 - MASK_CU) & (Y < y1 + MASK_CU) & (Z >= H) & (Z < H + t + MASK_CU)] = MASK_ER
        return e

    idx = np.arange(ny * nz).reshape(ny, nz)
    dy, dz = np.diff(y), np.diff(z)
    out = []
    Yn, Zn = np.meshgrid(y, z, indexing="ij")
    strip = (Yn >= y0 - 1e-9) & (Yn <= y1 + 1e-9) & (Zn >= H - 1e-9) & (Zn <= H + t + 1e-9)
    ground = (Zn <= 1e-12) | (Zn >= z[-1] - 1e-12) | (Yn >= y[-1] - 1e-12)
    if mode == "odd":
        ground |= Yn <= 1e-12
    for air in (False, True):
        e = eps_map(air)
        # edge conductances: y-edges weighted by adjacent cells in z, and vice versa
        gy = np.zeros((ny - 1, nz))
        gy[:, :-1] += e * dz[None, :] / 2
        gy[:, 1:] += e * dz[None, :] / 2
        gy /= dy[:, None]
        gz = np.zeros((ny, nz - 1))
        gz[:-1, :] += e * dy[:, None] / 2
        gz[1:, :] += e * dy[:, None] / 2
        gz /= dz[None, :]
        i = np.concatenate([idx[:-1, :].ravel(), idx[:, :-1].ravel()])
        j = np.concatenate([idx[1:, :].ravel(), idx[:, 1:].ravel()])
        g = np.concatenate([gy.ravel(), gz.ravel()])
        K = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])),
                          shape=(ny * nz, ny * nz)).tocsr()
        V = np.zeros(ny * nz)
        V[strip.ravel()] = 1.0
        free = ~(strip | ground).ravel()
        Kf = K[free]
        V[free] = spsolve(Kf[:, free].tocsc(), -Kf @ V)
        out.append(EPS0 * float(V @ (K @ V)))
    c, ca = out
    z_ = 1 / (C0 * np.sqrt(c * ca))
    if mode == "single":
        z_ /= 2  # half strip carries half the capacitance
    return {"Z": z_, "eeff": c / ca}


def job(a):
    name, w, gap, mask = a
    r = {"name": name, "w": w, "gap": gap, "mask": mask}
    for mode in (["single"] if name.startswith("val") else ["odd", "even"]):
        lv = [solve(w, gap, mode, d, mask) for d in (0.005, 0.0025)]
        r[mode] = {"Z_d5um": lv[0]["Z"], "Z_d2.5um": lv[1]["Z"], "eeff": lv[1]["eeff"],
                   "Z_extrap": 2 * lv[1]["Z"] - lv[0]["Z"]}
    return r


if __name__ == "__main__":
    jobs = [("val_single_w0.44", 0.44, 0.0, False)]
    jobs += [(n, w, g, m) for n, (w, g) in CASES.items() for m in (False, True)]
    jobs += [(f"w{w:.2f}_g{g:.2f}", w, g, m) for w in SWEEP_W for g in SWEEP_G for m in (False, True)]
    with Pool(3) as p:
        res = p.map(job, jobs, chunksize=1)
    json.dump(res, open("xsec2d.json", "w"), indent=1)
    for r in res[:7]:
        print(r)
