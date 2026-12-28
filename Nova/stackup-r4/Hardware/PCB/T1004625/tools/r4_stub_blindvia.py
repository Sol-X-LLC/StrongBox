#!/usr/bin/env python3
"""Turn the through vias of the listed pairs into blind vias (top..bottom layer of the JSON), refill zones, save.
Objects are addressed by net name only. usage: r4_stub_blindvia.py BOARD r4_stub_blindvia.json [--check]
--check changes nothing and exits 1 unless every listed via is already blind on that layer pair."""
import json, sys
import pcbnew

board_path, cfg = sys.argv[1], json.load(open(sys.argv[2])); check = "--check" in sys.argv
b = pcbnew.LoadBoard(board_path)
top, bot = b.GetLayerID(cfg["top"]), b.GetLayerID(cfg["bottom"])
nets = {f"{p}_{s}" for p in cfg["pairs"] for s in "PN"}
count = {n: 0 for n in nets}; changed = 0; wrong = 0
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA" or t.GetNetname() not in nets:
        continue
    count[t.GetNetname()] += 1
    ok = t.GetViaType() == pcbnew.VIATYPE_BLIND and t.TopLayer() == top and t.BottomLayer() == bot
    if ok:
        continue
    wrong += 1
    if not check:
        t.SetViaType(pcbnew.VIATYPE_BLIND); t.SetLayerPair(top, bot); changed += 1
bad = {n: c for n, c in count.items() if c != cfg["expect_vias_per_net"]}
if bad:
    sys.exit(f"unexpected via count per net: {bad}")
if check:
    print(f"check: {sum(count.values())} vias, {wrong} not blind {cfg['top']}..{cfg['bottom']}"); sys.exit(1 if wrong else 0)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(board_path, b)
print(f"blind {cfg['top']}..{cfg['bottom']}: {changed} vias changed of {sum(count.values())}")
