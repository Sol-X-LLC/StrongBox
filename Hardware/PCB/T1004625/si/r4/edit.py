#!/usr/bin/env python3
"""si-r4 copper edits to routes.json. Explicit coordinates, no router. usage: edit.py base.json out.json
base.json = routes.json at commit 40423fd (same bytes as 7662d91). Needs pads.json beside it (pad bounding boxes dumped
from that board with pcbnew). One-off transform kept for audit; routes.json is the source of truth."""
import sys, os, json, math, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rlib
R = rlib.R(sys.argv[1])
NM = 1e6
W = 0.14

# 1. USB2: D- crosses D+ at the receptacle through an F-B-F via dive (2 x 1.565 mm of barrel that D+ does not have).
#    Give D+ the same barrel on its open hub trunk with two shallow dives (2 x 1.113 + 2 x 0.451 = 3.13 mm).
#    The connector crossover itself is boxed in on every other layer (VBUS on In2, SHIELD on In5), so it is not touched.
import dive, trunk
DB = dive.load(R)
added = {}
for p in ('USA', 'USB', 'DS3', 'DS4', 'DS5', 'DS6', 'DS7', 'DS8'):
    net = p + '_DP'
    longest = max((t for t in R.r['tracks'] if t[1] == net), key=lambda t: (t[4] - t[2]) ** 2 + (t[5] - t[3]) ** 2)[0]
    # B.Cu trunk: one B-F-B dive is 3.13 mm by itself; else two shallow ones (B-In2-B 2.23 + B-In5-B 0.90)
    plans = [[{'B.Cu': 'F.Cu'}], [{'B.Cu': 'In2.Cu'}, {'B.Cu': 'In5.Cu'}]] if longest == 'B.Cu' else [[{'In2.Cu': 'B.Cu'}, {'In2.Cu': 'F.Cu'}]]
    plan = next(pl for pl in plans if len(pl) == 2 or trunk.find(R, DB, net, pl[0]))
    print(net, 'trunk', longest)
    for to in plan:
        d = trunk.find(R, DB, net, to)
        assert d, (net, to)
        added[net] = added.get(net, 0) + d['added']
        R.r['tracks'] = [t for t in R.r['tracks'] if t is not d['track']]
        R.new_tracks[:] = [t for t in R.new_tracks if t is not d['track']]
        for layer, x0, y0, x1, y1, w in d['f']:
            R.poly(layer, net, [(x0, y0), (x1, y1)], w)
        layer, a, b, w = d['dive']
        R.poly(layer, net, [a, b], w)
        R.via(net, *a)
        R.via(net, *b)
        DB = dive.load(R)
        print(net, d['track'][0], '->', layer, d['vias'], 'added mm', d['added'])

# keep the flat-length match: D- gets one 0.099 mm bulge per 0.1 mm that the D+ via offsets added
for p in ('USA', 'USB', 'DS3', 'DS4', 'DS5', 'DS6', 'DS7', 'DS8'):
    for _ in range(int(round(added.get(p + '_DP', 0) / 0.0994))):
        net = p + '_DM'
        d = trunk.bump(R, DB, net)
        assert d, net
        R.r['tracks'] = [t for t in R.r['tracks'] if t is not d['track']]
        for layer, x0, y0, x1, y1, w in d['f']:
            R.poly(layer, net, [(x0, y0), (x1, y1)], w)
        DB = dive.load(R)
        print(net, 'length bulge')

# 2. hub-side TX/RX spacing (improvement item 2, re-drawn on the current copper); pair legs move together
yj, dr, dt = 55.7, 0.50, 0.35
for net, c, yw, ye, dy, xw in (('DS5_HRX_P', 108.1518 - 40.275, 40.275, 56.875, 0.0, 84.6482), ('DS5_HRX_N', 108.0482 - 40.525, 40.525, 57.125, 0.25, 84.7518)):
    R.rm_path('F.Cu', net, [(xw, yw), (c + yw, yw), (c + ye, ye)])
    R.poly('F.Cu', net, [(xw, yw), (c - dr + yw, yw), (c - dr + yj + dy, yj + dy), (c + yj + dy, yj + dy), (c + ye, ye)], W)
