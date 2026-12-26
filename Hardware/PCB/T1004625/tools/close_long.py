#!/usr/bin/env python3
"""Close long leftover opens with route.py's C++ A*, all existing copper as fixed obstacles (single-ended,
last resort; run finalize_routes.py afterwards so DRC has the last word). usage: close_long.py"""
import json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import numpy as np
import complete_nets as C
import route as R

T = C.T
N, NL, RES, NX, NY = R.N, R.NL, R.RES, R.NX, R.NY


def main():
    rep, board = C.build_drc()
    r = json.load(open("routes.json"))
    uu = {}
    for f in board.GetFootprints():
        for p in f.Pads():
            uu[p.m_Uuid.AsString()] = (p.GetNetname(), (T(p.GetPosition().x), T(p.GetPosition().y)))
    for t in board.GetTracks():
        uu[t.m_Uuid.AsString()] = (t.GetNetname(), (T(t.GetStart().x), T(t.GetStart().y)))
    first = os.environ.get("FIRST", "")              # net to route before the others
    for item in sorted(rep["unconnected_items"], key=lambda i: first not in i["items"][0]["description"].split("[")[-1].split("]")[0] if first else 0):
        hit = [uu[i["uuid"]] for i in item["items"] if i["uuid"] in uu]
        if len(hit) != 2:
            continue
        net, pa, pb = hit[0][0], hit[0][1], hit[1][1]
        router = R.Router(board)
        nid = router.nid[net]
        for ln, n, x1, y1, x2, y2, w in r["tracks"]:
            l = R.LNAME.index(ln)
            a, b, me = (T(x1), T(y1)), (T(x2), T(y2)), router.nid[n]
            for k in R.CLS:
                router.own(router.static[k][l * N:(l + 1) * N], router.seg_idx(a, b, T(w) / 2 + R.CLS[k][l] + R.CLR), me)
            router.own(router.vstatic, router.seg_idx(a, b, T(w) / 2 + R.VIA / 2 + R.CLR), me)
        for n, x, y, dia, drill in r["vias"]:
            p, me = (T(x), T(y)), router.nid[n]
            for k in R.CLS:
                for l in range(NL):
                    router.own(router.static[k][l * N:(l + 1) * N], router.seg_idx(p, p, R.VIA / 2 + R.CLS[k][l] + R.CLR), me)
            router.vstatic[router.seg_idx(p, p, R.VIA + R.CLR)] = -1
        items, find = C.clusters(net, r, router.pads, [])

        def near(q):
            return find(min(range(len(items)), key=lambda i: math.dist(items[i][2].c, q) if items[i][0] == "pad"
                            else R.seg_pt(items[i][2][0], items[i][2][1], q)))
        ca, cb = near(pa), near(pb)
        if ca == cb:
            print("skip", net)
            continue

        def nodes(c):
            out = []
            for i, it in enumerate(items):
                if find(i) != c:
                    continue
                if it[0] == "pad":
                    out += router.pad_nodes(it[2], 0.1)
                else:
                    a, b, _ = it[2]
                    m = max(1, int(math.dist(a, b) / RES))
                    for k in range(m + 1):
                        x, y = a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m
                        out += [l * N + int(round(y / RES)) * NX + int(round(x / RES)) for l in it[1]]
            return out
        src, dst = nodes(ca), nodes(cb)
        target = np.zeros(NL * N, np.uint8)
        target[np.array(dst)] = 1
        xs, ys = [t % N % NX for t in dst], [t % N // NX for t in dst]
        for width in (0.25, 0.15, 0.1) if net.startswith("+") else (0.14, 0.1):
            path = router.run_single(net, R.cls_of(width), src, target, None, (min(xs), min(ys), max(xs), max(ys)),
                                     0.0, 8.0, (0, 0, NX - 1, NY - 1))
            if path:
                break
        if not path:
            print("open", net, "no path")
            continue
        u = R.Unit(net, (net,))
        router.emit(u, net, path, width)
        r["tracks"] += [[R.LNAME[l], n, C.G.mm(a[0]), C.G.mm(a[1]), C.G.mm(b[0]), C.G.mm(b[1]), C.G.mm(w)]
                        for l, n, a, b, w in u.tracks]
        r["vias"] += [[n, C.G.mm(p[0]), C.G.mm(p[1]), C.G.mm(R.VIA), C.G.mm(R.DRILL)] for n, p in u.vias]
        print(f"closed {net}: width {width}, {len(u.vias)} vias", flush=True)
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
