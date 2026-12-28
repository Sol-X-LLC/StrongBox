#!/usr/bin/env python3
"""End-to-end intra-pair length per differential channel, measured on the board file (pad to pad,
shortest copper path, flow-through ESD segment and AC-cap split included, via barrels not counted).
usage: skew_report.py [board.kicad_pcb]   (needs pcbnew; writes skew-report.md beside the design)
tune_skew.py imports the same measurement, so what is tuned is what is reported."""
import heapq, math, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pcbnew
import design as D

BUDGET = 0.12
T = pcbnew.ToMM
pads, segs, vias, NETS = {}, {}, {}, D.nets()     # segs[net] = [(layer id, p, q, width)] in board units


def load(board):
    pads.clear(), segs.clear(), vias.clear()
    for f in board.GetFootprints():
        for p in f.Pads():
            pads.setdefault((f.GetReference(), p.GetNumber()), p)
    for t in board.GetTracks():
        a, b = t.GetStart(), t.GetEnd()
        if t.GetClass() == "PCB_VIA":
            vias.setdefault(t.GetNetname(), []).append((a.x, a.y))
        else:
            segs.setdefault(t.GetNetname(), []).append((t.GetLayer(), (a.x, a.y), (b.x, b.y), t.GetWidth()))


def length(net, a, b, path=None):
    """shortest copper path from pad a to pad b of a net, mm (None = open). path: list that receives its edges"""
    mine = segs.get(net, ())
    g = {}

    def edge(u, v, d):
        g.setdefault(u, []).append((v, d))
        g.setdefault(v, []).append((u, d))
    ends = [(l, e, w) for l, p, q, w in mine for e in (p, q)]
    netpads = [pads[k] for k in NETS[net]]
    for layer, p, q, w in mine:          # split each segment wherever other copper of the net touches it
        dx, dy = q[0] - p[0], q[1] - p[1]
        L2 = dx * dx + dy * dy
        cuts = {0.0: [], 1.0: []}
        proj = lambda e: max(0.0, min(1.0, ((e[0] - p[0]) * dx + (e[1] - p[1]) * dy) / L2)) if L2 else 0.0
        at = lambda t: (round(p[0] + t * dx), round(p[1] + t * dy))
        for l, e, w2 in ends:
            if l == layer:
                t = proj(e)
                if math.dist(e, at(t)) <= min(0.45 * max(w, w2), 63000):   # 63 um: what 0.45 x width was at 0.14 mm tracks
                    cuts.setdefault(t, []).append((layer,) + e)
        for v in vias.get(net, ()):
            t = proj(v)
            if math.dist(v, at(t)) <= 150000:
                cuts.setdefault(t, []).append(("via",) + v)
        for k, pad in zip(NETS[net], netpads):
            if pad.IsOnLayer(layer):
                c = pad.GetPosition()
                t = proj((c.x, c.y))
                if pad.HitTest(pcbnew.VECTOR2I(*at(t))):
                    cuts.setdefault(t, []).append(("pad", k))
        order = sorted(cuts)
        for t in order:
            node = ("cut", layer) + at(t)
            g.setdefault(node, [])
            for other in cuts[t]:
                if other[0] == "pad":
                    c = pads[other[1]].GetPosition()
                    edge(node, other, T(math.dist((c.x, c.y), at(t))))
                elif other[0] == "via":
                    edge(node, other, T(math.dist(other[1:], at(t))))
                else:
                    edge(node, ("cut",) + other, T(math.dist(other[1:], at(t))))
        for s, t in zip(order, order[1:]):
            edge(("cut", layer) + at(s), ("cut", layer) + at(t), T(math.dist(at(s), at(t))))
    heap, seen, n, prev = [(0.0, 0, ("pad", a), None)], set(), 0, {}
    while heap:
        d, _, u, par = heapq.heappop(heap)
        if u in seen:
            continue
        seen.add(u)
        prev[u] = par
        if u == ("pad", b):
            while path is not None and prev[u] is not None:
                path.insert(0, (prev[u], u))
                u = prev[u]
            return d
        for v, w in g.get(u, ()):
            n += 1
            heapq.heappush(heap, (d + w, n, v, u))
    return None


def legs(net):
    """(connector-or-hub pad, far pad) of one net"""
    keys = NETS[net]
    conn = sorted(k for k in keys if k[0].startswith("J"))
    other = sorted(k for k in keys if k[0][0] not in "JD")
    if conn:
        return [conn[0], other[0]]
    assert len(other) == 2, (net, keys)
    return sorted(other, key=lambda k: (k[0][0] != "U", k))