for net, c, yw, ye, xw, xe in (('DS5_HTX_P', 107.6518 - 39.075, 39.075, 54.575, 83.5482, 125.9518), ('DS5_HTX_N', 107.5482 - 39.325, 39.325, 54.825, 83.6518, 125.8482)):
    R.rm_path('F.Cu', net, [(xw, yw), (c + yw, yw), (c + ye, ye), (xe, ye)])
    R.poly('F.Cu', net, [(xw, yw), (c + dt + yw, yw), (c + dt + ye, ye), (xe, ye)], W)
for net, x0, c2, y in (('DS8_HRX_P', 101.351776, 122.951776, 121.375), ('DS8_HRX_N', 101.248224, 122.848224, 121.625)):
    seg = [t for t in R.r['tracks'] if t[1] == net and t[0] == 'F.Cu' and abs(t[3] / NM - y) < 1e-3 and abs(t[5] / NM - y) < 1e-3 and abs(t[4] - t[2]) > 10 * NM]
    assert len(seg) == 1, (net, seg)
    a, b = sorted([seg[0][2] / NM, seg[0][4] / NM])
    d = [t for t in R.r['tracks'] if t[1] == net and t[0] == 'F.Cu' and (abs(t[2] / NM - a) < 2e-3 and abs(t[3] / NM - y) < 2e-3 or abs(t[4] / NM - a) < 2e-3 and abs(t[5] / NM - y) < 2e-3) and t is not seg[0]]
    assert len(d) == 1, (net, d)
    p = [(d[0][2] / NM, d[0][3] / NM), (d[0][4] / NM, d[0][5] / NM)]
    x0d, y0d = min(p)                                   # start of the 45-degree run
    R.r['tracks'] = [t for t in R.r['tracks'] if t is not seg[0] and t is not d[0]]
    R.rm_path('F.Cu', net, [(b, y), (b + 1.8, y + 1.8)])
    R.poly('F.Cu', net, [(x0d, y0d), (a + 0.6, y + 0.6), (b + 0.6, y + 0.6), (b + 1.8, y + 1.8)], W)
R.rm_via('VBUS_J8', 112.8, 122.1)
R.via('VBUS_J8', 113.7, 123.0)
R.rm_path('F.Cu', 'VBUS_J8', [(116.2, 125.5), (112.8, 122.1)])
R.poly('F.Cu', 'VBUS_J8', [(116.2, 125.5), (113.7, 123.0)], 0.6)
R.poly('In2.Cu', 'VBUS_J8', [(112.8, 122.1), (113.7, 123.0)], 0.6)

# 3. power and ID tracks away from pairs
R.rm_path('F.Cu', 'VBUS_J7', [(83.8, 97.0), (90.1, 103.3), (109.1, 103.3), (109.8, 104.0), (123.5, 104.0)])
R.poly('F.Cu', 'VBUS_J7', [(83.8, 97.0), (90.8, 104.0), (123.5, 104.0)], 0.6)
R.rm_path('F.Cu', 'J8_ID_N', [(95.5, 103.9), (95.7, 104.1), (109.2, 104.1), (124.3, 119.2)])
R.rm_via('J8_ID_N', 95.5, 103.9)
R.via('J8_ID_N', 96.3, 104.7)
R.poly('In2.Cu', 'J8_ID_N', [(95.5, 103.9), (96.3, 104.7)], 0.10)
R.poly('F.Cu', 'J8_ID_N', [(96.3, 104.7), (109.8, 104.7), (124.3, 119.2)], 0.10)
R.rm_path('F.Cu', 'VBUS_J4', [(85.4, 37.0), (109.1, 37.0), (109.8, 37.7), (123.5, 37.7)])
R.poly('F.Cu', 'VBUS_J4', [(85.4, 37.0), (87.9, 37.0), (88.6, 37.7), (123.5, 37.7)], 0.6)
R.rm_path('F.Cu', 'J5_ID_N', [(86.4, 37.8), (109.2, 37.8), (124.3, 52.9)])
R.poly('F.Cu', 'J5_ID_N', [(86.4, 37.8), (86.9, 38.3), (109.7, 38.3), (124.3, 52.9)], 0.10)
R.rm_path('F.Cu', 'J4_ID_N', [(85.3, 36.0), (118.6, 36.0), (124.4, 30.2)])
R.poly('F.Cu', 'J4_ID_N', [(85.3, 36.0), (88.4, 36.0), (88.85, 35.55), (119.05, 35.55), (124.4, 30.2)], 0.10)
# narrow +3V3 rail taps running beside the upstream receive pairs
R.rm_path('F.Cu', '+3V3_B', [(20.3, 91.9), (50.1, 91.9)])
R.poly('F.Cu', '+3V3_B', [(20.3, 91.9), (21.0, 91.9), (21.2, 92.1), (49.9, 92.1), (50.1, 91.9)], 0.10)
R.rm_path('F.Cu', '+3V3_A', [(20.7, 35.9), (40.4, 35.9)])
R.poly('F.Cu', '+3V3_A', [(20.7, 35.9), (21.3, 35.9), (21.5, 36.1), (40.2, 36.1), (40.4, 35.9)], 0.10)

