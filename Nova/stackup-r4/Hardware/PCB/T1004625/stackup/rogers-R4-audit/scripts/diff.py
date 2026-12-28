#!/usr/bin/env python3
"""Audit lane: copper / part / zone diff between two extracted boards. usage: diff.py A.json B.json ncpat.json"""
import sys, json, re, collections
A, B = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); pat = json.load(open(sys.argv[3]))
def ncl(n):
    for e in pat:
        if re.fullmatch(e['pattern'], n): return e['netclass']
    return 'Default'
PAIR = ('USB3_SS_90R', 'USB2_HS_90R')
r = lambda x: round(x, 4)
def tk(t):
    a, b = (r(t[2]), r(t[3])), (r(t[4]), r(t[5]))
    return (t[0], t[1]) + tuple(sorted([a, b])) + (r(t[6]),)
ta, tb = collections.Counter(map(tk, A['tracks'])), collections.Counter(map(tk, B['tracks']))
rem, add = ta - tb, tb - ta
print('A', A['sha256'][:12], 'B', B['sha256'][:12])
print('tracks', sum(ta.values()), '->', sum(tb.values()), 'removed', sum(rem.values()), 'added', sum(add.values()))
bynet = collections.Counter(); 
for k, v in list(rem.items()) + list(add.items()): bynet[k[0]] += v
nonpair = {n: c for n, c in bynet.items() if ncl(n) not in PAIR}
print('nets with changed tracks', len(bynet), '; non-pair nets:', nonpair)
for n in nonpair:
    print('  non-pair detail', n, 'removed', [k for k in rem if k[0] == n][:6], 'added', [k for k in add if k[0] == n][:6])
vk = lambda v: (v[0], r(v[1]), r(v[2]), r(v[3]), r(v[4]), v[5], v[6])
va, vb = collections.Counter(map(vk, A['vias'])), collections.Counter(map(vk, B['vias']))
vr, vadd = va - vb, vb - va
print('vias', sum(va.values()), '->', sum(vb.values()), 'removed', sum(vr.values()), 'added', sum(vadd.values()))
print('  via removed by net', dict(collections.Counter(k[0] for k in vr.elements())), 'added by net', dict(collections.Counter(k[0] for k in vadd.elements())))
import math
mv = []
for k in vr:
    best = min(((math.hypot(k[1] - j[1], k[2] - j[2]), j) for j in vadd if j[0] == k[0]), default=(None, None))
    mv.append((k[0], k[1], k[2], best[0]))
print('  via moves (net, x, y, distance to nearest added same-net via):', [(m[0], m[1], m[2], round(m[3], 3) if m[3] is not None else None) for m in mv])
pk = lambda p: (p[0], p[1], p[2], r(p[3]), r(p[4]), tuple(p[5]), r(p[6]), tuple(tuple(map(r, q)) for q in p[7]))
pa, pb = set(map(pk, A['pads'])), set(map(pk, B['pads']))
print('pads', len(A['pads']), '->', len(B['pads']), 'differ', len(pa ^ pb))
na = {(p[0], p[1]): p[2] for p in A['pads']}; nb = {(p[0], p[1]): p[2] for p in B['pads']}
print('pad-net map identical:', na == nb, 'pads', len(na), 'nets', len(set(na.values())), '; differing:', [(k, na.get(k), nb.get(k)) for k in set(na) | set(nb) if na.get(k) != nb.get(k)][:10])
fa = {f[0]: f for f in A['fps']}; fb = {f[0]: f for f in B['fps']}
print('footprints', len(fa), '->', len(fb), 'differ', [(k, fa.get(k), fb.get(k)) for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)][:6])
zk = lambda z: json.dumps({k: z[k] for k in z}, sort_keys=True)
za, zb = collections.Counter(map(zk, A['zones'])), collections.Counter(map(zk, B['zones']))
print('zones+rule areas', len(A['zones']), '->', len(B['zones']), 'removed', sum((za - zb).values()), 'added', sum((zb - za).values()))
for z in (zb - za): 
    z = json.loads(z); print('   added', z['net'], z['name'], z['layers'], 'rule_area', z['rule_area'], 'no_tracks', z['no_tracks'], 'no_pour', z['no_pour'], 'no_fp', z['no_fp'])
from shapely.geometry import Polygon
from shapely.ops import unary_union
for L in sorted(set(A['fills']) | set(B['fills'])):
    def area(d):
        byn = collections.defaultdict(float)
        for net, o, h in d['fills'].get(L, []):
            pg = Polygon(o, h); pg = pg if pg.is_valid else pg.buffer(0); byn[net] += pg.area
        return {k: round(v, 2) for k, v in byn.items()}
    aa, bb = area(A), area(B)
    print('  fill', L, 'polys', len(A['fills'].get(L, [])), '->', len(B['fills'].get(L, [])), 'area mm2', aa, '->', bb if aa != bb else 'same')
