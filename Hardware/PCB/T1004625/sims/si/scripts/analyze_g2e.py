#!/usr/bin/env python3
"""Summarise gerber2ems/openEMS differential S-parameters (data_sdd.s2p, ref 100 ohm).

Usage: python3 -I analyze_g2e.py <raw_root> <out_csv>
Zdiff(f) = R*(1+S11)/(1-S11), R=100 ohm (from the touchstone header).
Delay from phase slope of Sdd21 over 1.5-3.5 GHz, divided by the coupon length (10 mm, make_coupon.py default).
"""
import csv
import glob
import math
import os
import sys

root, out_csv = sys.argv[1], sys.argv[2]
C0 = 299792458.0
L_MM = 10.0
rows = []
for path in sorted(glob.glob(os.path.join(root, "*", "slices", "SS_Diff", "ems", "results", "data_sdd.s2p"))):
    case = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(path))))))
    data = []
    for line in open(path):
        if line.startswith(("!", "#")) or not line.strip():
            continue
        v = [float(x) for x in line.split()]
        data.append(v)
    def z_at(fhz):
        best = min(data, key=lambda r: abs(r[0] - fhz))
        s11 = complex(best[1], best[2])
        return best[0], 100 * (1 + s11) / (1 - s11), complex(best[3], best[4])
    def z_stats(fhz):
        f, z, s21 = z_at(fhz)
        return f, z, s21
    # group phase slope for delay
    sel = [r for r in data if 1.5e9 <= r[0] <= 3.5e9]
    ph = [math.atan2(r[4], r[3]) for r in sel]
    uph = [ph[0]]
    for p in ph[1:]:
        d = p - uph[-1]
        while d > math.pi:
            d -= 2 * math.pi
        while d < -math.pi:
            d += 2 * math.pi
        uph.append(uph[-1] + d)
    fs = [r[0] for r in sel]
    n = len(fs)
    mf, mp = sum(fs) / n, sum(uph) / n
    slope = sum((f - mf) * (p - mp) for f, p in zip(fs, uph)) / sum((f - mf) ** 2 for f in fs)
    tau_ps_per_mm = -slope / (2 * math.pi) * 1e12 / L_MM
    eeff = (tau_ps_per_mm * 1e-12 * 1e3 * C0) ** 2
    rec = {"case": case}
    for fg in (1.0, 2.5, 5.0, 7.5):
        f, z, s21 = z_stats(fg * 1e9)
        rec[f"Zdiff_{fg}G_re"] = round(z.real, 2)
        rec[f"Zdiff_{fg}G_im"] = round(z.imag, 2)
        rec[f"S21dB_{fg}G"] = round(20 * math.log10(abs(s21)), 3)
    rec["eeff_1.5-3.5G"] = round(eeff, 4)
    rec["delay_ps_per_mm"] = round(tau_ps_per_mm, 3)
    rows.append(rec)
keys = sorted({k for r in rows for k in r}, key=lambda k: (k != "case", k))
with open(out_csv, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys)
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
