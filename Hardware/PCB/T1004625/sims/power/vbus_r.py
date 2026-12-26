#!/usr/bin/env python3
"""DC resistance of each camera VBUS path (port switch output pin -> receptacle VBUS pads) from the
board's tracks and vias. Run with KiCad's python: vbus_r.py board.kicad_pcb out.json
Copper 35 um outer / 18 um inner, rho 1.72e-8 ohm m at 20 C, via 1 mohm each (assumed). Zones ignored."""
import json, sys, collections
import numpy as np, pcbnew as P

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
    for (x, y, l), i in list(nodes.items()):
        ends.append((P.VECTOR2I(x, y), l, i))
    src, dst = node('src'), node('dst')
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
    N = len(nodes); M = np.eye(N) * 1e-9
    for (a, c), g in G.items():
        M[a, a] += g; M[c, c] += g; M[a, c] -= g; M[c, a] -= g
    I = np.zeros(N); I[src] = 1; I[dst] -= 1
    v = np.linalg.solve(M, I); r = float(v[src] - v[dst])
    out[f'J{n}'] = round(r, 5) if r < 10 else None
    print(net, 'ohm', out[f'J{n}'], 'tracks', len(tracks))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
