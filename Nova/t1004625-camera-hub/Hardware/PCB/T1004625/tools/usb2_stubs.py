#!/usr/bin/env python3
"""Match the two USB-C plug orientations of every D+/D- pair by redoing only the receptacle-row link.

A receptacle has D+ on A6 and B6, D- on A7 and B7. The trunk from the hub reaches one row ("trunk row", the
orientation that already meets the budget); the other row hangs off it. This tool removes that branch from
routes.json and routes it again, short, on both legs, then adds serpentine to the shorter leg until both
orientations are inside the budget. Trunk copper is not moved. Pure Python grid maze router (0.05 mm).
Where the direct route leaves no room for the second wire it re-lays the port's two CC links and the VBUS track
under the pads (matched stubs first, then CC, then VBUS) using a two-via crossover between the pad columns.
usage: usb2_stubs.py [PORT ...]   (PORT = USA USB DS3..DS8; needs pcbnew; rewrites routes.json and the board)"""
import heapq, itertools, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import pcbnew
import design as D
import skew_report as S

T = pcbnew.ToMM
PATH = os.path.join(HERE, "routes.json")
BOARD = os.path.join(HERE, "T1004625-Orin-Camera-Connection.kicad_pcb")
LAYERS = ["F.Cu", "In2.Cu", "In5.Cu", "B.Cu"]
RES, W, CLR, VIA, DRILL = 0.05, 0.1, 0.093, 0.4, 0.2
MARGIN = 4.0          # routing window round the four receptacle pads
NM = 1000000
PORTS = ["USA", "USB", "DS3", "DS4", "DS5", "DS6", "DS7", "DS8"]


def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def seg_seg(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def mm_track(t):
    return (t[2] / NM, t[3] / NM), (t[4] / NM, t[5] / NM)


class Board:
    def __init__(self):
        self.board = pcbnew.LoadBoard(BOARD)
        S.load(self.board)
        self.r = json.load(open(PATH))
        self.pads = []        # (net, x0, y0, x1, y1, layers, through)
        for f in self.board.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                thru = p.HasHole()
                layers = set(LAYERS) if thru else {l for l, i in (("F.Cu", pcbnew.F_Cu), ("B.Cu", pcbnew.B_Cu))
                                                   if p.IsOnLayer(i)}
                if layers:
                    self.pads.append((p.GetNetname(), T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()),
                                      T(bb.GetBottom()), layers, thru))

        self.keepouts = []    # (x0, y0, x1, y1, layers, no_tracks, no_vias): footprint and board rule areas
        zones = [z for f in self.board.GetFootprints() for z in f.Zones()] + list(self.board.Zones())
        for z in zones:
            if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                bb = z.GetBoundingBox()
                layers = {l for l in LAYERS if z.GetLayerSet().Contains(self.board.GetLayerID(l))}
                self.keepouts.append((T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()), layers,
                                      z.GetDoNotAllowTracks(), z.GetDoNotAllowVias()))

    def sync(self):
        """make skew_report's copper tables equal to routes.json"""
        S.segs.clear(), S.vias.clear()
        for t in self.r["tracks"]:
            S.segs.setdefault(t[1], []).append((self.board.GetLayerID(t[0]), (t[2], t[3]), (t[4], t[5]), t[6]))
        for v in self.r["vias"]:
            S.vias.setdefault(v[0], []).append((v[1], v[2]))


def keys(port, net, row):
    j = sorted(k for k in S.NETS[net] if k[0].startswith("J") and k[1].startswith(row))[0]
    hub = next(k for k in S.NETS[net] if k[0] in ("U1", "U2"))
    return j, hub


def measure(b, port):
    """{row: (P, N)} hub-to-pad lengths"""
    b.sync()
    out = {}
    for row in "AB":
        v = []
        for net in (port + "_DP", port + "_DM"):
            j, hub = keys(port, net, row)
            v.append(S.length(net, j, hub))
        out[row] = tuple(v)
    return out


