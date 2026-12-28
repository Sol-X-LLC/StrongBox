#!/usr/bin/env python3
"""Board census for the Rogers stackups (TOOL: geometry of the stored board file; no impedance here).
usage: census.py BOARD.kicad_pcb [STACKUP-ROGERS.json] > census.json
Exit 0 only when differential-pair copper on In5.Cu is 0 mm (rule R1-IN5); exit 2 otherwise.
Reuses the parser and pair discovery of the pcb-hardware-design skill's pcb-check (PCBCHECK_DIR overrides)."""
import json, math, os, sys, collections
sys.path.insert(0, os.environ.get("PCBCHECK_DIR", os.path.expanduser("~/.claude/skills/pcb-hardware-design/scripts/pcb-check")))
from pcbcheck.board import Board
from pcbcheck.channels import discover

STEP = 0.05
b = Board(sys.argv[1])
pairs = discover(b)
pairnets = {c["p"]: c for c in pairs}; pairnets.update({c["n"]: c for c in pairs})
tracks = b.tracks()
ln = lambda s: math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])
out = dict(board_sha256=b.sha256, pairs=len(pairs))

def samples(s, step=STEP):
    L = ln(s); n = max(1, int(math.ceil(L / step)))
    for i in range(n):
        f = (i + 0.5) / n
        yield s["x1"] + f * (s["x2"] - s["x1"]), s["y1"] + f * (s["y2"] - s["y1"]), L / n

def segdist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; d = dx * dx + dy * dy
    t = 0 if d == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / d))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)

