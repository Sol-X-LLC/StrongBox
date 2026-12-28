#!/usr/bin/env python3
"""Push straight runs of copper sideways, away from the copper they run beside (KiCad 10 pcbnew).

A run is a chain of connected segments that go one way (each within 45 degrees of the chain axis). Between two stations
it is moved by d along the chain normal, with 45 degree ramps; a pair moves as one (both legs, same d, ramp corners
staggered by the leg offset x tan 22.5), so the gap holds and both legs gain exactly the same length (skew unchanged).
Ends, vias, pads and tees are never moved, so connectivity cannot change. A move is taken only if, sample by sample, the
moved copper keeps CLR to other nets (holes, rule areas, edge), does not come closer to another pair than WANT and does
not come closer to any other track than it was (or than KEEP). The KiCad rule check is the judge afterwards.

usage: r4_push.py BOARD --jobs jobs.json [--routes routes.json] [--report out.json]
jobs: [{"name":..,"kind":"pair","a":"DS8_HRX","b":"DS8_HTX","want":0.75}, {"kind":"other","want":0.6,"nets":"regex"}]
Geometry only; nothing built or measured.
"""
import argparse, collections, json, math, os, pathlib, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pcbnew
import r4_widen as W

T = pcbnew.ToMM
CLR, KEEP, STEP, TAN = 0.095, 0.30, 0.05, math.tan(math.pi / 8)
DELTAS = (0.9, 0.75, 0.6, 0.5, 0.45, 0.4, 0.35, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05)
is_pair = lambda n: bool(W.PAIR.search(n))


def pname(n):
    return W.pair_name(n) if is_pair(n) else n