def prune(b, net, row):
    """remove every track/via of the net not needed for hub -> trunk-row pad and hub -> ESD pads, lengths unchanged"""
    j, hub = keys(None, net, row)
    need = [j] + [k for k in S.NETS[net] if k[0].startswith("D")]

    def lengths():
        b.sync()
        return [S.length(net, k, hub) for k in need]
    ref = lengths()
    assert None not in ref, (net, ref)
    removed = 0
    changed = True
    while changed:
        changed = False
        for kind in ("tracks", "vias"):
            for item in [i for i in b.r[kind] if i[1 if kind == "tracks" else 0] == net]:
                idx = b.r[kind].index(item)
                b.r[kind].pop(idx)
                now = lengths()
                if None not in now and all(abs(x - y) < 0.002 for x, y in zip(now, ref)):
                    removed += 1
                    changed = True
                else:
                    b.r[kind].insert(idx, item)
    b.sync()
    return removed


class Grid:
    def __init__(self, b, net, win, width=W):
        self.x0, self.y0, x1, y1 = win
        self.nx, self.ny = int((x1 - self.x0) / RES) + 1, int((y1 - self.y0) / RES) + 1
        self.blk = [bytearray(self.nx * self.ny) for _ in LAYERS]
        self.novia = bytearray(self.nx * self.ny)
        self.segshapes = [[] for _ in LAYERS]      # exact obstacles for straight-line checks
        self.boxshapes = [[] for _ in LAYERS]
        self.width = width
        hw = width / 2 + CLR
        vr = VIA / 2 + CLR
        for t in b.r["tracks"]:
            a, c = mm_track(t)
            half = t[6] / NM / 2
            l = LAYERS.index(t[0]) if t[0] in LAYERS else None
            if t[1] != net:
                if l is not None:
                    self.stamp_seg(self.blk[l], a, c, half + hw)
                    self.segshapes[l].append((a, c, half + hw))
                self.stamp_seg(self.novia, a, c, half + vr)
        for v in b.r["vias"]:
            p = (v[1] / NM, v[2] / NM)
            if v[0] != net:
                for l in range(len(LAYERS)):
                    self.stamp_seg(self.blk[l], p, p, v[3] / NM / 2 + hw)
                    self.segshapes[l].append((p, p, v[3] / NM / 2 + hw))
                self.stamp_seg(self.novia, p, p, v[3] / NM / 2 + vr)
            else:
                self.stamp_seg(self.novia, p, p, VIA + 0.005)
        for pnet, a0, b0, a1, b1, layers, thru in b.pads:
            if pnet != net:
                for l in layers:
                    if l in LAYERS:
                        self.stamp_rect(self.blk[LAYERS.index(l)], a0, b0, a1, b1, hw)
                        self.boxshapes[LAYERS.index(l)].append((a0, b0, a1, b1, hw))
                self.stamp_rect(self.novia, a0, b0, a1, b1, vr)
            else:   # no via in or touching our own pads
                self.stamp_rect(self.novia, a0, b0, a1, b1, VIA / 2 + 0.01)

        for a0, b0, a1, b1, layers, no_t, no_v in b.keepouts:
            for l in layers:
                if no_t:
                    self.stamp_rect(self.blk[LAYERS.index(l)], a0, b0, a1, b1, width / 2 + 0.005)
                    self.boxshapes[LAYERS.index(l)].append((a0, b0, a1, b1, width / 2 + 0.005))
            if no_v:
                self.stamp_rect(self.novia, a0, b0, a1, b1, VIA / 2 + 0.005)

    def cells(self, x0, y0, x1, y1):
        for i in range(max(0, int((x0 - self.x0) / RES)), min(self.nx, int((x1 - self.x0) / RES) + 2)):
            for j in range(max(0, int((y0 - self.y0) / RES)), min(self.ny, int((y1 - self.y0) / RES) + 2)):
                yield i, j, self.x0 + i * RES, self.y0 + j * RES

    def stamp_seg(self, g, a, c, r):
        for i, j, x, y in self.cells(min(a[0], c[0]) - r, min(a[1], c[1]) - r, max(a[0], c[0]) + r, max(a[1], c[1]) + r):
            if pt_seg((x, y), a, c) < r:
                g[i * self.ny + j] = 1

    def stamp_rect(self, g, x0, y0, x1, y1, r):
        for i, j, x, y in self.cells(x0 - r, y0 - r, x1 + r, y1 + r):
            dx, dy = max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)
            if math.hypot(dx, dy) < r:
                g[i * self.ny + j] = 1

    def xy(self, i, j):
        return (round(self.x0 + i * RES, 4), round(self.y0 + j * RES, 4))

    def free_line(self, l, a, c):
        """exact clearance check of a straight new track"""
        lo = (min(a[0], c[0]), min(a[1], c[1]))
        hi = (max(a[0], c[0]), max(a[1], c[1]))
        if not (self.x0 <= lo[0] and self.y0 <= lo[1] and hi[0] <= self.x0 + self.nx * RES
                and hi[1] <= self.y0 + self.ny * RES):
            return False
        segs = [(p, q, r) for p, q, r in self.segshapes[l]
                if min(p[0], q[0]) - r <= hi[0] and max(p[0], q[0]) + r >= lo[0]
                and min(p[1], q[1]) - r <= hi[1] and max(p[1], q[1]) + r >= lo[1]]
        boxes = [s for s in self.boxshapes[l] if s[0] - s[4] <= hi[0] and s[2] + s[4] >= lo[0]
                 and s[1] - s[4] <= hi[1] and s[3] + s[4] >= lo[1]]
        if any(seg_seg(a, c, p, q) < r for p, q, r in segs):
            return False
        for x0, y0, x1, y1, r in boxes:
            if any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in (a, c)):
                return False
            k = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
            if any(seg_seg(a, c, k[m], k[(m + 1) % 4]) < r for m in range(4)):
                return False
        return True