def inpoly(x, y, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c

fills = collections.defaultdict(list)    # layer -> [(net, pts, bbox)]
for z in b.zones:
    if z["keepout"]:
        continue
    for layer, pts in z["fills"]:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        fills[layer].append((z["net"], pts, (min(xs), min(ys), max(xs), max(ys))))

def fillnet(layer, x, y):
    for net, pts, (a, c, d, e) in fills[layer]:
        if a <= x <= d and c <= y <= e and inpoly(x, y, pts):
            return net
    return None

# 1 pair copper per layer, width histogram, gap to mate (both legs sampled)
bynet = collections.defaultdict(list)
for s in tracks:
    bynet[(s["net"], s["layer"])].append(s)
per = collections.defaultdict(float); widths = collections.defaultdict(float); geo = collections.defaultdict(float)
for s in tracks:
    c = pairnets.get(s["net"])
    if not c:
        continue
    L = s["layer"]; per[L] += ln(s); widths[(L, round(s["w"], 3))] += ln(s)
    mate = c["n"] if s["net"] == c["p"] else c["p"]
    for x, y, dl in samples(s):
        best = None
        for m in bynet.get((mate, L), ()):
            g = segdist(x, y, m["x1"], m["y1"], m["x2"], m["y2"]) - (s["w"] + m["w"]) / 2
            if best is None or g < best:
                best = g
        geo[(L, round(s["w"], 3), round(best, 2) if best is not None and best < 0.40 else None)] += dl
out["pair_copper_mm_by_layer"] = {l: round(per.get(l, 0.0), 1) for l in b.copper_layers}
out["pair_copper_on_In5_mm"] = round(per.get("In5.Cu", 0.0), 3)
out["width_mm_by_layer"] = {l: {str(w): round(v, 1) for (ll, w), v in sorted(widths.items()) if ll == l} for l in per}
out["top_width_gap_mm"] = {l: [dict(width=w, gap=g, mm=round(v, 1)) for (ll, w, g), v in sorted(geo.items(), key=lambda kv: -kv[1]) if ll == l][:6] for l in per}

# 2 ground pour beside pair traces on the same layer (coplanar effect): edge distance to same-layer fill, probed outward
pour = collections.defaultdict(float)
for s in tracks:
    if s["net"] not in pairnets or not fills.get(s["layer"]):
        continue
    L = ln(s) or 1e-9; nx, ny = -(s["y2"] - s["y1"]) / L, (s["x2"] - s["x1"]) / L
    for x, y, dl in samples(s, 0.5):
        near = None
        for k in range(1, 21):          # 0.025 .. 0.5 mm from the trace edge
            d = s["w"] / 2 + 0.025 * k
            if fillnet(s["layer"], x + nx * d, y + ny * d) is not None or fillnet(s["layer"], x - nx * d, y - ny * d) is not None:
                near = round(0.025 * k, 3); break
        pour[(s["layer"], "<=0.15" if near and near <= 0.15 else "0.175-0.30" if near and near <= 0.30 else "0.325-0.50" if near else "none within 0.5")] += dl
out["pair_copper_mm_by_same_layer_pour_clearance"] = {"%s %s" % k: round(v, 1) for k, v in sorted(pour.items())}

# 3 copper fraction per layer (zone fill + tracks) inside the Edge.Cuts bounding box; pads and via pads ignored
def area(P):
    return abs(sum(P[i][0] * P[i - 1][1] - P[i - 1][0] * P[i][1] for i in range(len(P)))) / 2
xs = [p for s in tracks for p in (s["x1"], s["x2"])]; ys = [p for s in tracks for p in (s["y1"], s["y2"])]
for f in fills.values():
    for _, _, bb in f:
        xs += [bb[0], bb[2]]; ys += [bb[1], bb[3]]
A = (max(xs) - min(xs)) * (max(ys) - min(ys))
frac = {l: round((sum(area(p) for _, p, _ in fills.get(l, [])) + sum(ln(s) * s["w"] for s in tracks if s["layer"] == l)) / A, 3) for l in b.copper_layers}
out["copper_fraction"] = dict(area_mm2=round(A), note="copper bounding box; pads and vias ignored (lower bound)", by_layer=frac)

# 4 vias on pair nets: which layers connect, and unused barrel (stub) under R1
z = {}
if len(sys.argv) > 2:
    J = json.load(open(sys.argv[2])); acc = 0.0
    for l in J["layers"]:
        if l["type"] == "soldermask":
            continue
        if l["type"] == "copper":
            z[l["name"]] = (acc, acc + l["t_mm"])
        acc += l["t_mm"]
    order = [l for l in b.copper_layers]
    trans = collections.defaultdict(lambda: dict(count=0))
    for v in b.vias:
        if v["net"] not in pairnets:
            continue
        used = sorted({s["layer"] for s in tracks if s["net"] == v["net"] and
                       (math.hypot(s["x1"] - v["x"], s["y1"] - v["y"]) < v["size"] / 2 or math.hypot(s["x2"] - v["x"], s["y2"] - v["y"]) < v["size"] / 2)}, key=order.index)
        pads = {("F.Cu" if "F.Cu" in p["layers"] else "B.Cu") for p in b.pads if p["net"] == v["net"] and math.hypot(p["x"] - v["x"], p["y"] - v["y"]) < max(p["w"], p["h"]) / 2}
        used = sorted(set(used) | pads, key=order.index)
        key = "<->".join(used) if len(used) > 1 else "one layer only: " + "".join(used)
        t = trans[key]; t["count"] += 1
        if len(used) > 1:
            top, bot = z[used[0]][0], z[used[-1]][1]
            t["stub_top_mm"] = round(top - z["F.Cu"][0], 3); t["stub_bottom_mm"] = round(z["B.Cu"][1] - bot, 3)
            t["drill_mm"] = v["drill"]
    out["pair_vias"] = dict(total=sum(t["count"] for t in trans.values()), by_transition=dict(trans))

# 5 single-ended nets on In5 crossing In4 power splits
cross = []; tot = void = 0.0
for net in sorted({s["net"] for s in tracks if s["layer"] == "In5.Cu"}):
    mm = gap = 0.0; changes = 0; refs = set()
    own = [(v["x"], v["y"]) for v in b.vias if v["net"] == net]   # own via antipads in In4 are not splits
    segs = [s for s in tracks if s["net"] == net and s["layer"] == "In5.Cu"]
    for s in segs:
        last = None
        for x, y, dl in samples(s, 0.1):
            r = fillnet("In4.Cu", x, y); mm += dl
            if r is None and any(math.hypot(x - a, y - c) < 0.6 for a, c in own):
                continue
            if r is None:
                gap += dl
            else:
                refs.add(r)
                if last is not None and r != last:
                    changes += 1
                last = r
    tot += mm; void += gap
    if changes or len(refs) > 1 or gap > 0.2:
        cross.append(dict(net=net, in5_mm=round(mm, 1), over_no_In4_copper_mm=round(gap, 1), island_changes_within_a_segment=changes, In4_islands_under=sorted(refs)))
out["in5_single_ended"] = dict(nets_on_In5=len({s["net"] for s in tracks if s["layer"] == "In5.Cu"}), in5_track_mm=round(tot, 1),
                               over_no_In4_copper_mm=round(void, 1), nets_with_split_or_void=len(cross), own_via_exclusion_radius_mm=0.6,
                               nets_touching_two_or_more_islands=sum(len(c["In4_islands_under"]) > 1 for c in cross), rows=cross)
json.dump(out, sys.stdout, indent=1); print()
sys.exit(0 if out["pair_copper_on_In5_mm"] == 0 else 2)
