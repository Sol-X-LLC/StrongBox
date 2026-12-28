#!/usr/bin/env python3
"""Audit lane: contiguous out-of-band pair copper (routed width at any gap, or no partner within 0.30 mm). usage: runs.py board.json an.npz out.json"""
import sys, json, math, collections, numpy as np
d = json.load(open(sys.argv[1])); z = np.load(sys.argv[2]); tr = d['tracks']
ti = z['ti']; gap = z['gap']; 
by = collections.defaultdict(list)
for j, i in enumerate(ti): by[int(i)].append(j)
TW = {'F.Cu': 0.30, 'B.Cu': 0.30, 'In2.Cu': 0.16}; INBAND = {'F.Cu': {(0.3, 0.17), (0.21, 0.11), (0.15, 0.1), (0.145, 0.1)}, 'In2.Cu': {(0.16, 0.125), (0.14, 0.1), (0.125, 0.1)}}
INBAND['B.Cu'] = INBAND['F.Cu']
cls = {}
for i, js in by.items():
    t = tr[i]; g = float(np.median(gap[js])); w = round(t[6], 3)
    ok = any(abs(w - a) < 0.003 and abs(g - b) <= 0.0125 for a, b in INBAND[t[1]])
    cls[i] = 'in' if ok else ('uncoupled' if g > 0.30 else 'coupled-out')
L = lambda i: math.hypot(tr[i][4] - tr[i][2], tr[i][5] - tr[i][3])
par = {i: i for i in cls}
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
ep = collections.defaultdict(list)
for i in cls:
    t = tr[i]
    for x, y in ((t[2], t[3]), (t[4], t[5])): ep[(t[0], t[1], round(x, 3), round(y, 3))].append(i)
for lst in ep.values():
    o = [i for i in lst if cls[i] != 'in']
    for a in o[1:]: par[find(a)] = find(o[0])
cl = collections.defaultdict(lambda: [0.0, collections.Counter()])
for i in cls:
    if cls[i] != 'in': r = cl[find(i)]; r[0] += L(i); r[1][cls[i]] += L(i)
runs = sorted([(round(v[0], 2), tr[k][0], tr[k][1], {a: round(b, 1) for a, b in v[1].items()}) for k, v in cl.items()], key=lambda r: -r[0])
tot = collections.Counter()
for i in cls: tot[cls[i]] += L(i)
out = dict(sha256=d['sha256'], leg_mm={k: round(v, 1) for k, v in tot.items()}, runs=len(runs), total_mm=round(sum(r[0] for r in runs), 1),
           hist={'under 1 mm': sum(r[0] < 1 for r in runs), '1 to 3 mm': sum(1 <= r[0] < 3 for r in runs), '3 to 7.5 mm': sum(3 <= r[0] < 7.5 for r in runs), '7.5 mm or more': sum(r[0] >= 7.5 for r in runs)},
           mm_in_runs_7p5_or_more=round(sum(r[0] for r in runs if r[0] >= 7.5), 1), longest=runs[:25])
json.dump(out, open(sys.argv[3], 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'longest'}); [print('  ', r) for r in runs[:16]]