DIRS = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
        (1, 1, 1.41421), (1, -1, 1.41421), (-1, 1, 1.41421), (-1, -1, 1.41421)]


def route(g, b, net, target, via_cost=0.6):
    """shortest new copper from the net's remaining copper to the pad at `target`: [(layer, (x,y))...] or None"""
    heap, best, prev = [], {}, {}
    for t in b.r["tracks"]:
        if t[1] != net or t[0] not in LAYERS:
            continue
        a, c = mm_track(t)
        l = LAYERS.index(t[0])
        n = max(1, int(math.dist(a, c) / RES))
        for k in range(n + 1):
            x, y = a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n
            i, j = round((x - g.x0) / RES), round((y - g.y0) / RES)
            if 0 <= i < g.nx and 0 <= j < g.ny and pt_seg(g.xy(i, j), a, c) < 0.03:
                s = (l, i, j)
                best[s] = 0.0
                prev[s] = None
                heapq.heappush(heap, (0.0, s))
    gi, gj = round((target[0] - g.x0) / RES), round((target[1] - g.y0) / RES)
    while heap:
        d, s = heapq.heappop(heap)
        if d > best[s]:
            continue
        l, i, j = s
        if l == 0 and abs(i - gi) <= 1 and abs(j - gj) <= 1 and g.free_line(0, g.xy(i, j), target):
            path = []
            while s is not None:
                path.append((s[0], g.xy(s[1], s[2])))
                s = prev[s]
            path.reverse()
            path.append((0, target))
            return path
        steps = []
        for di, dj, c in DIRS:
            u, v = i + di, j + dj
            if 0 <= u < g.nx and 0 <= v < g.ny and not g.blk[l][u * g.ny + v]:
                steps.append(((l, u, v), c * RES))
        if not g.novia[i * g.ny + j]:
            steps += [((m, i, j), via_cost) for m in range(len(LAYERS)) if m != l and not g.blk[m][i * g.ny + j]]
        for t, c in steps:
            nd = d + c
            if nd < best.get(t, 1e18):
                best[t] = nd
                prev[t] = s
                heapq.heappush(heap, (nd, t))
    return None


