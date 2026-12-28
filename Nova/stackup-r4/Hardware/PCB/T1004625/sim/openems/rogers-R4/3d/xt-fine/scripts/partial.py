#!/usr/bin/env python3
"""GPU vs CPU on the same case over the time the CPU run reached: port-voltage and current probes, max difference as a
fraction of that probe family's excited-port peak. NOT an S-parameter check. usage: partial.py gpu_case cpu_case exc"""
import sys, json
import numpy as np
g, c, exc = sys.argv[1], sys.argv[2], int(sys.argv[3]); out = {}
def probe(p):
    rows = [l.split() for l in open(p) if not l.startswith('%')]
    return np.array([[float(r[0]), float(r[1])] for r in rows if len(r) == 2])
for kind in ('ut', 'it'):
    ref = np.abs(probe(f'{g}/port_{kind}_{exc}')[:, 1]).max(); worst = 0.0; tmax = 1e9
    for n in range(1, 9):
        a, b = probe(f'{g}/port_{kind}_{n}'), probe(f'{c}/port_{kind}_{n}')
        t1 = min(a[-1, 0], b[-1, 0]); b = b[b[:, 0] <= t1]
        worst = max(worst, float(np.abs(np.interp(b[:, 0], a[:, 0], a[:, 1]) - b[:, 1]).max() / ref)); tmax = min(tmax, t1)
    out[kind] = dict(max_diff_over_excited_peak=worst, common_time_ns=tmax * 1e9)
print(json.dumps(out))