def channels():
    for name, p, n in D.SS_PAIRS:
        if name.endswith("_M"):
            continue
        m = re.match(r"J\d_TX\d$", name)
        yield name, "SuperSpeed", [(p, n)] + ([(p + "_M", n + "_M")] if m else [])
    for net in sorted(NETS):
        if re.match(r"(US[AB]|DS\d)_DP$", net):
            for row in "AB":                 # one channel per plug orientation
                yield f"{net[:-3]} D+/D- (row {row})", "USB2", [(net, net[:-1] + "M")]


def totals(name, kind, parts):
    """[P length, N length] of a channel, None where open. USB2: to the receptacle row named in the channel
    (A6/A7 or B6/B7): each plug orientation uses one of the two."""
    if kind == "USB2":
        row, v = name[-2], []
        for net in parts[0]:
            j = sorted(k for k in NETS[net] if k[0].startswith("J") and k[1].startswith(row))[0]
            hub = next(k for k in NETS[net] if k[0] in ("U1", "U2"))
            v.append(length(net, j, hub))
        return v
    tot = [0.0, 0.0]
    for pair in parts:
        for k, net in enumerate(pair):
            v = length(net, *legs(net))
            tot[k] = None if v is None or tot[k] is None else tot[k] + v
    return tot


def coupled(p, n):
    """share of the P copper (sampled every 0.2 mm) with N copper on the same layer within 0.26 mm edge to edge (0.4 mm centre to centre at 0.14 mm tracks)"""
    hit = total = 0
    for layer, a, b, w1 in segs.get(p, ()):
        m = max(1, int(T(math.dist(a, b)) / 0.2))
        for i in range(m):
            q = (a[0] + (b[0] - a[0]) * (i + 0.5) / m, a[1] + (b[1] - a[1]) * (i + 0.5) / m)
            total += T(math.dist(a, b)) / m
            for l2, c, d, w2 in segs.get(n, ()):
                if l2 != layer:
                    continue
                dx, dy = d[0] - c[0], d[1] - c[1]
                L2 = dx * dx + dy * dy
                t = max(0, min(1, ((q[0] - c[0]) * dx + (q[1] - c[1]) * dy) / L2)) if L2 else 0
                if math.dist(q, (c[0] + t * dx, c[1] + t * dy)) <= (w1 + w2) / 2 + 260000:
                    hit += T(math.dist(a, b)) / m
                    break
    return hit, total


def main():
    load(pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/T1004625-Orin-Camera-Connection.kicad_pcb"))
    rows = []
    for name, kind, parts in channels():
        tot = totals(name, kind, parts)
        open_ = None in tot
        c = [coupled(*pair) for pair in parts]
        frac = sum(h for h, _ in c) / max(1e-9, sum(t for _, t in c))
        rows.append((name, kind, tot[0], tot[1], None if open_ else abs(tot[0] - tot[1]), frac))
    out = ["# T1004625 intra-pair length per channel (measured on the board file)", "",
           f"Budget {BUDGET} mm (AN91378 p.16). Pad to pad, shortest copper path; via barrels not counted. "
           "Geometry measurement, not an electrical measurement.", "",
           "Coupled = share of P copper with N copper beside it on the same layer (edges within 0.26 mm). Low values mean the "
           "pair is not a controlled 90 ohm differential pair over that part of its length.", "",
           "| Channel | Class | P (mm) | N (mm) | Skew (mm) | Within budget | Coupled |", "|---|---|---|---|---|---|---|"]
    f = lambda v: "open" if v is None else f"{v:.3f}"
    for name, kind, a, b, s, frac in rows:
        out.append(f"| {name} | {kind} | {f(a)} | {f(b)} | {f(s)} | "
                   f"{'no (open)' if s is None else 'yes' if s <= BUDGET + 1e-6 else 'NO'} | {frac:.0%} |")
    for kind in ("SuperSpeed", "USB2"):
        r = [x for x in rows if x[1] == kind]
        ok = [x for x in r if x[4] is not None]
        out += ["", f"{kind}: {len(ok)} of {len(r)} channels connected, {sum(x[4] > BUDGET + 1e-6 for x in ok)} over {BUDGET} mm, "
                f"worst {max((x[4] for x in ok), default=0):.3f} mm; {sum(x[5] < 0.5 for x in r)} coupled over less than half their length"]
    open(f"{HERE}/skew-report.md", "w").write("\n".join(out) + "\n")
    print("\n".join(out[-4:]))


if __name__ == "__main__":
    main()
