"""Length-match CSI-2 pairs after autorouting by inserting rectangular jogs, clearance-checked.

Targets (SIMS.md): intra-pair <= 0.08 mm, pair-to-clock <= 2.5 mm. Each jog of height h adds 2h.
Only copper length on tracks is counted (not via barrels or package delay).
"""
import math
import re
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I

CLR = 0.13


def pt_seg(px, py, a):
    x1, y1, x2, y2 = a
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    t = 0 if l2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def seg_seg(a, b):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    p1, p2, p3, p4 = a[:2], a[2:], b[:2], b[2:]
    if o(p1, p2, p3) * o(p1, p2, p4) < 0 and o(p3, p4, p1) * o(p3, p4, p2) < 0:
        return 0
    return min(pt_seg(*p1, b), pt_seg(*p2, b), pt_seg(*p3, a), pt_seg(*p4, a))


def tune(bd, W, H):
    obstacles = []   # (layer or None, net, segment, half width)
    for t in bd.GetTracks():
        a, b = t.GetStart(), t.GetEnd()
        if isinstance(t, pcbnew.PCB_VIA):
            obstacles.append((None, t.GetNetname(), (ToMM(a.x), ToMM(a.y)) * 2, ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, t))
        else:
            obstacles.append((t.GetLayer(), t.GetNetname(), (ToMM(a.x), ToMM(a.y), ToMM(b.x), ToMM(b.y)), ToMM(t.GetWidth()) / 2, t))
    pads = []
    for fp in bd.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            box = (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
            layers = None if p.HasDrilledHole() else (pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
            pads.append((layers, p.GetNetname(), box))

    def free(seg, layer, net, half, own):
        for x, y in (seg[:2], seg[2:]):
            if not (0.6 < x < W - 0.6 and 0.6 < y < H - 0.6):
                return False
        for lay, n, s, hw, obj in obstacles:
            if lay is not None and lay != layer:
                continue
            if obj is own:
                continue
            need = half + hw + CLR
            if n == net:
                continue
            if seg_seg(seg, s) < need:
                return False
        for lay, n, (l, t, r, b) in pads:
            if (lay is not None and lay != layer) or n == net:
                continue
            need = half + CLR
            edges = ((l, t, r, t), (r, t, r, b), (r, b, l, b), (l, b, l, t))
            if min(seg_seg(seg, e) for e in edges) < need or (l <= seg[0] <= r and t <= seg[1] <= b):
                return False
        return True

    def length(net):
        return sum(ToMM(t.GetLength()) for t in bd.GetTracks() if t.GetNetname() == net and not isinstance(t, pcbnew.PCB_VIA))

    def extend(net, extra):
        added = 0.0
        for _ in range(150):
            need = extra - added
            if need <= 0.03:
                break
            segs = sorted((t for t in bd.GetTracks() if t.GetNetname() == net and not isinstance(t, pcbnew.PCB_VIA)
                           and ToMM(t.GetLength()) > 0.8), key=lambda t: -t.GetLength())
            done = False
            for hmax in (min(need / 2, 2.5), min(need / 2, 1.2), min(need / 2, 0.6), min(need / 2, 0.25)):
                for t in segs:
                    a, b = t.GetStart(), t.GetEnd()
                    ax, ay, bx, by = ToMM(a.x), ToMM(a.y), ToMM(b.x), ToMM(b.y)
                    L = math.hypot(bx - ax, by - ay)
                    ux, uy = (bx - ax) / L, (by - ay) / L
                    wid = min(0.7, L - 0.4)
                    half = ToMM(t.GetWidth()) / 2
                    k = 0.2
                    while k + wid <= L - 0.19 and not done:
                        for side in (1, -1):
                            nx, ny = -uy * side * hmax, ux * side * hmax
                            p0 = (ax + ux * k, ay + uy * k)
                            p3 = (ax + ux * (k + wid), ay + uy * (k + wid))
                            p1 = (p0[0] + nx, p0[1] + ny)
                            p2 = (p3[0] + nx, p3[1] + ny)
                            new = [(*p0, *p1), (*p1, *p2), (*p2, *p3)]
                            if all(free(s, t.GetLayer(), net, half, t) for s in new):
                                pts = [(ax, ay), p0, p1, p2, p3, (bx, by)]
                                obstacles[:] = [o for o in obstacles if o[4] is not t]
                                layer, width, ni = t.GetLayer(), t.GetWidth(), t.GetNet()
                                bd.Remove(t)
                                for q, r in zip(pts, pts[1:]):
                                    n = pcbnew.PCB_TRACK(bd)
                                    n.SetStart(VECTOR2I(FromMM(q[0]), FromMM(q[1])))
                                    n.SetEnd(VECTOR2I(FromMM(r[0]), FromMM(r[1])))
                                    n.SetLayer(layer); n.SetWidth(width); n.SetNet(ni)
                                    bd.Add(n)
                                    obstacles.append((layer, net, (*q, *r), half, n))
                                added += 2 * hmax
                                done = True
                                break
                        k += 0.25
                    if done:
                        break
                if done:
                    break
            if not done:
                break
        return added

    pairs = sorted({t.GetNetname()[:-2] for t in bd.GetTracks() if t.GetNetname().startswith("CSI") and t.GetNetname().endswith(("_P", "_N"))})
    groups = {}
    for p in pairs:
        groups.setdefault(p.split("_")[0], []).append(p)
    result = {}
    for g, pl in groups.items():
        # pull all pairs of a port up to the longest pair, then match within each pair
        target = max(max(length(p + "_P"), length(p + "_N")) for p in pl)
        for p in pl:
            longest = max(length(p + "_P"), length(p + "_N"))
            if target - longest > 1.5:
                for s in ("_P", "_N"):
                    extend(p + s, target - 1.0 - length(p + s))
        for p in pl:
            lp, ln = length(p + "_P"), length(p + "_N")
            short = p + ("_P" if lp < ln else "_N")
            if abs(lp - ln) > 0.05:
                extend(short, abs(lp - ln))
        worst_intra = max(abs(length(p + "_P") - length(p + "_N")) for p in pl)
        means = {p: (length(p + "_P") + length(p + "_N")) / 2 for p in pl}
        clk = means.get(g + "_CLK", 0)
        result[g] = dict(worst_intra_pair_mm=round(worst_intra, 3),
                         worst_pair_to_clock_mm=round(max(abs(v - clk) for v in means.values()), 2),
                         mean_len_mm={p: round(v, 2) for p, v in means.items()})
    return result


def fanout(bd, W, H, nets):
    """Pre-route: short stub + via from every SMD pad of a plane net, so planes connect them."""
    nets = set(nets)
    pads = []
    for fp in bd.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            pads.append((p, p.GetNetname(), (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())),
                         fp))
    vias, stubs = [], []
    vr, vd = 0.25, 0.25

    def rect_dist(x, y, box):
        l, t, r, b = box
        return math.hypot(max(l - x, 0, x - r), max(t - y, 0, y - b))

    def seg_rect(seg, box):
        l, t, r, b = box
        if l <= seg[0] <= r and t <= seg[1] <= b:
            return 0
        return min(seg_seg(seg, e) for e in ((l, t, r, t), (r, t, r, b), (r, b, l, b), (l, b, l, t)))

    ok = fail = 0
    for p, net, box, fp in pads:
        if net not in nets or p.HasDrilledHole() or not p.GetNumber():
            continue
        l, t, r, b = box
        if re.match(r"^U[123]0$", fp.GetReference()):   # UB954 GND pins tie inward to the exposed pad
            continue
        if (r - l) * (b - t) > 6:          # exposed pads already carry thermal vias
            continue
        layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        cx, cy = (l + r) / 2, (t + b) / 2
        c = fp.GetPosition()
        base = math.atan2(cy - ToMM(c.y), cx - ToMM(c.x))
        half = min(0.125, min(r - l, b - t) / 2)
        found = None
        for dist in (0.2, 0.35, 0.55, 0.8, 1.2, 1.7):
            for k in range(16):
                a = base + (k + 1) // 2 * math.pi / 8 * (1 if k % 2 else -1)
                dx, dy = math.cos(a), math.sin(a)
                reach = min((r - l) / 2 / max(abs(dx), 1e-9), (b - t) / 2 / max(abs(dy), 1e-9))
                x, y = cx + dx * (reach + vr + dist - 0.1), cy + dy * (reach + vr + dist - 0.1)
                if not (0.9 < x < W - 0.9 and 0.9 < y < H - 0.9):
                    continue
                seg = (cx, cy, x, y)
                bad = False
                for q, qn, qbox, _ in pads:
                    if q.HasDrilledHole():
                        if rect_dist(x, y, qbox) < vr + 0.25:
                            bad = True
                    elif rect_dist(x, y, qbox) < vr + 0.15:       # no via-in-pad, any side
                        bad = True
                    if not bad and qn != net and (q.HasDrilledHole() or q.IsOnLayer(layer)) and seg_rect(seg, qbox) < half + CLR:
                        bad = True
                    if bad:
                        break
                if bad:
                    continue
                for vx, vy, vn in vias:
                    if math.hypot(x - vx, y - vy) < 2 * vr + (0.15 if vn != net else 0.05):
                        bad = True
                        break
                    if vn != net and pt_seg(vx, vy, seg) < vr + half + CLR:
                        bad = True
                        break
                for s, sn, slay in stubs:
                    if bad:
                        break
                    if sn != net and (pt_seg(x, y, s) < vr + 0.125 + CLR or (slay == layer and seg_seg(seg, s) < half + 0.125 + CLR)):
                        bad = True
                if not bad:
                    found = (x, y, seg)
                    break
            if found:
                break
        if not found:
            fail += 1
            continue
        x, y, seg = found
        v = pcbnew.PCB_VIA(bd)
        v.SetPosition(VECTOR2I(FromMM(x), FromMM(y)))
        v.SetDrill(FromMM(vd)); v.SetWidth(FromMM(2 * vr)); v.SetNet(p.GetNet())
        bd.Add(v)
        tr = pcbnew.PCB_TRACK(bd)
        tr.SetStart(p.GetPosition()); tr.SetEnd(VECTOR2I(FromMM(x), FromMM(y)))
        tr.SetLayer(layer); tr.SetWidth(FromMM(2 * half)); tr.SetNet(p.GetNet())
        bd.Add(tr)
        vias.append((x, y, net)); stubs.append((seg, net, layer))
        ok += 1
    return ok, fail
