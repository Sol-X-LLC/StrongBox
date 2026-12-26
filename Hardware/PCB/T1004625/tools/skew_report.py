#!/usr/bin/env python3
"""End-to-end intra-pair length per differential channel, measured on the board file (pad to pad,
shortest copper path, flow-through ESD segment and AC-cap split included, via barrels not counted).
usage: skew_report.py [board.kicad_pcb]   (needs pcbnew; writes skew-report.md beside the design)"""
import heapq, math, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pcbnew
import design as D

BUDGET = 0.12
T = pcbnew.ToMM
board = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/T1004625-Orin-Camera-Connection.kicad_pcb")
pads, segs, vias = {}, {}, {}
for f in board.GetFootprints():
    for p in f.Pads():
        pads.setdefault((f.GetReference(), p.GetNumber()), p)
for t in board.GetTracks():
    a, b = t.GetStart(), t.GetEnd()
    if t.GetClass() == "PCB_VIA":
        vias.setdefault(t.GetNetname(), []).append((a.x, a.y))
    else:
        segs.setdefault(t.GetNetname(), []).append((t.GetLayer(), (a.x, a.y), (b.x, b.y)))
NETS = D.nets()


def length(net, a, b):
    """shortest copper path from pad a to pad b of a net, mm (None = open)"""
    g, pts = {}, {}

    def join(q):
        cx, cy = q[0] // 1000, q[1] // 1000
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for r in pts.get((cx + i, cy + j), ()):
                    if math.dist(q, r) <= 20:
                        return r
        pts.setdefault((cx, cy), []).append(q)
        return q

    def edge(u, v, d):
        g.setdefault(u, []).append((v, d))
        g.setdefault(v, []).append((u, d))
    mine = segs.get(net, ())
    taps = [(None, v) for v in vias.get(net, ())] + [(l, e) for l, p, q in mine for e in (p, q)]
    for key in NETS[net]:
        c = pads[key].GetPosition()
        taps.append(("pad" + str(key), (c.x, c.y)))
    for layer, p, q in mine:           # split each segment where a via, another end or a pad centre taps it mid-way
        dx, dy = q[0] - p[0], q[1] - p[1]
        L2 = dx * dx + dy * dy
        cuts = {0.0: p, 1.0: q}
        for l, e in taps:
            if L2 and (l is None or l == layer or str(l).startswith("pad")):
                t = ((e[0] - p[0]) * dx + (e[1] - p[1]) * dy) / L2
                if 0 < t < 1 and ((str(l).startswith("pad") and pads[eval(l[3:])].IsOnLayer(layer) and
                                   pads[eval(l[3:])].HitTest(pcbnew.VECTOR2I(round(p[0] + t * dx), round(p[1] + t * dy)))) or
                                  math.dist(e, (p[0] + t * dx, p[1] + t * dy)) < 50000):
                    cuts[t] = (round(p[0] + t * dx), round(p[1] + t * dy)) if str(l).startswith("pad") else e
        chain = [join(cuts[t]) for t in sorted(cuts)]
        for u, v in zip(chain, chain[1:]):
            edge((layer,) + u, (layer,) + v, T(math.dist(u, v)))
    at = {}
    for node in list(g):
        at.setdefault(node[1:], []).append(node)
    for q, group in at.items():
        for u in group[1:]:
            edge(group[0], u, 0.0)
    for key in NETS[net]:
        pad = pads[key]
        c = pad.GetPosition()
        for node in [n for n in g if n[0] != "pad"]:
            if pad.IsOnLayer(node[0]) and pad.HitTest(pcbnew.VECTOR2I(node[1], node[2])):
                edge(("pad", key), node, T(math.dist((c.x, c.y), node[1:])))
    heap, seen = [(0.0, 0, ("pad", a))], set()
    n = 0
    while heap:
        d, _, u = heapq.heappop(heap)
        if u == ("pad", b):
            return d
        if u in seen:
            continue
        seen.add(u)
        for v, w in g.get(u, ()):
            n += 1
            heapq.heappush(heap, (d + w, n, v))
    return None


def legs(net):
    """(connector-or-hub pad, far pad) of one net"""
    keys = NETS[net]
    conn = sorted(k for k in keys if k[0].startswith("J"))
    other = sorted(k for k in keys if k[0][0] not in "JD")
    if re.match(r"(US[AB]|DS\d)_D[PM]$", net):
        j = conn[0][0]
        row = "B" if int(j[1:]) in D.USB2_FLIP else "A"
        return [(k for k in conn if k[1].startswith(row)).__next__(), other[0]]
    if conn:
        return [conn[0], other[0]]
    assert len(other) == 2, (net, keys)
    return sorted(other, key=lambda k: (k[0][0] != "U", k))


def channels():
    seen = set()
    for name, p, n in D.SS_PAIRS:
        if name.endswith("_M"):
            continue
        m = re.match(r"J\d_TX\d$", name)
        parts = [(p, n)] + ([(p + "_M", n + "_M")] if m else [])
        yield name, "SuperSpeed", parts
    for net in sorted(NETS):
        if re.match(r"(US[AB]|DS\d)_DP$", net):
            yield net[:-3] + " D+/D-", "USB2", [(net, net[:-1] + "M")]


rows = []
for name, kind, parts in channels():
    tot = [0.0, 0.0]
    for pair in parts:
        for k, net in enumerate(pair):
            v = length(net, *legs(net))
            tot[k] = None if v is None or tot[k] is None else tot[k] + v
    open_ = None in tot
    rows.append((name, kind, tot[0], tot[1], None if open_ else abs(tot[0] - tot[1])))
out = ["# T1004625 intra-pair length per channel (measured on the board file)", "",
       f"Budget {BUDGET} mm (AN91378 p.16). Pad to pad, shortest copper path; via barrels not counted. "
       "Geometry measurement, not an electrical measurement.", "",
       "| Channel | Class | P (mm) | N (mm) | Skew (mm) | Within budget |", "|---|---|---|---|---|---|"]
f = lambda v: "open" if v is None else f"{v:.3f}"
for name, kind, a, b, s in rows:
    out.append(f"| {name} | {kind} | {f(a)} | {f(b)} | {f(s)} | {'no (open)' if s is None else 'yes' if s <= BUDGET + 1e-6 else 'NO'} |")
for kind in ("SuperSpeed", "USB2"):
    r = [x for x in rows if x[1] == kind]
    ok = [x for x in r if x[4] is not None]
    out += ["", f"{kind}: {len(ok)} of {len(r)} channels connected, {sum(x[4] > BUDGET + 1e-6 for x in ok)} over {BUDGET} mm, "
            f"worst {max((x[4] for x in ok), default=0):.3f} mm"]
open(f"{HERE}/skew-report.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[-4:]))
