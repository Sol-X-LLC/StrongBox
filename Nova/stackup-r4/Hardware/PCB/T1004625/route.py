#!/usr/bin/env python3
"""Route the generated board and save the copper to routes.json.

Negotiated-congestion grid router (PathFinder style) over four signal layers
(F.Cu, In2.Cu, In5.Cu, B.Cu), followed by intra-pair length tuning, ground
return vias and thermal vias. SuperSpeed and USB 2.0 pairs are routed coupled
on F.Cu, In2.Cu (stripline, its own solved width) or B.Cu. KiCad DRC is the
judge: copper it rejects is ripped up and routed again.
generate_kicad.py replays routes.json, so regeneration stays deterministic.

usage: route.py            (needs g++, numpy, KiCad 10 pcbnew and kicad-cli)
"""
import ctypes, json, math, os, pickle, random, re, subprocess, sys, time
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__" and os.path.exists(os.path.join(HERE, "routes.json")):
    os.remove(os.path.join(HERE, "routes.json"))
import design as D
import generate_kicad as G

RES = 0.1
NX, NY = int(round(G.BW / RES)) + 1, int(round(G.BH / RES)) + 1
N = NX * NY
LNAME = ["F.Cu", "In2.Cu", "In5.Cu", "B.Cu"]
NL = 4
PAIR_LAYERS = (0, 1, 3)
OUTER, INNER = G.GEO["outer"], G.GEO["inner"]
WID = [OUTER["width_mm"], INNER["width_mm"], INNER["width_mm"], OUTER["width_mm"]]
GAP = [OUTER["gap_mm"], INNER["gap_mm"], INNER["gap_mm"], OUTER["gap_mm"]]
PITCH = [w + g for w, g in zip(WID, GAP)]
# Breakout (pad or via to the start of the coupled run) width per layer. Equal to WID unless si-geometry.json gives
# "neck_mm": wide pairs do not fit between connector pad rows, so the breakout is necked and its length is reported.
NECK = [G.GEO.get("neck_mm", {}).get(n, w) for n, w in zip(("outer", "inner", "inner", "outer"), WID)]
CLR = 0.093                       # KiCad rule is 0.09; the margin covers grid rounding
VIA, DRILL = 0.4, 0.2
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
# half widths of the query classes, per layer
CLS = {"T": [0.05] * 4, "S": [0.07] * 4, "N": [0.125] * 4, "V": [VIA / 2] * 4, "H": [0.3] * 4,
       "P": [p / 2 + w / 2 for p, w in zip(PITCH, WID)]}
PLANE_LAYERS = {"In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu"}
T = pcbnew.ToMM


def cls_of(width):
    return "T" if width <= 0.101 else "S" if width <= 0.141 else "N" if width <= 0.251 else "V" if width <= 0.401 else "H"


# ------------------------------------------------------------ C++ kernels
def load_core():
    so = os.path.join("/tmp", "t1004625_router_core.so")
    subprocess.run(["g++", "-O3", "-march=native", "-shared", "-fPIC", "-std=c++17",
                    os.path.join(HERE, "router_core.cpp"), "-o", so], check=True)
    lib = ctypes.CDLL(so)
    lib.stamp_seg.restype = lib.astar_single.restype = lib.astar_pair.restype = ctypes.c_int
    return lib


def P(a):
    return a.ctypes.data_as(ctypes.c_void_p) if a is not None else None


CF, CD, CI = ctypes.c_float, ctypes.c_double, ctypes.c_int


# ------------------------------------------------------------ exact geometry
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
    """Copper obstacle: rectangle (x0,y0,x1,y1) or capsule (a,b,r)."""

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
    def __init__(self, clr=CLR):
        self.buckets, self.clr = {}, clr

    def add(self, it):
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
        m = half + self.clr
        if min(a[0], b[0]) - half < 0.3 or max(a[0], b[0]) + half > G.BW - 0.3 or \
           min(a[1], b[1]) - half < 0.3 or max(a[1], b[1]) + half > G.BH - 0.3:
            return False
        for it in self.near(min(a[0], b[0]) - m, min(a[1], b[1]) - m, max(a[0], b[0]) + m, max(a[1], b[1]) + m):
            if it.net not in own and layer in it.layers and it.dist_seg(a, b) < m - 1e-4:
                return False
        return all(min(seg_pt(a, b, h) for h in (hh,)) >= G.WASHER_R + half for hh in G.HOLES
                   if abs(hh[0] - a[0]) < 30 and abs(hh[1] - a[1]) < 30)

    def clear_via(self, p, own):
        m = VIA / 2 + self.clr
        if not (0.6 < p[0] < G.BW - 0.6 and 0.6 < p[1] < G.BH - 0.6):
            return False
        if any(math.dist(p, h) < G.WASHER_R + VIA / 2 for h in G.HOLES):
            return False
        return all(it.net in own or it.dist_pt(p) >= m - 1e-4 for it in self.near(p[0] - m, p[1] - m, p[0] + m, p[1] + m))


class Pad:
    def __init__(self, f, p):
        self.ref, self.num, self.net = f.GetReference(), p.GetNumber(), p.GetNetname()
        c, bb = p.GetPosition(), p.GetBoundingBox()
        self.c = (T(c.x), T(c.y))
        self.rect = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
        self.layers = tuple(i for i, l in ((0, pcbnew.F_Cu), (3, pcbnew.B_Cu)) if p.IsOnLayer(l))
        self.tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if self.tht:
            self.layers = (0, 1, 2, 3)
        self.bga = False                  # 88-QFN hubs: no ball-grid via field
        self.w, self.h = self.rect[2] - self.rect[0], self.rect[3] - self.rect[1]
        self.virtual = False


class Virtual:
    """Point on In2 where the two legs of an inner-ball pair, routed singly out of the via field, couple up."""

    def __init__(self, name, net, c):
        self.ref, self.num, self.net, self.c = name, net, net, c
        self.rect = (c[0] - 0.02, c[1] - 0.02, c[0] + 0.02, c[1] + 0.02)
        self.layers, self.tht, self.bga, self.virtual = (1,), False, False, True
        self.w = self.h = 0.04


def read_pads(board):
    return [Pad(f, p) for f in board.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)]


