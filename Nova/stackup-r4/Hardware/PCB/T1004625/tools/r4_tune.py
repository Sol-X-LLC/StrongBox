#!/usr/bin/env python3
"""Length-match the differential channels on the board file after the pair geometry changed (KiCad 10 pcbnew).

Measurement is tools/skew_report.py (pad to pad, shortest copper path), so what is tuned is what is reported.
The shorter leg gets trapezoid bumps (45 degree sides) on its longest straight coupled tracks, pointing away from the
partner leg; a bump is placed only where its three new tracks keep the clearance to every other net.
usage: r4_tune.py BOARD.kicad_pcb [--routes routes.json] [--target 0.03] [--hmax 0.30] [--clearance 0.09] [--report out.json]
Geometry only; nothing built or measured.
"""
import argparse, collections, json, math, os, pathlib, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import pcbnew
import skew_report as S
import r4_widen as W

K = 2 * (math.sqrt(2) - 1)                       # length added per mm of bump height
FLAT = 0.15


def world(board, C):
    segs, vias, pads, holes, areas, edge = W.load(board)
    G = collections.defaultdict(lambda: W.Grid(1.0))
    for s in segs:
        G[s.layer].add(W.box_of(s.a, s.b), ("seg", s.net, s.a, s.b, s.w / 2))
    for l in {s.layer for s in segs}:
        for n, c, r in vias:
            G[l].add((c[0], c[1], c[0], c[1]), ("via", n, c, c, r))
        for n, r, name in pads[l]:
            G[l].add(r, ("pad", n, r, name, 0.0))
        for r in holes:
            G[l].add(r, ("hole", None, r, "npth", 0.16))
        for c, r, ls in areas:
            if l in ls:
                G[l].add((c[0] - r, c[1] - r, c[0] + r, c[1] + r), ("area", None, c, c, r))
    return segs, G, edge


def clear(G, edge, layer, net, g0, g1, hw, C):
    for x in (g0, g1):
        if not (edge[0] + 0.25 + hw <= x[0] <= edge[2] - 0.25 - hw and edge[1] + 0.25 + hw <= x[1] <= edge[3] - 0.25 - hw):
            return False
    for kind, n, c, d, r in G[layer].near(W.box_of(g0, g1), hw + C + 0.7):
        if n == net:
            continue
        if kind in ("seg", "via"):
            if W.seg_seg(g0, g1, c, d) < hw + r + C - 1e-4:
                return False
        elif kind in ("pad", "hole"):
            if W.seg_rect(g0, g1, c) < hw + C + r - 1e-4:
                return False
        elif W.seg_pt(g0, g1, c) < hw + r - 1e-4:
            return False
    return True


