#!/usr/bin/env python3
"""Extend any track that ends inside a test point's bounding box but off its round pad to the pad centre.
usage: fix_testpoints.py   (edits routes.json; run finalize_routes.py afterwards)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import pcbnew
import generate_kicad as G

board = pcbnew.LoadBoard(G.build(None, quiet=True))
tps = [(p.GetNetname(), p.GetPosition().x, p.GetPosition().y, p.GetBoundingBox().GetWidth() / 2)
       for f in board.GetFootprints() if f.GetReference().startswith("TP") for p in f.Pads()]
r = json.load(open("routes.json"))
add = []
for net, x, y, rad in tps:
    for layer, n, x1, y1, x2, y2, w in r["tracks"]:
        for q in ((x1, y1), (x2, y2)):
            if n == net and layer == "F.Cu" and abs(q[0] - x) <= rad and abs(q[1] - y) <= rad and math.dist(q, (x, y)) > 1000:
                add.append([layer, n, q[0], q[1], x, y, min(w, pcbnew.FromMM(0.25))])
r["tracks"] += add
json.dump(r, open("routes.json", "w"), separators=(",", ":"))
print("test point stubs added:", len(add))