# ------------------------------------------------------------ pair breakouts
def add45(path, a, b):
    """append a -> b using one axis-aligned and one 45 degree piece"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = min(abs(dx), abs(dy))
    mid = (b[0] - math.copysign(d, dx), b[1] - math.copysign(d, dy))
    for p in (mid, b):
        if math.dist(path[-1], p) > 1e-3:
            path.append(p)


class End:
    """One pair breakout: pad -> (optional via pair) -> start of the coupled section at s."""

    def __init__(self, layer, s, d, pathP, pathN, vias, fpaths, side, cost):
        self.layer, self.s, self.d, self.pathP, self.pathN = layer, s, d, pathP, pathN
        self.vias, self.fpaths, self.side, self.cost = vias, fpaths, side, cost


def snap(v):
    return round(v / RES) * RES


def ends_for(world, padP, padN, netP, netN, flip):
    """Candidate breakouts for one end. flip = arriving."""
    own = (netP, netN)
    pp, pn = padP.c, padN.c
    ax, ay = pp[0] - pn[0], pp[1] - pn[1]
    al = math.hypot(ax, ay)
    starts = [(0, pp, pn, [], None, 0.0)]           # layer, qp, qn, vias, F stubs, cost
    via_starts = []
    if padP.virtual:
        starts = [(1, pp, pn, [], None, 0.0)]
    elif padP.bga:
        if world.clear_via(pp, (netP,)) and world.clear_via(pn, (netN,)):
            via_starts.append((pp, pn, [(netP, pp), (netN, pn)], None, 3.0))
    else:
        found = 0
        for off in (0.65, 0.75, 1.1, 1.5, 2.0, 2.8):
            for sgn in (1, -1):
                nx, ny = -ay / al * sgn, ax / al * sgn
                grow = max(0.0, (0.5 - al) / 2)
                q = (lambda v: round(v, 3)) if off == 0.65 else snap     # 0.65: corridor between receptacle pad rows
                vp = (q(pp[0] + nx * off + ax / al * grow), q(pp[1] + ny * off + ay / al * grow))
                vn = (q(pn[0] + nx * off - ax / al * grow), q(pn[1] + ny * off - ay / al * grow))
                if math.dist(vp, vn) < VIA + CLR or not (world.clear_via(vp, (netP,)) and world.clear_via(vn, (netN,))):
                    continue
                fp, fn = [pp], [pn]
                add45(fp, pp, vp)
                add45(fn, pn, vn)
                if not all(world.clear_seg(p[i], p[i + 1], NECK[0] / 2, 0, (net,)) for p, net in ((fp, netP), (fn, netN))
                           for i in range(len(p) - 1)):
                    continue
                if any(seg_seg(a, b, c, d) < NECK[0] + CLR for a, b in zip(fp, fp[1:]) for c, d in zip(fn, fn[1:])):
                    continue
                via_starts.append((vp, vn, [(netP, vp), (netN, vn)], (fp, fn), 3.0 + off))
                found += 1
            if found >= 4:
                break
    for vp, vn, vias, fpaths, cost in via_starts:
        for layer in (1, 3):
            starts.append((layer, vp, vn, vias, fpaths, cost + (0.3 if layer == 3 else 0.0)))
    out = []
    for layer, qp, qn, vias, fpaths, cost in starts:
        w, pitch, wn = WID[layer], PITCH[layer], NECK[layer]
        mm_ = ((qp[0] + qn[0]) / 2, (qp[1] + qn[1]) / 2)
        for k, (dx, dy) in enumerate(DIRS):
            n = math.hypot(dx, dy)
            u = (dx / n, dy / n)
            if abs(u[0] * ax + u[1] * ay) / al > 0.75 or (padP.virtual and u[0] * padP.out[0] + u[1] * padP.out[1] < 0.5):
                continue
            left = (-u[1], u[0])
            across = (qp[0] - qn[0]) * left[0] + (qp[1] - qn[1]) * left[1]
            if abs(across) < 0.05:
                continue
            side = 1 if across > 0 else -1              # which side of the travel direction is P on
            for L in (0.6, 0.9, 1.3, 1.8, 2.5, 3.5, 4.8):
                s = (snap(mm_[0] + u[0] * L), snap(mm_[1] + u[1] * L))
                paths, ok = [], True
                for q, sg, net in ((qp, side, netP), (qn, -side, netN)):
                    tgt = (s[0] + left[0] * sg * pitch / 2, s[1] + left[1] * sg * pitch / 2)
                    path = [q]
                    lead = min(0.3, max(0.0, L - 0.35))
                    w1 = (q[0] + u[0] * lead, q[1] + u[1] * lead)
                    if math.dist(q, w1) > 1e-3:
                        path.append(w1)
                    add45(path, path[-1], tgt)
                    if not all(world.clear_seg(path[i], path[i + 1], wn / 2, layer, (net,)) for i in range(len(path) - 1)):
                        ok = False
                        break
                    paths.append(path)
                if ok and vias:
                    for (net, v), other in ((vias[0], paths[1]), (vias[1], paths[0])):
                        if any(seg_pt(a, b, v) < VIA / 2 + wn / 2 + CLR for a, b in zip(other, other[1:])):
                            ok = False
                if not ok or min(seg_seg(a, b, c, d) for a, b in zip(paths[0], paths[0][1:])
                                 for c, d in zip(paths[1], paths[1][1:])) < wn + CLR - 1e-4:
                    continue
                if not world.clear_seg(s, s, pitch / 2 + w / 2, layer, own):
                    continue
                d = (k + 4) % 8 if flip else k
                sd = -side if flip else side      # expressed in travel direction
                out.append(End(layer, s, d, paths[0], paths[1], vias, fpaths, sd, cost + L))
    return out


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


# ------------------------------------------------------------ units
class Unit:
    def __init__(self, name, nets):
        self.name, self.nets = name, nets
        self.tracks, self.vias = [], []        # (layer, net, a, b, w), (net, p)
        self.stamps = {}                       # net -> {cls: idx}
        self.probe = []                        # (cls, idx) used to detect conflicts
        self.failed = None
        self.direct = False


class Router:
    def __init__(self, board):
        self.lib = load_core()
        self.board = board
        self.pads = read_pads(board)
        self.by_key, self.all_pads = {}, {}
        for p in self.pads:
            if p.num:
                self.by_key.setdefault((p.ref, p.num), p)
                self.all_pads.setdefault((p.ref, p.num), []).append(p)
        names = sorted({p.net for p in self.pads if p.net})
        self.nid = {n: i + 1 for i, n in enumerate(names)}
        self.static = {k: np.zeros(NL * N, np.int32) for k in CLS}
        self.vstatic = np.zeros(N, np.int32)
        self.usage = {k: np.zeros(NL * N, np.uint16) for k in CLS}
        self.hist = np.zeros(NL * N, np.float32)
        self.world = World()
        self.plane = G.plane_rects()
        self.buf = np.zeros(N, np.int32)
        self.path = np.zeros(200000, np.int32)
        self.net_units = {}
        self._static()

    # ---- static obstacles
    @staticmethod
    def rect_nodes(rect, r):
        x0, y0, x1, y1 = rect
        ix = np.arange(max(0, int(math.floor((x0 - r) / RES))), min(NX - 1, int(math.ceil((x1 + r) / RES))) + 1)
        iy = np.arange(max(0, int(math.floor((y0 - r) / RES))), min(NY - 1, int(math.ceil((y1 + r) / RES))) + 1)
        X, Y = ix * RES, iy * RES
        dx = np.maximum(np.maximum(x0 - X, X - x1), 0)
        dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)
        m = dx[None, :] ** 2 + dy[:, None] ** 2 < (r - 1e-6) ** 2
        return (iy[:, None] * NX + ix[None, :])[m]

    def disc_nodes(self, c, r):
        n = self.lib.stamp_seg(NX, NY, CD(c[0] / RES), CD(c[1] / RES), CD(c[0] / RES), CD(c[1] / RES), CD(r / RES), P(self.buf), N)
        return self.buf[:n].copy()

    @staticmethod
    def own(arr, idx, net):
        v = arr[idx]
        arr[idx] = np.where((v == 0) | (v == net), net, -1)

    def _static(self):
        ep = []
        for p in self.pads:
            nid = self.nid.get(p.net, -1)
            circle = p.bga
            for layer in p.layers:
                self.world.add(Item(p.net or "?", (layer,), rect=p.rect))
                for k in CLS:
                    r = CLS[k][layer] + CLR
                    idx = self.disc_nodes(p.c, r + p.w / 2) if circle else self.rect_nodes(p.rect, r)
                    self.own(self.static[k][layer * N:(layer + 1) * N], idx, nid)
            r = VIA / 2 + CLR
            self.own(self.vstatic, self.disc_nodes(p.c, r + p.w / 2) if circle else self.rect_nodes(p.rect, r), -1)
            if p.bga and p.net:
                ep.append((int(round(p.c[1] / RES)) * NX + int(round(p.c[0] / RES)), nid, p))
            if p.ref.startswith("UM") and p.num == "31" and p.w > 1:
                x0, y0, x1, y1 = p.rect
                ix = np.arange(int(math.ceil((x0 + 0.25) / RES)), int((x1 - 0.25) / RES) + 1)
                iy = np.arange(int(math.ceil((y0 + 0.25) / RES)), int((y1 - 0.25) / RES) + 1)
                for j in iy:
                    for i in ix:
                        ep.append((j * NX + i, nid, None))
        for node, nid, p in ep:          # via-in-pad: BGA ball centres and mux exposed pads only
            self.vstatic[node] = nid
        # rule areas inside footprints (receptacle keep-outs)
        for f in self.board.GetFootprints():
            for z in f.Zones():
                if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                    bb = z.GetBoundingBox()
                    rect = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
                    for i, l in ((0, pcbnew.F_Cu), (3, pcbnew.B_Cu)):
                        if not z.IsOnLayer(l):
                            continue
                        self.world.add(Item("?keepout", (i,), rect=rect))
                        for k in CLS:
                            self.static[k][i * N + self.rect_nodes(rect, CLS[k][i] + 0.01)] = -1
                        self.vstatic[self.rect_nodes(rect, VIA / 2 + 0.01)] = -1
        # mounting washers and board edge
        for h in G.HOLES:
            for k in CLS:
                for layer in range(NL):
                    self.static[k][layer * N + self.disc_nodes(h, G.WASHER_R + CLS[k][layer])] = -1
            self.vstatic[self.disc_nodes(h, G.WASHER_R + VIA / 2)] = -1
        X, Y = np.arange(NX) * RES, np.arange(NY) * RES
        for k in CLS:
            for layer in range(NL):
                m = 0.3 + CLS[k][layer]
                s = self.static[k][layer * N:(layer + 1) * N].reshape(NY, NX)
                s[:, (X < m) | (X > G.BW - m)] = -1
                s[(Y < m) | (Y > G.BH - m), :] = -1
        s = self.vstatic.reshape(NY, NX)
        s[:, (X < 0.7) | (X > G.BW - 0.7)] = -1
        s[(Y < 0.7) | (Y > G.BH - 0.7), :] = -1
        # plane patches on the In5 signal layer
        for net, layer, rect, prio in self.plane:
            if layer == "In5.Cu":
                for k in CLS:
                    self.static[k][2 * N + self.rect_nodes(rect, CLS[k][2] + 0.1)] = -1

    def zone_mask(self, net):
        """nodes where a via of `net` lands in filled plane copper of that net"""
        m = np.zeros((NY, NX), np.uint8)

        def box(rect, inset, val):
            x0, y0, x1, y1 = rect
            m[max(0, int(math.ceil((y0 + inset) / RES))):max(0, int((y1 - inset) / RES) + 1),
              max(0, int(math.ceil((x0 + inset) / RES))):max(0, int((x1 - inset) / RES) + 1)] = val
        for n, layer, rect, prio in self.plane:
            if n == net:
                part = np.zeros_like(m)
                x0, y0, x1, y1 = rect
                part[int(math.ceil((y0 + 0.4) / RES)):int((y1 - 0.4) / RES) + 1, int(math.ceil((x0 + 0.4) / RES)):int((x1 - 0.4) / RES) + 1] = 1
                for n2, l2, r2, p2 in self.plane:
                    if l2 == layer and p2 > prio:
                        a, b, c, d = r2
                        part[max(0, int((b - 0.4) / RES)):int((d + 0.4) / RES) + 1, max(0, int((a - 0.4) / RES)):int((c + 0.4) / RES) + 1] = 0
                m |= part
        return m.ravel()

    # ---- stamping
    def seg_idx(self, a, b, r):
        n = self.lib.stamp_seg(NX, NY, CD(a[0] / RES), CD(a[1] / RES), CD(b[0] / RES), CD(b[1] / RES), CD(r / RES), P(self.buf), N)
        return self.buf[:n].copy()

    def make_stamps(self, u):
        u.stamps = {}
        acc = {}
        for layer, net, a, b, w in u.tracks:
            for k in CLS:
                acc.setdefault((net, k), []).append(self.seg_idx(a, b, w / 2 + CLS[k][layer] + CLR) + layer * N)
        for net, p in u.vias:
            for k in CLS:
                for layer in range(NL):
                    acc.setdefault((net, k), []).append(self.seg_idx(p, p, VIA / 2 + CLS[k][layer] + CLR) + layer * N)
        for (net, k), v in acc.items():
            u.stamps.setdefault(net, {})[k] = np.unique(np.concatenate(v))

    def apply(self, u, sign, nets=None):
        for net, st in u.stamps.items():
            if nets is None or net in nets:
                for k, idx in st.items():
                    if sign > 0:
                        self.usage[k][idx] += 1
                    else:
                        self.usage[k][idx] -= 1

    def siblings(self, u):
        seen = []
        for n in u.nets:
            for v in self.net_units.get(n, ()):
                if v is not u and v not in seen:
                    seen.append(v)
        return seen

    def conflicted(self, u):
        if u.direct:
            return []
        sib = self.siblings(u)
        self.apply(u, -1)
        for v in sib:
            self.apply(v, -1, u.nets)
        bad = [(k, idx[self.usage[k][idx] > 0]) for k, idx in u.probe]
        for v in sib:
            self.apply(v, 1, u.nets)
        self.apply(u, 1)
        return [(k, i) for k, i in bad if len(i)]

    def probe_path(self, pts, layer, width):
        out = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, int(math.dist(a, b) / RES))
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                out.append(layer * N + int(round(y / RES)) * NX + int(round(x / RES)))
        return (cls_of(width), np.unique(np.array(out, np.int64)))

    def probe_via(self, p):
        xs = {int(math.floor(p[0] / RES + 1e-6)), int(math.ceil(p[0] / RES - 1e-6))}
        ys = {int(math.floor(p[1] / RES + 1e-6)), int(math.ceil(p[1] / RES - 1e-6))}
        return ("V", np.array([l * N + j * NX + i for l in range(NL) for i in xs for j in ys], np.int64))

    # ---- single nets and plane fan-out
    def width_for(self, net, a, b):
        small = min(min(a.w, a.h), min(b.w, b.h) if b else 9)
        if a.bga or (b and b.bga):
            return 0.1
        base = 0.1
        if net.startswith(("VBUS_J", "VBUS_US_")) and "SNS" not in net:
            base = 0.6
        elif net.endswith("_SW") or net == "+5V_IN" or net.startswith("+5V"):
            base = 0.6
        elif net.startswith(("+", "VBUS_DS")) or net == "GND":
            base = 0.25
        if (a.ref.startswith("J") or (b and b.ref.startswith("J"))) and base > 0.25:
            base = 0.25 if small >= 0.29 else 0.1
        if small < 0.21:
            return 0.1
        if small < 0.45:
            return min(base, 0.25)
        return base

    def pad_nodes(self, p, width):
        x0, y0, x1, y1 = p.rect
        dx, dy = min(width / 2, p.w / 2), min(width / 2, p.h / 2)
        if p.bga:
            dx = dy = p.w / 2 - 0.01
        elif p.ref.startswith("TP"):        # round pad: stay near the centre, the box corners are bare laminate
            dx = dy = p.w * 0.3
        elif p.tht:
            dx, dy = p.w * 0.3, p.h * 0.3
        xs = range(int(math.ceil((x0 + dx) / RES - 1e-6)), int((x1 - dx) / RES + 1e-6) + 1)
        ys = range(int(math.ceil((y0 + dy) / RES - 1e-6)), int((y1 - dy) / RES + 1e-6) + 1)
        nodes = [j * NX + i for j in ys for i in xs] or [int(round(p.c[1] / RES)) * NX + int(round(p.c[0] / RES))]
        return [l * N + n for l in p.layers for n in nodes]

    def run_single(self, net, cls, sources, target, tvia, tbb, pres, via_cost, window):
        src = np.array(sources, np.int32)
        allowed = np.array([1, 1, 1, 1], np.uint8)
        bb = (CI * 4)(*tbb)
        for win in (window, (0, 0, NX - 1, NY - 1)):
            n = self.lib.astar_single(NX, NY, NL, self.nid[net], P(allowed), P(self.static[cls]), P(self.usage[cls]),
                                      P(self.hist), P(self.vstatic), P(self.usage["V"]), CF(pres), CF(via_cost),
                                      P(src), len(src), P(target), P(tvia), bb, (CI * 4)(*win), P(self.path), len(self.path))
            if n:
                return [int(v) for v in self.path[:n][::-1]]
        return None

    @staticmethod
    def xy(s):
        node = s % N
        return (node % NX * RES, node // NX * RES)

    def emit(self, u, net, states, width):
        """grid path -> segments and vias"""
        pts = [self.xy(s) for s in states]
        layers = [s // N for s in states]
        i = 0
        while i + 1 < len(states):
            if layers[i + 1] != layers[i]:
                u.vias.append((net, pts[i]))
                i += 1
                continue
            d = (round((pts[i + 1][0] - pts[i][0]) / RES), round((pts[i + 1][1] - pts[i][1]) / RES))
            j = i + 1
            while j + 1 < len(states) and layers[j + 1] == layers[i] and \
                    (round((pts[j + 1][0] - pts[j][0]) / RES), round((pts[j + 1][1] - pts[j][1]) / RES)) == d:
                j += 1
            u.tracks.append((layers[i], net, pts[i], pts[j], width))
            i = j

    def route_net(self, u, pres):
        net = u.nets[0]
        pads = u.pads
        done = [pads[0]]
        rest = pads[1:]
        tree = set()
        while rest:
            a, b = min(((a, b) for a in done for b in rest), key=lambda t: (math.dist(t[0].c, t[1].c), t[1].ref, t[1].num))
            width = self.width_for(net, a, b)
            cls = cls_of(width)
            src = sorted(tree | {s for p in done for s in self.pad_nodes(p, width)})
            tgt = self.pad_nodes(b, width)
            target = np.zeros(NL * N, np.uint8)
            target[np.array(tgt)] = 1
            xs, ys = [t % N % NX for t in tgt], [t % N // NX for t in tgt]
            tbb = (min(xs), min(ys), max(xs), max(ys))
            ax, ay = int(a.c[0] / RES), int(a.c[1] / RES)
            m = 120
            window = (max(0, min(ax, tbb[0]) - m), max(0, min(ay, tbb[1]) - m), min(NX - 1, max(ax, tbb[2]) + m), min(NY - 1, max(ay, tbb[3]) + m))
            path = self.run_single(net, cls, src, target, None, tbb, pres, 8.0, window)
            if path is None:
                u.failed = f"no path {a.ref}.{a.num} -> {b.ref}.{b.num}"
            else:
                self.emit(u, net, path, width)
                u.probe.append((cls, np.array([s for s in path], np.int64)))
                for i in range(len(path) - 1):
                    if path[i] // N != path[i + 1] // N:
                        u.probe.append(("V", np.array([l * N + path[i] % N for l in range(NL)], np.int64)))
                tree |= set(path)
            done.append(b)
            rest = [p for p in rest if p is not b]

    def route_leg(self, u, pres):
        net, ball, v = u.nets[0], u.pads[0], u.pads[1]
        node = int(round(v.c[1] / RES)) * NX + int(round(v.c[0] / RES))
        target = np.zeros(NL * N, np.uint8)
        target[N + node] = 1            # must arrive on In2 (a via at the point is allowed)
        tbb = (node % NX, node // NX, node % NX, node // NX)
        path = self.run_single(net, "T", self.pad_nodes(ball, 0.1), target, None, tbb, pres, 6.0,
                               (max(0, tbb[0] - 90), max(0, tbb[1] - 90), min(NX - 1, tbb[0] + 90), min(NY - 1, tbb[1] + 90)))
        if path is None:
            u.failed = f"no escape {ball.ref}.{ball.num}"
            return
        self.emit(u, net, path, 0.1)
        end = self.xy(path[-1])
        if math.dist(end, v.c) > 1e-3:
            u.tracks.append((1, net, end, v.c, 0.1))
        u.probe.append(("T", np.array(path, np.int64)))
        for i in range(len(path) - 1):
            if path[i] // N != path[i + 1] // N:
                u.probe.append(("V", np.array([l * N + path[i] % N for l in range(NL)], np.int64)))

    def route_fan(self, u, pres):
        net, pad = u.nets[0], u.pads[0]
        width = 0.1 if pad.bga else min(0.25, pad.w, pad.h) if min(pad.w, pad.h) >= 0.21 else 0.1
        if u.count > 1:
            width = min(0.6, pad.w, pad.h)
        cls = cls_of(width)
        zm = u.zmask
        px, py = int(round(pad.c[0] / RES)), int(round(pad.c[1] / RES))
        target = np.tile(zm, NL)
        zm2 = zm.copy()
        if u.count == 1:          # vias already placed on this net are free: balls share them
            for v_ in self.net_units.get(net, ()):
                if v_ is not u:
                    for _, q in v_.vias:
                        j = int(round(q[1] / RES)) * NX + int(round(q[0] / RES))
                        if zm2[j]:
                            zm2[j] = 2
        taken = []
        for k in range(u.count):
            src = self.pad_nodes(pad, width)
            if k:
                for p in taken:
                    for l in range(NL):
                        target[l * N + self.disc_nodes(p, VIA + 0.06)] = 0
            # nearest plane copper, for the heuristic
            yy, xx = None, None
            for r in (12, 40, 120, 400, 1600):
                y0, x0 = max(0, py - r), max(0, px - r)
                sub = zm.reshape(NY, NX)[y0:py + r + 1, x0:px + r + 1]
                if sub.any():
                    yy, xx = np.nonzero(sub)
                    break
            tbb = (x0 + int(xx.min()), y0 + int(yy.min()), x0 + int(xx.max()), y0 + int(yy.max()))
            window = (max(0, min(px, tbb[0]) - 60), max(0, min(py, tbb[1]) - 60), min(NX - 1, max(px, tbb[2]) + 60), min(NY - 1, max(py, tbb[3]) + 60))
            path = self.run_single(net, cls, src, target, zm2, tbb, pres, 14.0 if pad.bga else 4.0, window)
            if path is None:
                if not k:
                    u.failed = f"no plane via for {pad.ref}.{pad.num}"
                return
            v = self.xy(path[-1])
            self.emit(u, net, path, width)
            u.vias.append((net, v))
            taken.append(v)
            if len(path) > 1:
                u.probe.append((cls, np.array(path, np.int64)))
            for i in range(len(path) - 1):
                if path[i] // N != path[i + 1] // N:
                    u.probe.append(("V", np.array([l * N + path[i] % N for l in range(NL)], np.int64)))
            u.probe.append(self.probe_via(v))

    # ---- coupled pairs
    def prepare_pair(self, u):
        netP, netN = u.nets
        pa, na, pb, nb = u.pads
        u.sa = ends_for(self.world, pa, na, netP, netN, False)
        u.sb = ends_for(self.world, pb, nb, netP, netN, True)
        for e in u.sa + u.sb:
            e.probe = [self.probe_path(e.pathP, e.layer, NECK[e.layer]), self.probe_path(e.pathN, e.layer, NECK[e.layer])]
            if e.fpaths:
                e.probe += [self.probe_path(e.fpaths[0], 0, NECK[0]), self.probe_path(e.fpaths[1], 0, NECK[0])]
            e.probe += [self.probe_via(v) for _, v in e.vias]
            e.probe = [(k, np.unique(np.concatenate([i for kk, i in e.probe if kk == k]))) for k in sorted({k for k, _ in e.probe})]
        u.banned = set()

    def end_cost(self, e, pres):
        c = e.cost / RES
        for k, idx in e.probe:
            c += pres * float(self.usage[k][idx].sum()) + float(self.hist[idx].sum()) * 0.5
        return c

    def direct_pair(self, u):
        netP, netN = u.nets
        pa, na, pb, nb = u.pads
        if math.dist(pa.c, pb.c) > 4.0 or pa.bga or pb.bga:
            return False
        ends = [(pb, nb, False), (nb, pb, True)] if u.swappable else [(pb, nb, False)]
        for qp, qn, swap in ends:
            for lead in (0.45, 0.6, 0.8, 0.3):
                legs = []
                for a, b, net in ((pa, qp, netP), (na, qn, netN)):
                    sx = lead if b.c[0] > a.c[0] else -lead
                    path = [a.c, (a.c[0] + sx, a.c[1])]
                    add45(path, path[-1], (b.c[0] - sx * 0.6, b.c[1]))
                    add45(path, path[-1], b.c)
                    if not all(self.world.clear_seg(p, q, WID[0] / 2, 0, (netP, netN) if i in (0, len(path) - 2) else (net,))
                               for i, (p, q) in enumerate(zip(path, path[1:]))):
                        break
                    legs.append(path)
                if len(legs) < 2 or any(seg_seg(a, b, c, d) < WID[0] + CLR for a, b in zip(legs[0], legs[0][1:])
                                        for c, d in zip(legs[1], legs[1][1:])):
                    continue
                at_a = swap and pb.ref != nb.ref
                nx_, ny_ = (netN, netP) if at_a else (netP, netN)
                for net, path in ((nx_, legs[0]), (ny_, legs[1])):
                    u.tracks += [(0, net, a, b, WID[0]) for a, b in zip(path, path[1:]) if math.dist(a, b) > 1e-3]
                    u.probe.append(self.probe_path(path, 0, WID[0]))
                u.info = dict(layer="F.Cu", swapped=swap, coupled_mm=0.0)
                u.swap = ([pa.ref, pa.num, na.num] if at_a else [pb.ref, pb.num, nb.num]) if swap else None
                return True
        return False

    def route_pair(self, u, pres):
        netP, netN = u.nets
        u.swap = None
        u.direct = self.direct_pair(u)      # pad-to-pad link: fixed geometry, everything else routes round it
        if u.direct:
            return
        for attempt in range(8):
            best = None
            for sides in (((1, -1),) if u.swappable else ((1,), (-1,))):
                sa = [e for e in u.sa if e.side in sides and id(e) not in u.banned]
                sb = [e for e in u.sb if (u.swappable or e.side in sides) and id(e) not in u.banned]
                both = {e.layer for e in sa} & {e.layer for e in sb}    # a coupled run stays on one layer
                sa, sb = [e for e in sa if e.layer in both], [e for e in sb if e.layer in both]
                if not sa or not sb:
                    continue
                ss = np.array([[e.layer, round(e.s[0] / RES), round(e.s[1] / RES), e.d] for e in sa], np.int32)
                gs = np.array([[e.layer, round(e.s[0] / RES), round(e.s[1] / RES), e.d] for e in sb], np.int32)
                sc = np.array([self.end_cost(e, pres) for e in sa], np.float32)
                gc = np.array([self.end_cost(e, pres) for e in sb], np.float32)
                xs, ys = np.r_[ss[:, 1], gs[:, 1]], np.r_[ss[:, 2], gs[:, 2]]
                which = (CI * 2)()
                for margin, weight in ((80, 1.45), (2000, 1.45), (2000, 3.0)):
                    win = (max(0, int(xs.min()) - margin), max(0, int(ys.min()) - margin),
                           min(NX - 1, int(xs.max()) + margin), min(NY - 1, int(ys.max()) + margin))
                    n = self.lib.astar_pair(NX, NY, NL, P(self.static["P"]), -2, P(self.usage["P"]), P(self.hist), CF(pres),
                                            len(sa), P(ss), P(sc), len(sb), P(gs), P(gc), (CI * 4)(*win),
                                            P(self.path), len(self.path), which, CF(weight))
                    if n:
                        break
                if n:
                    states = [int(v) for v in self.path[:n][::-1]]
                    c = length([self.xy(s) for s in states]) + (sc[which[0]] + gc[which[1]]) * RES
                    if best is None or c < best[0]:
                        best = (c, states, sa[which[0]], sb[which[1]])
            if not best:
                u.failed = f"no path (breakouts {len(u.sa)}/{len(u.sb)})"
                return
            _, states, ea, eb = best
            if self.build_pair(u, states, ea, eb):
                return
            u.banned |= {id(eb)} if attempt % 2 else {id(ea)}
        u.failed = "legs collide"

    def build_pair(self, u, states, ea, eb):
        netP, netN = u.nets
        pa, na, pb, nb = u.pads
        layer = ea.layer
        w, pitch = WID[layer], PITCH[layer]
        mid = [self.xy(s) for s in states]
        side = ea.side
        swap = eb.side != side
        cX, cY = offset(mid, side * pitch / 2), offset(mid, -side * pitch / 2)
        tailX, tailY = (eb.pathN, eb.pathP) if swap else (eb.pathP, eb.pathN)
        # trace X starts on end A's P pad; when swapped it lands on end B's N pad
        fullX = ea.pathP + cX[1:-1] + tailX[::-1]
        fullY = ea.pathN + cY[1:-1] + tailY[::-1]
        at_a = swap and pb.ref != nb.ref                 # exchange the pins at end A instead
        nx_, ny_ = (netN, netP) if at_a else (netP, netN)
        stubs = {0: [], 1: []}                           # F.Cu pad-to-via pieces, per trace X / Y
        vias = {0: [], 1: []}
        for end, is_b in ((ea, False), (eb, True)):
            for k in (0, 1):
                trace = (1 - k) if (is_b and swap) else k
                if end.fpaths:
                    stubs[trace].append(end.fpaths[k])
                if end.vias:
                    vias[trace].append(end.vias[k][1])
        wn = NECK[layer]

        def pieces(head, body, tail):
            full = head + body + tail[::-1]
            n0, n1 = len(head) - 1, len(full) - len(tail)    # segment index range of the coupled run
            return [(a, b, w if n0 <= i < n1 else wn) for i, (a, b) in enumerate(zip(full, full[1:])) if math.dist(a, b) > 1e-3]
        segX, segY = pieces(ea.pathP, cX[1:-1], tailX), pieces(ea.pathN, cY[1:-1], tailY)
        assert fullX and fullY
        allX = [(layer, a, b) for a, b, _ in segX] + [(0, a, b) for s in stubs[0] for a, b in zip(s, s[1:])]
        allY = [(layer, a, b) for a, b, _ in segY] + [(0, a, b) for s in stubs[1] for a, b in zip(s, s[1:])]
        tm = w + CLR - 3e-3
        for l1, a, b in allX:
            if any(l1 == l2 and seg_seg(a, b, c, d) < tm for l2, c, d in allY):
                return False
        for v_, other, ov in ((vias[0], allY, vias[1]), (vias[1], allX, vias[0])):
            for v in v_:
                if any(seg_pt(c, d, v) < VIA / 2 + w / 2 + CLR - 3e-3 for _, c, d in other):
                    return False
                if any(math.dist(v, q) < VIA + CLR - 3e-3 for q in ov):
                    return False
        # the other half of the same channel (connector side / far side of the ESD array) is a separate unit that
        # conflicted() does not test against this one: keep each leg clear of the sibling's partner-net copper
        for net, mine, myvias in ((nx_, allX, vias[0]), (ny_, allY, vias[1])):
            for o in self.siblings(u):
                st = [(l, a, b, ow) for l, n, a, b, ow in o.tracks if n != net]
                sv = [q for n, q in o.vias if n != net]
                if any(l == l2 and seg_seg(a, b, c, d) < (w + ow) / 2 + CLR - 3e-3 for l, a, b in mine for l2, c, d, ow in st) \
                        or any(seg_pt(c, d, v) < VIA / 2 + ow / 2 + CLR - 3e-3 for v in myvias for _, c, d, ow in st) \
                        or any(seg_pt(a, b, q) < VIA / 2 + w / 2 + CLR - 3e-3 for q in sv for _, a, b in mine) \
                        or any(math.dist(v, q) < VIA + CLR - 3e-3 for v in myvias for q in sv):
                    return False
        for net, segs, s_, v_ in ((nx_, segX, stubs[0], vias[0]), (ny_, segY, stubs[1], vias[1])):
            u.tracks += [(layer, net, a, b, sw) for a, b, sw in segs]
            u.tracks += [(0, net, a, b, NECK[0]) for s in s_ for a, b in zip(s, s[1:]) if math.dist(a, b) > 1e-3]
            u.vias += [(net, v) for v in v_]
        u.probe.append(("P", np.array(states, np.int64)))
        for e in (ea, eb):
            u.probe += e.probe
        u.info = dict(layer=LNAME[layer], swapped=swap, coupled_mm=round(length(mid), 2))
        u.swap = ([pa.ref, pa.num, na.num] if at_a else [pb.ref, pb.num, nb.num]) if swap else None
        u.legs = {nx_: (segX, stubs[0]), ny_: (segY, stubs[1])}
        return True

    # ---- negotiation
    def route_thru(self, u, pres):
        a, b = u.pads
        if u.nets[0] == "GND":        # one via between pins 3 and 8, the two ground pads of a DQA array
            mid = ((a.c[0] + b.c[0]) / 2, (a.c[1] + b.c[1]) / 2)
            u.vias.append(("GND", mid))
            u.probe.append(self.probe_via(mid))
        u.tracks.append((0, u.nets[0], a.c, b.c, WID[0]))
        u.probe.append(self.probe_path([a.c, b.c], 0, WID[0]))

    def reroute(self, u, pres):
        self.apply(u, -1)
        sib = self.siblings(u)
        for v in sib:
            self.apply(v, -1, u.nets)
        u.tracks, u.vias, u.probe, u.failed, u.stamps = [], [], [], None, {}
        {"pair": self.route_pair, "net": self.route_net, "fan": self.route_fan, "leg": self.route_leg, "thru": self.route_thru}[u.kind](u, pres)
        self.make_stamps(u)
        for v in sib:
            self.apply(v, 1, u.nets)
        self.apply(u, 1)

    def negotiate(self, units, todo, start_iter=0, max_iter=60):
        for it in range(start_iter, start_iter + max_iter):
            pres = min(60.0, 0.6 * 1.45 ** (it - 1)) if it else 0.5
            t0 = time.time()
            spent = {}
            for u in todo:
                t1 = time.time()
                self.reroute(u, pres)
                spent[u.kind] = spent.get(u.kind, 0) + time.time() - t1
            t2 = time.time()
            bad = []
            for u in units:
                c = self.conflicted(u) if not u.failed else []
                if c or u.failed:
                    bad.append(u)
                    for k, idx in c:
                        self.hist[idx] += 0.4
            kinds = {k: sum(u.kind == k for u in bad) for k in ("pair", "leg", "net", "fan")}
            print(f"iter {it}: rerouted {len(todo)}, conflicted/failed {len(bad)} {kinds}, pres {pres:.1f}, {time.time() - t0:.0f}s by kind {({k: round(v) for k, v in spent.items()})} check {time.time() - t2:.0f}s", flush=True)
            if not bad:
                return []
            if it % 10 == 9:
                print("   stuck:", sorted(u.name for u in bad)[:200], flush=True)
            todo = bad
            if it % 12 == 11:       # widen: also move the neighbours of what is stuck
                near = set()
                pts = [p.c for u in bad for p in u.pads]
                for u in units:
                    if any(math.dist(p, q) < 2.5 for _, p in u.vias for q in pts):
                        near.add(id(u))
                todo = bad + [u for u in units if id(u) in near and u not in bad]
        return todo


def freeze(R, u):
    """make a routed unit part of the static obstacle map"""
    for net, st in u.stamps.items():
        nid = R.nid[net]
        for k, idx in st.items():
            R.own(R.static[k], idx, nid)
        R.own(R.vstatic, np.unique(st["V"] % N), nid)
    R.apply(u, -1)
    u.direct, u.stamps, u.probe = True, {}, []


def unroute(R, u):
    R.apply(u, -1)
    u.tracks, u.vias, u.probe, u.stamps, u.swap, u.info = [], [], [], {}, None, {}


def bbox_of(u):
    xs = [p[0] for l, n, a, b, w in u.tracks for p in (a, b)] + [p[0] for _, p in u.vias]
    ys = [p[1] for l, n, a, b, w in u.tracks for p in (a, b)] + [p[1] for _, p in u.vias]
    return (min(xs) - 1.5, min(ys) - 1.5, max(xs) + 1.5, max(ys) + 1.5) if xs else None


def settle(R, units, budget, seed=1004625):
    """Make the result legal: rip-up and retry until nothing is left over or the budget (route attempts) is spent.
    Returns with every routed unit conflict-free; the rest are unrouted."""
    rng = random.Random(seed)
    queue, rips, boxes = [], {}, {}
    for u in units:
        if u.failed:
            unroute(R, u)
            queue.append(u)
    bad = [u for u in units if u.tracks or u.vias]
    bad = [u for u in bad if R.conflicted(u)]
    rng.shuffle(bad)
    for u in bad:
        if R.conflicted(u):
            unroute(R, u)
            queue.append(u)
    for u in units:
        boxes[u] = bbox_of(u)

    def snapshot():
        return {u: (list(u.tracks), list(u.vias), list(u.probe), dict(u.stamps), u.swap, dict(u.info)) for u in units}

    def score():
        # an unrouted pair or a net with many pads costs more than one plane via
        return sum((3 if u.kind == "pair" else max(1, len(u.pads) - 1)) for u in units if not (u.tracks or u.vias))
    best, best_snap, t0 = score(), snapshot(), time.time()
    print(f"settle: start unrouted units {len(queue)} score {best}", flush=True)
    step = 0
    limit = float(os.environ.get("SETTLE_S", "600"))      # wall-clock bound; what is left is reported, not dropped
    while queue and step < budget and time.time() - t0 < limit:
        step += 1
        u = queue.pop(0)
        if u.tracks or u.vias:
            continue
        R.reroute(u, 3000.0 if rips.get(u, 0) % 4 else 40.0)
        if u.failed or not (u.tracks or u.vias):
            unroute(R, u)
            rips[u] = rips.get(u, 0) + 1
            if rips[u] < 6:
                queue.append(u)
            continue
        boxes[u] = bbox_of(u)
        hits = R.conflicted(u)
        if hits:
            nodes = {}
            for k, idx in hits:
                nodes.setdefault(k, []).append(idx)
            nodes = {k: np.concatenate(v) for k, v in nodes.items()}
            a = boxes[u]
            blockers = []
            for v in units:
                b = boxes[v]
                if v is u or v.direct or not (v.tracks or v.vias) or set(v.nets) & set(u.nets) or not b or \
                        b[2] < a[0] or a[2] < b[0] or b[3] < a[1] or a[3] < b[1]:
                    continue
                if any(k in st and np.isin(nodes[k], st[k], assume_unique=False).any()
                       for st in v.stamps.values() for k in nodes):
                    blockers.append(v)
            cost = sum(1 + rips.get(v, 0) for v in blockers)
            if blockers and len(blockers) <= 4 and cost <= 3 + 3 * rips.get(u, 0):
                for v in blockers:
                    unroute(R, v)
                    rips[v] = rips.get(v, 0) + 1
                    queue.append(v)
                for k, idx in hits:
                    R.hist[idx] += 0.5
                if R.conflicted(u):
                    unroute(R, u)
                    queue.append(u)
            else:
                for k, idx in hits:
                    R.hist[idx] += 0.3
                unroute(R, u)
                rips[u] = rips.get(u, 0) + 1
                if rips[u] < 40:
                    queue.append(u)
        s_ = score()
        if s_ < best:
            best, best_snap = s_, snapshot()
        if step % 200 == 0:
            print(f"settle step {step}: queue {len(queue)} score {s_} best {best} ({time.time() - t0:.0f}s)", flush=True)
    for u in units:
        R.apply(u, -1) if u.stamps else None
        u.tracks, u.vias, u.probe, u.stamps, u.swap, u.info = (best_snap[u][0], best_snap[u][1], best_snap[u][2],
                                                             best_snap[u][3], best_snap[u][4], best_snap[u][5])
        R.apply(u, 1)
        u.failed = None if (u.tracks or u.vias) else "unrouted"
    for u in units:
        if (u.tracks or u.vias) and R.conflicted(u):
            unroute(R, u)
            u.failed = "unrouted"
    left = [u.name for u in units if u.failed]
    print(f"settle done: steps {step}, unrouted units {len(left)}: {left}", flush=True)


def make_units(R):
    nets = D.nets()
    pad = R.by_key

    def rank(t):
        r = t[0]
        return (0 if r.startswith("UM") else 1 if r in ("U1", "U2") else 2 if r.startswith("J") else 3, r, t[1])
    units, paired = [], {}
    ring = lambda q: min("ABCDEFGHJK".index(q.num[0]), int(q.num[1:]) - 1, 9 - "ABCDEFGHJK".index(q.num[0]), 10 - int(q.num[1:]))

    def escape(u, k):
        """inner-ball pair: leave the via field as two single traces and couple outside the BGA"""
        bp, bn = u.pads[k], u.pads[k + 1]
        if not (bp.bga and bn.bga and ring(bp) >= 1 and ring(bn) >= 1):
            return
        hx, hy = G.HUB_XY[bp.ref]
        off = 0.3
        mx, my = (bp.c[0] + bn.c[0]) / 2, (bp.c[1] + bn.c[1]) / 2
        if bp.num[0] == "C":                                   # row C: leave northwards
            sgn = -1 if bp.c[0] < bn.c[0] else 1
            out, pts = (0, -1), [(round(round(mx, 1) + s_ * off, 3), round(hy - 4.6, 1)) for s_ in (sgn, -sgn)]
        else:                                                  # otherwise eastwards
            sgn = 1 if bp.c[1] > bn.c[1] else -1
            y = round(hy - 0.05, 1) if my < hy + 0.5 else round(hy + 1.95, 1)
            out, pts = (1, 0), [(round(hx + 4.55, 1), round(y + s_ * off, 3)) for s_ in (sgn, -sgn)]
        vs = [Virtual("VP", bp.net, pts[0]), Virtual("VN", bn.net, pts[1])]
        for ball, v in zip((bp, bn), vs):
            v.out = out
            leg = Unit(f"{ball.net}@escape", (ball.net,))
            leg.kind, leg.pads = "leg", [ball, v]
            units.append(leg)
        u.pads = u.pads[:k] + vs + u.pads[k + 2:]
    def esd_split(name, p, n, outer_end, far):
        """net with a flow-through array: connector -> array, straight through the package, array -> far end"""
        sides = {}
        for net in (p, n):
            k = [key for key in nets[net] if key[0].startswith("D") and key[0][-2:] in ("01", "02", "03")]
            assert len(k) == 2, (net, k)
            c = pad[outer_end[net]].c
            sides[net] = sorted((pad[x] for x in k), key=lambda q: math.dist(q.c, c))
        (op, ip), (on, inn) = sides[p], sides[n]
        for net, o, i in ((p, op, ip), (n, on, inn)):
            t = Unit(f"{net}@thru", (net,))
            t.kind, t.pads, t.direct = "thru", [o, i], True
            units.append(t)
        cp, cn = pad[outer_end[p]], pad[outer_end[n]]
        fp_, fn_ = pad[far[p]], pad[far[n]]
        ext = Unit(name + ".ext", (p, n))
        ext.kind, ext.swappable, ext.pads = "pair", False, [cp, cn, op, on]
        inner = Unit(name + ".int", (p, n))
        inner.kind, inner.swappable, inner.pads = "pair", fp_.ref == fn_.ref and fp_.ref.startswith("UM"), [ip, inn, fp_, fn_]
        for u in (ext, inner):
            u.real = list(u.pads)
            units.append(u)

    for name, p, n in D.SS_PAIRS:
        if any(k[0].startswith("D") for k in nets[p]):
            conn = {m: next(k for k in nets[m] if k[0].startswith("J")) for m in (p, n)}
            far = {m: next(k for k in nets[m] if k[0][0] not in "JD") for m in (p, n)}
            esd_split(name, p, n, conn, far)
            paired[p], paired[n] = set(nets[p]), set(nets[n])
            continue
        a, b = sorted(nets[p], key=rank), sorted(nets[n], key=rank)
        assert len(a) == 2 and len(b) == 2, name
        u = Unit(name, (p, n))
        u.kind, u.swappable = "pair", True
        u.pads = [pad[a[0]], pad[b[0]], pad[a[1]], pad[b[1]]]
        u.real = list(u.pads)
        units.append(u)
        paired[p], paired[n] = set(nets[p]), set(nets[n])
    # USB 2.0: coupled from the connector's A-side pads to the hub; the B-side pads are a short stub
    for net in sorted(nets):
        m = [x for x in (net.endswith("_DP"),) if x]
        if not m or not net.startswith(("US", "DS")):
            continue
        neg = net[:-1] + "M"
        conn = {r for r, _ in nets[net] if r.startswith("J")}
        hub = {r for r, _ in nets[net] if r in ("U1", "U2")}
        if len(conn) != 1 or len(hub) != 1:
            continue
        j, h = conn.pop(), hub.pop()
        row = "B" if j[0] == "J" and int(j[1:]) in D.USB2_FLIP else "A"
        first = lambda n: min(x for x in nets[n] if x[0] == j and x[1].startswith(row))
        ball = lambda n: next(x for x in nets[n] if x[0] == h)
        esd_split(net[:-3] + "_USB2", net, neg, {net: first(net), neg: first(neg)}, {net: ball(net), neg: ball(neg)})
        for m in (net, neg):
            paired[m] = {ball(m), first(m)} | {k for k in nets[m] if k[0].startswith("D")}
    arrays = sorted({k[0] for k in nets["GND"] if re.match(r"D\d0[123]$", k[0])})
    for ref in arrays:
        u = Unit(f"GND@{ref}", ("GND",))
        u.kind, u.pads, u.direct = "thru", [pad[(ref, "3")], pad[(ref, "8")]], True
        units.append(u)
    planes = {n for n, *_ in R.plane}
    zmasks = {n: R.zone_mask(n) & (R.vstatic.reshape(-1) != -1) for n in planes}
    for net in sorted(nets):
        keys = nets[net]
        if net in planes:
            for ref, num in sorted(keys):
                p = pad[(ref, num)]
                if p.tht or (ref in ("U1", "U2") and num == "89") or ref in arrays:
                    continue
                if ref.startswith("UM") and num == "31":
                    cnt = 4
                else:
                    big = min(p.w, p.h) >= 0.55 and (net.startswith("+") and net != "+1V2C_A")
                    cnt = 3 if big else 1
                u = Unit(f"{net}@{ref}.{num}", (net,))
                u.kind, u.pads, u.count, u.zmask = "fan", [p], cnt, zmasks[net]
                if p.bga and ring(p) == 0:
                    z = zmasks[net].copy().reshape(NY, NX)
                    hx, hy = G.HUB_XY[ref]
                    z[int((hy - 2.45) / RES):int((hy + 2.45) / RES) + 1, int((hx - 2.45) / RES):int((hx + 2.45) / RES) + 1] = 0
                    u.zmask = z.ravel()
                units.append(u)
            continue
        ps = [p for k in sorted(keys) for p in R.all_pads[k]]     # every physical pad (shields have four "SH")
        if net in paired:
            if not net.endswith(("_DP", "_DM")):
                continue
            used = paired[net]
            anchor = next(p for p in ps if (p.ref, p.num) in used and p.ref.startswith("J"))
            ps = [anchor] + [p for p in ps if (p.ref, p.num) not in used]
        if len(ps) < 2:
            continue
        done, rest = [ps[0]], ps[1:]
        while rest:
            a, b = min(((a, b) for a in done for b in rest), key=lambda t: (math.dist(t[0].c, t[1].c), t[1].ref, t[1].num))
            u = Unit(f"{net}:{a.ref}.{a.num}-{b.ref}.{b.num}#{len(done)}", (net,))
            u.kind, u.pads = "net", [a, b]
            units.append(u)
            done.append(b)
            rest = [p for p in rest if p is not b]
    for u in units:
        u.info, u.swap = {}, None
        for n in u.nets:
            R.net_units.setdefault(n, []).append(u)
    return units


def order_units(units):
    def span(u):
        return math.dist(u.pads[0].c, u.pads[-1].c)

    def key(u):
        if u.kind == "thru":
            return (-1, 0, u.name)
        if u.kind == "fan" and u.pads[0].bga:
            return (0, 0, u.name)
        if u.kind == "leg":
            return (0, 1, u.name)
        if u.kind == "pair":
            return (1, 0 if (u.pads[0].bga or u.pads[2].bga) else 1, span(u), u.name)
        if u.kind == "fan":
            return (2, 0, u.name)
        return (3, span(u), u.name)
    return sorted(units, key=key)


# ------------------------------------------------------------ output
def routes_dict(units):
    tracks, vias, seen_v = [], [], set()
    pts = {}
    for u in units:
        for layer, net, a, b, w in u.tracks:
            pts.setdefault((layer, net), set()).update((a, b))
    for u in units:
        for layer, net, a, b, w in u.tracks:
            # split at any same-net junction that falls inside this segment
            inner = sorted((math.dist(a, p), p) for p in pts[(layer, net)]
                           if 1e-3 < math.dist(a, p) < math.dist(a, b) - 1e-3 and seg_pt(a, b, p) < 1e-4)
            chain = [a] + [p for _, p in inner] + [b]
            for p, q in zip(chain, chain[1:]):
                t = [LNAME[layer], net, G.mm(p[0]), G.mm(p[1]), G.mm(q[0]), G.mm(q[1]), G.mm(w)]
                if (t[2], t[3]) != (t[4], t[5]):
                    tracks.append(t)
        for net, p in u.vias:
            key = (net, G.mm(p[0]), G.mm(p[1]))
            if key not in seen_v:
                seen_v.add(key)
                vias.append([net, key[1], key[2], G.mm(VIA), G.mm(DRILL)])
    merged, kept = [], {}
    for v in sorted(vias):
        near = next((w for w in kept.get(v[0], ()) if math.dist((v[1], v[2]), (w[1], w[2])) < G.mm(0.41)), None)
        if near is None:
            kept.setdefault(v[0], []).append(v)
            merged.append(v)
            continue
        for layer in LNAME:                      # reconnect whatever ended on the dropped via
            w_ = [t[6] for t in tracks if t[0] == layer and t[1] == v[0] and ([t[2], t[3]] == v[1:3] or [t[4], t[5]] == v[1:3])]
            if w_:
                tracks.append([layer, v[0], v[1], v[2], near[1], near[2], min(w_)])
    vias = merged
    uniq = {}
    for t in tracks:
        k = (t[0], t[1]) + tuple(sorted([(t[2], t[3]), (t[4], t[5])]))
        if k not in uniq or uniq[k][6] < t[6]:
            uniq[k] = t
    return sorted(uniq.values()), sorted(vias)


def save(units, extra_vias=(), extra_tracks=None, pairs=(), meta=None):
    tracks, vias = routes_dict(units)
    if extra_tracks is not None:
        tracks = extra_tracks
    swaps = [u.swap for u in units if u.swap]
    d = dict(swaps=swaps, tracks=tracks, vias=sorted(vias + list(extra_vias)), pairs=list(pairs), meta=meta or {})
    with open(os.path.join(HERE, "routes.json"), "w") as f:
        json.dump(d, f, separators=(",", ":"))
    return d


def drc():
    """build the board from routes.json in a scratch directory and run KiCad DRC"""
    out = os.environ.get("DRCDIR", "/tmp/t1004625_drc")
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, T1004625_OUT=out)
    subprocess.run([sys.executable, "-c", "import generate_kicad as G; G.build('routes.json', quiet=True)"], check=True, env=env, cwd=HERE)
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", f"{out}/drc.json",
                    f"{out}/{G.NAME}.kicad_pcb"], check=True, stdout=subprocess.DEVNULL)
    return json.load(open(f"{out}/drc.json")), pcbnew.LoadBoard(f"{out}/{G.NAME}.kicad_pcb")


# ------------------------------------------------------------ length tuning
def geom_world(R, tracks, vias):
    w = World(clr=0.092)
    for p in R.pads:
        for layer in p.layers:
            w.add(Item(p.net or "?", (layer,), rect=p.rect))
    items = {}
    for i, (ln, net, x1, y1, x2, y2, wd) in enumerate(tracks):
        it = Item(net, (LNAME.index(ln),), seg=((T(x1), T(y1)), (T(x2), T(y2))), r=T(wd) / 2)
        items[i] = it
        w.add(it)
    for net, x, y, dia, drill in vias:
        w.add(Item(net, (0, 1, 2, 3), seg=((T(x), T(y)), (T(x), T(y))), r=VIA / 2))
    for net, layer, rect, prio in R.plane:
        if layer == "In5.Cu":
            w.add(Item("?plane", (2,), rect=rect))
    return w, items


def net_length(u, net):
    return sum(math.dist(a, b) for l, n, a, b, w in u.tracks if n == net)


def bump(world, items, a, b, layer, net, width, need, hmax):
    """replace segment a-b by one with trapezoidal bumps adding up to `need`; returns (points, gained)"""
    L = math.dist(a, b)
    if L < 0.45:
        return None, 0
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    K = 2 * (math.sqrt(2) - 1)
    top = max(0.16, width + 0.04)
    for h in [x for x in (hmax, 0.6, 0.4, 0.28, 0.2, 0.14, 0.1, 0.06) if x <= hmax]:
        h = min(h, need / K)
        if h < 0.01:
            return None, 0
        span = 2 * h + top
        count = min(int((L - 0.1) / (span + top)), max(1, math.ceil(need / (K * h) - 1e-9)))
        if count < 1:
            continue
        h = min(h, need / (K * count))
        span = 2 * h + top
        pts, gained, t = [a], 0.0, 0.05
        placed = 0
        while placed < count and t + span <= L - 0.05:
            done = False
            for sgn in (1, -1):
                nv = (-u[1] * sgn, u[0] * sgn)

                def at(s, up):
                    return (a[0] + u[0] * s + nv[0] * up, a[1] + u[1] * s + nv[1] * up)
                q = [at(t, 0), at(t + h, h), at(t + h + top, h), at(t + span, 0)]
                # the raised part must clear everything, including the pair partner and this net's other copper
                if all(world.clear_seg(q[k], q[k + 1], width / 2, layer, (net,)) for k in range(3)) and \
                        all(seg_seg(q[k], q[k + 1], it.seg[0], it.seg[1]) > width + 0.02
                            for k in (1,) for it in world.near(min(q[1][0], q[2][0]) - .5, min(q[1][1], q[2][1]) - .5,
                                                               max(q[1][0], q[2][0]) + .5, max(q[1][1], q[2][1]) + .5)
                            if it.net == net and it.seg and layer in it.layers and it.seg[0] != it.seg[1]
                            and seg_seg(a, b, it.seg[0], it.seg[1]) > 1e-3):
                    pts += q
                    gained += K * h
                    placed += 1
                    t += span + top
                    done = True
                    break
            if not done:
                t += 0.2
        if placed:
            pts.append(b)
            return pts, gained
    return None, 0


def channel(name):
    """end-to-end channel of a pair unit: connector/ESD/AC-cap segments of one lane belong together"""
    return re.sub(r"_M$", "", re.sub(r"\.(ext|int)$", "", name))


def tune(R, pairs, tracks, vias):
    """lengthen the shorter side of every channel until |P - N| <= 0.10 mm, using any of its segments"""
    groups = {}
    for u in pairs:
        groups.setdefault(channel(u.name), []).append(u)
    report = []
    for name, us in groups.items():
        def lengths():
            tot = [0.0, 0.0]
            for u in us:
                for k in (0, 1):
                    tot[k] += pair_len(tracks, u, u.nets[k])
            return tot
        lp, ln = lengths()
        if max(lp, ln) > 1e8:            # a leg is open: nothing to match
            report.append(dict(pair=name, ok=False, why="not routed"))
            continue
        before = abs(lp - ln)
        for rnd in range(10):
            lp, ln = lengths()
            need = abs(lp - ln)
            if need <= 0.10:
                break
            k = 0 if lp < ln else 1
            short = {u.nets[k] for u in us}
            need -= 0.03
            world, _ = geom_world(R, tracks, vias)
            idx = sorted((i for i, t in enumerate(tracks) if t[1] in short),
                         key=lambda i: -math.dist((T(tracks[i][2]), T(tracks[i][3])), (T(tracks[i][4]), T(tracks[i][5]))))
            for i in idx:
                lname, net, x1, y1, x2, y2, wd = tracks[i]
                a, b = (T(x1), T(y1)), (T(x2), T(y2))
                pts, gained = bump(world, None, a, b, LNAME.index(lname), net, T(wd), need, 1.0)
                if not pts:
                    continue
                new = [[lname, net, G.mm(p[0]), G.mm(p[1]), G.mm(q[0]), G.mm(q[1]), wd] for p, q in zip(pts, pts[1:])]
                new = [t for t in new if (t[2], t[3]) != (t[4], t[5])]
                new[0][2], new[0][3], new[-1][4], new[-1][5] = x1, y1, x2, y2
                old = tracks[i]
                tracks[i:i + 1] = new
                la, lb = lengths()
                if abs(la - lb) < abs(lp - ln) - 1e-3:
                    break
                tracks[i:i + len(new)] = [old]      # not on a measured path: undo
            else:
                break
        lp, ln = lengths()
        report.append(dict(pair=name, ok=True, len_p=round(lp, 3), len_n=round(ln, 3), skew=round(abs(lp - ln), 3),
                           skew_before_tuning=round(before, 3)))
    return tracks, report


def pair_len(tracks, u, net):
    """pad-to-pad length of the coupled connection (shortest path through the net's copper)"""
    import heapq
    k = 0 if net == u.nets[0] else 1
    swap_nets = [u.nets[0], u.nets[1]]
    g, pts = {}, {}

    def join(q):                      # endpoints a few nm apart are one junction
        cx, cy = q[0] // 1000, q[1] // 1000
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for r in pts.get((cx + i, cy + j), ()):
                    if math.dist(q, r) <= 20:
                        return r
        pts.setdefault((cx, cy), []).append(q)
        return q
    for t in tracks:
        if t[1] != net:
            continue
        p, q = join((t[2], t[3])), join((t[4], t[5]))
        a, b = (t[0],) + p, (t[0],) + q
        d = math.dist((T(t[2]), T(t[3])), (T(t[4]), T(t[5])))
        g.setdefault(a, []).append((b, d))
        g.setdefault(b, []).append((a, d))
    # vias join layers
    at = {}
    for node in g:
        at.setdefault(node[1:], []).append(node)
    for group in at.values():
        for a in group:
            for b in group:
                if a != b:
                    g[a].append((b, 0.0))
    ends = u.endpts[net]

    def nodes(c, rect):
        return [n for n in g if n[0] == "F.Cu" and rect[0] - 1e-3 <= T(n[1]) <= rect[2] + 1e-3 and rect[1] - 1e-3 <= T(n[2]) <= rect[3] + 1e-3]
    src, dst = nodes(*ends[0]), set(nodes(*ends[1]))
    heap = [(math.dist((T(n[1]), T(n[2])), ends[0][0]), n) for n in src]
    heapq.heapify(heap)
    best, seen = 1e9, set()
    while heap:
        d, n = heapq.heappop(heap)
        if d >= best:
            break
        if n in seen:
            continue
        seen.add(n)
        if n in dst:
            best = min(best, d + math.dist((T(n[1]), T(n[2])), ends[1][0]))
        for m, w in g[n]:
            if m not in seen:
                heapq.heappush(heap, (d + w, m))
    return best


def set_endpoints(units):
    for u in units:
        if u.kind != "pair":
            continue
        u.endpts = {}
        pa, na, pb, nb = u.real
        if u.swap:
            ref, a, b = u.swap
            if ref == pa.ref and {a, b} == {pa.num, na.num}:
                pa, na = na, pa
            else:
                pb, nb = nb, pb
        u.endpts[u.nets[0]] = [(pa.c, pa.rect), (pb.c, pb.rect)]
        u.endpts[u.nets[1]] = [(na.c, na.rect), (nb.c, nb.rect)]


# ------------------------------------------------------------ return and thermal vias
def extra_vias(R, tracks, vias):
    world, _ = geom_world(R, tracks, vias)
    have = [(v[0], T(v[1]), T(v[2])) for v in vias]
    all_pads = World(clr=0.092)
    for p in R.pads:
        all_pads.add(Item("?", (0,), rect=p.rect))
    added = []

    def legal(p, own_pad_ok=False):
        if not world.clear_via(p, ("GND",)):
            return False
        if any(math.dist(p, (x, y)) < VIA + 0.04 for _, x, y in have):
            return False
        if not own_pad_ok and any(it.dist_pt(p) < VIA / 2 + 0.05 for it in all_pads.near(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1)):
            return False
        return True

    def put(p):
        added.append(["GND", G.mm(p[0]), G.mm(p[1]), G.mm(VIA), G.mm(DRILL)])
        have.append(("GND", *p))
        world.add(Item("GND", (0, 1, 2, 3), seg=(p, p), r=VIA / 2))
    ss = {n for _, a, b in D.SS_PAIRS for n in (a, b)}
    missing = 0
    for net, x, y in [v for v in have if v[0] in ss]:
        if any(n == "GND" and math.dist((x, y), (a, b)) <= 1.0 for n, a, b in have):
            continue
        for p in ((round(x + r * math.cos(k * math.pi / 12), 3), round(y + r * math.sin(k * math.pi / 12), 3))
                  for r in (0.55, 0.65, 0.75, 0.85, 0.95) for k in range(24)):
            if legal(p):
                put(p)
                break
        else:
            missing += 1
    n_return = len(added)
    # thermal vias: the QFN footprint carries 16 through vias in the exposed pad; add a ring just outside the pads
    thermal = {}
    for hub, (hx, hy) in G.HUB_XY.items():
        for r10 in range(64, 81, 8):
            r = r10 / 10
            n = int(8 * r / 0.7)
            for k in range(n):
                side, frac = divmod(4 * k / n, 1)
                s = -r + 2 * r * frac
                dx, dy = [(s, -r), (r, s), (-s, r), (-r, -s)][int(side)]
                p = (round(hx + dx, 2), round(hy + dy, 2))
                if legal(p):
                    put(p)
        thermal[hub] = dict(
            within_3mm=sum(n == "GND" and abs(x - hx) <= 3 and abs(y - hy) <= 3 for n, x, y in have),
            within_pedestal=sum(n == "GND" and abs(x - hx) <= G.PEDESTAL / 2 and abs(y - hy) <= G.PEDESTAL / 2 for n, x, y in have))
    return added, dict(return_vias=n_return, return_vias_no_room=missing, thermal=thermal)


def main():
    pcb = G.build(None, quiet=True)
    R = Router(pcbnew.LoadBoard(pcb))
    units = order_units(make_units(R))
    # SEED=<routes.json> KEEP=<regex of nets>: those nets keep their copper from that file, as fixed obstacles
    seeds = []
    if os.environ.get("SEED"):
        old = json.load(open(os.environ["SEED"]))
        keep = re.compile(os.environ["KEEP"])
        nets = sorted({t[1] for t in old["tracks"] if keep.fullmatch(t[1])})
        units = [u for u in units if not set(u.nets) <= set(nets)]
        for net in nets:
            u = Unit(f"{net}@seed", (net,))
            u.kind, u.pads, u.direct, u.frozen, u.swap, u.info = "seed", [], True, True, None, {}
            u.tracks = [(LNAME.index(l), n, (T(a), T(b)), (T(c), T(d)), T(w)) for l, n, a, b, c, d, w in old["tracks"] if n == net]
            u.vias = [(n, (T(x), T(y))) for n, x, y, dia, drill in old["vias"] if n == net]
            R.net_units[net] = [u]
            R.make_stamps(u)
            freeze(R, u)
            for l, n, a, b, w in u.tracks:
                R.world.add(Item(n, (l,), seg=(a, b), r=w / 2))
            for n, q in u.vias:
                R.world.add(Item(n, (0, 1, 2, 3), seg=(q, q), r=VIA / 2))
            seeds.append(u)
        print("seeded nets", len(seeds), flush=True)
    for u in units:
        if u.kind == "pair":
            R.prepare_pair(u)
    print("units", {k: sum(u.kind == k for u in units) for k in ("pair", "leg", "net", "fan")}, flush=True)
    ck = os.environ.get("CHECKPOINT", "/tmp/t1004625_units.pkl")
    if os.environ.get("RESUME") and os.path.exists(ck):
        state = pickle.load(open(ck, "rb"))
        for u in units:
            if u.name in state:
                u.tracks, u.vias, u.probe, u.swap, u.info, u.failed = state[u.name]
                R.make_stamps(u)
                R.apply(u, 1)
            else:
                u.failed = "new"
        print("resumed", sum(u.name in state for u in units), "of", len(units), flush=True)
        settle(R, units, int(os.environ.get("BUDGET", "1500")))
    else:
        # differential pairs first, on a board with no other copper, then frozen: every pair that found a legal
        # coupled path becomes a fixed obstacle, so single nets and plane vias detour round it, never the reverse
        first = [u for u in units if u.kind in ("pair", "thru", "leg")]
        R.negotiate(first, first, max_iter=int(os.environ.get("PAIR_ITERS", "30")))
        settle(R, first, int(os.environ.get("BUDGET", "6000")))
        for rnd in range(6):              # KiCad judges the pair-only board before anything is frozen
            save(first)
            rep, board = drc()
            cu = {t.m_Uuid.AsString(): t for t in board.GetTracks()}
            hit = {}
            for v in rep["violations"]:
                for i in v["items"]:
                    t = cu.get(i["uuid"])
                    if t is None:
                        continue
                    a = (T(t.GetStart().x), T(t.GetStart().y))
                    for u in R.net_units.get(t.GetNetname(), ()):
                        if u in first and u.kind == "pair" and (
                                any(seg_pt(x, y, a) < 2e-3 for l, n, x, y, w in u.tracks if n == t.GetNetname())):
                            hit[id(u)] = u
                            R.hist[[l * N + j for l in range(NL) for j in R.disc_nodes(a, 0.3)]] += 1.0
                            break
            print(f"pair drc round {rnd}: violations {len(rep['violations'])} pair units hit {len(hit)}", flush=True)
            if not hit:
                break
            for u in hit.values():
                unroute(R, u)
                u.failed = "drc"
            settle(R, first, 1500, seed=rnd)
        frozen = [u for u in first if not u.failed and not R.conflicted(u) and not (rnd == 5 and id(u) in hit)]
        for u in frozen:
            u.frozen = True
            freeze(R, u)
        for u in [u for u in first if u.kind == "pair" and u not in frozen]:
            unroute(R, u)
            units.remove(u)
            u.failed, u.uncoupled, u.swap = None, True, None
            for k, n in enumerate(u.nets):
                R.net_units[n].remove(u)
                leg = Unit(f"{u.name}.leg{'PN'[k]}", (n,))
                leg.kind, leg.pads, leg.info, leg.swap = "net", [u.pads[k], u.pads[k + 2]], {}, None
                R.net_units[n].append(leg)
                units.insert(0, leg)
            print("UNCOUPLED", u.name, flush=True)
        rest = [u for u in units if u not in frozen]
        print("frozen", len(frozen), "of", len(first), "pair units; open:", [u.name for u in first if u not in frozen], flush=True)
        R.negotiate(rest, rest, max_iter=int(os.environ.get("ITERS", "14")))
        settle(R, rest, int(os.environ.get("BUDGET", "6000")))
    pickle.dump({u.name: (u.tracks, u.vias, u.probe, u.swap, u.info, u.failed) for u in units}, open(ck, "wb"))
    units += seeds
    pairs = [u for u in units if u.kind == "pair"]
    # a pair with no legal coupled path is routed as two single traces (length-matched afterwards, reported as uncoupled)
    legs = []
    for u in [u for u in pairs if u.failed or R.conflicted(u)]:
        unroute(R, u)
        units.remove(u)
        u.failed, u.uncoupled, u.swap = None, True, None
        for k, n in enumerate(u.nets):
            R.net_units[n].remove(u)
            leg = Unit(f"{u.name}.leg{'PN'[k]}", (n,))
            leg.kind, leg.pads, leg.info, leg.swap = "net", [u.pads[k], u.pads[k + 2]], {}, None
            R.net_units[n].append(leg)
            units.append(leg)
            legs.append(leg)
        print("UNCOUPLED", u.name, flush=True)
    if legs:
        R.negotiate(units, legs, start_iter=6, max_iter=8)
        settle(R, units, int(os.environ.get("BUDGET", "6000")), seed=7)
    for u in units:
        if u.failed or R.conflicted(u):
            print("UNRESOLVED", u.name, u.kind, u.failed)
    set_endpoints(pairs)
    for rnd in range(int(os.environ.get("DRC_ROUNDS", "8"))):
        save(units)
        rep, board = drc()
        cu = {t.m_Uuid.AsString(): t for t in board.GetTracks()}
        owner = {}
        for u in units:
            for layer, net, a, b, w in u.tracks:
                owner.setdefault((net, layer), []).append((a, b, u))
        hit = {}
        for v in rep["violations"]:
            found = []
            for i in v["items"]:
                t = cu.get(i["uuid"])
                if t is None:
                    continue
                net = t.GetNetname()
                a = (T(t.GetStart().x), T(t.GetStart().y))
                for u in R.net_units.get(net, ()):
                    if any(seg_pt(x, y, a) < 2e-3 for l, n, x, y, w in u.tracks if n == net) or \
                            any(math.dist(p, a) < 2e-3 for n, p in u.vias if n == net):
                        found.append((u, a))
                        break
            found = [f for f in found if not getattr(f[0], "frozen", False)]      # frozen pairs never move
            if not found or any(id(u) in hit for u, _ in found):
                continue
            u, a = min(found, key=lambda t: (t[0].kind == "pair", len(t[0].tracks)))
            hit[id(u)] = u
            R.hist[[l * N + j for l in range(NL) for j in R.disc_nodes(a, 0.3)]] += 1.0
        print(f"drc round {rnd}: violations {len(rep['violations'])} unconnected {len(rep['unconnected_items'])} units hit {len(hit)}", flush=True)
        for v in rep["violations"][:6]:
            print("   ", v["type"], v["description"], [(i["description"], i["pos"]) for i in v["items"]])
        for v in rep["unconnected_items"][:6]:
            print("    open", [(i["description"], i["pos"]) for i in v["items"]])
        if not hit:
            break
        for u in hit.values():
            unroute(R, u)
            u.failed = "drc"
        settle(R, [u for u in units if not getattr(u, "frozen", False)], 1500, seed=rnd)
        set_endpoints(pairs)
    tracks, vias = routes_dict(units)
    tracks, report = tune(R, pairs, tracks, vias)
    d = save(units, extra_tracks=tracks, pairs=report)
    extra, meta = extra_vias(R, tracks, d["vias"])
    save(units, extra_vias=extra, extra_tracks=tracks, pairs=report, meta=meta)
    over = [r for r in report if r.get("skew", 0) > 0.12]
    print("pairs", len(report), "routed", sum(r["ok"] for r in report), "max skew", max(r.get("skew", 0) for r in report), "over 0.12:", [(r["pair"], r["skew"]) for r in over])
    print("meta", meta)
    rep, _ = drc()
    print(f"final: violations {len(rep['violations'])} unconnected {len(rep['unconnected_items'])}")
    for v in rep["violations"][:10]:
        print("   ", v["type"], v["description"], [(i["description"], i["pos"]) for i in v["items"]])
    for v in rep["unconnected_items"][:20]:
        print("    open", [(i["description"], i["pos"]) for i in v["items"]])


if __name__ == "__main__":
    main()
