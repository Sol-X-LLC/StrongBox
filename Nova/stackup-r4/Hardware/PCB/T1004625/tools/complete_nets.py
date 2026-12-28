#!/usr/bin/env python3
"""Close leftover single-ended connections (shields, straps, crystal, sense, power) around the existing copper.
Differential pairs are never touched. Adds copper only; run finalize_routes.py afterwards so DRC has the last word.
usage: complete_nets.py   (needs pcbnew, kicad-cli, g++, numpy)"""
import heapq, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import pcbnew
import design as D
import generate_kicad as G
import route as R

T = pcbnew.ToMM
STEP = 0.05
OUT = os.environ.get("T1004625_SCRATCH", "/tmp/t1004625_cmp")
PAIRED = {n for _, a, b in D.SS_PAIRS for n in (a, b)}


def build_drc():
    subprocess.run([sys.executable, "-c", "import generate_kicad as G; G.build('routes.json', quiet=True)"], check=True,
                   env=dict(os.environ, T1004625_OUT=OUT), cwd=HERE)
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", f"{OUT}/drc.json",
                    f"{OUT}/{G.NAME}.kicad_pcb"], check=True, stdout=subprocess.DEVNULL)
    return json.load(open(f"{OUT}/drc.json")), pcbnew.LoadBoard(f"{OUT}/{G.NAME}.kicad_pcb")


class Stub:
    def __init__(self, board):
        self.pads = R.read_pads(board)
        self.plane = G.plane_rects()


