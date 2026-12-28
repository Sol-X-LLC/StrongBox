#!/usr/bin/env python3
"""Audit lane: ground vias inside each B.Cu land rule area; zip member names. usage: misc.py board.json zip"""
import sys, json, zipfile, collections
from shapely.geometry import Polygon, Point
d = json.load(open(sys.argv[1]))
out = {}
for z in d['zones']:
    if z['rule_area'] and z['name'].startswith('R4_LAND'):
        pg = Polygon(z['outline'][0])
        out[z['name']] = sum(1 for v in d['vias'] if v[0] == 'GND' and pg.contains(Point(v[1], v[2])))
print('GND vias inside land rule areas:', dict(sorted(out.items())))
tr_in = collections.Counter()
for z in d['zones']:
    if z['rule_area'] and z['name'].startswith('R4_LAND'):
        pg = Polygon(z['outline'][0])
        for t in d['tracks']:
            if t[1] == 'B.Cu' and pg.intersects(Polygon([(t[2], t[3]), (t[4], t[5]), (t[4] + 1e-6, t[5] + 1e-6)])): tr_in[z['name']] += 1
print('B.Cu track segments crossing land rule areas:', dict(sorted(tr_in.items())))
n = zipfile.ZipFile(sys.argv[2]).namelist()
print('zip members named like later-changed files:', [x for x in n if 'fab-notes-R4' in x or 'run3d' in x or 'queue3d' in x or 'r4-partial' in x])