def simplify(g, path):
    """merge grid steps into long segments (only where the straight line is clear and at 45 degree angles)"""
    out = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = i + 1
        for k in range(len(path) - 1, i + 1, -1):
            (l, a), (m, c) = path[i], path[k]
            if any(path[q][0] != l for q in range(i, k + 1)):
                continue
            dx, dy = abs(c[0] - a[0]), abs(c[1] - a[1])
            if (dx < 1e-3 or dy < 1e-3 or abs(dx - dy) < 1e-3) and g.free_line(l, a, c):
                j = k
                break
        out.append(path[j])
        i = j
    return out


def emit(b, net, path, width=W):
    """append the path to routes.json; returns the items added"""
    added = []
    U = lambda v: int(round(v * NM / 1000.0)) * 1000
    for (l, a), (m, c) in zip(path, path[1:]):
        if l != m:
            item = [net, U(a[0]), U(a[1]), int(VIA * NM), int(DRILL * NM)]
            b.r["vias"].append(item)
            added.append(("vias", item))
        elif math.dist(a, c) > 1e-4:
            item = [LAYERS[l], net, U(a[0]), U(a[1]), U(c[0]), U(c[1]), int(width * NM)]
            b.r["tracks"].append(item)
            added.append(("tracks", item))
    return added


def serpentine(g, path, extra):
    """candidate paths lengthened by `extra` mm with rectangular bumps on one straight run"""
    for wid in (0.3, 0.2, 0.15, 0.4):
        for nb in (1, 2, 3, 4, 5, 6, 8):
            h = extra / (2 * nb)
            if h < 0.02:
                continue
            runs = sorted(range(len(path) - 1), key=lambda k: -math.dist(path[k][1], path[k + 1][1]))
            for k in runs:
                (l, a), (m, c) = path[k], path[k + 1]
                L = math.dist(a, c)
                need = nb * wid + (nb - 1) * 0.15
                if l != m or L < need + 0.04:
                    continue
                ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
                off = 0.02
                while off + need <= L - 0.02 + 1e-9:
                    for side in (1, -1):
                        nx, ny = -uy * side, ux * side
                        pts, ok = [a], True
                        for q in range(nb):
                            s = off + q * (wid + 0.15)
                            p0 = (a[0] + ux * s, a[1] + uy * s)
                            p1 = (p0[0] + nx * h, p0[1] + ny * h)
                            p2 = (p1[0] + ux * wid, p1[1] + uy * wid)
                            p3 = (p0[0] + ux * wid, p0[1] + uy * wid)
                            ok &= g.free_line(l, p0, p1) and g.free_line(l, p1, p2) and g.free_line(l, p2, p3)
                            pts += [p0, p1, p2, p3]
                        if ok:
                            pts.append(c)
                            yield path[:k] + [(l, p) for p in pts] + path[k + 2:]
                    off += 0.1


def rip_link(b, net, key):
    """remove the copper that only serves pad `key` of a low-speed net; the rest of the net stays connected"""
    rest = [k for k in S.NETS[net] if k != key]

    def ok():
        b.sync()
        return all(S.length(net, rest[0], k) is not None for k in rest[1:])
    if not ok():
        return False
    changed = True
    while changed:
        changed = False
        for kind in ("tracks", "vias"):
            for item in [i for i in b.r[kind] if i[1 if kind == "tracks" else 0] == net]:
                idx = b.r[kind].index(item)
                b.r[kind].pop(idx)
                if ok():
                    changed = True
                else:
                    b.r[kind].insert(idx, item)
    b.sync()
    return True


