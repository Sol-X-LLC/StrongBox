#!/usr/bin/env python3
"""Re-draw the routed differential pairs at a new width / gap on the routed centre lines (KiCad 10 pcbnew).

Every coupled stretch of a pair is found from the copper itself (two legs of one pair, parallel, at the routed pitch).
Each leg of a coupled stretch moves away from its partner to the new pitch and takes the new width; bends are mitred.
A stretch (in 0.2 mm pieces) keeps the routed width and position (a "neck") wherever the new copper would come closer
than the clearance to another net's track, via, pad, hole, no-track area or the board edge, or to another widened pair.
Fans to pads and vias keep the routed geometry. Connectivity is unchanged by construction: only pair tracks are
re-drawn, every end point that touches a pad, via or another track stays where it was.

A layer can be given a ladder of geometries (first = target, next = a compact pair for tight places); a piece takes the
first one that fits, and both legs of a pair always take the same one. Last resort is the routed neck.
Inputs are parameters: --outer W,G[;W,G..]  --inner W,G[;W,G..]  --clearance C  --piece MM  --minrun MM.
usage: r4_widen.py BOARD.kicad_pcb [--out NEW.kicad_pcb] [--routes routes.json] [--report out.json] [--dry]
Geometry and rule checks only; nothing built or measured.
"""
import argparse, collections, json, math, pathlib, re, sys
import pcbnew

T = pcbnew.ToMM
PAIR = re.compile(r"_[HS]?[RT]X\d?_[PN](_M)?$|_D[PM]$")
OUTER = ("F.Cu", "B.Cu")


def mate(n):
    if n.endswith("_DP"):
        return n[:-1] + "M"
    if n.endswith("_DM"):
        return n[:-1] + "P"
    s = "_M" if n.endswith("_M") else ""
    base = n[:-2] if s else n
    return base[:-1] + {"P": "N", "N": "P"}[base[-1]] + s


def pair_name(n):
    if n.endswith(("_DP", "_DM")):
        return n[:-3] + "_D"
    s = "_M" if n.endswith("_M") else ""
    base = n[:-2] if s else n
    return base[:-2] + s


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def seg_pt(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    k = 0.0 if L < 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy)


