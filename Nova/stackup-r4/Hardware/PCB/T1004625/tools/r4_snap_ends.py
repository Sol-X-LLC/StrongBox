#!/usr/bin/env python3
"""Join track ends of one net and layer that are within 100 nm of each other but not identical (KiCad 10 pcbnew).
KiCad counts them as connected (the copper overlaps); a path search on coordinates can read them as open.
usage: r4_snap_ends.py BOARD [--routes routes.json]. Geometry only; nothing built or measured."""
import argparse, collections, json, pathlib, pcbnew
ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("--routes"); a = ap.parse_args()
b = pcbnew.LoadBoard(a.board)
tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
grid = collections.defaultdict(list); moved = {}
for t in tracks:
    for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        q = get(); key = (t.GetNetname(), t.GetLayer()); cell = (q.x // 1000, q.y // 1000); hit = None
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for x, y in grid.get(key + (cell[0] + i, cell[1] + j), []):
                    if hit is None and abs(x - q.x) <= 100 and abs(y - q.y) <= 100:
                        hit = (x, y)
        if hit is None:
            grid[key + cell].append((q.x, q.y))
        elif hit != (q.x, q.y):
            moved[(t.GetNetname(), q.x, q.y)] = hit
            put(pcbnew.VECTOR2I(*hit))
for t in [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetStart() == t.GetEnd()]:
    b.Remove(t)
p = pathlib.Path(a.board); pro = p.with_suffix(".kicad_pro"); keep = pro.read_bytes() if pro.exists() else None
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(str(p), b)
if keep is not None:
    pro.write_bytes(keep)
p.with_suffix(".kicad_prl").unlink(missing_ok=True)
if a.routes:
    r = json.load(open(a.routes))
    for t in r["tracks"]:
        for i in (2, 4):
            k = (t[1], t[i], t[i + 1])
            if k in moved:
                t[i], t[i + 1] = moved[k]
    json.dump(r, open(a.routes, "w"), separators=(",", ":"))
print("ends joined", len(moved))
