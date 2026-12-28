#!/usr/bin/env python3
"""Write a minimal 2-layer coupon .kicad_pcb/.kicad_pro (KiCad 10 pcbnew) for si-wrapper.

F.Cu differential pair over a B.Cu ground pour, one SMD pad at every trace end.
Usage: make_coupon.py outdir w_mm gap_mm [length_mm]
"""
import json
import os
import sys

import pcbnew

out, w, gap = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
L = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0
os.makedirs(out, exist_ok=True)
V = pcbnew.VECTOR2I_MM
b = pcbnew.BOARD()
nets = {}
for n in ("GND", "SS_P", "SS_N"):
    nets[n] = pcbnew.NETINFO_ITEM(b, n)
    b.Add(nets[n])


def pad(ref, net, x, y, sx, sy):
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref)
    fp.SetPosition(V(x, y))
    p = pcbnew.PAD(fp)
    p.SetNumber("1")
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetShape(pcbnew.PAD_SHAPE_RECT)
    p.SetSize(V(sx, sy))
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    p.SetLayerSet(ls)
    p.SetPosition(V(x, y))
    p.SetNet(nets[net])
    fp.Add(p)
    b.Add(fp)


x0, x1, yc = 100.0, 100.0 + L, 100.0
pitch = w + gap
for name, y, ref in (("SS_P", yc - pitch / 2, "J1"), ("SS_N", yc + pitch / 2, "J2")):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(x0, y))
    t.SetEnd(V(x1, y))
    t.SetWidth(pcbnew.FromMM(w))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(nets[name])
    b.Add(t)
    pad(ref + "A", name, x0, y, w, w)
    pad(ref + "B", name, x1, y, w, w)
for i, (x, y) in enumerate([(x0, yc - 1.2), (x0, yc + 1.2), (x1, yc - 1.2), (x1, yc + 1.2)]):
    pad(f"G{i}", "GND", x, y, 0.4, 0.4)

r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetLayer(pcbnew.Edge_Cuts)
r.SetStart(V(x0 - 2, yc - 3))
r.SetEnd(V(x1 + 2, yc + 3))
b.Add(r)
z = pcbnew.ZONE(b)
z.SetLayer(pcbnew.B_Cu)
z.SetNet(nets["GND"])
ol = z.Outline()
ol.NewOutline()
for x, y in [(x0 - 2, yc - 3), (x1 + 2, yc - 3), (x1 + 2, yc + 3), (x0 - 2, yc + 3)]:
    ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
path = os.path.join(out, "coupon.kicad_pcb")
pcbnew.SaveBoard(path, b)

pro = os.path.join(out, "coupon.kicad_pro")
p = json.load(open(pro)) if os.path.exists(pro) else {"meta": {"filename": "coupon.kicad_pro", "version": 3}}
cls = {"name": "90Ohm-SS-diff", "track_width": w, "diff_pair_width": w, "diff_pair_gap": gap,
       "clearance": 0.1, "via_diameter": 0.45, "via_drill": 0.2, "priority": 0}
ns = p.setdefault("net_settings", {"meta": {"version": 4}})
ns["classes"] = [{"name": "Default", "clearance": 0.1, "track_width": 0.2, "priority": 2147483647}, cls]
ns["netclass_patterns"] = [{"netclass": "90Ohm-SS-diff", "pattern": "SS_*"}]
json.dump(p, open(pro, "w"), indent=1)
