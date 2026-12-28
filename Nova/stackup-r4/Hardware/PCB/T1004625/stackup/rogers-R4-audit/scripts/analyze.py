#!/usr/bin/env python3
"""Audit lane: own geometry census of one extracted board (extract.py JSON). numpy + shapely only.
usage: analyze.py board.json out.json
Per 0.05 mm sample of every pair-net track: partner edge gap, nearest foreign copper (track / pad / via) edge distance,
nearest same-layer zone fill edge distance. Then aggregates."""
import sys, json, math, re, collections
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
d = json.load(open(sys.argv[1]))
STEP = 0.05
nc = d['netclass']
import os
_p = json.load(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'ncpat.json')))
nc = {n: 'Default' for n in nc}
for e in _p:
    for n in list(nc):
        if re.fullmatch(e['pattern'], n): nc[n] = e['netclass']
PAIRCLS = ('USB3_SS_90R', 'USB2_HS_90R')
pairnets = sorted(n for n, c in nc.items() if c in PAIRCLS)


def partner(n):
    for a, b in (('_P_M', '_N_M'), ('_N_M', '_P_M')):
        if n.endswith(a): return n[:-len(a)] + b
    for a, b in (('_P', '_N'), ('_N', '_P'), ('_DP', '_DM'), ('_DM', '_DP')):
        if n.endswith(a): return n[:-len(a)] + b
    return None


def pairname(n):
    p = partner(n)
    return '|'.join(sorted([n, p])) if p else n


missing = [n for n in pairnets if partner(n) not in nc]
layers = sorted(set(t[1] for t in d['tracks']))
res = dict(sha256=d['sha256'], pairnets=len(pairnets), partner_missing=missing)
# ---- geometry per layer
G = {}
for L in layers:
    geoms, meta = [], []
    for i, t in enumerate(d['tracks']):
        if t[1] != L: continue
        ls = LineString([(t[2], t[3]), (t[4], t[5])])
        geoms.append(ls.buffer(t[6] / 2, quad_segs=8) if ls.length > 0 else Point(t[2], t[3]).buffer(t[6] / 2)); meta.append(('track', t[0], i))
    for i, v in enumerate(d['vias']):
        geoms.append(Point(v[1], v[2]).buffer(v[4] / 2, quad_segs=8)); meta.append(('via', v[0], i))
    for i, p in enumerate(d['pads']):
        if (L in p[5]) and len(p[7]) >= 3:
            geoms.append(Polygon(p[7])); meta.append(('pad', p[2], i))
    G[L] = (np.array(geoms, dtype=object), meta, STRtree(geoms))
FILL = {}
for L, polys in d['fills'].items():
    gs = []
    for net, o, holes in polys:
        try:
            pg = Polygon(o, holes)
            if not pg.is_valid: pg = pg.buffer(0)
            gs.append((net, pg))
        except Exception as ex:
            pass
    FILL[L] = gs
# ---- samples
S = []  # per sample: track idx, x, y
for i, t in enumerate(d['tracks']):
    if nc.get(t[0]) not in PAIRCLS: continue
    L = math.hypot(t[4] - t[2], t[5] - t[3])
    n = max(1, int(round(L / STEP)))
    for k in range(n):
        f = (k + 0.5) / n
        S.append((i, t[2] + f * (t[4] - t[2]), t[3] + f * (t[5] - t[3]), L / n))
S = np.array(S)
ti = S[:, 0].astype(int); dl = S[:, 3]
tr = d['tracks']
s_net = np.array([tr[i][0] for i in ti]); s_lay = np.array([tr[i][1] for i in ti]); s_w = np.array([tr[i][6] for i in ti])
N = len(S)
pw = np.zeros(N); gap = np.full(N, np.inf); fdist = np.full(N, np.inf); fnet = np.array([''] * N, dtype=object); fkind = np.array([''] * N, dtype=object)
ppdist = np.full(N, np.inf); ppnet = np.array([''] * N, dtype=object)   # nearest OTHER-pair track
zdist = np.full(N, np.inf); znet = np.array([''] * N, dtype=object)
R = 1.6
for L in layers:
    idx = np.where(s_lay == L)[0]
    if not len(idx): continue
    pts = shapely.points(S[idx, 1], S[idx, 2])
    geoms, meta, tree = G[L]
    a, b = tree.query(pts, predicate='dwithin', distance=R)
    dist = shapely.distance(pts[a], geoms[b])
    for q, g, dd in zip(a, b, dist):
        j = idx[q]; kind, net, _ = meta[g]
        e = dd - s_w[j] / 2
        me = s_net[j]
        if net == me: continue
        if net == partner(me):
            if kind == 'track' and e < gap[j]: gap[j] = e; pw[j] = tr[_][6]
            continue
        if e < fdist[j]: fdist[j] = e; fnet[j] = net; fkind[j] = kind
        if kind == 'track' and nc.get(net) in PAIRCLS and e < ppdist[j]: ppdist[j] = e; ppnet[j] = net
    for net, pg in FILL.get(L, []):
        dd = shapely.distance(pts, pg) - s_w[idx] / 2
        m = dd < zdist[idx]
        zdist[idx[m]] = dd[m]; znet[idx[m]] = net