def run(a):
    board = pcbnew.LoadBoard(a.board)
    C = a.clearance
    log, tries = [], 0

    def measure():
        S.load(board)
        out = []
        for name, kind, parts in S.channels():
            tot = S.totals(name, kind, parts)
            out.append((name, kind, parts, tot))
        return out
    before = measure()
    done = set()
    for rnd in range(a.rounds):
        segs, G, edge = world(board, C)
        by = collections.defaultdict(list)
        for s in segs:
            by[s.net].append(s)
        work = {}
        for name, kind, parts, tot in measure():
            if None in tot:
                continue
            d = tot[0] - tot[1]
            if abs(d) <= a.target:
                continue
            short = 1 if d > 0 else 0
            key = tuple(pair[short] for pair in parts)    # USB2 rows A and B share the trunk: tune it once per round
            if key not in work or abs(d) < abs(work[key][0]):
                work[key] = (abs(d), name)
        if not work:
            break
        changed = False
        for nets, (need, name) in sorted(work.items()):
            cands = []
            for net in nets:
                for s in by[net]:
                    if s.L < 2 * 0.05 + FLAT + 0.5 or id(s.obj) in done:
                        continue
                    side = None
                    m = ((s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2)
                    for t in by[W.mate(net)]:
                        if t.layer == s.layer and abs(s.u[0] * t.u[1] - s.u[1] * t.u[0]) < 0.02 and W.seg_pt(t.a, t.b, m) < s.w / 2 + t.w / 2 + 0.3:
                            tm = ((t.a[0] + t.b[0]) / 2 - m[0], (t.a[1] + t.b[1]) / 2 - m[1])
                            side = -1.0 if tm[0] * s.n[0] + tm[1] * s.n[1] > 0 else 1.0
                            break
                    if side is not None:                  # coupled straight track: bump away from the partner
                        cands.append((s.L, s, side))
            cands.sort(key=lambda c: -c[0])
            left = need - a.target / 2
            for L, s, side in cands:
                if left <= 1e-3:
                    break
                h = min(a.hmax, left / K, (s.L - FLAT - 0.4) / 2)
                while h >= 0.05:
                    tries += 1
                    s0 = (s.L - 2 * h - FLAT) / 2
                    at = lambda t, off: (s.a[0] + s.u[0] * t + s.n[0] * off * side, s.a[1] + s.u[1] * t + s.n[1] * off * side)
                    pts = [s.a, at(s0, 0), at(s0 + h, h), at(s0 + h + FLAT, h), at(s0 + 2 * h + FLAT, 0), s.b]
                    if all(clear(G, edge, s.layer, s.net, p, q, s.w / 2, C) for p, q in zip(pts[1:4], pts[2:5])):
                        ip = [s.ia] + [(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1])) for p in pts[1:5]] + [s.ib]
                        board.Remove(s.obj)
                        for p, q in zip(ip, ip[1:]):
                            t = pcbnew.PCB_TRACK(board)
                            t.SetStart(pcbnew.VECTOR2I(*p))
                            t.SetEnd(pcbnew.VECTOR2I(*q))
                            t.SetWidth(pcbnew.FromMM(s.w))
                            t.SetLayer(board.GetLayerID(s.layer))
                            t.SetNet(board.FindNet(s.net))
                            board.Add(t)
                            done.add(id(t))
                        for p, q in zip(pts[1:4], pts[2:5]):
                            G[s.layer].add(W.box_of(p, q), ("seg", s.net, p, q, s.w / 2))
                        left -= K * h
                        log.append((name, s.net, s.layer, round(h, 3)))
                        changed = True
                        break
                    h *= 0.7
        if not changed:
            break
    after = measure()
    rep = {"board": a.board, "target_mm": a.target, "bumps": len(log), "channels": []}
    for (name, kind, _, b), (_, _, _, c) in zip(before, after):
        rep["channels"].append({"channel": name, "class": kind, "skew_before_mm": None if None in b else round(abs(b[0] - b[1]), 3),
                                "skew_after_mm": None if None in c else round(abs(c[0] - c[1]), 3)})
    worst = lambda k, kind: max((x[k] or 0 for x in rep["channels"] if x["class"] == kind), default=0)
    for kind in ("SuperSpeed", "USB2"):
        over = sum((9 if x["skew_after_mm"] is None else x["skew_after_mm"]) > S.BUDGET + 1e-6 for x in rep["channels"] if x["class"] == kind)
        print(f"{kind}: worst before {worst('skew_before_mm', kind):.3f} mm, after {worst('skew_after_mm', kind):.3f} mm, over {S.BUDGET} mm after: {over}")
    print("bumps", len(log), "placement tries", tries)
    if a.report:
        rep["bump_list"] = log
        json.dump(rep, open(a.report, "w"), indent=1)
    if a.dry:
        return
    p = pathlib.Path(a.board)
    pro = p.with_suffix(".kicad_pro")
    keep = pro.read_bytes() if pro.exists() else None
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(p), board)
    if keep is not None:
        pro.write_bytes(keep)
    p.with_suffix(".kicad_prl").unlink(missing_ok=True)
    if a.routes:
        r = json.load(open(a.routes))
        new = []
        for t in board.GetTracks():
            if t.GetClass() == "PCB_TRACK" and W.PAIR.search(t.GetNetname()):
                new.append([board.GetLayerName(t.GetLayer()), t.GetNetname(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth()])
        r["tracks"] = [t for t in r["tracks"] if not W.PAIR.search(t[1])] + new
        json.dump(r, open(a.routes, "w"), separators=(",", ":"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--routes")
    ap.add_argument("--report")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--target", type=float, default=0.03)
    ap.add_argument("--hmax", type=float, default=0.30)
    ap.add_argument("--clearance", type=float, default=0.09)
    ap.add_argument("--rounds", type=int, default=6)
    run(ap.parse_args())
