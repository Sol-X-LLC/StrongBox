#!/usr/bin/env python3
"""Audit lane: own copper connectivity per pair net (tracks, vias, pads; overlap of real copper shapes). usage: conn.py board.json ncpat.json"""
import sys, json, re, collections
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
d = json.load(open(sys.argv[1])); pat = json.load(open(sys.argv[2]))
def ncl(n):
    for e in pat:
        if re.fullmatch(e['pattern'], n): return e['netclass']
    return 'Default'
zone_nets = set(z['net'] for z in d['zones'] if z['net'])
nets = sorted(set(p[2] for p in d['pads'] if p[2]))
bad = []; checked = 0; pairbad = []
items = collections.defaultdict(list)
for t in d['tracks']:
    ls = LineString([(t[2], t[3]), (t[4], t[5])]); items[t[0]].append(({t[1]}, ls.buffer(t[6] / 2) if ls.length else Point(t[2], t[3]).buffer(t[6] / 2), 'track'))
for v in d['vias']: items[v[0]].append((None, Point(v[1], v[2]).buffer(v[4] / 2), 'via'))
for p in d['pads']:
    if p[2] and len(p[7]) >= 3: items[p[2]].append((set(p[5]) if p[6] == 0 else None, Polygon(p[7]), 'pad %s.%s' % (p[0], p[1])))
for n in nets:
    if n in zone_nets: continue
    it = items[n]
    if len(it) < 2: continue
    checked += 1
    par = list(range(len(it)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    tree = STRtree([g for _, g, _ in it])
    for i, (li, gi, _) in enumerate(it):
        for j in tree.query(gi, predicate='intersects'):
            if j <= i: continue
            lj = it[j][0]
            if li is None or lj is None or (li & lj): par[find(i)] = find(j)
    comps = collections.defaultdict(list)
    for i in range(len(it)): comps[find(i)].append(it[i][2])
    padcomps = [c for c in comps.values() if any(x.startswith('pad') for x in c)]
    if len(padcomps) > 1 or len(comps) > 1:
        bad.append((n, len(comps), len(padcomps)))
        if ncl(n) in ('USB3_SS_90R', 'USB2_HS_90R'): pairbad.append((n, len(comps), len(padcomps)))
print(d['sha256'][:12], 'nets without zones checked', checked, '; nets with more than one copper island:', len(bad), bad[:12], '; pair nets among them:', pairbad)
