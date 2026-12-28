#!/usr/bin/env python3
"""Mixed-mode post-processing for gerber2ems results (fills the gaps named in DECOMPILE.md section 7).

gerber2ems writes a single-ended 4-port (ems/results/data_se.s4p, port order start_p, start_n, stop_p, stop_n)
and SDD only.  This tool adds, from that file:
  * full mixed-mode set SDD / SCC / SCD / SDC, renormalised to any differential reference (default 90 ohm)
  * line impedance of the pair from the 2-port (uniform-line extraction), not the port-referenced "Z_diff" plot
  * loss per cm and effective permittivity from TWO lengths of the same line (eigenvalues of T2*inv(T1)),
    which removes the port/launch discontinuity exactly when both launches are identical
usage:
  mixed_mode.py one  <case dir> [--zref 90] [--freqs 2.5e9 5e9]
  mixed_mode.py pair <short case dir> <long case dir> --dl-mm 10 [--zref 90] [--freqs 2.5e9 5e9] [--csv out.csv] [--tag x]
Needs numpy + scikit-rf (both are in the openEMS venv).  Evidence class: SIMULATED."""
import argparse, csv, json, os, re
import numpy as np
import skrf


def load_se(case_dir):
    return skrf.Network(os.path.join(case_dir, "ems", "results", "data_se.s4p"))


def mixed(nw, zref_diff):
    """4-port SE (p1,n1,p2,n2) -> dict of 2x2 mixed-mode blocks referenced to zref_diff (diff) / zref_diff/4 (comm)."""
    z0 = float(np.real(nw.z0[0, 0]))
    s = nw.s
    m = np.array([[1, -1, 0, 0], [0, 0, 1, -1], [1, 1, 0, 0], [0, 0, 1, 1]]) / np.sqrt(2)
    smm = m @ s @ m.T                      # order d1, d2, c1, c2 ; refs 2*z0 (d), z0/2 (c)
    out = {}
    for name, (r, c) in {"dd": (0, 0), "dc": (0, 2), "cd": (2, 0), "cc": (2, 2)}.items():
        out[name] = smm[:, r:r + 2, c:c + 2]
    dd = skrf.Network(frequency=nw.frequency, s=out["dd"], z0=2 * z0)
    cc = skrf.Network(frequency=nw.frequency, s=out["cc"], z0=z0 / 2)
    if abs(2 * z0 - zref_diff) > 1e-9:
        dd.renormalize(zref_diff)
    return dd, cc, out


def line_z(two_port):
    """Characteristic impedance of a uniform line from its 2-port S (reference two_port.z0)."""
    s11, s21 = two_port.s[:, 0, 0], two_port.s[:, 1, 0]
    zr = np.real(two_port.z0[:, 0])
    z = zr * np.sqrt(((1 + s11) ** 2 - s21 ** 2) / ((1 - s11) ** 2 - s21 ** 2))
    return np.where(np.real(z) < 0, -z, z)


def s2t(s):
    """2-port S -> wave-cascade T (T_total = T_a @ T_b). scikit-rf 2.1.0 has no s2t."""
    s11, s12, s21, s22 = s[:, 0, 0], s[:, 0, 1], s[:, 1, 0], s[:, 1, 1]
    t = np.empty_like(s)
    t[:, 0, 0] = -(s11 * s22 - s12 * s21) / s21
    t[:, 0, 1] = s11 / s21
    t[:, 1, 0] = -s22 / s21
    t[:, 1, 1] = 1 / s21
    return t


def at(f, arr, f0):
    return arr[int(np.argmin(np.abs(f - f0)))]


def energy_decay(case_dir):
    """Last 'Energy: ... (-xx.xdB)' value per excitation from run.log, and timesteps reached."""
    p = os.path.join(case_dir, "run.log")
    if not os.path.exists(p):
        return None
    txt = open(p, errors="ignore").read()
    e = re.findall(r"Timestep:\s*(\d+).*?Energy:\s*~?\s*([0-9.eE+-]+)\s*\(-\s*([0-9.]+)dB\)", txt)
    cells = re.findall(r"FDTD simulation size: (\S+) --> ([0-9.]+) FDTD cells", txt)
    return {"last_timestep": int(e[-1][0]) if e else None, "final_energy_dB": -float(e[-1][2]) if e else None,
            "min_energy_dB": -max(float(x[2]) for x in e) if e else None,
            "grid": cells[-1][0] if cells else None, "cells": float(cells[-1][1]) if cells else None}