def clusters(net, r, pads, planes):
    """union-find over the net's pads, tracks, vias (and its planes); returns (items, find)"""
    items = []
    for p in pads:
        if p.net == net:
            items.append(("pad", p.layers, p))
    for ln, n, x1, y1, x2, y2, w in r["tracks"]:
        if n == net:
            items.append(("seg", (R.LNAME.index(ln),), ((T(x1), T(y1)), (T(x2), T(y2)), T(w) / 2)))
    for n, x, y, dia, drill in r["vias"]:
        if n == net:
            items.append(("via", (0, 1, 2, 3), ((T(x), T(y)), (T(x), T(y)), T(dia) / 2)))
    up = list(range(len(items)))

    def find(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    def touch(a, b):
        if not set(a[1]) & set(b[1]):
            return False
        if a[0] == "pad" and b[0] == "pad":
            return False
        if b[0] == "pad":
            a, b = b, a
        if a[0] == "pad":
            x0, y0, x1, y1 = a[2].rect
            s, e, h = b[2]
            return R.Item(net, (0,), rect=(x0, y0, x1, y1)).dist_seg(s, e) <= h * 0.5
        return R.seg_seg(a[2][0], a[2][1], b[2][0], b[2][1]) <= max(a[2][2], b[2][2]) * 0.8
    for i in range(len(items)):
        for j in range(i):
            if find(i) != find(j) and touch(items[i], items[j]):
                up[find(i)] = find(j)
    for n, layer, rect, prio in planes:
        if n != net:
            continue
        first = None
        for i, it in enumerate(items):
            if it[0] == "via" or (it[0] == "pad" and it[2].tht):
                c = it[2].c if it[0] == "pad" else it[2][0]
                if rect[0] + 0.5 < c[0] < rect[2] - 0.5 and rect[1] + 0.5 < c[1] < rect[3] - 0.5:
                    if first is None:
                        first = i
                    else:
                        up[find(i)] = find(first)
    return items, find


def points(it):
    """grid cells covered by the centre of an item, per layer"""
    out = []
    if it[0] == "pad":
        c = it[2].c
        out = [(l, round(c[0] / STEP), round(c[1] / STEP)) for l in it[1]]
    else:
        a, b, h = it[2]
        n = max(1, int(math.dist(a, b) / STEP))
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            out += [(l, round(x / STEP), round(y / STEP)) for l in it[1]]
    return out


def astar(world, net, src, dst, width, vias, margin, limit=int(os.environ.get("ASTAR_LIMIT", "250000"))):
    xs = [p[1] for p in src] + [p[1] for p in dst]
    ys = [p[2] for p in src] + [p[2] for p in dst]
    m = int(margin / STEP)
    box = (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
    dst = set(dst)
    dx0, dy0 = min(p[1] for p in dst), min(p[2] for p in dst)
    dx1, dy1 = max(p[1] for p in dst), max(p[2] for p in dst)

    def h(n):
        a, b = max(dx0 - n[1], 0, n[1] - dx1), max(dy0 - n[2], 0, n[2] - dy1)
        return (max(a, b) + 0.414 * min(a, b)) * STEP
    cost, back, heap = {}, {}, []
    for s in src:
        cost[s] = 0.0
        heapq.heappush(heap, (h(s), s))
    edge, viaok, count = {}, {}, 0

    def mm(n):
        return (round(n[1] * STEP, 4), round(n[2] * STEP, 4))
    while heap and count < limit:
        f, n = heapq.heappop(heap)
        if n in dst:
            path = [n]
            while path[-1] in back:
                path.append(back[path[-1]])
            return path[::-1]
        if f - h(n) > cost[n] + 1e-9:
            continue
        count += 1
        l, x, y = n
        prev = back.get(n)
        for dx, dy in R.DIRS:
            m2 = (l, x + dx, y + dy)
            if not (box[0] <= m2[1] <= box[2] and box[1] <= m2[2] <= box[3]):
                continue
            step = STEP * (1.414 if dx and dy else 1)
            if prev and prev[0] == l and (x - prev[1], y - prev[2]) != (dx, dy):
                step += 0.02
            c = cost[n] + step
            if c >= cost.get(m2, 1e18):
                continue
            key = (n, m2) if n < m2 else (m2, n)
            if key not in edge:
                edge[key] = world.clear_seg(mm(n), mm(m2), width / 2, l, (net,))
            if edge[key]:
                cost[m2], back[m2] = c, n
                heapq.heappush(heap, (c + h(m2), m2))
        if x % 2 == 0 and y % 2 == 0:
            if (x, y) not in viaok:
                p = mm(n)
                viaok[x, y] = world.clear_via(p, (net,)) and all(math.dist(p, q) >= R.VIA + 0.02 for q in vias) \
                    and not any(it.net == net and it.rect and it.dist_pt(p) < R.VIA / 2 for it in world.near(p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1))
            if viaok[x, y]:
                for l2 in range(4):
                    m2 = (l2, x, y)
                    c = cost[n] + 1.0
                    if l2 != l and c < cost.get(m2, 1e18):
                        cost[m2], back[m2] = c, n
                        heapq.heappush(heap, (c + h(m2), m2))
    return None


def emit(path, net, width, r):
    def mm(n):
        return (G.mm(n[1] * STEP), G.mm(n[2] * STEP))
    i = 0
    while i < len(path) - 1:
        a, b = path[i], path[i + 1]
        if a[0] != b[0]:
            r["vias"].append([net, *mm(a), G.mm(R.VIA), G.mm(R.DRILL)])
            i += 1
            continue
        d = (b[1] - a[1], b[2] - a[2])
        j = i + 1
        while j + 1 < len(path) and path[j + 1][0] == a[0] and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == d:
            j += 1
        r["tracks"].append([R.LNAME[a[0]], net, *mm(a), *mm(path[j]), G.mm(width)])
        i = j


def main():
    rep, board = build_drc()
    r = json.load(open("routes.json"))
    stub = Stub(board)
    world, _ = R.geom_world(stub, r["tracks"], r["vias"])
    for f in board.GetFootprints():             # receptacle keep-out rule areas
        for z in f.Zones():
            if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
                bb = z.GetBoundingBox()
                rect = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
                for i, l in ((0, pcbnew.F_Cu), (3, pcbnew.B_Cu)):
                    if z.IsOnLayer(l):
                        world.add(R.Item("?keepout", (i,), rect=rect))
    by_uuid = {}
    for f in board.GetFootprints():
        for p in f.Pads():
            by_uuid[p.m_Uuid.AsString()] = (p.GetNetname(), (T(p.GetPosition().x), T(p.GetPosition().y)))
    for t in board.GetTracks():
        by_uuid[t.m_Uuid.AsString()] = (t.GetNetname(), (T(t.GetStart().x), T(t.GetStart().y)))
    done = failed = 0
    open_nets = []
    for u in rep["unconnected_items"]:
        hit = [by_uuid[i["uuid"]] for i in u["items"] if i["uuid"] in by_uuid]
        if len(hit) == 2 and (os.environ.get("CLOSE_PAIRS") or
                              hit[0][0] not in PAIRED and not re.match(r"(US[AB]|DS\d)_D[PM]$", hit[0][0])):
            open_nets.append((math.dist(hit[0][1], hit[1][1]), hit[0][0], hit[0][1], hit[1][1]))
    for dist, net, pa, pb in sorted(open_nets):
        items, find = clusters(net, r, stub.pads, stub.plane)

        def near(q):
            def d(it):
                if it[0] == "pad":
                    return math.dist(it[2].c, q)
                return R.seg_pt(it[2][0], it[2][1], q)
            return find(min(range(len(items)), key=lambda i: d(items[i])))
        ca, cb = near(pa), near(pb)
        if ca == cb:              # joined only through a plane KiCad finds no fill for: ignore planes and route copper
            items, find = clusters(net, r, stub.pads, [])
            ca, cb = near(pa), near(pb)
        if ca == cb:
            print("skip (already joined)", net)
            continue
        src = [n for i, it in enumerate(items) if find(i) == ca for n in points(it)]
        dst = [n for i, it in enumerate(items) if find(i) == cb for n in points(it)]
        power = net == "GND" or net.startswith(("+", "VBUS")) and "SNS" not in net
        widths = (0.5, 0.3, 0.2) if power and net != "GND" else (0.15, 0.1)
        if net == "GND":
            widths = (0.2, 0.1)
        vias = [(T(v[1]), T(v[2])) for v in r["vias"]]
        path = None
        for margin in (2, 8, 20):
            for width in widths:
                path = astar(world, net, src, dst, width, vias, margin)
                if path:
                    break
            if path:
                break
        if not path:
            failed += 1
            print(f"open {net}: no path ({dist:.1f} mm apart)", flush=True)
            continue
        nt, nv = len(r["tracks"]), len(r["vias"])
        emit(path, net, width, r)
        for ln, n, x1, y1, x2, y2, w in r["tracks"][nt:]:
            world.add(R.Item(n, (R.LNAME.index(ln),), seg=((T(x1), T(y1)), (T(x2), T(y2))), r=T(w) / 2))
        for n, x, y, dia, drill in r["vias"][nv:]:
            world.add(R.Item(n, (0, 1, 2, 3), seg=((T(x), T(y)), (T(x), T(y))), r=R.VIA / 2))
        done += 1
        length = sum(math.hypot(T(x2 - x1), T(y2 - y1)) for ln, n, x1, y1, x2, y2, w in r["tracks"][nt:])
        print(f"closed {net}: {length:.1f} mm, width {width}, {len(r['vias']) - nv} vias", flush=True)
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))
    print("closed", done, "failed", failed)


if __name__ == "__main__":
    main()