def pad_xy(key):
    c = S.pads[key].GetPosition()
    return (T(c.x), T(c.y))


def cc_links(b, port):
    """(net, receptacle pad) of the two CC links at this port's receptacle"""
    j = keys(port, port + "_DP", "A")[0][0]
    return sorted((net, k) for net, ks in S.NETS.items() for k in ks
                  if k[0] == j and "_CC" in net)


def rip_vbus(b, port):
    """remove the inner/back-layer power track that runs under the D+/D- pads; returns (net, via, via) to rejoin"""
    pads = [pad_xy(keys(port, port + s, row)[0]) for s in ("_DP", "_DM") for row in "AB"]
    cx, cy = sum(p[0] for p in pads) / 4, sum(p[1] for p in pads) / 4
    net = next(n for n, ks in S.NETS.items() if n.startswith("VBUS") and
               any(k[0] == keys(port, port + "_DP", "A")[0][0] for k in ks))
    inside = lambda x, y: abs(x / NM - cx) < 0.9 and abs(y / NM - cy) < 1.5
    gone = [t for t in b.r["tracks"] if t[1] == net and t[0] != "F.Cu" and inside(t[2], t[3]) and inside(t[4], t[5])]
    for t in gone:
        b.r["tracks"].remove(t)
    ends = []
    for t in gone:
        ends += [(t[2], t[3]), (t[4], t[5])]
    # endpoints to rejoin: chain ends, plus any via that also carries copper that stays (a branch point)
    stays = [t for t in b.r["tracks"] if t[1] == net]
    vias = [(v[1], v[2]) for v in b.r["vias"] if v[0] == net]
    terms = sorted({e for e in ends if ends.count(e) == 1 or
                    (e in vias and any(e in ((t[2], t[3]), (t[4], t[5])) for t in stays))})
    b.sync()
    if len(terms) < 2:
        b.r["tracks"] += gone
        b.sync()
        return None
    return (net, [(x / NM, y / NM) for x, y in terms], gone[0][6] / NM, None)


def join(g, a, c):
    """path between two existing vias on the inner and back layers"""
    ai, aj = round((a[0] - g.x0) / RES), round((a[1] - g.y0) / RES)
    ci, cj = round((c[0] - g.x0) / RES), round((c[1] - g.y0) / RES)
    heap = [(0.0, (l, ai, aj)) for l in (1, 2, 3)]
    best, prev = {s: 0.0 for _, s in heap}, {s: None for _, s in heap}
    while heap:
        d, s = heapq.heappop(heap)
        l, i, j = s
        if d > best[s]:
            continue
        if (i, j) == (ci, cj):
            path = []
            while s is not None:
                path.append((s[0], g.xy(s[1], s[2])))
                s = prev[s]
            path.reverse()
            path[0], path[-1] = (path[0][0], a), (path[-1][0], c)
            return path
        for di, dj, cost in DIRS:
            t = (l, i + di, j + dj)
            if 0 <= t[1] < g.nx and 0 <= t[2] < g.ny and not g.blk[l][t[1] * g.ny + t[2]]:
                nd = d + cost * RES
                if nd < best.get(t, 1e18):
                    best[t] = nd
                    prev[t] = s
                    heapq.heappush(heap, (nd, t))
    return None


def reconnect(b, links, win, via_cost):
    for link in links:
        if len(link) == 4:          # power track: (net, [via points], width, None)
            net, terms, width, _ = link
            for c in terms[1:]:
                g = Grid(b, net, win, width)
                path = join(g, terms[0], c)
                if path is None:
                    return net
                emit(b, net, simplify(g, path), width)
            b.sync()
            pads = S.NETS[net]
            if any(S.length(net, pads[0], k) is None for k in pads[1:]):
                return net + " (a pad left open)"
            continue
        net, key = link
        g = Grid(b, net, win)
        path = route(g, b, net, pad_xy(key), via_cost)
        if path is None:
            return net
        emit(b, net, simplify(g, path))
        b.sync()
        if any(S.length(net, key, k) is None for k in S.NETS[net] if k != key):
            return net + " (still open)"
    return None


