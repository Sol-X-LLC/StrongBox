#!/usr/bin/env python3
"""Post-route measurements for T1004625 (KiCad 10 python): per-net routed length / layers / vias for the USB3 SS and USB2
pairs, intra-pair skew, widths used,
fraction of each pair routed at the designed coupled pitch (W+S), plus board-level track/via counts.  Writes build/si-route-report.json."""
import collections
import json
import os
import re
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
b = pcbnew.LoadBoard(os.path.join(HERE, "T1004625-Orin-Camera-Connection.kicad_pcb"))
per = collections.defaultdict(lambda: {"len_mm": 0.0, "vias": 0, "layers": set(), "widths": set(), "segs": []})
GEO = json.load(open(os.path.join(HERE, "si-geometry.json")))["F.Cu_microstrip"]
PITCH = GEO["width"] + GEO["gap"]  # designed centre-to-centre pitch of a coupled SS pair


def _pt_seg(px, py, s):
    (x1, y1), (x2, y2) = s[0], s[1]
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return ((px - x1 - u * dx) ** 2 + (py - y1 - u * dy) ** 2) ** 0.5


def coupled_fraction(sa, sb, tol=0.03, step=0.05):
    """Fraction of net A's routed length whose nearest same-layer net-B segment sits at the designed pitch +-tol."""
    tot = cpl = 0.0
    for (p1, p2, lay) in sa:
        L = ((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5
        n = max(1, int(L / step))
        others = [s for s in sb if s[2] == lay]
        for i in range(n):
            f = (i + 0.5) / n
            x, y = p1[0] + f * (p2[0] - p1[0]), p1[1] + f * (p2[1] - p1[1])
            d = min((_pt_seg(x, y, s) for s in others), default=1e9)
            tot += L / n
            if abs(d - PITCH) <= tol:
                cpl += L / n
    return None if tot == 0 else cpl / tot
nvia = nseg = 0
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        nvia += 1
        per[n]["vias"] += 1
        continue
    nseg += 1
    per[n]["len_mm"] += pcbnew.ToMM(t.GetLength())
    per[n]["layers"].add(t.GetLayerName())
    per[n]["widths"].add(round(pcbnew.ToMM(t.GetWidth()), 3))
    st, en = t.GetStart(), t.GetEnd()
    per[n]["segs"].append(((pcbnew.ToMM(st.x), pcbnew.ToMM(st.y)), (pcbnew.ToMM(en.x), pcbnew.ToMM(en.y)), t.GetLayerName()))

for _n in b.GetNetsByName().keys():
    per[str(_n)]
pairs = {}
for n in list(per):
    m = re.search(r"(_(?:TX|RX)[12]?|_D)(P|N|M)(?=_|$)", n)
    if not m:
        continue
    key = n[:m.start(2)] + "#" + n[m.end(2):]
    pairs.setdefault(key, {})[m.group(2)] = n
rep = {"tracks": nseg, "vias": nvia, "pairs": {}}
for k, v in sorted(pairs.items()):
    names = sorted(v.values())
    if len(names) != 2:
        continue
    a, c = per[names[0]], per[names[1]]
    rep["pairs"][k] = {"nets": names, "len_mm": [round(a["len_mm"], 3), round(c["len_mm"], 3)],
                       "skew_mm": round(abs(a["len_mm"] - c["len_mm"]), 3), "vias": [a["vias"], c["vias"]],
                       "layers": sorted(a["layers"] | c["layers"]), "widths": sorted(a["widths"] | c["widths"]),
                       "coupled_frac": (None if not a["segs"] else round(coupled_fraction(a["segs"], c["segs"]), 3))}
ss = [p for k, p in rep["pairs"].items() if "_TX" in k or "_RX" in k]
rep["ss_summary"] = {"pairs": len(ss), "max_skew_mm": max((p["skew_mm"] for p in ss), default=None),
                     "pairs_skew_gt_0p127mm": sum(1 for p in ss if p["skew_mm"] > 0.127),
                     "pairs_off_outer_layers": sum(1 for p in ss if set(p["layers"]) - {"F.Cu", "B.Cu"}),
                     "designed_pitch_mm": PITCH,
                     "median_coupled_frac": (sorted(f for f in (p["coupled_frac"] for p in ss) if f is not None) or [None])[
                         len([1 for p in ss if p["coupled_frac"] is not None]) // 2],
                     "pairs_with_vias": sum(1 for p in ss if sum(p["vias"]) > 0),
                     "unrouted_pairs": sum(1 for p in ss if min(p["len_mm"]) == 0)}
for v in per.values():
    v.pop("segs", None)
json.dump(rep, open(os.path.join(HERE, "build", "si-route-report.json"), "w"), indent=1, default=list)
print(json.dumps({k: rep[k] for k in ("tracks", "vias", "ss_summary")}, indent=1))