def _ccw(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def seg_seg(a, b, c, d):
    d1, d2, d3, d4 = _ccw(c, d, a), _ccw(c, d, b), _ccw(a, b, c), _ccw(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(seg_pt(a, b, c), seg_pt(a, b, d), seg_pt(c, d, a), seg_pt(c, d, b))


def seg_rect(a, b, r):
    x0, y0, x1, y1 = r
    if (x0 <= a[0] <= x1 and y0 <= a[1] <= y1) or (x0 <= b[0] <= x1 and y0 <= b[1] <= y1):
        return 0.0
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return min(seg_seg(a, b, c[i], c[(i + 1) % 4]) for i in range(4))


class Grid:
    def __init__(self, cell=1.0):
        self.c, self.g = cell, collections.defaultdict(list)

    def cells(self, x0, y0, x1, y1, m=0.0):
        c = self.c
        for i in range(int(math.floor((x0 - m) / c)), int(math.floor((x1 + m) / c)) + 1):
            for j in range(int(math.floor((y0 - m) / c)), int(math.floor((y1 + m) / c)) + 1):
                yield (i, j)

    def add(self, box, item):
        for k in self.cells(*box):
            self.g[k].append(item)

    def near(self, box, m):
        seen = set()
        for k in self.cells(*box, m=m):
            for it in self.g.get(k, ()):
                if id(it) not in seen:
                    seen.add(id(it))
                    yield it


def box_of(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))


class Seg:
    __slots__ = ("net", "layer", "a", "b", "w", "L", "u", "n", "ia", "ib", "iv", "pieces", "obj")


class Piece:
    """a stretch of one routed segment: s0..s1 (mm from Seg.a). A coupled piece has a ladder of (shift vector, width);
    lv is the rung in use, lv == len(levels) is the routed neck"""
    __slots__ = ("seg", "s0", "s1", "coupled", "levels", "lv", "ok", "why", "idx", "partner")

    @property
    def wide(self):
        return self.coupled and self.lv < len(self.levels)

    def sh(self, lv=None):
        lv = self.lv if lv is None else lv
        return self.levels[lv][0] if self.coupled and lv < len(self.levels) else (0.0, 0.0)

    def wd(self, lv=None):
        lv = self.lv if lv is None else lv
        return self.levels[lv][1] if self.coupled and lv < len(self.levels) else self.seg.w

    def pt(self, s, lv=None):
        g, v = self.seg, self.sh(lv)
        return (g.a[0] + g.u[0] * s + v[0], g.a[1] + g.u[1] * s + v[1])

    def geom(self, lv=None):
        return self.pt(self.s0, lv), self.pt(self.s1, lv), self.wd(lv) / 2

    def demote(self):
        """next rung that clears the fixed copper"""
        self.lv += 1
        while self.lv < len(self.levels) and not self.ok[self.lv]:
            self.lv += 1


def load(board):
    segs, vias, pads, holes, areas = [], [], collections.defaultdict(list), [], []
    for t in board.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            vias.append((n, (T(t.GetPosition().x), T(t.GetPosition().y)), T(t.GetWidth(pcbnew.F_Cu)) / 2))
            continue
        if t.GetClass() != "PCB_TRACK":
            raise SystemExit("arc tracks are not handled")
        s = Seg()
        s.net, s.layer, s.w, s.obj = n, board.GetLayerName(t.GetLayer()), T(t.GetWidth()), t
        s.ia, s.ib = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        s.a, s.b = (T(s.ia[0]), T(s.ia[1])), (T(s.ib[0]), T(s.ib[1]))
        s.L = math.dist(s.a, s.b)
        if s.L < 1e-6:
            s.u = (1.0, 0.0)
        else:
            s.u = ((s.b[0] - s.a[0]) / s.L, (s.b[1] - s.a[1]) / s.L)
        s.n = (-s.u[1], s.u[0])
        segs.append(s)
    cu = [board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack()]
    for f in board.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            r = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                holes.append(r)
                continue
            for l in cu:
                if p.IsOnLayer(board.GetLayerID(l)):
                    pads[l].append((p.GetNetname(), r, f.GetReference() + "." + p.GetNumber()))
    for z in board.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            bb = z.GetBoundingBox()
            areas.append(((T(bb.GetCenter().x), T(bb.GetCenter().y)), T(bb.GetWidth()) / 2,
                          {board.GetLayerName(l) for l in z.GetLayerSet().CuStack()}))
    bb = board.GetBoardEdgesBoundingBox()
    edge = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    return segs, vias, pads, holes, areas, edge


def couple(segs, geo, a):
    """split every pair segment into pieces; mark the coupled ones"""
    by = collections.defaultdict(list)
    for s in segs:
        if PAIR.search(s.net):
            by[s.net, s.layer].append(s)
    pieces = []
    cuts = collections.defaultdict(lambda: Grid(1.0))    # piece boundaries of the first leg, for the second leg to copy
    for (net, layer), mine in sorted(by.items(), key=lambda kv: (kv[0][0] != min(kv[0][0], mate(kv[0][0])), kv[0])):
        ladder = geo[layer]
        master = net == min(net, mate(net))
        ckey = (pair_name(net), layer)
        theirs = by.get((mate(net), layer), [])
        G = Grid(2.0)
        for t in theirs:
            G.add(box_of(t.a, t.b), t)
        for s in mine:
            iv = []
            if s.L > 1e-6:
                for t in G.near(box_of(s.a, s.b), 0.6):
                    if t.L < 1e-6 or abs(s.u[0] * t.u[1] - s.u[1] * t.u[0]) > 0.02:
                        continue
                    m = ((t.a[0] + t.b[0]) / 2 - s.a[0], (t.a[1] + t.b[1]) / 2 - s.a[1])
                    d = m[0] * s.n[0] + m[1] * s.n[1]
                    gap = abs(d) - (s.w + t.w) / 2
                    if not (a.gapmin - 1e-3 <= gap <= a.gapmax + 1e-3):
                        continue
                    p0 = (t.a[0] - s.a[0]) * s.u[0] + (t.a[1] - s.a[1]) * s.u[1]
                    p1 = (t.b[0] - s.a[0]) * s.u[0] + (t.b[1] - s.a[1]) * s.u[1]
                    lo, hi = max(0.0, min(p0, p1)), min(s.L, max(p0, p1))
                    if hi - lo > 1e-3:
                        sg = -1.0 if d > 0 else 1.0
                        lev = []
                        c = s.n if (s.n[0] > 1e-9 or (abs(s.n[0]) <= 1e-9 and s.n[1] > 0)) else (-s.n[0], -s.n[1])
                        for neww, newg in ladder:
                            sh = (neww + newg - abs(d)) / 2
                            if sh > 1e-6 or neww > s.w + 1e-6:
                                for sl in [0.0] + [x for v in a.slide for x in (v, -v)]:   # the same absolute slide for both legs
                                    lev.append(((s.n[0] * sg * sh + c[0] * sl, s.n[1] * sg * sh + c[1] * sl), neww))
                        iv.append([lo, hi, lev])
            iv.sort(key=lambda x: x[0])
            merged = []
            for x in iv:
                same = merged and len(merged[-1][2]) == len(x[2]) and all(math.dist(p[0], q[0]) < 0.03 for p, q in zip(merged[-1][2], x[2]))
                if same and x[0] - merged[-1][1] < a.absorb_gap:
                    merged[-1][1] = max(merged[-1][1], x[1])
                else:
                    merged.append(x)
            if merged:                                   # slivers past the partner's end at a bend belong to the stretch
                if merged[0][0] < a.absorb_end:
                    merged[0][0] = 0.0
                if s.L - merged[-1][1] < a.absorb_end:
                    merged[-1][1] = s.L
            s.pieces, pos = [], 0.0

            def add(s0, s1, shift):
                if s1 - s0 < 1e-6:
                    return
                n = max(1, int(math.ceil((s1 - s0) / a.piece))) if shift else 1
                marks = [s0 + (s1 - s0) * k / n for k in range(n + 1)]
                if shift and not master:                 # cut where the first leg is cut, so both legs change together
                    A, B = (s.a[0] + s.u[0] * s0, s.a[1] + s.u[1] * s0), (s.a[0] + s.u[0] * s1, s.a[1] + s.u[1] * s1)
                    ts = set()
                    for q in cuts[ckey].near(box_of(A, B), 0.6):
                        r = (q[0] - s.a[0], q[1] - s.a[1])
                        tt, pp = r[0] * s.u[0] + r[1] * s.u[1], abs(r[0] * s.n[0] + r[1] * s.n[1])
                        if pp < 0.5 and s0 + 0.03 < tt < s1 - 0.03:
                            ts.add(round(tt, 4))
                    m2 = [s0]
                    for tt in sorted(ts):
                        if tt - m2[-1] > 0.03:
                            m2.append(tt)
                    m2.append(s1)
                    marks = []
                    for x0, x1 in zip(m2, m2[1:]):       # stretches the first leg does not cover: uniform pieces
                        k2 = max(1, int(math.ceil((x1 - x0) / (1.5 * a.piece))))
                        marks += [x0 + (x1 - x0) * k / k2 for k in range(k2)]
                    marks.append(s1)
                if shift and master:
                    for mk in marks:
                        q = (s.a[0] + s.u[0] * mk, s.a[1] + s.u[1] * mk)
                        cuts[ckey].add((q[0], q[1], q[0], q[1]), q)
                for k in range(len(marks) - 1):
                    p = Piece()
                    p.seg, p.s0, p.s1 = s, marks[k], marks[k + 1]
                    p.coupled, p.levels, p.lv, p.why, p.partner, p.ok = bool(shift), shift or [], 0, None, None, None
                    p.idx = len(s.pieces)
                    s.pieces.append(p)
                    pieces.append(p)
            for lo, hi, shift in merged:
                if lo < pos:
                    lo = pos
                add(pos, lo, None)
                add(lo, hi, shift)
                pos = max(pos, hi)
            add(pos, s.L, None)
            if not s.pieces:                             # zero-length segment
                p = Piece()
                p.seg, p.s0, p.s1, p.coupled, p.levels, p.lv, p.why, p.idx, p.partner, p.ok = s, 0.0, s.L, False, [], 0, None, 0, None, None
                s.pieces.append(p)
                pieces.append(p)
    return pieces


def run(a):
    board = pcbnew.LoadBoard(a.board)
    segs, vias, pads, holes, areas, edge = load(board)
    geo = {l: (a.outer if l in OUTER else a.inner) for l in ("F.Cu", "B.Cu", "In2.Cu", "In5.Cu", "In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu")}
    pieces = couple(segs, geo, a)
    C = a.clearance
    # ---- fixed copper per layer
    fixed = collections.defaultdict(lambda: Grid(1.0))
    for s in segs:
        if not PAIR.search(s.net):
            fixed[s.layer].add(box_of(s.a, s.b), ("seg", s.net, s.a, s.b, s.w / 2))
    for p in pieces:
        if not p.coupled:
            g = p.geom()
            fixed[p.seg.layer].add(box_of(g[0], g[1]), ("seg", p.seg.net, g[0], g[1], g[2]))
    layers = {p.seg.layer for p in pieces}
    for l in layers:
        for n, c, r in vias:
            fixed[l].add((c[0], c[1], c[0], c[1]), ("via", n, c, c, r))
        for n, r, name in pads[l]:
            fixed[l].add(r, ("pad", n, r, name, 0.0))
        for r in holes:
            fixed[l].add(r, ("hole", None, r, "npth", 0.0))
        for c, r, ls in areas:
            if l in ls:
                fixed[l].add((c[0] - r, c[1] - r, c[0] + r, c[1] + r), ("area", None, c, c, r))

    def clash_fixed(p, lv):
        g0, g1, hw = p.geom(lv)
        net = p.seg.net
        for x in (g0, g1):
            if not (edge[0] + 0.25 + hw <= x[0] <= edge[2] - 0.25 - hw and edge[1] + 0.25 + hw <= x[1] <= edge[3] - 0.25 - hw):
                return "edge"
        for kind, n, c, d, r in fixed[p.seg.layer].near(box_of(g0, g1), hw + C + 0.7):
            if n == net:
                continue
            if kind in ("seg", "via"):
                if seg_seg(g0, g1, c, d) < hw + r + C - 1e-4:
                    return ("mate-" if n == mate(net) else "pair-" if n and PAIR.search(n) else "") + ("track" if kind == "seg" else "via")
            elif kind == "pad":
                if seg_rect(g0, g1, c) < hw + C - 1e-4:
                    return "pad:" + re.sub(r"\d+\.", ".", d).split(".")[0]
            elif kind == "hole":
                if seg_rect(g0, g1, c) < hw + 0.25 - 1e-4:
                    return "hole"
            elif kind == "area":
                if seg_pt(g0, g1, c) < hw + r - 1e-4:
                    return "no-track area"
        return None
    coupled = [p for p in pieces if p.coupled]
    for p in coupled:
        res = [clash_fixed(p, lv) for lv in range(len(p.levels))]
        p.ok = [r is None for r in res]
        p.why = res[0]
        p.lv = -1
        p.demote()
    # ---- the partner piece on the other leg (both legs take the same rung)
    dyn = collections.defaultdict(lambda: Grid(1.0))
    for p in coupled:
        g = p.pt(p.s0, 99), p.pt(p.s1, 99)
        dyn[p.seg.layer].add(box_of(*g), p)

    def mid(p):
        return p.pt((p.s0 + p.s1) / 2, 99)
    for p in coupled:
        m, best = mid(p), (0.45, None)
        for q in dyn[p.seg.layer].near((m[0], m[1], m[0], m[1]), 0.6):
            if q.seg.net == mate(p.seg.net):
                d = math.dist(m, mid(q))
                if d < best[0]:
                    best = (d, q)
        p.partner = best[1]

    def sync():
        ch = False
        for p in coupled:
            q = p.partner
            while q is not None and p.lv != q.lv:
                lo = p if p.lv < q.lv else q
                lo.demote()
                lo.why = lo.why or "partner leg"
                ch = True
        return ch
    # ---- widened pairs against each other
    order = sorted(coupled, key=lambda p: (pair_name(p.seg.net), p.seg.net))

    def settle():
        changed = True
        while changed:
            changed = False
            for p in order:
                while p.wide:
                    g0, g1, hw = p.geom()
                    hit = None
                    for q in dyn[p.seg.layer].near(box_of(g0, g1), hw + C + 0.7):
                        if q.seg.net == p.seg.net or q.seg.net == mate(p.seg.net):
                            continue                     # the partner leg follows by sync(); verify() checks the result
                        h0, h1, hq = q.geom()
                        if seg_seg(g0, g1, h0, h1) < hw + hq + C - 1e-4:
                            hit = q
                            break
                    if hit is None:
                        break
                    p.demote()
                    p.why = p.why or ("mate" if hit.seg.net == mate(p.seg.net) else "other pair")
                    changed = True
            changed = sync() or changed
    # ---- end conditions, minimum run, mitres
    ends = collections.defaultdict(list)                 # (net, layer, point) -> [(seg, at_b)]
    for s in segs:
        if PAIR.search(s.net):
            ends[s.net, s.layer, s.ia].append((s, False))
            ends[s.net, s.layer, s.ib].append((s, True))
    viaat = {(n, (pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1]))) for n, c, r in vias}

    def neighbour(s, at_b):
        """the one other segment at this end if the vertex is a plain bend, else None"""
        pt = s.ib if at_b else s.ia
        e = ends[s.net, s.layer, pt]
        if len(e) != 2 or (s.net, pt) in viaat:
            return None
        o = e[0] if e[1][0] is s else e[1]
        return None if o[0] is s else o

    def end_piece(s, at_b):
        return s.pieces[-1] if at_b else s.pieces[0]

    def mitred(s, at_b):
        p = end_piece(s, at_b)
        if not p.wide:
            return None
        o = neighbour(s, at_b)
        if o is None:
            return None
        q = end_piece(*o)
        if not q.wide or q.lv != p.lv or len(q.levels) != len(p.levels):
            return None
        t1 = s.u if at_b else (-s.u[0], -s.u[1])         # along the path, into the bend and out of it
        t2 = (-o[0].u[0], -o[0].u[1]) if o[1] else o[0].u
        o1 = p.sh()[0] * -t1[1] + p.sh()[1] * t1[0]
        o2 = q.sh()[0] * -t2[1] + q.sh()[1] * t2[0]
        if abs(o1 - o2) > 0.03:                          # the two sides of the bend moved to different sides
            return None
        return q

    def same(p, q):
        if p.wide != q.wide:
            return False
        return (not p.wide) or (p.lv == q.lv and math.dist(p.sh(), q.sh()) < 1e-9)

    def runs(s):
        P, i, out = s.pieces, 0, []
        while i < len(P):
            j = i
            while j + 1 < len(P) and same(P[i], P[j + 1]):
                j += 1
            out.append((i, j))
            i = j + 1
        return out

    def jogs(s, R, k):
        """(jog length taken from run k at its start, at its end, mitred start, mitred end)"""
        P = s.pieces
        i, j = R[k]
        p = P[i]
        if not p.wide:
            return 0.0, 0.0, False, False
        res = []
        for first, at_b, other in ((True, False, R[k - 1] if k else None), (False, True, R[k + 1] if k + 1 < len(R) else None)):
            if other is None:
                m = mitred(s, at_b) is not None
                res.append((0.0 if m else math.hypot(*p.sh()), m))
            else:
                q = P[other[0]]
                d = math.dist(p.sh(), q.sh())
                res.append((d if (not q.wide or p.lv < q.lv or (p.lv == q.lv and not first)) else 0.0, False))   # the jog sits in the wider run
        return res[0][0], res[1][0], res[0][1], res[1][1]

    def stabilise():
        any_change, stable = False, False
        while not stable:
            stable = True
            for s in segs:
                if not PAIR.search(s.net):
                    continue
                R = runs(s)
                for k, (i, j) in enumerate(R):
                    P = s.pieces
                    if not P[i].wide:
                        continue
                    j0, j1, m0, m1 = jogs(s, R, k)
                    need = j0 + j1 + (0.0 if ((m0 and m1) or max(j0, j1, math.hypot(*P[i].sh())) < 0.02) else a.minrun)   # a rung on the routed centre line may be short
                    if P[j].s1 - P[i].s0 < need - 1e-9:
                        for x in range(i, j + 1):
                            P[x].demote()
                            P[x].why = P[x].why or "short run"
                        stable = False
                        any_change = True
                        break
            if sync():
                stable = False
                any_change = True
        return any_change

    # ---- emit
    def mitre_pt(s, at_b):
        p, q = end_piece(s, at_b), mitred(s, at_b)
        a0, u = p.pt(0.0), p.seg.u
        c0, v = q.pt(0.0), q.seg.u
        den = u[0] * v[1] - u[1] * v[0]
        if abs(den) < 1e-6:
            return p.pt(p.s1 if at_b else p.s0)
        t = ((c0[0] - a0[0]) * v[1] - (c0[1] - a0[1]) * v[0]) / den
        return (a0[0] + t * u[0], a0[1] + t * u[1])
    cache = {}

    def ipt(pt):
        return (int(round(pt[0] * 1e6)), int(round(pt[1] * 1e6)))

    def vertex(s, at_b):
        key = (s.net, s.layer, s.ib if at_b else s.ia)
        if key not in cache:
            cache[key] = ipt(mitre_pt(s, at_b))
        return cache[key]
    nm = lambda w: int(round(w * 1e6))

    def emit():
      cache.clear()
      out = []                                           # (layer, net, ia, ib, width nm, owner pieces or None)
      stats = collections.defaultdict(lambda: collections.Counter())
      for s in segs:
          if not PAIR.search(s.net):
              continue
          P, R = s.pieces, runs(s)
          st = stats[pair_name(s.net)]
          for x in P:
              L = x.s1 - x.s0
              if not x.coupled:
                  st["fan_mm"] += L
                  continue
              st["coupled_mm"] += L
              tag = "neck" if not x.wide else "wide" if abs(x.wd() - x.levels[0][1]) < 1e-9 else "compact"
              st[tag + "_mm"] += L
              st["layer:" + s.layer + ":" + tag] += L
              if tag != "wide":
                  st["why:" + (x.why or "?")] += L
          for k, (i, j) in enumerate(R):
              p = P[i]
              s0, s1 = p.s0, P[j].s1
              j0, j1, m0, m1 = jogs(s, R, k)
              if not p.wide:
                  a0 = s.ia if i == 0 else ipt(p.pt(s0, 99))
                  b0 = s.ib if j == len(P) - 1 else ipt(p.pt(s1, 99))
                  out.append((s.layer, s.net, a0, b0, nm(s.w), None))
                  continue
              if m0:
                  w0 = vertex(s, False)
              else:
                  w0 = ipt(p.pt(s0 + j0))
                  if j0 > 0:                               # jog up from the narrower neighbour (or from the routed end)
                      q = P[R[k - 1][0]] if k else None
                      a0 = s.ia if q is None else ipt(q.pt(s0))
                      out.append((s.layer, s.net, a0, w0, nm(s.w if q is None else q.wd()), [x for x in P[i:j + 1] if x.s0 < s0 + j0 + a.piece]))
              if m1:
                  w1 = vertex(s, True)
              else:
                  w1 = ipt(p.pt(s1 - j1))
              out.append((s.layer, s.net, w0, w1, nm(p.wd()), P[i:j + 1]))
              if not m1 and j1 > 0:
                  q = P[R[k + 1][0]] if k + 1 < len(R) else None
                  b0 = s.ib if q is None else ipt(q.pt(s1))
                  out.append((s.layer, s.net, w1, b0, nm(s.w if q is None else q.wd()), [x for x in P[i:j + 1] if x.s1 > s1 - j1 - a.piece]))
      return out, stats

    def verify(out):
        """every re-drawn segment against the fixed copper and against the other nets' re-drawn copper"""
        G = collections.defaultdict(lambda: Grid(1.0))
        E = []
        for layer, net, p0, p1, w, own in out:
            e = (layer, net, (p0[0] / 1e6, p0[1] / 1e6), (p1[0] / 1e6, p1[1] / 1e6), w / 2e6, own)
            E.append(e)
            G[layer].add(box_of(e[2], e[3]), e)
        bad = set()
        for layer, net, g0, g1, hw, own in E:
            if own is None:
                continue
            hits = []
            for kind, n, c, d, r in fixed[layer].near(box_of(g0, g1), hw + C + 0.7):
                if n == net:
                    continue
                if kind in ("seg", "via") and seg_seg(g0, g1, c, d) < hw + r + C - 1e-4:
                    hits.append((c, d, r))
                elif kind == "pad" and seg_rect(g0, g1, c) < hw + C - 1e-4:
                    hits.append(None)
                elif kind == "hole" and seg_rect(g0, g1, c) < hw + 0.25 - 1e-4:
                    hits.append(None)
                elif kind == "area" and seg_pt(g0, g1, c) < hw + r - 1e-4:
                    hits.append(None)
            for e in G[layer].near(box_of(g0, g1), hw + C + 0.7):
                if e[1] != net and seg_seg(g0, g1, e[2], e[3]) < hw + e[4] + C - 1e-4:
                    hits.append((e[2], e[3], e[4]))
            if not hits:
                continue
            if len(own) <= 3:
                bad.update(own)
                continue
            n0 = len(bad)
            for x in own:                                # only the pieces of a long run that are in the way
                h0, h1, hx = x.geom()
                for h in hits:
                    if h is None or seg_seg(h0, h1, h[0], h[1]) < hx + h[2] + C - 1e-4:
                        bad.add(x)
                        break
            if len(bad) == n0:
                bad.update(own[:1] + own[-1:])
        return bad
    rounds = 0
    while True:
        settle()
        if stabilise():
            continue
        out, stats = emit()
        bad = verify(out)
        rounds += 1
        if not bad or rounds > 60:
            break
        for x in bad:
            if x.wide:
                x.demote()
                x.why = x.why or "transition"
    print("verify rounds", rounds, "left over", len(bad))
    out = [o for o in out if math.hypot(o[2][0] - o[3][0], o[2][1] - o[3][1]) > 1000]   # nothing shorter than 1 um
    tot = collections.Counter()
    for st in stats.values():
        tot.update(st)
    rep = {"board": a.board, "outer": a.outer, "inner": a.inner, "slide": a.slide, "clearance": C,
           "pairs": len(stats), "coupled_mm": round(tot["coupled_mm"], 1), "wide_mm": round(tot["wide_mm"], 1),
           "compact_mm": round(tot["compact_mm"], 1), "neck_mm": round(tot["neck_mm"], 1), "fan_mm": round(tot["fan_mm"], 1),
           "wide_pct_of_coupled": round(100 * tot["wide_mm"] / max(tot["coupled_mm"], 1e-9), 1),
           "by_layer": {k[6:]: round(v, 1) for k, v in sorted(tot.items()) if k.startswith("layer:")},
           "not_at_target_reasons_mm": {k[4:]: round(v, 1) for k, v in sorted(tot.items(), key=lambda kv: -kv[1]) if k.startswith("why:")},
           "per_pair": {n: {"coupled_mm": round(st["coupled_mm"], 2), "wide_mm": round(st["wide_mm"], 2),
                            "compact_mm": round(st["compact_mm"], 2), "neck_mm": round(st["neck_mm"], 2), "fan_mm": round(st["fan_mm"], 2),
                            "neck_reasons_mm": {k[4:]: round(v, 2) for k, v in st.items() if k.startswith("why:")}}
                        for n, st in sorted(stats.items())}}
    print(json.dumps({k: v for k, v in rep.items() if k != "per_pair"}, indent=1))
    if a.report:
        if a.trace:                                      # every piece not at the target of the named pairs
            rep["trace"] = [[p.seg.net, p.seg.layer, round(m[0], 2), round(m[1], 2), p.lv if p.wide else -1, p.why]
                            for p in coupled for m in [p.pt((p.s0 + p.s1) / 2, 99)]
                            if any(p.seg.net.startswith(x) for x in a.trace) and (not p.wide or p.lv > 0)]
        json.dump(rep, open(a.report, "w"), indent=1)
    if a.dry:
        return
    for s in segs:
        if PAIR.search(s.net) and s.obj is not None:
            board.Remove(s.obj)
    for layer, net, p0, p1, w, own in out:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(*p0))
        t.SetEnd(pcbnew.VECTOR2I(*p1))
        t.SetWidth(w)
        t.SetLayer(board.GetLayerID(layer))
        t.SetNet(board.FindNet(net))
        board.Add(t)
    dst = pathlib.Path(a.out or a.board)
    pro = pathlib.Path(a.board).with_suffix(".kicad_pro")
    keep = pro.read_bytes() if pro.exists() else None
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(dst), board)
    if keep is not None:
        dst.with_suffix(".kicad_pro").write_bytes(keep)
    dst.with_suffix(".kicad_prl").unlink(missing_ok=True)
    if a.routes:
        r = json.load(open(a.routes))
        r["tracks"] = [t for t in r["tracks"] if not PAIR.search(t[1])] + [[l, n, p0[0], p0[1], p1[0], p1[1], w] for l, n, p0, p1, w, own in out]
        json.dump(r, open(a.routes, "w"), separators=(",", ":"))
    print("written", dst, "pair segments", len(out))


def two(s):
    return [tuple(float(v) for v in x.split(",")) for x in s.split(";")]


def parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--out")
    ap.add_argument("--routes")
    ap.add_argument("--report")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--trace", type=lambda s: s.split(","), default=[], help="net name prefixes to list piece by piece in the report")
    ap.add_argument("--outer", type=two, default=[(0.30, 0.17)])
    ap.add_argument("--inner", type=two, default=[(0.16, 0.125)])
    ap.add_argument("--slide", type=lambda s: [float(v) for v in s.split(",") if v], default=[], help="sideways moves of a whole pair to try, mm")
    ap.add_argument("--clearance", type=float, default=0.09)
    ap.add_argument("--piece", type=float, default=0.2)
    ap.add_argument("--minrun", type=float, default=0.6)
    ap.add_argument("--gapmin", type=float, default=0.08, help="routed edge gap that counts as coupled, from")
    ap.add_argument("--gapmax", type=float, default=0.21, help="... to")
    ap.add_argument("--absorb-gap", dest="absorb_gap", type=float, default=0.3)
    ap.add_argument("--absorb-end", dest="absorb_end", type=float, default=0.6)
    return ap


if __name__ == "__main__":
    run(parser().parse_args())