def crossovers(g, b, start, end):
    """two-via crossover in the gap between the receptacle pad columns: start -F- via -inner- via -F- end"""
    mid = (start[0] + end[0]) / 2
    xs = [round(mid + d, 3) for d in (0.0, -0.05, 0.05)]
    ys = [round(min(start[1], end[1]) - 0.4 + 0.05 * k, 3) for k in range(int((abs(start[1] - end[1]) + 0.8) / 0.05) + 1)]

    def via_ok(p):
        i, j = round((p[0] - g.x0) / RES), round((p[1] - g.y0) / RES)
        q = g.xy(i, j)
        return None if g.novia[i * g.ny + j] else q
    spots = [q for q in (via_ok((x, y)) for x in xs for y in ys) if q]
    found = []
    for v1 in spots:
        if not g.free_line(0, start, v1):
            continue
        for v2 in spots:
            if math.dist(v1, v2) < 0.68 or not g.free_line(0, v2, end):
                continue
            for l in (1, 2, 3):
                if g.free_line(l, v1, v2):
                    found.append((math.dist(start, v1) + math.dist(v1, v2) + math.dist(v2, end), l, v1, v2))
                    break
    for _, l, v1, v2 in sorted(found)[::3][:60]:
        yield [(0, start), (0, v1), (l, v1), (l, v2), (0, v2), (0, end)]


