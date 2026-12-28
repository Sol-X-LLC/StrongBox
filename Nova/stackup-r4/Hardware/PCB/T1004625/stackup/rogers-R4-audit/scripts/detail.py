#!/usr/bin/env python3
"""Audit lane: near-leg proximity profiles from analyze.py samples. usage: detail.py an-X.npz out.json"""
import sys, json, collections, numpy as np
z = np.load(sys.argv[1]); net = z['net']; lay = z['lay']; dl = z['dl']; pp = z['ppdist']; ppn = z['ppnet']; fd = z['fdist']; fn = z['fnet']; fk = z['fkind']; w = z['w']; gap = z['gap']
def base(n):
    for s in ('_P_M', '_N_M'):
        if n.endswith(s): return n[:-4] + '_M'
    for s in ('_P', '_N'):
        if n.endswith(s): return n[:-2]
    for s in ('_DP', '_DM'):
        if n.endswith(s): return n[:-3]
    return n
B = np.array([base(n) for n in net]); PB = np.array([base(n) if n else '' for n in ppn])
edges = [0, 0.125, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7, 1.0]
out = dict(p2p=[], power=[])
keys = collections.defaultdict(list)
for j in np.where((pp < 1.0) & (PB != '') & (PB != B))[0]:
    if B[j].replace('_M', '') == PB[j].replace('_M', ''): continue
    keys[(B[j], PB[j], lay[j], net[j])].append(j)
best = {}
for (a, b, L, leg), js in keys.items():
    js = np.array(js); h = np.histogram(pp[js], bins=edges, weights=dl[js])[0]
    tot07 = float(dl[js][pp[js] < 0.7].sum())
    k = (tuple(sorted([a, b])), L)
    if k not in best or tot07 > best[k]['near_leg_mm_lt_0p7']:
        srt = js[np.argsort(pp[js])]; m = pp[srt] < 0.7
        cum = np.cumsum(dl[srt][m]); med = float(pp[srt][m][np.searchsorted(cum, cum[-1] / 2)]) if m.any() else None
        best[k] = dict(a=a, b=b, layer=L, near_leg=leg, min=round(float(pp[js].min()), 3), near_leg_mm_lt_0p7=round(tot07, 1), median_lt_0p7=med and round(med, 3),
                       hist_mm={'%.3f-%.3f' % (edges[i], edges[i + 1]): round(float(h[i]), 2) for i in range(len(h)) if h[i] > 0.005},
                       victim_w=sorted(set(np.round(w[js][pp[js] < 0.7], 3).tolist())))
out['p2p'] = sorted(best.values(), key=lambda r: -r['near_leg_mm_lt_0p7'])
kk = collections.defaultdict(list)
for j in np.where((fd < 0.6) & (fk == 'track'))[0]:
    if fn[j].endswith(('_P', '_N', '_DP', '_DM', '_P_M', '_N_M')): continue
    kk[(fn[j], net[j], lay[j])].append(j)
rows = []
for (f, leg, L), js in kk.items():
    js = np.array(js); h = np.histogram(fd[js], bins=edges[:10], weights=dl[js])[0]
    rows.append(dict(foreign=f, leg=leg, layer=L, min=round(float(fd[js].min()), 3), mm_lt_0p17=round(float(dl[js][fd[js] < 0.17].sum()), 1), mm_lt_0p3=round(float(dl[js][fd[js] < 0.3].sum()), 1), mm_lt_0p6=round(float(dl[js].sum()), 1),
                     leg_w=sorted(set(np.round(w[js], 3).tolist())), leg_gap_to_partner=sorted(set(np.round(gap[js][fd[js] < 0.3], 2).tolist()))[:6]))
out['power'] = sorted(rows, key=lambda r: -r['mm_lt_0p3'])[:40]
out['tot'] = dict(nonpair_track_leg_mm_lt_0p17=round(sum(r['mm_lt_0p17'] for r in rows), 1), lt_0p3=round(sum(r['mm_lt_0p3'] for r in rows), 1), lt_0p6=round(sum(r['mm_lt_0p6'] for r in rows), 1))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(sys.argv[1], 'non-pair track totals', out['tot'])
for r in out['p2p'][:12]: print(' p2p', r)
for r in out['power'][:14]: print(' np ', r)