class Board:
    def __init__(self, path):
        self.b = pcbnew.LoadBoard(path)
        self.reload()

    def reload(self):
        segs, vias, pads, holes, areas, edge = W.load(self.b)
        self.segs, self.vias, self.pads, self.holes, self.areas, self.edge = segs, vias, pads, holes, areas, edge
        self.ends = collections.defaultdict(list)
        for s in segs:
            self.ends[s.net, s.layer, s.ia].append(s)
            self.ends[s.net, s.layer, s.ib].append(s)
        self.anchor = collections.defaultdict(list)          # net -> points that must stay: vias, pad centres
        for n, c, r in vias:
            self.anchor[n].append((c, r))
        for l, lst in pads.items():
            for n, r, name in lst:
                self.anchor[n].append((((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), max(r[2] - r[0], r[3] - r[1]) / 2))
        self.bylayer = collections.defaultdict(list)
        for s in segs:
            self.bylayer[s.layer].append(s)
        self.arr = {l: np.array([[s.a[0], s.a[1], s.b[0], s.b[1], s.w / 2] for s in v]) for l, v in self.bylayer.items()}
        self.names = {l: np.array([s.net for s in v]) for l, v in self.bylayer.items()}


def chain_of(B, seed):
    """walk from seed both ways while the path keeps going along seed's axis. returns (axis u, ordered segs)"""
    u = seed.u if (seed.u[0] > 1e-9 or (abs(seed.u[0]) <= 1e-9 and seed.u[1] > 0)) else (-seed.u[0], -seed.u[1])
    proj = lambda p: p[0] * u[0] + p[1] * u[1]
    out = [seed]
    for sign in (1, -1):
        cur = seed
        while True:
            end = max((cur.ia, cur.ib), key=lambda p: sign * proj(p))
            nxt = [s for s in B.ends[cur.net, cur.layer, end] if s is not cur]
            pt = (end[0] / 1e6, end[1] / 1e6)
            if len(nxt) != 1 or any(math.dist(pt, c) < max(r, 0.05) for c, r in B.anchor[cur.net]):
                break
            s = nxt[0]
            far = s.ib if s.ia == end else s.ia
            d = (far[0] - end[0], far[1] - end[1])
            L = math.hypot(*d)
            if L == 0 or sign * (d[0] * u[0] + d[1] * u[1]) / L < 0.70 or s in out:
                break
            out.append(s)
            cur = s
    out.sort(key=lambda s: proj(s.a) + proj(s.b))
    return u, out


class Chain:
    def __init__(self, B, u, segs):
        self.u, self.n = u, (-u[1], u[0])
        self.segs, self.net, self.layer = segs, segs[0].net, segs[0].layer
        rows = []
        for s in segs:
            a, b = s.a, s.b
            if a[0] * u[0] + a[1] * u[1] > b[0] * u[0] + b[1] * u[1]:
                a, b = b, a
            rows.append((self.st(a), self.lat(a), self.st(b), self.lat(b), s.w))
        self.rows = sorted(rows)
        self.lo, self.hi = self.rows[0][0], max(r[2] for r in self.rows)
        # stations that must not move: tees, vias, pads of this net on the chain
        self.fixed = []
        for c, r in B.anchor[self.net]:
            s = self.st(c)
            if self.lo - r < s < self.hi + r and abs(self.lat(c) - self.at(s)[0]) < r + 0.05:
                self.fixed.append((s - r, s + r))
        ids = {id(s) for s in segs}
        for s in B.bylayer[self.layer]:
            if s.net == self.net and id(s) not in ids:
                for p in (s.a, s.b):
                    t = self.st(p)
                    if self.lo + 0.01 < t < self.hi - 0.01 and abs(self.lat(p) - self.at(t)[0]) < 0.02:
                        self.fixed.append((t - 0.02, t + 0.02))

    def st(self, p):
        return p[0] * self.u[0] + p[1] * self.u[1]

    def lat(self, p):
        return p[0] * self.n[0] + p[1] * self.n[1]

    def at(self, s):
        for a, la, b, lb, w in self.rows:
            if a - 1e-6 <= s <= b + 1e-6:
                k = 0 if b - a < 1e-9 else (s - a) / (b - a)
                return la + k * (lb - la), w
        r = self.rows[0] if s < self.lo else self.rows[-1]
        return (r[1], r[4]) if s < self.lo else (r[3], r[4])

    def pt(self, s, lat):
        return (s * self.u[0] + lat * self.n[0], s * self.u[1] + lat * self.n[1])


def corners(s0, s1, d, e):
    """ramp corner stations of one leg; d signed move along n, e signed leg offset from the pair centre along n"""
    sh = e * TAN * (1 if d > 0 else -1)
    return s0 - sh, s0 + abs(d) - sh, s1 - abs(d) + sh, s1 + sh


def ramp(s, c, d):
    c0, c1, c2, c3 = c
    if s <= c0 or s >= c3:
        return 0.0
    if s < c1:
        return d * (s - c0) / (c1 - c0)
    if s > c2:
        return d * (c3 - s) / (c3 - c2)
    return d


def obstacles(B, legs, box, moving):
    L = legs[0].layer
    A, N = B.arr[L], B.names[L]
    x0, y0, x1, y1 = box
    m = (np.minimum(A[:, 0], A[:, 2]) < x1) & (np.maximum(A[:, 0], A[:, 2]) > x0) & (np.minimum(A[:, 1], A[:, 3]) < y1) \
        & (np.maximum(A[:, 1], A[:, 3]) > y0) & ~np.isin(N, list(moving))
    seg = A[m]
    segnet = N[m]
    vias = np.array([[c[0], c[1], c[0], c[1], r] for n, c, r in B.vias if n not in moving and x0 < c[0] < x1 and y0 < c[1] < y1]).reshape(-1, 5)
    rect = [(r, CLR) for n, r, nm in B.pads[L] if n not in moving] + [(r, 0.25) for r in B.holes]
    rect = [(r, c) for r, c in rect if r[0] < x1 and r[2] > x0 and r[1] < y1 and r[3] > y0]
    areas = [(c, r) for c, r, ls in B.areas if L in ls]
    return seg, segnet, vias, rect, areas


def dist_seg(P, S):
    """P (m,2) to each of S (k,5) centre lines minus half width -> (m,k)"""
    a, d = S[:, 0:2], S[:, 2:4] - S[:, 0:2]
    L2 = np.maximum((d * d).sum(1), 1e-12)
    ap = P[:, None, :] - a[None]
    t = np.clip((ap * d[None]).sum(2) / L2, 0, 1)
    return np.linalg.norm(ap - t[:, :, None] * d[None], axis=2) - S[:, 4]


class Judge:
    """per sample: is the moved point allowed, and does it help (farther from the target copper)"""

    def __init__(self, B, legs, job, moving, targets):
        xs = [c.pt(s, c.at(s)[0]) for c in legs for s in (c.lo, c.hi)]
        box = (min(p[0] for p in xs) - 2.5, min(p[1] for p in xs) - 2.5, max(p[0] for p in xs) + 2.5, max(p[1] for p in xs) + 2.5)
        self.B, self.job = B, job
        self.seg, segnet, self.vias, self.rect, self.areas = obstacles(B, legs, box, moving)
        mine = is_pair(legs[0].net)
        req, floor = [], []
        for n in segnet:
            if is_pair(n) and (not mine):
                req.append(job["want"]); floor.append(True)          # other copper keeps WANT to pairs
            elif is_pair(n):
                req.append(max(job.get("pairkeep", 0.60), KEEP) if n not in targets else CLR); floor.append(True)
            else:
                req.append(KEEP if mine else CLR); floor.append(True)
        self.req = np.array(req)
        self.tgt = np.array([n in targets for n in segnet], bool)
        self.edge = B.edge

    def check(self, P0, P1, hw):
        """P0 original points, P1 moved points (m,2), hw (m,) -> ok (m,), gain (m,)"""
        m = len(P1)
        ok = np.ones(m, bool)
        gain = np.zeros(m)
        e = self.edge
        ok &= (P1[:, 0] >= e[0] + 0.25 + hw) & (P1[:, 0] <= e[2] - 0.25 - hw) & (P1[:, 1] >= e[1] + 0.25 + hw) & (P1[:, 1] <= e[3] - 0.25 - hw)
        moved = np.linalg.norm(P1 - P0, axis=1) > 1e-6
        if len(self.seg):
            d0 = dist_seg(P0, self.seg) - hw[:, None]
            d1 = dist_seg(P1, self.seg) - hw[:, None]
            ok &= ((d1 >= self.req - 1e-4) | (d1 >= d0 - 1e-4)).all(1)
            ok &= (d1 >= CLR - 1e-4).all(1) | ~moved
            if self.tgt.any():
                w = self.job["want"]
                a0, a1 = d0[:, self.tgt].min(1), d1[:, self.tgt].min(1)
                gain = np.clip(np.minimum(a1, w) - np.minimum(a0, w), -w, w)
        if len(self.vias):
            d0 = dist_seg(P0, self.vias) - hw[:, None]
            d1 = dist_seg(P1, self.vias) - hw[:, None]
            ok &= ((d1 >= CLR) | ~moved[:, None] | (d1 >= d0 - 1e-4)).all(1)
        for r, c in self.rect:
            dx = np.maximum(np.maximum(r[0] - P1[:, 0], P1[:, 0] - r[2]), 0)
            dy = np.maximum(np.maximum(r[1] - P1[:, 1], P1[:, 1] - r[3]), 0)
            ok &= (np.hypot(dx, dy) - hw >= c - 1e-4) | ~moved
        for c, r in self.areas:
            ok &= (np.linalg.norm(P1 - np.array(c), axis=1) >= r + hw) | ~moved
        return ok, gain


def samples(ch, s0, s1, d, e):
    c = corners(s0, s1, d, e)
    a, b = c[0], c[3]
    s = np.arange(a, b + STEP / 2, STEP)
    lat = np.array([ch.at(x)[0] for x in s])
    hw = np.array([ch.at(x)[1] / 2 for x in s])
    mv = np.array([ramp(x, c, d) for x in s])
    u, n = np.array(ch.u), np.array(ch.n)
    P0 = s[:, None] * u + lat[:, None] * n
    return P0, P0 + mv[:, None] * n, hw


def best_move(B, legs, job, targets):
    """legs: chains of one pair (or one net) sharing an axis. returns (score, s0, s1, d, offsets)"""
    moving = {c.net for c in legs}
    lo, hi = max(c.lo for c in legs), min(c.hi for c in legs)
    if hi - lo < 0.5:
        return None
    mid = (lo + hi) / 2
    lats = [c.at(mid)[0] for c in legs]
    es = [v - sum(lats) / len(lats) for v in lats]
    if len(legs) == 2 and abs(es[0] - es[1]) > 1.2:
        return None
    J = Judge(B, legs, job, moving, targets)
    if not J.tgt.any():
        return None
    margin = max(abs(e) for e in es) * TAN + 0.02
    a, b = lo + margin, hi - margin
    for c in legs:                                                   # stay off fixed stations
        pass
    fixed = [f for c in legs for f in c.fixed]
    ss = np.arange(a, b + 1e-9, 0.1)
    if len(ss) < 3:
        return None
    best = None
    for d0 in [x for x in DELTAS if x <= job.get("dmax", 9)]:
        for d in (d0, -d0):
            ok = np.ones(len(ss), bool)
            gain = np.zeros(len(ss))
            for c, e in zip(legs, es):
                lat = np.array([c.at(x)[0] for x in ss]); hw = np.array([c.at(x)[1] / 2 for x in ss])
                P0 = ss[:, None] * np.array(c.u) + lat[:, None] * np.array(c.n)
                o, g = J.check(P0, P0 + d * np.array(c.n), hw)
                ok &= o
                gain += g / len(legs)
            for f0, f1 in fixed:
                ok &= ~((ss > f0 - margin) & (ss < f1 + margin))
            if gain[ok].sum() <= 0:
                continue
            i = 0
            while i < len(ss):
                if not ok[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(ss) and ok[j + 1]:
                    j += 1
                x, y = i, j
                i = j + 1
                # plateau ss[x..y]; ramps of length |d| go outside it where possible, then trim to the helpful part
                pos = np.nonzero(gain[x:y + 1] > 1e-4)[0]
                if len(pos) == 0:
                    continue
                s0, s1 = max(a, ss[x + pos[0]] - abs(d)), min(b, ss[x + pos[-1]] + abs(d))
                for _ in range(200):
                    if s1 - s0 < 2 * abs(d) + 2 * margin + 0.1:
                        break
                    if any(s0 - margin < f1 and s1 + margin > f0 for f0, f1 in fixed):
                        break
                    res = [J.check(*samples(c, s0, s1, d, e)) for c, e in zip(legs, es)]
                    bad = [r[0] for r in res]
                    if all(v.all() for v in bad):
                        score = sum(r[1].sum() for r in res) * STEP / len(legs)
                        if score > job.get("min_gain", 0.15) and (best is None or score - 0.05 * abs(d) > best[0]):
                            best = (score - 0.05 * abs(d), s0, s1, d, es)
                        break
                    head = any(not v[:len(v) // 2].all() for v in bad)
                    tail = any(not v[len(v) // 2:].all() for v in bad)
                    s0 += 0.1 if head else 0.0
                    s1 -= 0.1 if tail else 0.0
    return best


def apply(B, legs, s0, s1, d, es):
    for c, e in zip(legs, es):
        cr = corners(s0, s1, d, e)
        layer = B.b.GetLayerID(c.layer)
        net = B.b.FindNet(c.net)
        new = []
        for s in c.segs:
            a, b = s.a, s.b
            ia, ib = s.ia, s.ib
            if c.st(a) > c.st(b):
                a, b, ia, ib = b, a, ib, ia
            sa, sb = c.st(a), c.st(b)
            cuts = [sa] + sorted(x for x in cr if sa + 0.002 < x < sb - 0.002) + [sb]
            pts = []
            for k, x in enumerate(cuts):
                f = 0 if sb - sa < 1e-9 else (x - sa) / (sb - sa)
                p = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
                mv = ramp(x, cr, d)
                if mv == 0.0 and k == 0:
                    pts.append(ia)
                elif mv == 0.0 and k == len(cuts) - 1:
                    pts.append(ib)
                else:
                    pts.append((int(round((p[0] + mv * c.n[0]) * 1e6)), int(round((p[1] + mv * c.n[1]) * 1e6))))
            for p, q in zip(pts, pts[1:]):
                if p != q:
                    new.append((p, q, int(round(s.w * 1e6))))
        for s in c.segs:
            B.b.Remove(s.obj)
        for p, q, w in new:
            t = pcbnew.PCB_TRACK(B.b)
            t.SetStart(pcbnew.VECTOR2I(*p))
            t.SetEnd(pcbnew.VECTOR2I(*q))
            t.SetWidth(w)
            t.SetLayer(layer)
            t.SetNet(net)
            B.b.Add(t)


def near(B, s, targets_mask_names, want):
    A, N = B.arr[s.layer], B.names[s.layer]
    m = np.isin(N, list(targets_mask_names))
    if not m.any():
        return False
    k = max(2, int(s.L / 0.2) + 1)
    P = np.linspace(s.a, s.b, k)
    return bool((dist_seg(P, A[m]) - s.w / 2 < want - 0.005).any())


def candidates(B, job):
    """(legs, target net names) for one job"""
    seen = set()
    allpair = {s.net for s in B.segs if is_pair(s.net)}
    if job["kind"] == "pair":
        sides = [(job["a"], job["b"]), (job["b"], job["a"])]
        sel = [(m, {n for n in allpair if pname(n) == o}) for m, o in sides]
    else:
        rx = re.compile(job.get("nets", "."))
        sel = [(n, allpair) for n in sorted({s.net for s in B.segs if not is_pair(s.net) and rx.search(s.net)})]
    for mover, targets in sel:
        mine = [s for s in B.segs if pname(s.net) == mover and s.L >= 0.3 and s.layer in job.get("layers", ["F.Cu", "In2.Cu", "B.Cu"])]
        for s in sorted(mine, key=lambda s: -s.L):
            if id(s) in seen or not near(B, s, targets, job["want"]):
                continue
            u, segs = chain_of(B, s)
            seen.update(id(x) for x in segs)
            ch = Chain(B, u, segs)
            if not is_pair(s.net):
                yield [ch], targets
                continue
            mate = W.mate(s.net)
            mid = ((s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2)
            partner = [t for t in B.bylayer[s.layer] if t.net == mate and abs(t.u[0] * u[0] + t.u[1] * u[1]) > 0.98 and W.seg_pt(t.a, t.b, mid) < 0.7]
            if not partner:
                continue
            p = min(partner, key=lambda t: W.seg_pt(t.a, t.b, mid))
            _, psegs = chain_of(B, p)
            seen.update(id(x) for x in psegs)
            yield [ch, Chain(B, u, psegs)], targets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--routes")
    ap.add_argument("--report")
    a = ap.parse_args()
    B = Board(a.board)
    rep, touched = [], set()
    for job in json.load(open(a.jobs)):
        for it in range(job.get("rounds", 40)):
            best = None
            for legs, targets in candidates(B, job):
                r = best_move(B, legs, job, targets)
                if r and (best is None or r[0] > best[0][0]):
                    best = (r, legs)
            if not best:
                break
            (score, s0, s1, d, es), legs = best
            rec = dict(job=job["name"], nets=[c.net for c in legs], layer=legs[0].layer, move_mm=round(float(d), 3), length_mm=round(float(s1 - s0), 2),
                       at=[round(float(v), 2) for v in legs[0].pt((s0 + s1) / 2, legs[0].at((s0 + s1) / 2)[0])], gain=round(float(score), 2))
            apply(B, legs, float(s0), float(s1), float(d), es)
            touched.update(c.net for c in legs)
            rep.append(rec)
            print(rec, flush=True)
            B.reload()
    p = pathlib.Path(a.board)
    pro = p.with_suffix(".kicad_pro")
    keep = pro.read_bytes() if pro.exists() else None
    pcbnew.ZONE_FILLER(B.b).Fill(B.b.Zones())
    pcbnew.SaveBoard(str(p), B.b)
    if keep is not None:
        pro.write_bytes(keep)
    p.with_suffix(".kicad_prl").unlink(missing_ok=True)
    if a.routes:
        r = json.load(open(a.routes))
        r["tracks"] = [t for t in r["tracks"] if t[1] not in touched] + [[s.layer, s.net, s.ia[0], s.ia[1], s.ib[0], s.ib[1], int(round(s.w * 1e6))] for s in B.segs if s.net in touched]
        json.dump(r, open(a.routes, "w"), separators=(",", ":"))
    if a.report:
        json.dump(dict(moves=rep, nets_touched=sorted(touched), clearance_mm=CLR, keep_mm=KEEP), open(a.report, "w"), indent=1)
    print("moves", len(rep), "nets", len(touched))


if __name__ == "__main__":
    main()
