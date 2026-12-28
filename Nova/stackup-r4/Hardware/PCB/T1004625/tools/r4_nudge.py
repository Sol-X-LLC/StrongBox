#!/usr/bin/env python3
"""Move ground vias that stand in the way of the wider pairs (KiCad 10 pcbnew). Run before r4_widen.py.

A via is moved only if it is a GND via with no track ending on it (it connects planes only), the move is at most
--max mm, and at the new place it keeps the clearance on every copper layer to every other net's track, pad and via,
the hole-to-hole distance, the no-via areas, the board edge, and the target geometry of every pair nearby.
usage: r4_nudge.py BOARD.kicad_pcb [--routes routes.json] [--outer W,G] [--inner W,G] [--max 0.4] [--report out.json]
Geometry only; nothing built or measured.
"""
import collections, json, math, os, pathlib, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import r4_widen as W

T = pcbnew.ToMM


def main():
    ap = W.parser()
    ap.add_argument("--max", type=float, default=0.4)
    a = ap.parse_args()
    board = pcbnew.LoadBoard(a.board)
    C = a.clearance
    segs, vias, pads, holes, areas, edge = W.load(board)
    geo = {l: (a.outer if l in W.OUTER else a.inner) for l in ("F.Cu", "B.Cu", "In2.Cu", "In5.Cu", "In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu")}
    pieces = [p for p in W.couple(segs, geo, a) if p.coupled and p.levels]
    PG = W.Grid(1.0)                                  # target geometry of every coupled piece (a via spans all layers)
    for p in pieces:
        g0, g1, hw = p.geom(0)
        PG.add(W.box_of(g0, g1), (p.seg.net, g0, g1, hw))
    SG = W.Grid(1.0)                                  # everything else, all layers
    for s in segs:
        SG.add(W.box_of(s.a, s.b), ("seg", s.net, s.a, s.b, s.w / 2))
    for l, lst in pads.items():
        for n, r, name in lst:
            SG.add(r, ("pad", n, r, name, 0.0))
    for r in holes:
        SG.add(r, ("hole", None, r, "npth", 0.0))
    noVia = []
    for z in board.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowVias():
            bb = z.GetBoundingBox()
            noVia.append(((T(bb.GetCenter().x), T(bb.GetCenter().y)), T(bb.GetWidth()) / 2))
    gnd_ends = W.Grid(1.0)
    for s in segs:
        if s.net == "GND":
            for e in (s.a, s.b):
                gnd_ends.add((e[0], e[1], e[0], e[1]), e)
    objs = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            objs[(t.GetNetname(), t.GetPosition().x, t.GetPosition().y)] = t
    VG = W.Grid(1.0)
    vlist = [[n, c, r] for n, c, r in vias]
    for v in vlist:
        VG.add((v[1][0], v[1][1], v[1][0], v[1][1]), v)

    def free(c, r, me):
        if not (edge[0] + 0.25 + r <= c[0] <= edge[2] - 0.25 - r and edge[1] + 0.25 + r <= c[1] <= edge[3] - 0.25 - r):
            return False
        box = (c[0], c[1], c[0], c[1])
        for net, g0, g1, hw in PG.near(box, r + C + 0.6):
            if W.seg_pt(g0, g1, c) < r + hw + C + 0.005:
                return False
        for kind, n, p, q, hw in SG.near(box, r + C + 0.8):
            if kind == "seg":
                if n != "GND" and W.seg_pt(p, q, c) < r + hw + C + 0.005:
                    return False
            elif kind == "pad":
                d = math.hypot(max(p[0] - c[0], 0, c[0] - p[2]), max(p[1] - c[1], 0, c[1] - p[3]))
                if d < r + C + 0.005 and not (n == "GND" and d == 0.0):
                    return False
            elif math.hypot(max(p[0] - c[0], 0, c[0] - p[2]), max(p[1] - c[1], 0, c[1] - p[3])) < r + 0.26:
                return False
        for v in VG.near(box, 1.2):
            if v is me:
                continue
            d = math.dist(v[1], c)
            if d < (0.41 if v[0] == "GND" else r + v[2] + C + 0.005):
                return False
        return all(math.dist(c, zc) >= zr + r for zc, zr in noVia)
    moved, stuck = [], 0
    for v in vlist:
        if v[0] != "GND":
            continue
        c, r = v[1], v[2]
        hits = [(net, g0, g1, hw) for net, g0, g1, hw in PG.near((c[0], c[1], c[0], c[1]), r + C + 0.6)
                if W.seg_pt(g0, g1, c) < r + hw + C - 1e-4]
        if not hits:
            continue
        if any(math.dist(e, c) < r + 0.05 for e in gnd_ends.near((c[0], c[1], c[0], c[1]), 0.5)):
            stuck += 1
            continue
        best = None
        for k in range(1, int(a.max / 0.025) + 1):       # nearest free place on a 0.025 mm ring search
            d = k * 0.025
            for i in range(24):
                q = (c[0] + d * math.cos(i * math.pi / 12), c[1] + d * math.sin(i * math.pi / 12))
                if free(q, r, v):
                    best = q
                    break
            if best:
                break
        if not best:
            stuck += 1
            continue
        o = objs[("GND", pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1]))] if ("GND", pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1])) in objs else None
        if o is None:
            o = min((t for k, t in objs.items() if k[0] == "GND"), key=lambda t: math.hypot(T(t.GetPosition().x) - c[0], T(t.GetPosition().y) - c[1]))
        moved.append(((round(c[0], 4), round(c[1], 4)), (round(best[0], 4), round(best[1], 4))))
        o.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(best[0]), pcbnew.FromMM(best[1])))
        v[1] = best
    print("ground vias in the way", len(moved) + stuck, "moved", len(moved), "left (track attached or no free place)", stuck)
    if a.report:
        json.dump({"moved": moved, "left": stuck, "max_mm": a.max}, open(a.report, "w"), indent=1)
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
        mv = {(pcbnew.FromMM(x[0][0]), pcbnew.FromMM(x[0][1])): (pcbnew.FromMM(x[1][0]), pcbnew.FromMM(x[1][1])) for x in moved}
        n = 0
        for via in r["vias"]:
            k = (via[1], via[2])
            if via[0] == "GND" and k in mv:
                via[1], via[2] = mv[k]
                n += 1
        json.dump(r, open(a.routes, "w"), separators=(",", ":"))
        print("routes.json vias updated", n, "of", len(moved), "(the rest are board-only vias)")


if __name__ == "__main__":
    main()