gap = np.round(gap, 4)
# ---- census: classes
cls = collections.defaultdict(float)
for j in range(N):
    g = gap[j]
    key = (s_lay[j], round(s_w[j], 3), round(round(g / 0.005) * 0.005, 3) if g <= 0.30 else 'uncoupled')
    cls[key] += dl[j]
res['classes'] = sorted([[k[0], k[1], k[2], round(v, 2)] for k, v in cls.items()], key=lambda r: -r[3])
res['pair_track_mm_total'] = round(float(dl.sum()), 1)
res['by_layer_mm'] = {L: round(float(dl[s_lay == L].sum()), 1) for L in layers if (s_lay == L).any()}
# ---- per-net lengths, per layer
nl = collections.defaultdict(lambda: collections.defaultdict(float))
for t in tr:
    if nc.get(t[0]) in PAIRCLS: nl[t[0]][t[1]] += math.hypot(t[4] - t[2], t[5] - t[3])
vc = collections.Counter(v[0] for v in d['vias'])
skew = []
for n in pairnets:
    p = partner(n)
    if not p or n > p: continue
    a = sum(nl[n].values()); b = sum(nl[p].values())
    skew.append(dict(pair=pairname(n), cls=nc[n], a=round(a, 3), b=round(b, 3), d=round(abs(a - b), 3), vias=[vc[n], vc[p]],
                     layers_a={k: round(v, 3) for k, v in nl[n].items()}, layers_b={k: round(v, 3) for k, v in nl[p].items()}))
res['skew_by_net_pair'] = sorted(skew, key=lambda r: -r['d'])
# ---- pair-to-pair proximity
pp = collections.defaultdict(list)
for j in range(N):
    if ppdist[j] < 1.0 and ppnet[j]:
        a = pairname(s_net[j]); b = pairname(ppnet[j])
        if a != b and a.replace('_M', '') != b.replace('_M', ''): pp[(a, b, s_lay[j])].append((ppdist[j], dl[j]))
rows = []
for (a, b, L), v in pp.items():
    v = np.array(v); n_legs = 2
    ln = lambda thr: float(v[v[:, 0] < thr, 1].sum()) / 2   # both legs of the victim sampled: /2 ~ pair length
    srt = v[np.argsort(v[:, 0])]
    cum = np.cumsum(srt[:, 1]); med = float(srt[np.searchsorted(cum, cum[-1] / 2), 0])
    rows.append(dict(victim=a, aggressor=b, layer=L, min=round(float(v[:, 0].min()), 3), median_nearleg=round(med, 3),
                     mm_lt_0p125=round(ln(0.125), 2), mm_lt_0p15=round(ln(0.15), 2), mm_lt_0p2=round(ln(0.2), 2), mm_lt_0p3=round(ln(0.3), 1), mm_lt_0p5=round(ln(0.5), 1), mm_lt_0p7=round(ln(0.7), 1), mm_lt_1p0=round(ln(1.0), 1)))
res['pair_to_pair'] = sorted(rows, key=lambda r: (-r['mm_lt_0p7'], r['min']))
# ---- foreign copper near pairs (any net)
fo = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 9.9])
for j in range(N):
    if fdist[j] < 0.6:
        k = (pairname(s_net[j]), fnet[j], fkind[j], s_lay[j]); r = fo[k]
        r[0] += dl[j]; r[3] = min(r[3], fdist[j])
        if fdist[j] < 0.3: r[1] += dl[j]
        if fdist[j] < 0.15: r[2] += dl[j]
res['foreign_lt_0p6'] = sorted([[k[0], k[1], k[2], k[3], round(v[0], 1), round(v[1], 1), round(v[2], 1), round(v[3], 3)] for k, v in fo.items()], key=lambda r: -r[4])[:150]
res['foreign_summary'] = dict(
    leg_mm_any_copper_lt_0p6=round(float(dl[fdist < 0.6].sum()), 1), leg_mm_any_lt_0p3=round(float(dl[fdist < 0.3].sum()), 1),
    leg_mm_any_lt_0p15=round(float(dl[fdist < 0.15].sum()), 1), min=round(float(fdist.min()), 4),
    by_kind_lt_0p6={k: round(float(dl[(fdist < 0.6) & (fkind == k)].sum()), 1) for k in ('track', 'via', 'pad')},
    track_nonpair_lt_0p6=round(float(sum(dl[j] for j in range(N) if fdist[j] < 0.6 and fkind[j] == 'track' and nc.get(fnet[j]) not in PAIRCLS)), 1),
    otherpair_leg_mm_lt_0p6=round(float(dl[ppdist < 0.6].sum()), 1), otherpair_leg_mm_lt_0p3=round(float(dl[ppdist < 0.3].sum()), 1),
    otherpair_min=round(float(ppdist.min()), 4))
