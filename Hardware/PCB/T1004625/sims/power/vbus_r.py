#!/usr/bin/env python3
"""DC resistance of each camera VBUS path (port switch output pin -> receptacle VBUS pads) from the
board's tracks and vias. Run with KiCad's python: vbus_r.py board.kicad_pcb out.json
Copper 35 um outer / 18 um inner, rho 1.72e-8 ohm m at 20 C, via 1 mohm each (assumed). Zones ignored."""
import json, sys, collections
import pcbnew as P

b = P.LoadBoard(sys.argv[1]); out = {}
for n in range(3, 9):
    net = f'VBUS_J{n}'
    tracks = [t for t in b.GetTracks() if t.GetNetname() == net]
    nodes = {}
    def node(k):
        return nodes.setdefault(k, len(nodes))
    G = collections.defaultdict(float)
    def res(a, c, r):
        if a != c:
            G[(min(a, c), max(a, c))] += 1 / max(r, 1e-6)
    ends = []
    for t in tracks:
        if isinstance(t, P.PCB_VIA):
            p = t.GetPosition()
            ids = [node((p.x, p.y, l)) for l in b.GetEnabledLayers().CuStack()]
            for a, c in zip(ids, ids[1:]):
                res(a, c, 0.001 / (len(ids) - 1))
            continue
        a, c = t.GetStart(), t.GetEnd(); l = t.GetLayer()
        th = 35e-6 if l in (P.F_Cu, P.B_Cu) else 18e-6
        r = 1.72e-8 * t.GetLength() * 1e-9 / (t.GetWidth() * 1e-9 * th)
        ia, ic = node((a.x, a.y, l)), node((c.x, c.y, l)); res(ia, ic, r)
        ends += [(a, l, ia), (c, l, ic)]
    keys = [(k, i) for k, i in nodes.items()]
    for n_, ((x, y, l), i) in enumerate(keys):
        for (x2, y2, l2), i2 in keys[n_ + 1:]:
            if l == l2 and abs(x - x2) < 1000 and abs(y - y2) < 1000: res(i, i2, 1e-6)
    for (x, y, l), i in list(nodes.items()):
        for t in tracks:
            if isinstance(t, P.PCB_VIA) or t.GetLayer() != l: continue
            a, c = t.GetStart(), t.GetEnd()
            if (x, y) not in ((a.x, a.y), (c.x, c.y)) and t.HitTest(P.VECTOR2I(x, y), 1000):
                res(i, nodes[(a.x, a.y, l)], 1e-6)   # T junction (short, ignores the partial length)
    for (x, y, l), i in list(nodes.items()):
        ends.append((P.VECTOR2I(x, y), l, i))
    src, dst = node('src'), node('dst')
    for k, fp in enumerate(b.GetFootprints()):   # any pad of the net conducts between the tracks landing on it
        for pad in fp.Pads():
            if pad.GetNetname() != net: continue
            hub = node(('pad', k, pad.GetNumber(), pad.GetPosition().x, pad.GetPosition().y))
            for p, l, i in ends:
                if pad.IsOnLayer(l) and pad.HitTest(p): res(hub, i, 1e-6)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref not in (f'UP{n}', f'J{n}'):
            continue
        for pad in fp.Pads():
            if pad.GetNetname() != net:
                continue
            tgt = src if ref.startswith('UP') else dst
            for p, l, i in ends:
                if pad.IsOnLayer(l) and pad.HitTest(p):
                    res(tgt, i, 1e-6)
    adj = collections.defaultdict(dict)
    for (a, c), g in G.items():
        adj[a][c] = adj[a].get(c, 0) + g; adj[c][a] = adj[c].get(a, 0) + g
    # Gauss-Seidel with over-relaxation: 1 A into src, dst held at 0 V
    x = [0.0] * len(nodes); w = 1.9; d = 1.0
    reach = {src}; q = [src]
    while q:
        for m in adj[q.pop()]:
            if m not in reach: reach.add(m); q.append(m)
    if dst in reach:
        for it in range(200000):
            d = 0.0
            for i in reach:
                if i == dst: continue
                new = ((1.0 if i == src else 0.0) + sum(g * x[j] for j, g in adj[i].items())) / sum(adj[i].values())
                new = x[i] + w * (new - x[i]); d = max(d, abs(new - x[i])); x[i] = new
            if d < 1e-10: break
        r = x[src]
    else:
        r = 1e9
    out[f'J{n}'] = round(r, 5) if r < 10 else None
    print(net, 'ohm', out[f'J{n}'], 'tracks', len(tracks))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
