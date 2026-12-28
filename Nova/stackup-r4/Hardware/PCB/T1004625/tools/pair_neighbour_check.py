#!/usr/bin/env python3
"""Pair-to-other-copper rule for power tracks (KiCad 10 pcbnew). KiCad's rule file cannot hold it: the board does not
meet the 0.6 mm construction distance at pin escapes, so a DRC rule at that value would never be clean. This check
measures every pair track against every power track (+*, VBUS*) on the same layer, edge to edge, and ratchets:
it fails when the length inside a distance is larger than the recorded value of this board.

usage: pair_neighbour_check.py BOARD [--record FILE] [--write]
exit 0: no worse than the record. exit 1: worse (or no record). The 0.6 mm verdict is printed either way.
Geometry only; nothing built or measured."""
import argparse, collections, hashlib, json, math, os, pathlib, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import r4_widen as W

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--record", default=str(pathlib.Path(__file__).resolve().parent.parent / "stackup/pair-neighbour-record.json"))
ap.add_argument("--write", action="store_true")
a = ap.parse_args()
segs = W.load(pcbnew.LoadBoard(a.board))[0]
grid = collections.defaultdict(lambda: W.Grid(1.0))
for s in segs:
    if re.match(r"^(\+|VBUS)", s.net):
        grid[s.layer].add(W.box_of(s.a, s.b), s)
LIM = (0.125, 0.17, 0.3, 0.6)
got, lowest = {str(x): 0.0 for x in LIM}, 9.0
for p in segs:
    if not W.PAIR.search(p.net):
        continue
    n = max(1, int(round(p.L / 0.05)))
    near = list(grid[p.layer].near(W.box_of(p.a, p.b), 1.0))
    for i in range(n):
        f = (i + 0.5) / n
        x = (p.a[0] + f * (p.b[0] - p.a[0]), p.a[1] + f * (p.b[1] - p.a[1]))
        d = min((W.seg_pt(q.a, q.b, x) - (p.w + q.w) / 2 for q in near), default=9.0)
        lowest = min(lowest, d)
        for lim in LIM:
            if d < lim - 0.0005:
                got[str(lim)] += p.L / n
got = {k: round(v, 1) for k, v in got.items()}
now = {"board_sha256": hashlib.sha256(open(a.board, "rb").read()).hexdigest(), "leg_mm_inside": got, "lowest_mm": round(lowest, 4),
       "construction_rule_mm": 0.6, "construction_rule_verdict": "PASS" if got["0.6"] == 0 else "FAIL"}
print(json.dumps(now))
if a.write:
    json.dump(now, open(a.record, "w"), indent=1)
    sys.exit(0)
try:
    rec = json.load(open(a.record))
except FileNotFoundError:
    sys.exit("FAIL: no record at %s" % a.record)
worse = {k: (rec["leg_mm_inside"][k], v) for k, v in got.items() if v > rec["leg_mm_inside"][k] + 0.2}
if worse or lowest < rec["lowest_mm"] - 0.002:
    print("FAIL: worse than the record:", worse, "lowest", round(lowest, 4), "record", rec["lowest_mm"])
    sys.exit(1)
print("PASS: no worse than the record (0.6 mm rule itself: %s)" % now["construction_rule_verdict"])