# ---- zone fill distance
zs = {}
for L in layers:
    m = (s_lay == L)
    if not m.any() or L not in FILL: continue
    zz = zdist[m]; ll = dl[m]
    zs[L] = dict(min=round(float(zz.min()), 4), leg_mm_lt_0p6=round(float(ll[zz < 0.5995].sum()), 2), leg_mm_lt_0p3=round(float(ll[zz < 0.3].sum()), 2),
                 leg_mm_lt_0p2=round(float(ll[zz < 0.2].sum()), 2), leg_mm_total=round(float(ll.sum()), 1),
                 nets=dict(collections.Counter(znet[m][zz < 0.5995])))
res['zone_fill_distance'] = zs
# coupled-only view of fill distance
cm = gap <= 0.30
res['zone_fill_distance_coupled_only'] = {L: dict(min=round(float(zdist[(s_lay == L) & cm].min()), 4), leg_mm_lt_0p6=round(float(dl[(s_lay == L) & cm & (zdist < 0.5995)].sum()), 2))
                                          for L in zs if ((s_lay == L) & cm).any()}
# ---- dangling ends / zero-length / duplicate segments on pair nets
ends = collections.defaultdict(list)
zero = 0; dup = collections.Counter()
for i, t in enumerate(tr):
    if nc.get(t[0]) not in PAIRCLS: continue
    if math.hypot(t[4] - t[2], t[5] - t[3]) < 1e-6: zero += 1
    dup[(t[0], t[1]) + tuple(sorted([(round(t[2], 4), round(t[3], 4)), (round(t[4], 4), round(t[5], 4))]))] += 1
dang = []
for i, t in enumerate(tr):
    if nc.get(t[0]) not in PAIRCLS: continue
    geoms, meta, tree = G[t[1]]
    for (x, y) in ((t[2], t[3]), (t[4], t[5])):
        hit = tree.query(Point(x, y), predicate='dwithin', distance=0.002)
        ok = False
        for g in hit:
            kind, net, k = meta[g]
            if net != t[0]: continue
            if kind == 'track' and k == i: continue
            ok = True; break
        if not ok: dang.append([t[0], t[1], round(x, 4), round(y, 4), t[6]])
res['pair_track_checks'] = dict(zero_length=zero, duplicates=sum(1 for v in dup.values() if v > 1), dangling_ends=len(dang), dangling=dang[:40])
# ---- width census on pair nets and min segment length
wc = collections.defaultdict(float)
for t in tr:
    if nc.get(t[0]) in PAIRCLS: wc[(t[1], t[6])] += math.hypot(t[4] - t[2], t[5] - t[3])
res['width_census'] = sorted([[k[0], k[1], round(v, 1)] for k, v in wc.items()], key=lambda r: -r[2])
# ---- contiguous off-target runs: cluster segments by class
TARGET = {'F.Cu': (0.30, 0.17), 'B.Cu': (0.30, 0.17), 'In2.Cu': (0.16, 0.125)}
segcls = {}
bytrack = collections.defaultdict(list)
for j in range(N): bytrack[ti[j]].append(j)
for i, js in bytrack.items():
    t = tr[i]; g = np.median(gap[js]); tw, tg = TARGET.get(t[1], (0, 0))
    if g > 0.30: c = 'uncoupled'
    elif abs(t[6] - tw) < 0.003 and abs(g - tg) < 0.008: c = 'target'
    else: c = 'offtarget(%.3f/%.3f)' % (t[6], round(g / 0.005) * 0.005)
    segcls[i] = c
res['segclass_mm'] = dict(collections.Counter())
sc = collections.defaultdict(float)
for i, c in segcls.items(): sc[(tr[i][1], c)] += math.hypot(tr[i][4] - tr[i][2], tr[i][5] - tr[i][3])
res['segclass_mm'] = sorted([[k[0], k[1], round(v, 1)] for k, v in sc.items()], key=lambda r: -r[2])
# cluster non-target contiguous
par = {i: i for i in segcls}
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
epi = collections.defaultdict(list)
for i in segcls:
    t = tr[i]
    for (x, y) in ((t[2], t[3]), (t[4], t[5])): epi[(t[0], t[1], round(x, 3), round(y, 3))].append(i)
