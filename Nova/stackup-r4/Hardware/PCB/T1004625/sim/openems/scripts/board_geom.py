#!/usr/bin/env python3
"""Geometry facts of a KiCad board that the requirement verdicts quote (TOOL; pure Python text parse, no KiCad needed).

usage: board_geom.py <board.kicad_pcb> <out.json> [--label TEXT]
Reports per SuperSpeed / USB2 pair: copper length per layer and width, P/N copper-length difference, via count,
plus zone nets per copper layer and the stackup depth of a F.Cu-In2.Cu via and its stub.
Copper length = sum of track segments of the net (pad-internal distance not included).
"""
import re, sys, json, math, hashlib, collections, argparse
ap = argparse.ArgumentParser(); ap.add_argument("pcb"); ap.add_argument("out"); ap.add_argument("--label", default="")
a = ap.parse_args(); raw = open(a.pcb, "rb").read(); s = raw.decode()
segs = collections.defaultdict(lambda: collections.defaultdict(float)); vias = collections.Counter()
for m in re.finditer(r'\(segment\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)\s+\(width ([-\d.]+)\)\s+\(layer "([^"]+)"\)\s+\(net "?([^")]+)"?\)', s):
    x1, y1, x2, y2, w = map(float, m.groups()[:5]); segs[m.group(7)][m.group(6)] += math.hypot(x2 - x1, y2 - y1)
for m in re.finditer(r'\(via\s+(?:\w+\s+)?\(at ([-\d.]+) ([-\d.]+)\)\s+\(size ([-\d.]+)\)\s+\(drill ([-\d.]+)\)\s+\(layers "([^"]+)" "([^"]+)"\)(.*?)\(net "?([^")]+)"?\)', s, re.S):
    vias[m.group(8)] += 1
zones = collections.defaultdict(set)
for m in re.finditer(r'\(zone\s+\(net "?([^")]+)"?\)(?:\s+\(net_name "([^"]*)"\))?\s+\(layers? ([^)]*)\)', s):
    for lay in re.findall(r'"([^"]+)"', m.group(3)): zones[lay].add(m.group(2) or m.group(1))
i = s.index("(stackup"); j = s.index("(copper_finish", i); lay = []
for m in re.finditer(r'\(layer "([^"]+)"(.*?)(?=\(layer "|$)', s[i:j], re.S):
    t = re.search(r'\(thickness ([\d.]+)', m.group(2))
    if t: lay.append((m.group(1), float(t.group(1))))
n = [l[0] for l in lay]; dep = lambda l1, l2: round(sum(t for _, t in lay[n.index(l1) + 1:n.index(l2)]), 4)
pairs = {}
for net in sorted(segs):
    m = re.match(r'(.*)_(P|DP)$', net)
    if not m: continue
    base = m.group(1); other = base + ("_N" if m.group(2) == "P" else "_DM")
    if other not in segs: continue
    kind = "USB2" if m.group(2) == "DP" else "SS"
    lp, ln = sum(segs[net].values()), sum(segs[other].values())
    pairs[base] = dict(kind=kind, p_mm=round(lp, 3), n_mm=round(ln, 3), p_minus_n_mm=round(lp - ln, 3), p_layers={k: round(v, 2) for k, v in segs[net].items()},
                       n_layers={k: round(v, 2) for k, v in segs[other].items()}, p_vias=vias[net], n_vias=vias[other])
ss = {k: v for k, v in pairs.items() if v["kind"] == "SS"}; u2 = {k: v for k, v in pairs.items() if v["kind"] == "USB2"}
tot = lambda d, key: {L: round(sum(v[key].get(L, 0) for v in d.values()), 1) for L in sorted({l for v in d.values() for l in v[key]})}
res = dict(label=a.label, board_sha256=hashlib.sha256(raw).hexdigest(), evidence="TOOL (text parse of the board file by scripts/board_geom.py)",
           ss_pairs=len(ss), usb2_pairs=len(u2),
           ss_over_0p12mm=sorted([[k, v["p_minus_n_mm"]] for k, v in ss.items() if abs(v["p_minus_n_mm"]) > 0.12], key=lambda x: -abs(x[1])),
           ss_worst_mismatch=max(([k, v["p_minus_n_mm"]] for k, v in ss.items()), key=lambda x: abs(x[1])),
           usb2_worst_mismatch=max(([k, v["p_minus_n_mm"]] for k, v in u2.items()), key=lambda x: abs(x[1])) if u2 else None,
           ss_pairs_with_vias=sorted(k for k, v in ss.items() if v["p_vias"] or v["n_vias"]), ss_signal_vias=sum(v["p_vias"] + v["n_vias"] for v in ss.values()),
           usb2_signal_vias=sum(v["p_vias"] + v["n_vias"] for v in u2.values()), usb2_via_count_differs=sorted(k for k, v in u2.items() if v["p_vias"] != v["n_vias"]),
           ss_copper_mm_by_layer=tot(ss, "p_layers"), usb2_copper_mm_by_layer_p=tot(u2, "p_layers"), usb2_copper_mm_by_layer_n=tot(u2, "n_layers"),
           zone_nets_by_layer={k: sorted(v) for k, v in sorted(zones.items()) if k.endswith(".Cu")},
           stack_layers=lay, via_F_In2_through_mm=dep("F.Cu", "In2.Cu"), board_F_to_B_mm=dep("F.Cu", "B.Cu"),
           via_F_In2_stub_mm=round(dep("F.Cu", "B.Cu") - dep("F.Cu", "In2.Cu") - next(t for k, t in lay if k == "In2.Cu"), 4), pairs=pairs)
json.dump(res, open(a.out, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ("pairs", "stack_layers")}, indent=1))
