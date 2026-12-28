#!/usr/bin/env python3
"""Clears the all-check-types-on KiCad warnings and adds mux centre-pad ground vias. Re-runnable (idempotent).
usage: r4_warnfix.py BOARD.kicad_pcb [r4_warnfix.json]
Objects are addressed by net, layer, reference and position, never by UUID or file order.
Fails (exit 1, board not written) if any addressed object is missing. Zones are refilled before saving.
Save keeps the board only; restore the .kicad_pro afterwards if KiCad rewrites it."""
import json, math, os, sys
import pcbnew
board = sys.argv[1]
cfg = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "r4_warnfix.json")))
b = pcbnew.LoadBoard(board)
M = pcbnew.ToMM
F = lambda mm: int(round(mm * 1e6))                # pcbnew.FromMM truncates: 65.1 -> 65099999 nm
P = lambda xy: pcbnew.VECTOR2I(F(xy[0]), F(xy[1]))
same = lambda v, w: abs(v.x - w.x) <= 1 and abs(v.y - w.y) <= 1            # 1 nm
items = list(b.GetTracks())
vias = [t for t in items if t.Type() == pcbnew.PCB_VIA_T]
trk = [t for t in items if t.Type() != pcbnew.PCB_VIA_T]
errors, n = [], {"snap": 0, "split": 0, "move": 0, "bridge": 0, "heatsink": 0, "via": 0, "already": 0}
for op in cfg["track_ends"]:
    a, c = P(op["from_mm"]), P(op["to_via_mm"])
    mine = [t for t in trk if t.GetNetname() == op["net"] and b.GetLayerName(t.GetLayer()) == op["layer"]]
    if not any(v.GetNetname() == op["net"] and same(v.GetPosition(), c) for v in vias):
        errors.append(f"no via for {op}"); continue
    if op["op"] == "snap":                                                 # rounding error of a few nm
        hit = 0
        for t in mine:
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                p = get()
                if (p.x, p.y) != (c.x, c.y) and abs(p.x - c.x) <= 3 and abs(p.y - c.y) <= 3:
                    put(c); hit += 1
        n["snap" if hit else "already"] += 1
    elif op["op"] == "move":                                               # move the whole joint onto the via
        hit = 0
        for t in mine:
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if same(get(), a):
                    put(c); hit += 1
        n["move" if hit else "already"] += 1
    elif op["op"] == "split":      # a segment already passes through the via centre: end it there, bridge the rest
        over = [t for t in mine if (same(t.GetStart(), a) and same(t.GetEnd(), P(op["far_mm"]))) or (same(t.GetEnd(), a) and same(t.GetStart(), P(op["far_mm"])))]
        if not over:
            if any(same(t.GetStart(), c) or same(t.GetEnd(), c) for t in mine):
                n["already"] += 1; continue
            errors.append(f"no segment for {op}"); continue
        t = over[0]
        (t.SetStart if same(t.GetStart(), a) else t.SetEnd)(c)
        s = pcbnew.PCB_TRACK(b); s.SetStart(c); s.SetEnd(a); s.SetLayer(t.GetLayer()); s.SetWidth(t.GetWidth()); s.SetNet(t.GetNet()); b.Add(s)
        n["split"] += 1
    else:                                                                  # short bridge: track end -> via centre
        if any((same(t.GetStart(), a) and same(t.GetEnd(), c)) or (same(t.GetStart(), c) and same(t.GetEnd(), a)) for t in mine):
            n["already"] += 1; continue
        ends = [t for t in mine if same(t.GetStart(), a) or same(t.GetEnd(), a)]
        if not ends:
            errors.append(f"no track end for {op}"); continue
        s = pcbnew.PCB_TRACK(b); s.SetStart(a); s.SetEnd(c); s.SetLayer(ends[0].GetLayer())
        s.SetWidth(F(op["width_mm"])); s.SetNet(ends[0].GetNet()); b.Add(s); n["bridge"] += 1
for h in cfg["heatsink_pads"]:
    f = b.FindFootprintByReference(h["ref"])
    pads = [p for p in f.Pads() if p.GetNumber() == h["pad"] and p.GetDrillSize().x > 0] if f else []
    if not pads:
        errors.append(f"no drilled pads {h}")
    for p in pads:
        if p.GetProperty() != pcbnew.PAD_PROP_HEATSINK:
            p.SetProperty(pcbnew.PAD_PROP_HEATSINK); n["heatsink"] += 1
for g in cfg["ground_vias"]:
    f = b.FindFootprintByReference(g["ref"])
    if not f:
        errors.append(f"no footprint {g['ref']}"); continue
    o = f.GetPosition()
    for dx, dy in g["offsets_mm"]:
        at = pcbnew.VECTOR2I(o.x + F(dx), o.y + F(dy))
        if any(same(v.GetPosition(), at) and v.GetNetname() == g["net"] for v in vias):
            n["already"] += 1; continue
        v = pcbnew.PCB_VIA(b); v.SetPosition(at); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(F(g["size_mm"])); v.SetDrill(F(g["drill_mm"]))
        v.SetNet(b.FindNet(g["net"])); b.Add(v); n["via"] += 1
if errors:
    print("\n".join(errors)); sys.exit(1)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(board, b)
print("r4_warnfix:", json.dumps(n))
