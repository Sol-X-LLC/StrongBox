#!/usr/bin/env python3
"""Route the generated board and save the copper to routes.json.

1. SuperSpeed pairs: coupled A* router at the solved width/gap.
2. Plane fanout: a via at (BGA) or next to every power/ground pad.
3. Everything else: Freerouting (headless), then import the session.
generate_kicad.py replays routes.json, so regeneration stays deterministic.

usage: route.py [freerouting.jar] [passes]
"""
import heapq, json, math, os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(HERE, "routes.json")):
    os.remove(os.path.join(HERE, "routes.json"))
import design as D
import generate_kicad as G

W = G.GEO["outer"]["width_mm"]
GAP = G.GEO["outer"]["gap_mm"]
PITCH = W + GAP          # centre to centre
CLR = 0.092              # copper clearance used by the pair router
RES = 0.1                # search grid
VIA, DRILL = 0.4, 0.2
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
NL = 2                   # pair router layers: F.Cu, B.Cu
LNAME = ["F.Cu", "B.Cu"]


def T(v):
    return pcbnew.ToMM(v)


# ------------------------------------------------------------ geometry
def seg_pt(a, b, p):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def seg_seg(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0:
        return 0.0
    return min(seg_pt(a, b, c), seg_pt(a, b, d), seg_pt(c, d, a), seg_pt(c, d, b))


class Item:
    """Copper obstacle: rectangle (x0,y0,x1,y1), capsule (a,b,r) or disc."""

    def __init__(self, net, layers, rect=None, seg=None, r=0.0):
        self.net, self.layers, self.rect, self.seg, self.r = net, layers, rect, seg, r
        if rect:
            self.bb = rect
        else:
            (ax, ay), (bx, by) = seg
            self.bb = (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)

    def dist_pt(self, p):
        if self.rect:
            x0, y0, x1, y1 = self.rect
            return math.hypot(max(x0 - p[0], 0, p[0] - x1), max(y0 - p[1], 0, p[1] - y1))
        return seg_pt(self.seg[0], self.seg[1], p) - self.r

    def dist_seg(self, a, b):
        if self.rect:
            x0, y0, x1, y1 = self.rect
            if x0 <= a[0] <= x1 and y0 <= a[1] <= y1:
                return 0.0
            c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            return min(seg_seg(a, b, c[i], c[(i + 1) % 4]) for i in range(4))
        return seg_seg(a, b, self.seg[0], self.seg[1]) - self.r


class World:
    def __init__(self, board):
        self.items = []
        self.buckets = {}
        for f in board.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                layers = tuple(i for i, l in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)) if p.IsOnLayer(l))
                self.add(Item(p.GetNetname() or "?", layers,
                              rect=(T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))))

    def add_keepouts(self, board):
        zones = list(board.Zones())
        for f in board.GetFootprints():
            zones += list(f.Zones())
        for z in zones:
            if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                bb = z.GetBoundingBox()
                layers = tuple(i for i, l in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)) if z.IsOnLayer(l))
                self.add(Item("?keepout", layers, rect=(T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))))

    def add(self, it):
        self.items.append(it)
        x0, y0, x1, y1 = it.bb
        for i in range(int((x0 - 1) // 4), int((x1 + 1) // 4) + 1):
            for j in range(int((y0 - 1) // 4), int((y1 + 1) // 4) + 1):
                self.buckets.setdefault((i, j), []).append(it)

    def near(self, x0, y0, x1, y1):
        seen, out = set(), []
        for i in range(int(x0 // 4), int(x1 // 4) + 1):
            for j in range(int(y0 // 4), int(y1 // 4) + 1):
                for it in self.buckets.get((i, j), ()):
                    if id(it) not in seen:
                        seen.add(id(it))
                        out.append(it)
        return out

    def clear_seg(self, a, b, half, layer, own):
        m = half + CLR
        if min(a[0], b[0]) - half < 0.3 or max(a[0], b[0]) + half > G.BW - 0.3 or \
           min(a[1], b[1]) - half < 0.3 or max(a[1], b[1]) + half > G.BH - 0.3:
            return False
        for it in self.near(min(a[0], b[0]) - m, min(a[1], b[1]) - m, max(a[0], b[0]) + m, max(a[1], b[1]) + m):
            if it.net not in own and layer in it.layers and it.dist_seg(a, b) < m - 1e-4:
                return False
        return True

    def clear_via(self, p, own):
        m = VIA / 2 + CLR
        if not (0.6 < p[0] < G.BW - 0.6 and 0.6 < p[1] < G.BH - 0.6):
            return False
        return all(it.net in own or it.dist_pt(p) >= m - 1e-4 for it in self.near(p[0] - m, p[1] - m, p[0] + m, p[1] + m))


# ------------------------------------------------------------ pair router
def add45(path, a, b):
    """append a -> b using one axis-aligned and one 45 degree piece"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = min(abs(dx), abs(dy))
    mid = (b[0] - math.copysign(d, dx), b[1] - math.copysign(d, dy))
    for p in (mid, b):
        if math.dist(path[-1], p) > 1e-3:
            path.append(p)


class End:
    def __init__(self, layer, s, d, pathP, pathN, vias, side, cost):
        self.layer, self.s, self.d, self.pathP, self.pathN = layer, s, d, pathP, pathN
        self.vias, self.side, self.cost = vias, side, cost


def ends_for(world, pp, pn, netP, netN, bga, flip):
    """Candidate breakouts for one end. pp/pn are pad centres, flip = arriving."""
    own = (netP, netN)
    m = ((pp[0] + pn[0]) / 2, (pp[1] + pn[1]) / 2)
    ax, ay = pp[0] - pn[0], pp[1] - pn[1]
    al = math.hypot(ax, ay)
    out = []
    starts = [(0, pp, pn, [], 0.0)]
    if bga:
        if world.clear_via(pp, own) and world.clear_via(pn, own):
            starts.append((1, pp, pn, [(netP, pp), (netN, pn)], 3.0))
    else:
        # via pair beside the pads, on either side across the pad axis
        for sgn in (1, -1):
            for off in (0.75, 1.1, 1.5):
                nx, ny = -ay / al * sgn, ax / al * sgn
                grow = max(0.0, (0.5 - al) / 2)
                vp = (pp[0] + nx * off + ax / al * grow, pp[1] + ny * off + ay / al * grow)
                vn = (pn[0] + nx * off - ax / al * grow, pn[1] + ny * off - ay / al * grow)
                if not (world.clear_via(vp, own) and world.clear_via(vn, own)):
                    continue
                fp, fn = [pp], [pn]
                add45(fp, pp, vp)
                add45(fn, pn, vn)
                ok = all(world.clear_seg(p[i], p[i + 1], W / 2, 0, (net,)) for p, net in ((fp, netP), (fn, netN))
                         for i in range(len(p) - 1))
                if ok:
                    starts.append((1, vp, vn, [(netP, vp), (netN, vn), ("fP", fp), ("fN", fn)], 3.0 + off))
                    break
    for layer, qp, qn, vias, cost in starts:
        mm_ = ((qp[0] + qn[0]) / 2, (qp[1] + qn[1]) / 2)
        for k, (dx, dy) in enumerate(DIRS):
            n = math.hypot(dx, dy)
            u = (dx / n, dy / n)
            perp = abs(u[0] * ax + u[1] * ay) / al
            if perp > 0.75:
                continue
            left = (-u[1], u[0])
            # which side of the travel direction is P on?
            side = 1 if (qp[0] - qn[0]) * left[0] + (qp[1] - qn[1]) * left[1] > 0 else -1
            if abs((qp[0] - qn[0]) * left[0] + (qp[1] - qn[1]) * left[1]) < 0.05:
                continue
            for L in (0.55, 0.8, 1.2, 1.8):
                s = (round((mm_[0] + u[0] * L) / RES) * RES, round((mm_[1] + u[1] * L) / RES) * RES)
                paths = []
                ok = True
                for q, sg, net in ((qp, side, netP), (qn, -side, netN)):
                    tgt = (s[0] + left[0] * sg * PITCH / 2, s[1] + left[1] * sg * PITCH / 2)
                    lead = max(0.0, L - 0.35)
                    path = [q]
                    w1 = (q[0] + u[0] * min(0.2, lead), q[1] + u[1] * min(0.2, lead))
                    if math.dist(q, w1) > 1e-3:
                        path.append(w1)
                    add45(path, path[-1], tgt)
                    for i in range(len(path) - 1):
                        if not world.clear_seg(path[i], path[i + 1], W / 2, layer, (net,)):
                            ok = False
                            break
                    paths.append(path)
                if not ok:
                    continue
                if min(seg_seg(paths[0][i], paths[0][i + 1], paths[1][j], paths[1][j + 1])
                       for i in range(len(paths[0]) - 1) for j in range(len(paths[1]) - 1)) < W + CLR - 1e-4:
                    continue
                if not world.clear_seg(s, s, PITCH / 2 + W / 2, layer, own):
                    continue
                d = (k + 4) % 8 if flip else k
                sd = -side if flip else side      # expressed in travel direction
                out.append(End(layer, s, d, paths[0], paths[1], vias, sd, cost + L))
    return out


def astar(world, own, starts, goals, window, limit=700000):
    half = PITCH / 2 + W / 2
    x0, y0, x1, y1 = window
    cache = {}

    def free(layer, ix, iy):
        key = (layer, ix, iy)
        v = cache.get(key)
        if v is None:
            p = (ix * RES, iy * RES)
            v = cache[key] = (x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and world.clear_seg(p, p, half + 0.008, layer, own))
        return v

    goal = {}
    for e in goals:
        goal.setdefault((e.layer, round(e.s[0] / RES), round(e.s[1] / RES), e.d), e)
    gpts = list({(k[0], k[1], k[2]) for k in goal})

    def h(layer, ix, iy):
        best = 1e9
        for gl, gx, gy in gpts:
            if gl != layer:
                continue
            dx, dy = abs(gx - ix), abs(gy - iy)
            best = min(best, dx + dy - 0.586 * min(dx, dy))
        return best

    heap, parent, cost = [], {}, {}
    for e in starts:
        st = (e.layer, round(e.s[0] / RES), round(e.s[1] / RES), e.d)
        g = e.cost / RES
        if st not in cost or g < cost[st]:
            cost[st], parent[st] = g, ("start", e)
            heapq.heappush(heap, (g + h(st[0], st[1], st[2]), g, st, 0))
    n = 0
    while heap and n < limit:
        _, g, st, run = heapq.heappop(heap)
        if g > cost[st]:
            continue
        n += 1
        e = goal.get(st)
        if e is not None and parent[st][0] != "start":
            path = []
            cur = st
            while parent[cur][0] != "start":
                path.append((cur[1] * RES, cur[2] * RES))
                cur = parent[cur]
            path.append((cur[1] * RES, cur[2] * RES))
            return parent[cur][1], e, path[::-1]
        layer, ix, iy, d = st
        for turn in (0, 1, -1):
            if turn and run < 4:
                continue
            nd = (d + turn) % 8
            dx, dy = DIRS[nd]
            nx, ny = ix + dx, iy + dy
            if not free(layer, nx, ny):
                continue
            ns = (layer, nx, ny, nd)
            ng = g + (1.414 if dx and dy else 1.0) + (6 if turn else 0)
            if ng < cost.get(ns, 1e18):
                cost[ns], parent[ns] = ng, st
                heapq.heappush(heap, (ng + 1.12 * h(layer, nx, ny), ng, ns, 0 if turn else run + 1))
    return None


def offset(path, dist):
    """offset a polyline to the left by dist with mitred joints"""
    pts = [path[0]]
    for i in range(1, len(path) - 1):
        a, b, c = path[i - 1], path[i], path[i + 1]
        u = (b[0] - a[0], b[1] - a[1])
        v = (c[0] - b[0], c[1] - b[1])
        if abs(u[0] * v[1] - u[1] * v[0]) > 1e-9:
            pts.append(b)
    pts.append(path[-1])
    lines = []
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * dist, (b[0] - a[0]) / L * dist)
        lines.append(((a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])))
    out = [lines[0][0]]
    for (a, b), (c, d) in zip(lines, lines[1:]):
        r = (b[0] - a[0], b[1] - a[1])
        s = (d[0] - c[0], d[1] - c[1])
        den = r[0] * s[1] - r[1] * s[0]
        t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
        out.append((a[0] + t * r[0], a[1] + t * r[1]))
    out.append(lines[-1][1])
    return out


def length(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def match(world, short, other, need, layer, net):
    """add one trapezoidal bump of extra length `need` to the shorter trace"""
    order = sorted(range(len(short) - 1), key=lambda i: -math.dist(short[i], short[i + 1]))
    h = need / (2 * (math.sqrt(2) - 1))
    for i in order:
        a, b = short[i], short[i + 1]
        L = math.dist(a, b)
        top = max(0.2, 2 * W)
        if L < 2 * h + top + 0.1:
            continue
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        for sgn in (1, -1):
            n = (-u[1] * sgn, u[0] * sgn)

            def at(t, up):
                return (a[0] + u[0] * t + n[0] * up, a[1] + u[1] * t + n[1] * up)
            t0 = (L - 2 * h - top) / 2
            bump = [at(t0, 0), at(t0 + h, h), at(t0 + h + top, h), at(t0 + 2 * h + top, 0)]
            ok = all(world.clear_seg(bump[k], bump[k + 1], W / 2, layer, (net,)) for k in range(3))
            apex = at(t0 + h + top / 2, h)
            if ok and min(seg_pt(x, y, apex) for x, y in zip(other, other[1:])) > \
                    min(seg_pt(x, y, at(t0 + h + top / 2, 0)) for x, y in zip(other, other[1:])):
                return short[:i + 1] + bump + short[i + 1:]
    return None


class Router:
    def __init__(self, board):
        self.board = board
        self.world = World(board)
        self.world.add_keepouts(board)
        self.tracks = []     # [layer, net, x1,y1,x2,y2,w] in nm
        self.vias = []
        self.pads = {}
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.GetNumber():
                    c = p.GetPosition()
                    self.pads[(f.GetReference(), p.GetNumber())] = (T(c.x), T(c.y))

    def track(self, path, layer, net, w):
        for a, b in zip(path, path[1:]):
            if math.dist(a, b) < 1e-3:
                continue
            self.tracks.append([LNAME[layer], net, G.mm(a[0]), G.mm(a[1]), G.mm(b[0]), G.mm(b[1]), G.mm(w)])
            self.world.add(Item(net, (layer,), seg=(a, b), r=w / 2))

    def via(self, p, net):
        self.vias.append([net, G.mm(p[0]), G.mm(p[1]), G.mm(VIA), G.mm(DRILL)])
        self.world.add(Item(net, (0, 1), seg=(p, p), r=VIA / 2))

    def self_clear(self, r, swap, side, netP, netN, pa, pb, nb):
        """P copper (tracks and vias) must clear N copper of the same pair, and each leg itself must not fold"""
        ea, eb, mid = r
        cp, cn = offset(mid, side * PITCH / 2), offset(mid, -side * PITCH / 2)
        tailX, tailY = (eb.pathN, eb.pathP) if swap else (eb.pathP, eb.pathN)
        legs = [ea.pathP + cp[1:-1] + tailX[::-1], ea.pathN + cn[1:-1] + tailY[::-1]]
        vias = [[], []]
        for end, is_b in ((ea, False), (eb, True)):
            for k, v in end.vias:
                leg = 0 if k in (netP, "fP") else 1
                if swap and is_b:
                    leg = 1 - leg
                if k in ("fP", "fN"):
                    continue
                vias[leg].append(v)
        stubs = [[], []]
        for end, is_b in ((ea, False), (eb, True)):
            for k, v in end.vias:
                if k in ("fP", "fN"):
                    leg = 0 if k == "fP" else 1
                    if swap and is_b:
                        leg = 1 - leg
                    stubs[leg] += list(zip(v, v[1:]))
        segs = [[(a, b) for a, b in zip(l, l[1:]) if math.dist(a, b) > 1e-3] for l in legs]
        tm = W + CLR - 2e-3
        for (a, b) in segs[0]:
            if any(seg_seg(a, b, c, d) < tm for c, d in segs[1]):
                return False
        for i in (0, 1):
            j = 1 - i
            for v in vias[i]:
                if any(seg_pt(c, d, v) < VIA / 2 + W / 2 + CLR - 2e-3 for c, d in segs[j] + stubs[j]):
                    return False
                if any(math.dist(v, w) < VIA + CLR - 2e-3 for w in vias[j]):
                    return False
        return True

    def route_pair(self, name, netP, netN, nets):
        def rank(t):
            r = t[0]
            return (0 if r.startswith("UM") else 1 if r in ("U1", "U2") else 2 if r.startswith("J") else 3, r, t[1])
        lp_, ln_ = sorted(nets[netP], key=rank), sorted(nets[netN], key=rank)
        if len(lp_) != 2 or len(ln_) != 2:
            return dict(pair=name, ok=False, why=f"{len(lp_)} endpoints")
        pa, pb, na, nb = lp_[0], lp_[1], ln_[0], ln_[1]
        refs = (pa[0], pb[0])
        A, B = (self.pads[pa], self.pads[na]), (self.pads[pb], self.pads[nb])
        own = (netP, netN)
        sa = ends_for(self.world, A[0], A[1], netP, netN, refs[0] in ("U1", "U2"), False)
        sb = ends_for(self.world, B[0], B[1], netP, netN, refs[1] in ("U1", "U2"), True)
        if not sa or not sb:
            return dict(pair=name, ok=False, why=f"no breakout at {refs[0] if not sa else refs[1]}")
        xs, ys = [p[0] for p in A + B], [p[1] for p in A + B]
        best = None
        for margin in (6, 16):
            window = (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
            for swap in (False, True):
                for side in (1, -1):
                    s1 = [e for e in sa if e.side == side]
                    g1 = [e for e in sb if e.side == (-side if swap else side)]
                    if not s1 or not g1:
                        continue
                    r = astar(self.world, own, s1, g1, window)
                    if r:
                        c = length(r[2]) + r[0].cost + r[1].cost
                        if (best is None or c < best[0]) and self.self_clear(r, swap, side, netP, netN, pa, pb, nb):
                            best = (c, r, swap, side)
                if best:
                    break
            if best:
                break
        if not best:
            return dict(pair=name, ok=False, why="no path")
        _, (ea, eb, mid), swap, side = best
        layer = ea.layer
        cp = offset(mid, side * PITCH / 2)
        cn = offset(mid, -side * PITCH / 2)
        # trace X starts on end A's P pad; when swapped it lands on end B's N pad
        tailX, tailY = (eb.pathN, eb.pathP) if swap else (eb.pathP, eb.pathN)
        at_a = swap and pb[0] != nb[0]          # exchange the pins at end A instead
        nx_, ny_ = (netN, netP) if at_a else (netP, netN)
        fullX = ea.pathP + cp[1:-1] + tailX[::-1]
        fullY = ea.pathN + cn[1:-1] + tailY[::-1]
        fullP, fullN = (fullY, fullX) if at_a else (fullX, fullY)
        # pre-via segments count toward length
        extra = {netP: 0.0, netN: 0.0}
        for end, is_b in ((ea, False), (eb, True)):
            for k, v in end.vias:
                net = netP if k in (netP, "fP") else netN          # pad it starts on
                exchanged = swap and (at_a != is_b)
                if exchanged:
                    net = netN if net == netP else netP
                if k in ("fP", "fN"):
                    self.track(v, 0, net, W)
                    extra[net] += length(v)
                else:
                    self.via(v, net)
        lp, ln = length(fullP) + extra[netP], length(fullN) + extra[netN]
        delta = lp - ln
        if abs(delta) > 0.1:
            if delta < 0:
                new = match(self.world, fullP, fullN, -delta, layer, netP)
                fullP = new or fullP
            else:
                new = match(self.world, fullN, fullP, delta, layer, netN)
                fullN = new or fullN
        lp, ln = length(fullP) + extra[netP], length(fullN) + extra[netN]
        self.track(fullP, layer, netP, W)
        self.track(fullN, layer, netN, W)
        info = dict(pair=name, ok=True, layer=LNAME[layer], len_p=round(lp, 3), len_n=round(ln, 3),
                    skew=round(abs(lp - ln), 3), swapped=swap, coupled_mm=round(length(mid), 2))
        if swap:
            info["swap"] = [pa[0], pa[1], na[1]] if at_a else [pb[0], pb[1], nb[1]]
        return info

    # -------------------------------------------------------- fanout
    def fanout(self):
        planes = {"GND", "+5V_A", "+5V_B", "+1V2_A", "+1V2_B", "+3V3_A", "+3V3_B"}
        missed = []
        for f in sorted(self.board.GetFootprints(), key=lambda f: f.GetReference()):
            ref = f.GetReference()
            for pad in f.Pads():
                net = pad.GetNetname()
                if net not in planes or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                layer = 0 if pad.IsOnLayer(pcbnew.F_Cu) else 1
                c = pad.GetPosition()
                c = (T(c.x), T(c.y))
                if ref in ("U1", "U2"):
                    if self.world.clear_via(c, (net,)):
                        self.via(c, net)
                    else:
                        missed.append(f"{ref}.{pad.GetNumber()}")
                    continue
                bb = pad.GetBoundingBox()
                if ref.startswith("UM") and pad.GetNumber() == "31":
                    for dy in (-1.0, 0.0, 1.0):
                        p = (c[0], c[1] + dy)
                        if self.world.clear_via(p, (net,)):
                            self.via(p, net)
                    continue
                reach = min(T(bb.GetWidth()), T(bb.GetHeight())) / 2 + VIA / 2
                done = False
                for extra in (0.1, 0.3, 0.55, 0.9, 1.4, 2.0):
                    for dx, dy in DIRS:
                        n = math.hypot(dx, dy)
                        hw = abs(dx) / n * T(bb.GetWidth()) / 2 + abs(dy) / n * T(bb.GetHeight()) / 2
                        p = (c[0] + dx / n * (hw + VIA / 2 + extra), c[1] + dy / n * (hw + VIA / 2 + extra))
                        w = min(0.25, min(T(bb.GetWidth()), T(bb.GetHeight())))
                        if self.world.clear_via(p, (net,)) and self.world.clear_seg(c, p, w / 2, layer, (net,)) \
                                and self.pad_free(p):
                            self.via(p, net)
                            self.track([c, p], layer, net, w)
                            done = True
                            break
                    if done:
                        break
                if not done:
                    missed.append(f"{ref}.{pad.GetNumber()}")
        return missed

    def pad_free(self, p):
        """no via inside any pad (tented, filled via-in-pad is used only under the BGAs)"""
        return all(not (it.rect and it.dist_pt(p) < VIA / 2 + 0.02) for it in self.world.near(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1))


def main():
    jar = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fr.jar"
    passes = sys.argv[2] if len(sys.argv) > 2 else "20"
    pcb = G.build(None, quiet=True)
    board = pcbnew.LoadBoard(pcb)
    R = Router(board)
    nets = D.nets()

    def span(t):
        n = t[1]
        pts = [R.pads[x] for x in nets[n]]
        return abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1])
    # hub-side pairs first (the constrained ones), then shortest first
    order = sorted(D.SS_PAIRS, key=lambda t: (not any(r in ("U1", "U2") for r, _ in nets[t[1]]), span(t), t[0]))
    # rip-up and reorder: failed pairs go to the front and the pass is repeated
    best = None
    for attempt in range(int(os.environ.get("PAIR_PASSES", "6"))):
        R = Router(board)
        report = [R.route_pair(name, p, n, nets) for name, p, n in order]
        failed = [r["pair"] for r in report if not r["ok"]]
        print(f"pair pass {attempt}: routed {len(report) - len(failed)}/{len(report)} failed {failed}", flush=True)
        if best is None or len(failed) < best[0]:
            best = (len(failed), R, report)
        if not failed:
            break
        order = sorted(order, key=lambda t: t[0] not in failed)
    _, R, report = best
    for r in report:
        print(r)
    swaps = [r["swap"] for r in report if r.get("swap")]
    D.apply_swaps(swaps)
    missed = R.fanout()
    print("fanout missed", len(missed), missed)
    json.dump(dict(swaps=swaps, tracks=R.tracks, vias=R.vias, pairs=report, fanout_missed=missed),
              open(os.path.join(HERE, "routes-pre.json"), "w"))
    if jar == "none":
        os.replace(os.path.join(HERE, "routes-pre.json"), os.path.join(HERE, "routes.json"))
        return
    # ---- hand the rest to freerouting
    os.replace(os.path.join(HERE, "routes-pre.json"), os.path.join(HERE, "routes.json"))
    pcb = G.build("routes.json", quiet=True)
    board = pcbnew.LoadBoard(pcb)
    for t in board.GetTracks():
        t.SetLocked(True)
    # plane layers are not for signals; unrouted SuperSpeed nets are withheld so the
    # autorouter cannot run them as uncontrolled single traces
    for layer in (pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In6_Cu):
        board.SetLayerType(layer, pcbnew.LT_POWER)
    done = {r["pair"] for r in report if r["ok"]}
    withheld = {n for name, p, q_ in D.SS_PAIRS if name not in done for n in (p, q_)}
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetname() in withheld:
                pad.SetNetCode(0)
    dsn, ses = os.path.join(HERE, "board.dsn"), os.path.join(HERE, "board.ses")
    assert pcbnew.ExportSpecctraDSN(board, dsn)
    java = "/usr/lib/jvm/java-25-openjdk-amd64/bin/java"
    subprocess.run([java, "-Xmx8g", "-jar", jar, "--gui.enabled=false", "--usage_and_diagnostic_data.disable_analytics=true",
                    "--router.job_timeout=00:35:00", "--router.fanout.enabled=false",
                    "-de", dsn, "-do", ses, "-mp", passes, "-mt", "1"], check=True, timeout=2700)
    assert pcbnew.ImportSpecctraSES(board, ses)
    have = {(t[0], t[2], t[3], t[4], t[5]) for t in R.tracks}
    have_v = {(v[1], v[2]) for v in R.vias}
    for t in board.GetTracks():
        net = t.GetNetname()
        if net in withheld:
            continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            if (p.x, p.y) not in have_v:
                R.vias.append([net, p.x, p.y, G.mm(VIA), G.mm(DRILL)])
                have_v.add((p.x, p.y))
        else:
            a, b = t.GetStart(), t.GetEnd()
            layer = board.GetLayerName(t.GetLayer())
            if (layer, a.x, a.y, b.x, b.y) not in have and (layer, b.x, b.y, a.x, a.y) not in have:
                R.tracks.append([layer, net, a.x, a.y, b.x, b.y, t.GetWidth()])
    R.tracks.sort()
    R.vias.sort()
    with open(os.path.join(HERE, "routes.json"), "w") as f:
        json.dump(dict(swaps=swaps, tracks=R.tracks, vias=R.vias, pairs=report, fanout_missed=missed), f,
                  separators=(",", ":"))


if __name__ == "__main__":
    main()