# ground return via within reach of every new D+ dive (one per dive, nearest clean spot, 0.6-2.4 mm from its middle)
DB = dive.load(R)
newv = [v for v in R.new_vias if v[0].endswith('_DP')]
assert len(newv) % 2 == 0
gnd = 0
for a, b in zip(newv[::2], newv[1::2]):
    mx, my = (a[1] + b[1]) / 2 / NM, (a[2] + b[2]) / 2 / NM
    L = dive.local(DB, mx, my, 3.5)
    spots = sorted(((math.hypot(dx / 10, dy / 10), round(mx + dx / 10, 3), round(my + dy / 10, 3)) for dx in range(-24, 25) for dy in range(-24, 25)))
    for dist, x, y in spots:
        inpad = any(abs(p['x'] - x) < p['sx'] / 2 + 0.3 and abs(p['y'] - y) < p['sy'] / 2 + 0.3 for p in L['pads'])
        inpad = inpad or any(p['ref'].startswith('H') and math.hypot(p['x'] - x, p['y'] - y) < 4.2 for p in DB['pads'])
        if dist >= 0.6 and not inpad and dive.clean(L, 'GND', [], [(x, y)]) and all(math.hypot(v['x'] - x, v['y'] - y) > 0.6 for v in L['vias']):
            R.via('GND', x, y)
            gnd += 1
            DB = dive.load(R)
            break
    else:
        print('no GND via spot near', mx, my)
print('GND return vias added', gnd)
json.dump(R.r, open(sys.argv[2], 'w'))
# local clearance pre-check (approximate; KiCad DRC is the authority)
B = dict(sha='x', pads=[], segs=[dict(x1=t[2] / NM, y1=t[3] / NM, x2=t[4] / NM, y2=t[5] / NM, w=t[6] / NM, layer=t[0], net=t[1]) for t in R.r['tracks']],
         vias=[dict(x=v[1] / NM, y=v[2] / NM, size=v[3] / NM, drill=v[4] / NM, net=v[0]) for v in R.r['vias']])
for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pads.json'))):
    B['pads'].append(dict(ref=p['ref'], num=p['num'], net=p['net'], x=(p['x0'] + p['x1']) / 2, y=(p['y0'] + p['y1']) / 2, sx=p['x1'] - p['x0'], sy=p['y1'] - p['y0'], rot=0,
                          layers=['*.Cu'] if p['th'] else (['F.Cu'] if p['f'] else ['B.Cu'])))
bad = [i for i in rlib.check(B, R.new_tracks, R.new_vias, report=0.09) if i[0] < 0.09 - 1e-6]
print('tracks', len(R.r['tracks']), 'vias', len(R.r['vias']), 'local clearance violations', len(bad))
for c, d in bad[:30]:
    print('  %.3f %s' % (c, d))