def cmd_one(a):
    nw = load_se(a.case)
    dd, cc, _ = mixed(nw, a.zref)
    f = nw.f
    zl = line_z(dd)
    rows = []
    for f0 in a.freqs:
        rows.append({"case": os.path.basename(os.path.normpath(a.case)), "f_GHz": f0 / 1e9, "zref_ohm": a.zref,
                     "SDD11_dB": 20 * np.log10(abs(at(f, dd.s[:, 0, 0], f0))),
                     "SDD21_dB": 20 * np.log10(abs(at(f, dd.s[:, 1, 0], f0))),
                     "SCC21_dB": 20 * np.log10(abs(at(f, cc.s[:, 1, 0], f0))),
                     "Zdiff_line_ohm": float(np.real(at(f, zl, f0)))})
    print(json.dumps({"rows": rows, "convergence": energy_decay(a.case)}, indent=1))
    return rows


def cmd_pair(a):
    n1, n2 = load_se(a.short), load_se(a.long)
    d1, _, _ = mixed(n1, a.zref)
    d2, _, _ = mixed(n2, a.zref)
    f = n1.f
    t1, t2 = s2t(d1.s), s2t(d2.s)
    dl = a.dl_mm * 1e-3
    alpha = np.zeros(len(f)); beta = np.zeros(len(f))
    # eigenvalues of T2*inv(T1) are exp(-gamma dl) (forward) and exp(+gamma dl).  Start at the lowest frequency
    # with the one that has phase lag, then follow it by phase continuity (works for a lossless line too).
    prev = None; step = 1.0
    for i in range(len(f)):
        lam = np.linalg.eigvals(t2[i] @ np.linalg.inv(t1[i]))
        if prev is None:
            pick = lam[np.argmin(np.angle(lam))]
        else:
            pick = lam[np.argmin(np.abs(lam - prev * step))]
            step = pick / prev
        prev = pick
        alpha[i] = -np.log(abs(pick)) / dl
        beta[i] = -np.angle(pick)
    beta = np.unwrap(beta) / dl
    c0 = 299792458.0
    eeff = (beta * c0 / (2 * np.pi * f)) ** 2
    z1, z2 = line_z(d1), line_z(d2)
    rows = []
    for f0 in a.freqs:
        rows.append({"tag": a.tag, "short": os.path.basename(os.path.normpath(a.short)),
                     "long": os.path.basename(os.path.normpath(a.long)), "f_GHz": f0 / 1e9, "zref_ohm": a.zref,
                     "loss_dB_per_cm": round(8.685889638 * at(f, alpha, f0) / 100, 5),
                     "eeff": round(float(at(f, eeff, f0)), 4),
                     "Zdiff_line_short_ohm": round(float(np.real(at(f, z1, f0))), 3),
                     "Zdiff_line_long_ohm": round(float(np.real(at(f, z2, f0))), 3),
                     "SDD11_short_dB": round(20 * np.log10(abs(at(f, d1.s[:, 0, 0], f0))), 3),
                     "SDD21_short_dB": round(20 * np.log10(abs(at(f, d1.s[:, 1, 0], f0))), 4),
                     "SDD21_long_dB": round(20 * np.log10(abs(at(f, d2.s[:, 1, 0], f0))), 4)})
    conv = {"short": energy_decay(a.short), "long": energy_decay(a.long)}
    print(json.dumps({"rows": rows, "convergence": conv}, indent=1))
    if a.csv:
        new = not os.path.exists(a.csv)
        with open(a.csv, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) + ["cells_long", "final_energy_dB_long"])
            if new:
                w.writeheader()
            for r in rows:
                r = dict(r, cells_long=(conv["long"] or {}).get("cells"), final_energy_dB_long=(conv["long"] or {}).get("final_energy_dB"))
                w.writerow(r)
    if a.npz:
        np.savez(a.npz, f=f, alpha_dB_per_cm=8.685889638 * alpha / 100, eeff=eeff, z_short=z1, z_long=z2,
                 sdd21_short=d1.s[:, 1, 0], sdd21_long=d2.s[:, 1, 0], sdd11_short=d1.s[:, 0, 0], sdd11_long=d2.s[:, 0, 0])
    return rows


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
o = sub.add_parser("one"); o.add_argument("case")
p = sub.add_parser("pair"); p.add_argument("short"); p.add_argument("long"); p.add_argument("--dl-mm", type=float, required=True)
p.add_argument("--csv"); p.add_argument("--npz"); p.add_argument("--tag", default="")
for x in (o, p):
    x.add_argument("--zref", type=float, default=90.0); x.add_argument("--freqs", type=float, nargs="+", default=[2.5e9, 5e9])
a = ap.parse_args()
(cmd_one if a.cmd == "one" else cmd_pair)(a)