for k, lst in epi.items():
    for a in lst[1:]:
        if (segcls[a] == 'target') == (segcls[lst[0]] == 'target'):
            par[find(a)] = find(lst[0])
cl = collections.defaultdict(float)
for i in segcls:
    if segcls[i] != 'target': cl[find(i)] += math.hypot(tr[i][4] - tr[i][2], tr[i][5] - tr[i][3])
runs = sorted([(round(v, 2), tr[k][0], tr[k][1], segcls[k]) for k, v in cl.items()], reverse=True)
res['offtarget_runs'] = dict(count=len(runs), total_mm=round(sum(r[0] for r in runs), 1), longest=runs[:40],
                             hist={'<1mm': sum(1 for r in runs if r[0] < 1), '1-3': sum(1 for r in runs if 1 <= r[0] < 3), '3-8': sum(1 for r in runs if 3 <= r[0] < 8), '>=8': sum(1 for r in runs if r[0] >= 8)})
# ---- audit groups
TW = {'F.Cu': 0.30, 'B.Cu': 0.30, 'In2.Cu': 0.16}; TG = {'F.Cu': 0.17, 'B.Cu': 0.17, 'In2.Cu': 0.125}
RW = {'F.Cu': (0.14,), 'B.Cu': (0.14,), 'In2.Cu': (0.11,)}
grp = collections.defaultdict(float)
for j in range(N):
    L = s_lay[j]; w = round(s_w[j], 3); g = gap[j]
    if g > 0.30: k = 'uncoupled (gap > 0.30)'
    elif abs(w - TW[L]) < 0.003 and abs(g - TG[L]) <= 0.0075: k = 'target'
    elif abs(w - TW[L]) < 0.003: k = 'target width, gap off by more than 7.5 um'
    elif w in RW[L] and g <= 0.135: k = 'routed width, close gap (neck)'
    elif w in RW[L]: k = 'routed width, gap 0.135..0.30 (loose)'
    elif w <= 0.105: k = '0.10 mm stub width, coupled'
    else: k = 'compact rung'
    grp[(L, k)] += dl[j]
res['groups_leg_mm'] = sorted([[k[0], k[1], round(v, 1)] for k, v in grp.items()], key=lambda r: (r[0], -r[2]))
tot = collections.defaultdict(float)
for (L, k), v in grp.items(): tot[k] += v
res['groups_total_leg_mm'] = {k: round(v, 1) for k, v in sorted(tot.items(), key=lambda kv: -kv[1])}
cm = gap <= 0.30
res['asymmetric_width_leg_mm'] = round(float(dl[cm & (np.abs(pw - s_w) > 0.004)].sum()), 1)
asy = collections.defaultdict(float)
for j in np.where(cm & (np.abs(pw - s_w) > 0.004))[0]: asy[(s_lay[j], round(s_w[j], 3), round(pw[j], 3))] += dl[j]
res['asymmetric_classes'] = sorted([[k[0], k[1], k[2], round(v, 1)] for k, v in asy.items()], key=lambda r: -r[3])[:12]
npa = collections.defaultdict(lambda: [0.0, 9.9])
for j in range(N):
    if fkind[j] == 'track' and fdist[j] < 0.3 and nc.get(fnet[j]) not in PAIRCLS:
        r_ = npa[(fnet[j], pairname(s_net[j]), s_lay[j])]; r_[0] += dl[j]; r_[1] = min(r_[1], fdist[j])
res['nonpair_track_lt_0p3'] = sorted([[k[0], k[1], k[2], round(v[0], 1), round(v[1], 3)] for k, v in npa.items()], key=lambda r: -r[3])[:40]
np.savez(sys.argv[2].replace('.json', '.npz'), ti=ti, x=S[:, 1], y=S[:, 2], dl=dl, gap=gap, fdist=fdist, ppdist=ppdist, zdist=zdist, w=s_w, pw=pw, net=s_net.astype(str), lay=s_lay.astype(str), ppnet=ppnet.astype(str), fnet=fnet.astype(str), fkind=fkind.astype(str))
json.dump(res, open(sys.argv[2], 'w'), indent=1)
print('groups', json.dumps(res['groups_total_leg_mm'])); print('asym', res['asymmetric_width_leg_mm'], res['asymmetric_classes'][:6])
print('samples', N, 'pair track mm', res['pair_track_mm_total'], res['by_layer_mm'])
print('checks', {k: v for k, v in res['pair_track_checks'].items() if k != 'dangling'})
print('zone', json.dumps(res['zone_fill_distance'])); print('zone coupled', json.dumps(res['zone_fill_distance_coupled_only']))
print('foreign', json.dumps(res['foreign_summary']))
