#!/usr/bin/env python3
"""Dump tracks, vias, pads and reference-plane coverage of a board to JSON (TOOL, KiCad 10 pcbnew).

usage: extract.py <board.kicad_pcb> <out.json>
"""
import sys, json, hashlib, re, pcbnew
T = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
name = b.GetLayerName
cu = [name(l) for l in b.GetEnabledLayers().CuStack()]
ids = {name(l): l for l in b.GetEnabledLayers().CuStack()}
tracks, vias, pads = [], [], []
for t in b.GetTracks():
    n = t.GetNetname().lstrip("/")
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        vias.append(dict(net=n, x=T(p.x), y=T(p.y), drill=T(t.GetDrillValue()), top=name(t.TopLayer()), bot=name(t.BottomLayer())))
        continue
    pts = [t.GetStart(), t.GetEnd()]
    if t.GetClass() == "PCB_ARC":
        pts = [t.GetStart(), t.GetMid(), t.GetEnd()]
    for a, c in zip(pts, pts[1:]):
        tracks.append(dict(net=n, layer=name(t.GetLayer()), w=T(t.GetWidth()), x1=T(a.x), y1=T(a.y), x2=T(c.x), y2=T(c.y)))
for fp in b.GetFootprints():
    for pd in fp.Pads():
        n = pd.GetNetname().lstrip("/")
        if not n:
            continue
        bb = pd.GetBoundingBox(); p = pd.GetPosition()
        pads.append(dict(net=n, ref=fp.GetReference(), num=pd.GetNumber(), x=T(p.x), y=T(p.y), w=T(bb.GetWidth()), h=T(bb.GetHeight()),
                         layers=[l for l in cu if pd.IsOnLayer(ids[l])]))

# reference-plane coverage: sample every high-speed track every 0.1 mm against the GND filled polygons of its reference layers
REF = {"F.Cu": ["In1.Cu"], "In2.Cu": ["In1.Cu", "In3.Cu"], "In5.Cu": ["In4.Cu", "In6.Cu"], "B.Cu": ["In6.Cu"]}
fills = {}
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname().lstrip("/") != "GND":
        continue
    for l in cu:
        if z.IsOnLayer(ids[l]):
            fills.setdefault(l, []).append(z.GetFilledPolysList(ids[l]))
HS = re.compile(r"(_(P|N)(_M)?|_(DP|DM)|_H[RT]X_[PN])$")
cover = []
for t in tracks:
    if not HS.search(t["net"]) or t["layer"] not in REF:
        continue
    L = ((t["x2"] - t["x1"]) ** 2 + (t["y2"] - t["y1"]) ** 2) ** 0.5
    k = max(1, int(round(L / 0.1)))
    for i in range(k):
        x = t["x1"] + (t["x2"] - t["x1"]) * (i + 0.5) / k; y = t["y1"] + (t["y2"] - t["y1"]) * (i + 0.5) / k
        pt = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        for ref in REF[t["layer"]]:
            if not any(f.Collide(pt) for f in fills.get(ref, [])):
                cover.append(dict(net=t["net"], layer=t["layer"], ref=ref, x=round(x, 3), y=round(y, 3), mm=round(L / k, 4)))
json.dump(dict(board_sha256=hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest(), copper=cu, tracks=tracks, vias=vias, pads=pads,
               uncovered=cover, gnd_fill_layers=sorted(fills)), open(sys.argv[2], "w"))
print("tracks", len(tracks), "vias", len(vias), "pads", len(pads), "uncovered samples", len(cover), "fill layers", sorted(fills))
