#!/usr/bin/env python3
"""Direct openEMS FDTD extraction of coupled microstrip odd/even mode Z and eeff.

Half domain with PEC (odd) or PMC (even) symmetry wall at y=0, PML ends in x.
Forward wave only; Z = sqrt(V dV/dx / (I dI/dx)) as in openEMS MSLPort.
Usage: fdtd_msl.py jobs.json outdir [nproc]
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from si_common import H, T, ER, TAND, MASK_ER, MASK_SUB, MASK_CU, C0

F = np.linspace(0.1e9, 7.5e9, 149)


def edge_lines(e, res, inward):
    """Thirds rule: line res/3 inside the metal edge, 2res/3 outside."""
    return [e + inward * res / 3, e - inward * 2 * res / 3]


def fill(lines, dmax, ratio=1.35):
    """Graded fill between the required lines."""
    from CSXCAD.SmoothMeshLines import SmoothMeshLines
    return np.unique(np.round(SmoothMeshLines(sorted(lines), dmax, ratio), 6))


def run(job):
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.ports import UI_data

    t0 = time.time()
    w, gap, mode, res, mask = job["w"], job["gap"], job["mode"], job["res"], job.get("mask", False)
    sim = os.path.abspath(os.path.join(job["outdir"], job["id"]))
    y0, y1 = (0.0, w / 2) if mode == "single" else (gap / 2, gap / 2 + w)
    L, dx = 8.0, 0.1
    ymax, zmax = y1 + 2.0, H + 2.0

    fd = openEMS(EndCriteria=1e-5)
    fd.SetGaussExcite(3.8e9, 3.7e9)
    fd.SetBoundaryCond(["PML_8", "PML_8", "PEC" if mode == "odd" else "PMC", "MUR", "PEC", "MUR"])
    csx = ContinuousStructure()
    fd.SetCSX(csx)
    g = csx.GetGrid()
    g.SetDeltaUnit(1e-3)

    x = np.round(np.arange(0, L + dx / 2, dx), 6)
    ylo = [0.0] + (edge_lines(y0, res, +1) if y0 > 0 else []) + edge_lines(y1, res, -1)
    ylo = [v for v in ylo if v >= 0]
    near = y1 + 0.15
    y = fill(ylo + [near], res)
    y = np.unique(np.round(np.r_[y, fill([near, ymax], 0.15)], 6))
    zreq = [0.0, H, H + T / 2, H + T]
    if mask:
        zreq += [H + T + MASK_CU]
    z = fill(zreq, max(res * 1.25, T / 2))
    zt = z[-1]
    z = np.unique(np.round(np.r_[z, fill([zt, zt + 0.1], res * 1.6), fill([zt + 0.1, zmax], 0.15)], 6))
    g.AddLine("x", x)
    g.AddLine("y", y)
    g.AddLine("z", z)

    kappa = 2 * np.pi * 2.5e9 * 8.854e-12 * ER * TAND
    sub = csx.AddMaterial("ro4003c", epsilon=ER, kappa=kappa)
    sub.AddBox([0, 0, 0], [L, ymax, H], priority=1)
    if mask:
        sm = csx.AddMaterial("mask", epsilon=MASK_ER)
        sm.AddBox([0, 0, H], [L, ymax, H + MASK_SUB], priority=2)
        sm.AddBox([0, max(y0 - MASK_CU, 0), H], [L, y1 + MASK_CU, H + T + MASK_CU], priority=3)
    met = csx.AddMetal("cu")
    met.AddBox([0, y0, H], [L, y1, H + T], priority=10)

    exc = csx.AddExcitation("exc", exc_type=0, exc_val=[0, 0, -1])
    exc.AddBox([1.2, y0, 0], [1.2, y1, H], priority=20)

    ym = y[1] if mode == "single" else y[np.argmin(np.abs(y - (y0 + y1) / 2))]  # openEMS reads 0 on the PMC wall itself
    xp = [4.4, 4.5, 4.6]
    for n, xx in enumerate(xp):
        csx.AddProbe(f"u{n}", p_type=0).AddBox([xx, ym, 0], [xx, ym, H])

    def dual(lines, v, side):
        """Dual (mid-cell) coordinate one full free cell outside a conductor face."""
        if side > 0:
            free = lines[lines > v + 1e-6]
            return (free[0] + free[1]) / 2
        free = lines[lines < v - 1e-6]
        return (free[-1] + free[-2]) / 2 if len(free) > 1 else (free[-1] + v) / 2

    iy0 = 0.0 if mode == "single" else dual(y, y0, -1)
    iy1, iz0, iz1 = dual(y, y1, +1), dual(z, H, -1), dual(z, H + T, +1)
    for n, xx in enumerate([4.45, 4.55]):
        csx.AddProbe(f"i{n}", p_type=1, norm_dir=0).AddBox([xx, iy0, iz0], [xx, iy1, iz1])

    fd.Run(sim, verbose=1, numThreads=job.get("threads", 1), cleanup=True)

    u = UI_data([f"u{n}" for n in range(3)], sim, F, "pulse").ui_f_val
    i = UI_data([f"i{n}" for n in range(2)], sim, F, "pulse").ui_f_val
    V, dV = u[1], (u[2] - u[0]) / 0.2e-3
    I, dI = (i[0] + i[1]) / 2, (i[1] - i[0]) / 0.1e-3
    Z = np.sqrt(V * dV / (I * dI))
    Z = np.where(Z.real < 0, -Z, Z)
    beta = np.sqrt(-dV * dI / (I * V))
    beta = np.where(beta.real < 0, -beta, beta)
    scale = 0.5 if mode == "single" else 1.0  # half strip carries half current
    Z *= scale
    eeff = (beta.real * C0 / (2 * np.pi * F)) ** 2
    at = lambda a, f: float(np.interp(f, F, a))
    out = dict(job)
    out.update(
        cells=int((len(x) - 1) * (len(y) - 1) * (len(z) - 1)),
        ny=len(y), nz=len(z), wall_s=time.time() - t0,
        Z_1G=at(Z.real, 1e9), Z_2p5G=at(Z.real, 2.5e9), Z_5G=at(Z.real, 5e9), Z_7p5G=at(Z.real, 7.5e9),
        Zim_2p5G=at(Z.imag, 2.5e9), eeff_2p5G=at(eeff, 2.5e9), eeff_5G=at(eeff, 5e9),
        delay_ps_per_mm=float(np.sqrt(at(eeff, 2.5e9)) / C0 * 1e9),
        freq_Hz=F.tolist(), Z_re=np.round(Z.real, 4).tolist(), Z_im=np.round(Z.imag, 4).tolist(),
        eeff=np.round(eeff, 5).tolist())
    json.dump(out, open(os.path.join(job["outdir"], job["id"] + ".json"), "w"))
    return out


def run_logged(job):
    """Fresh process per job; C++ solver output goes to <id>.log."""
    path = os.path.join(job["outdir"], job["id"] + ".log")
    with open(path, "w") as lf:
        os.dup2(lf.fileno(), 1)
        os.dup2(lf.fileno(), 2)
        return run(job)


if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1]))
    outdir = os.path.abspath(sys.argv[2])
    os.makedirs(outdir, exist_ok=True)
    jobs = [dict(j, outdir=outdir) for j in jobs if not os.path.exists(os.path.join(outdir, j["id"] + ".json"))]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    with Pool(n, maxtasksperchild=1) as p:
        for r in p.imap_unordered(run_logged, jobs, chunksize=1):
            sys.__stdout__.write(f"{r['id']} Z2.5={r['Z_2p5G']:.3f} Z5={r['Z_5G']:.3f} "
                                 f"eeff={r['eeff_2p5G']:.3f} cells={r['cells']} {r['wall_s']:.0f}s\n")
            sys.__stdout__.flush()