def solve(b, port, soft=False):
    before = measure(b, port)
    skews = {r: abs(v[0] - v[1]) for r, v in before.items()}
    trunk = min(skews, key=skews.get)
    other = "B" if trunk == "A" else "A"
    if max(skews.values()) <= S.BUDGET:
        return True, f"{port}: already within budget {skews}"
    if skews[trunk] > S.BUDGET:
        return False, f"{port}: no row within budget {skews}"
    nets = (port + "_DP", port + "_DM")
    saved = json.loads(json.dumps({k: b.r[k] for k in ("tracks", "vias")}))
    pruned = [prune(b, n, trunk) for n in nets]
    links = cc_links(b, port) if soft else []
    links = [(n, k) for n, k in links if rip_link(b, n, k)]
    if soft:
        vb = rip_vbus(b, port)
        if vb:
            links.append(vb)
    base = json.loads(json.dumps({k: b.r[k] for k in ("tracks", "vias")}))
    ps = [pad_xy(keys(port, n, row)[0]) for n in nets for row in "AB"]
    win = (min(p[0] for p in ps) - MARGIN, min(p[1] for p in ps) - MARGIN,
           max(p[0] for p in ps) + MARGIN, max(p[1] for p in ps) + MARGIN)
    tried = []
    all_links = links

    def candidates():
        """yield (label, links, via_cost, paths): both legs placed in b.r"""
        for order, perm in [(o, q) for o in ((1, 0), (0, 1)) for q in itertools.permutations(all_links)]:
            for via_cost in (0.6, 2.0):
                b.r.update(json.loads(json.dumps(base)))
                paths = {}
                for k in order:
                    g = Grid(b, nets[k], win)
                    p = route(g, b, nets[k], pad_xy(keys(port, nets[k], other)[0]), via_cost)
                    if p is None:
                        break
                    p = simplify(g, p)
                    paths[k] = (p, emit(b, nets[k], p))
                if len(paths) == 2:
                    yield f"order {order} via {via_cost}", list(perm), via_cost, paths
                else:
                    tried.append(f"order {order} via {via_cost}: no path")
        for k in (1, 0):
            b.r.update(json.loads(json.dumps(base)))
            start = pad_xy(keys(port, nets[k], trunk)[0])
            end = pad_xy(keys(port, nets[k], other)[0])
            for n, cross in enumerate(list(crossovers(Grid(b, nets[k], win), b, start, end))):
                for perm in itertools.permutations(all_links):
                    b.r.update(json.loads(json.dumps(base)))
                    paths = {k: (cross, emit(b, nets[k], cross))}
                    m = 1 - k
                    g = Grid(b, nets[m], win)
                    p = route(g, b, nets[m], pad_xy(keys(port, nets[m], other)[0]), 0.6)
                    if p is None:
                        break
                    p = simplify(g, p)
                    paths[m] = (p, emit(b, nets[m], p))
                    yield f"crossover {nets[k]} #{n}", list(perm), 0.6, paths

    for label, links, via_cost, paths in candidates():
        failed = reconnect(b, links, win, via_cost) if len(paths) == 2 else None
        if failed:
            tried.append(f"{label}: no path for {failed}")
            continue
        ok = False
        for _ in range(14):
            lp, ln = measure(b, port)[other]
            if lp is None or ln is None:
                break
            diff = abs(lp - ln)
            if diff <= 0.06:
                ok = True
                break
            k = 0 if lp < ln else 1
            path, added = paths[k]
            for kind, item in added:
                b.r[kind].remove(item)
            g = Grid(b, nets[k], win)          # sees the other leg's new copper
            chosen = None
            for f in (1, 0.66, 0.4, 0.25, 0.12):
                for n_try, cand in enumerate(serpentine(g, path, diff * f)):
                    trial = emit(b, nets[k], cand)
                    a2, b2 = measure(b, port)[other]
                    if a2 is not None and b2 is not None and abs(a2 - b2) < diff - 0.5 * f * diff:
                        chosen = (cand, trial)
                        break       # a bump that touches its own net is shortcut and adds no length
                    for kind, item in trial:
                        b.r[kind].remove(item)
                    if n_try > 20:
                        break
                if chosen:
                    break
            if not chosen:
                paths[k] = (path, emit(b, nets[k], path))
                break
            paths[k] = chosen
        lp, ln = measure(b, port)[other]
        ok = lp is not None and ln is not None and abs(lp - ln) <= S.BUDGET - 0.02
        m = measure(b, port)
        sk = {r: (None if None in v else round(abs(v[0] - v[1]), 3)) for r, v in m.items()}
        stubs = {nets[k][-2:]: round(sum(math.dist(a[1], c[1]) for a, c in zip(paths[k][0], paths[k][0][1:])), 2)
                 for k in (0, 1)}
        tried.append(f"{label}: skew {sk} new copper {stubs}")
        if ok and all(v is not None and v <= S.BUDGET for v in sk.values()):
            return True, (f"{port}: trunk row {trunk}; skew {({r: round(v, 3) for r, v in skews.items()})} -> {sk}; "
                          f"new copper mm {stubs}; pruned {pruned}; {label}; re-laid {[x[0] for x in links]}")
    b.r.update(saved)
    return False, f"{port}: FAILED (trunk {trunk}, {skews}); " + " | ".join(tried[-8:])


def main():
    ports = sys.argv[1:] or PORTS
    if len(ports) > 1:      # one process per port: pcbnew's Python objects accumulate and exhaust 4 GB
        for port in ports:
            subprocess.run([sys.executable, os.path.abspath(__file__), port], check=True)
        return
    b = Board()
    ok, msg = solve(b, ports[0])
    if not ok:
        ok, msg = solve(b, ports[0], soft=True)
    print(msg, flush=True)
    json.dump(b.r, open(PATH, "w"), separators=(",", ":"))
    b.board = None
    subprocess.run([sys.executable, "-c", "import generate_kicad as G; G.build()"], cwd=HERE, check=True,
                   stdout=subprocess.DEVNULL)    # the next port reads pads and rule areas from a current board
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
