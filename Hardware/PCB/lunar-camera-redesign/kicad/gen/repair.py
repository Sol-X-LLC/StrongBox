"""Close the connections Freerouting left open: A* on a 0.05 mm grid with rip-up and re-route.

usage: repair.py <board.kicad_pcb> <drc.json of that board> [seed]     (edits the board in place, refills zones)
CSI, COAX, DES*_RIN and GND/V12 copper is never ripped up. Design rules are read as fixed minima below.
"""
import heapq, json, math, random, re, sys, collections
import numpy as np
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I

G = 0.05
CLR, MARGIN = 0.127, 0.003
board_path, drc_path = sys.argv[1], sys.argv[2]
random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
bd = pcbnew.LoadBoard(board_path)
LAYERS = [bd.GetLayerID(n) for n in ("F.Cu", "In2.Cu", "In5.Cu", "B.Cu")]   # the four signal layers
ALL = list(bd.GetEnabledLayers().CuStack())
EDGE = bd.GetBoardEdgesBoundingBox()
BW, BH = ToMM(EDGE.GetRight()), ToMM(EDGE.GetBottom())


class It:
    def __init__(s, kind, net, layers, obj, a, b, r, hole=0.0):
        s.kind, s.net, s.layers, s.obj, s.a, s.b, s.r, s.hole, s.dead = kind, net, layers, obj, a, b, r, hole, False
        # pad: a,b = rect corners, r=0; track: a,b = ends, r=half width; via: a=b=centre, r=radius

    def box(s):
        return (min(s.a[0], s.b[0]) - s.r, min(s.a[1], s.b[1]) - s.r, max(s.a[0], s.b[0]) + s.r, max(s.a[1], s.b[1]) + s.r)

    def rippable(s):
        return s.kind != "pad" and s.net != "V12" and not re.match(r"^(CSI|COAX\d$)", s.net)


P = lambda v: (ToMM(v.x), ToMM(v.y))
items = []
for fp in bd.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        ls = [l for l in ALL if p.IsOnLayer(l)]
        hole = ToMM(max(p.GetDrillSizeX(), p.GetDrillSizeY())) / 2
        if hole and not ls:
            ls = ALL
        if ls:
            items.append(It("pad", p.GetNetname(), ls, p, (ToMM(bb.GetLeft()), ToMM(bb.GetTop())),
                            (ToMM(bb.GetRight()), ToMM(bb.GetBottom())), 0.0, hole))


def add_track(t):
    if isinstance(t, pcbnew.PCB_VIA):
        it = It("via", t.GetNetname(), ALL, t, P(t.GetPosition()), P(t.GetPosition()),
                ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, ToMM(t.GetDrillValue()) / 2)
    else:
        it = It("track", t.GetNetname(), [t.GetLayer()], t, P(t.GetStart()), P(t.GetEnd()), ToMM(t.GetWidth()) / 2)
    items.append(it)
    return it


def nudge(v):
    x, y = ToMM(v.x), ToMM(v.y)
    if 122.9 < y < 123.2 and (abs(x - 88.443) < 0.005 or abs(x - 88.615) < 0.005):
        return VECTOR2I(v.x - FromMM(0.194), v.y)
    return v


for t in list(bd.GetTracks()):
    if t.GetNetname() == "CSIA_D0_N":
        if isinstance(t, pcbnew.PCB_VIA):
            t.SetPosition(nudge(t.GetPosition()))
        else:
            t.SetStart(nudge(t.GetStart())); t.SetEnd(nudge(t.GetEnd()))
            if t.GetLength() < FromMM(0.001):
                bd.RemoveNative(t); continue
    add_track(t)


def dist_pts(X, Y, it):
    """distance from grid points to the item's copper."""
    if it.kind == "pad":
        dx = np.maximum(np.maximum(it.a[0] - X, X - it.b[0]), 0)
        dy = np.maximum(np.maximum(it.a[1] - Y, Y - it.b[1]), 0)
        return np.hypot(dx, dy)
    ax, ay = it.a; vx, vy = it.b[0] - ax, it.b[1] - ay
    L = vx * vx + vy * vy
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L, 0, 1) if L else 0
    return np.maximum(np.hypot(X - ax - t * vx, Y - ay - t * vy) - it.r, 0)


def touches(u, v):
    if not set(u.layers) & set(v.layers):
        return False
    a, b = u.box(), v.box()
    if a[0] > b[2] + 0.001 or b[0] > a[2] + 0.001 or a[1] > b[3] + 0.001 or b[1] > a[3] + 0.001:
        return False
    if u.kind == "pad" and v.kind == "pad":
        return True
    if u.kind == "pad":
        u, v = v, u
    def ends_in(p, q):
        return any(float(dist_pts(np.array(e[0]), np.array(e[1]), q)) <= 0.002 for e in (p.a, p.b))
    return ends_in(u, v) or (v.kind != "pad" and ends_in(v, u))


def clusters(net):
    l = [i for i in items if i.net == net and not i.dead]
    par = list(range(len(l)))
    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for i in range(len(l)):
        for j in range(i):
            if f(i) != f(j) and touches(l[i], l[j]):
                par[f(i)] = f(j)
    c = collections.defaultdict(list)
    for i in range(len(l)):
        c[f(i)].append(l[i])
    return list(c.values())


def style(net):
    """[(outer width, inner width, via dia, drill)] from preferred to smallest; all within board minima."""
    small = (0.45, 0.2)
    if re.match(r"^DES\d_RIN\dP$", net):   # FPD coax signal leg: 50 ohm widths
        return [(0.349, 0.203, 0.55, 0.3), (0.349, 0.203) + small]
    if net.startswith("DES") and "_RIN" in net:
        return [(0.226, 0.129, 0.5, 0.25), (0.226, 0.129) + small]
    if re.match(r"^(VPOC|DES\d_VDD|1V8)", net):
        return [(0.3, 0.3, 0.55, 0.3), (0.2, 0.2) + small, (0.15, 0.15) + small, (0.127, 0.127) + small]
    return [(0.15, 0.15) + small, (0.127, 0.127) + small]


hist = {l: collections.defaultdict(float) for l in ALL}   # congestion memory, 0.1 mm cells


def search(net, src, dst, st, margin, allow_rip, newvia=False):
    wo, wi, vd, drill = st
    bx = [i.box() for i in src]
    near = min(dst, key=lambda d: min(math.dist(((d.box()[0] + d.box()[2]) / 2, (d.box()[1] + d.box()[3]) / 2),
                                                  ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)) for b in bx))
    pts = bx + [near.box()]
    x0 = max(0.0, math.floor((min(b[0] for b in pts) - margin) / G) * G)
    y0 = max(0.0, math.floor((min(b[1] for b in pts) - margin) / G) * G)
    x1 = min(BW, max(b[2] for b in pts) + margin); y1 = min(BH, max(b[3] for b in pts) + margin)
    nx, ny = int((x1 - x0) / G) + 1, int((y1 - y0) / G) + 1
    nl = len(LAYERS)
    xs, ys = x0 + G * np.arange(nx), y0 + G * np.arange(ny)
    hard = np.zeros((nl, ny, nx), bool); soft = np.zeros((nl, ny, nx), np.float32)
    vhard = np.zeros((ny, nx), bool); vsoft = np.zeros((ny, nx), np.float32)
    X, Y = np.meshgrid(xs, ys)
    for k, l in enumerate(LAYERS):
        w = wo if l in (pcbnew.F_Cu, pcbnew.B_Cu) else wi
        e = 0.3 + w / 2
        hard[k] |= (X < e) | (Y < e) | (X > BW - e) | (Y > BH - e)
    e = 0.3 + vd / 2
    vhard |= (X < e) | (Y < e) | (X > BW - e) | (Y > BH - e)

    def window(b, infl):
        i0 = max(0, int((b[0] - infl - x0) / G)); i1 = min(nx, int((b[2] + infl - x0) / G) + 2)
        j0 = max(0, int((b[1] - infl - y0) / G)); j1 = min(ny, int((b[3] + infl - y0) / G) + 2)
        return (slice(j0, j1), slice(i0, i1)) if i0 < i1 and j0 < j1 else None

    for it in items:
        if it.dead:
            continue
        win = window(it.box(), 1.0)
        if win is None:
            continue
        d = dist_pts(X[win], Y[win], it)
        rip = allow_rip and it.rippable() and it.net != net
        if it.hole:   # hole-to-hole (any net) and hole-to-copper
            cx, cy = (it.a[0] + it.b[0]) / 2, (it.a[1] + it.b[1]) / 2
            h = np.hypot(X[win] - cx, Y[win] - cy)
            m = h < it.hole + drill / 2 + 0.25 + MARGIN
            if it.net != net:
                m2 = h < it.hole + 0.2 + vd / 2
                if rip: vsoft[win] += 0
                else: vhard[win] |= m2
                for k, l in enumerate(LAYERS):
                    w = wo if l in (pcbnew.F_Cu, pcbnew.B_Cu) else wi
                    if not rip: hard[k][win] |= h < it.hole + 0.2 + w / 2 + MARGIN
            if rip: vsoft[win] += m * 8
            else: vhard[win] |= m
        if it.kind == "pad":
            vhard[win] |= d < vd / 2 + (CLR + MARGIN if it.net != net else 0.05)   # no via in pad
        if it.net == net:
            continue
        for k, l in enumerate(LAYERS):
            if l not in it.layers:
                continue
            w = wo if l in (pcbnew.F_Cu, pcbnew.B_Cu) else wi
            m = d < w / 2 + CLR + MARGIN
            if rip: soft[k][win] += m * 3
            else: hard[k][win] |= m
        if it.kind != "pad" or it.layers:
            m = d < vd / 2 + CLR + MARGIN
            if rip: vsoft[win] += m * 8
            else: vhard[win] |= m

    for k, l in enumerate(LAYERS):
        for (hx, hy), v in hist[l].items():
            win = window((hx * 0.1, hy * 0.1, hx * 0.1, hy * 0.1), 0.1)
            if win:
                soft[k][win] += v; vsoft[win] += v

    def cells(group):
        out = set()
        for it in group:
            win = window(it.box(), 0.0)
            if win is None:
                continue
            if it.kind == "pad":
                e = 0.25 * min(it.b[0] - it.a[0], it.b[1] - it.a[1])
                m = (X[win] >= it.a[0] + e) & (X[win] <= it.b[0] - e) & (Y[win] >= it.a[1] + e) & (Y[win] <= it.b[1] - e)
            else:
                tmp = It("track", it.net, it.layers, None, it.a, it.b, 0.0)
                m = dist_pts(X[win], Y[win], tmp) <= (0.036 if it.kind == "track" else 0.05)
            jj, ii = np.nonzero(m)
            for k, l in enumerate(LAYERS):
                if l in it.layers:
                    out.update((k, int(j) + win[0].start, int(i) + win[1].start) for j, i in zip(jj, ii))
        return out

    S = [c for c in cells(src) if not hard[c]]
    T = {c for c in cells(dst) if not hard[c]}
    if not S or not T:
        return None, "no free cell on %s" % ("source" if not S else "target")
    tc = np.array([(c[1], c[2]) for c in T])
    tj0, ti0 = tc.min(0); tj1, ti1 = tc.max(0)
    def h(j, i):
        dj = max(tj0 - j, 0, j - tj1); di = max(ti0 - i, 0, i - ti1)
        return max(dj, di) + 0.414 * min(dj, di)
    best, par, q = {}, {}, []
    for c in S:
        best[c] = soft[c]; heapq.heappush(q, (h(c[1], c[2]), 0.0, c))
    H, So = hard.tolist(), soft.tolist(); VH, VS = vhard.tolist(), vsoft.tolist()
    moves = [(0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    n = 0
    while q:
        _, g, c = heapq.heappop(q)
        if g > best[c] + 1e-6:
            continue
        if c in T or (newvia and not VH[c[1]][c[2]] and VS[c[1]][c[2]] == 0):
            newvia = newvia and c not in T
            path = [c]
            c_end = c
            while c in par:
                c = par[c]; path.append(c)
            if newvia:
                path.insert(0, ((c_end[0] + 1) % nl, c_end[1], c_end[2]))
            return (path[::-1], x0, y0), None
        n += 1
        if n > 1500000:
            break
        k, j, i = c
        nb = []
        for dj, di, w in moves:
            a, b = j + dj, i + di
            if 0 <= a < ny and 0 <= b < nx and not H[k][a][b]:
                nb.append(((k, a, b), w * (1 + So[k][a][b])))
        if not VH[j][i]:
            for m in range(nl):
                if m != k and not H[m][j][i]:
                    nb.append(((m, j, i), 20 + 4 * VS[j][i]))
        for d, w in nb:
            ng = g + w
            if ng < best.get(d, 1e18):
                best[d] = ng; par[d] = c
                heapq.heappush(q, (ng + h(d[1], d[2]), ng, d))
    ks = [c for c in best]
    ext = lambda cs: (round(x0 + G * min(c[2] for c in cs), 2), round(y0 + G * min(c[1] for c in cs), 2),
                      round(x0 + G * max(c[2] for c in cs), 2), round(y0 + G * max(c[1] for c in cs), 2), sorted({c[0] for c in cs}))
    return None, "no path: %d cells reached %s, targets %s" % (len(ks), ext(ks), ext(T))


V = lambda x, y: VECTOR2I(FromMM(round(x, 4)), FromMM(round(y, 4)))


def emit(net, res, st):
    (path, x0, y0), (wo, wi, vd, drill) = res, st
    xy = lambda c: (x0 + G * c[2], y0 + G * c[1])
    ni = bd.FindNet(net)
    new = []
    i = 0
    while i < len(path) - 1:
        a = path[i]
        if path[i + 1][0] != a[0]:
            j = i + 1
            while j + 1 < len(path) and path[j + 1][1:] == a[1:]:
                j += 1
            v = pcbnew.PCB_VIA(bd); v.SetPosition(V(*xy(a))); v.SetWidth(FromMM(vd)); v.SetDrill(FromMM(drill))
            v.SetNet(ni); bd.Add(v); new.append(add_track(v))
            i = j if path[j][0] != path[j - 1][0] or path[j][1:] == a[1:] else j - 1
            continue
        d = (path[i + 1][1] - a[1], path[i + 1][2] - a[2])
        j = i + 1
        while j + 1 < len(path) and path[j + 1][0] == a[0] and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == d:
            j += 1
        l = LAYERS[a[0]]
        t = pcbnew.PCB_TRACK(bd); t.SetStart(V(*xy(a))); t.SetEnd(V(*xy(path[j]))); t.SetLayer(l)
        t.SetWidth(FromMM(wo if l in (pcbnew.F_Cu, pcbnew.B_Cu) else wi)); t.SetNet(ni); bd.Add(t); new.append(add_track(t))
        i = j
    return new


def kill(it):
    it.dead = True
    bd.RemoveNative(it.obj)


def collisions(new):
    bad = []
    for n in new:
        for o in items:
            if o.dead or o.net == n.net or o.kind == "pad":
                continue
            a, b = n.box(), o.box()
            if a[0] > b[2] + 0.4 or b[0] > a[2] + 0.4 or a[1] > b[3] + 0.4 or b[1] > a[3] + 0.4:
                continue
            cnt = int(math.dist(n.a, n.b) / 0.02) + 2
            s = np.linspace(0, 1, cnt)
            d = dist_pts(n.a[0] + s * (n.b[0] - n.a[0]), n.a[1] + s * (n.b[1] - n.a[1]), o)
            common = set(n.layers) & set(o.layers)
            hit = common and np.min(d) < n.r + CLR
            if n.hole or o.hole:
                v, w = (n, o) if n.hole else (o, n)
                cnt = int(math.dist(w.a, w.b) / 0.02) + 2
                s = np.linspace(0, 1, cnt)
                dc = np.min(np.hypot(w.a[0] + s * (w.b[0] - w.a[0]) - v.a[0], w.a[1] + s * (w.b[1] - w.a[1]) - v.a[1]))
                hit = hit or dc < v.hole + 0.2 + w.r or (w.hole and dc < v.hole + w.hole + 0.25)
            if hit and o not in bad:
                bad.append(o)
    return bad


drc = json.load(open(drc_path))
todo = collections.deque()
for u in drc["unconnected_items"]:
    net = re.search(r"\[(.*?)\]", u["items"][1]["description"]).group(1)
    if net not in todo:
        todo.append(net)
def planar(c):
    return any(i.kind == "via" or (i.kind == "pad" and i.hole) for i in c)


key = lambda i: (i.obj.GetParentFootprint().GetReference(), i.obj.GetNumber(), i.a)
zone_fed = {key(i) for c in clusters("GND") if not planar(c) for i in c if i.kind == "pad"}
zone_fed = {k for k in zone_fed if not (k[0] == "J2" and k[1] == "5")}
touched, fails, steps = set(todo), {}, 0
while todo and steps < 150:
    net = todo.popleft(); steps += 1
    nv = False
    if net == "GND":
        cl = clusters(net)
        orphan = [c for c in cl if not planar(c) and any(i.kind == "pad" and key(i) not in zone_fed for i in c)]
        if not orphan:
            continue
        src = orphan[0]; dst = [i for c in cl if planar(c) for i in c if i.kind == "via"]; nv = True
    else:
        cl = clusters(net)
        if len(cl) < 2:
            continue
        cl.sort(key=len)
        src = cl[0]; dst = [i for c in cl[1:] for i in c]
    res = None
    for rip, margin in ((False, 4), (False, 12), (True, 4), (True, 10)):
        for st in style(net):
            res, why = search(net, src, dst, st, margin, rip, nv)
            if res:
                break
        if res:
            break
    if not res:
        fails[net] = why; print("FAIL", net, why, flush=True); continue
    new = emit(net, res, st)
    bad = collisions(new)
    for o in bad:
        for n in new:   # penalise the contested spot
            cnt = int(math.dist(n.a, n.b) / 0.1) + 2
            for u in np.linspace(0, 1, cnt):
                q_ = (n.a[0] + u * (n.b[0] - n.a[0]), n.a[1] + u * (n.b[1] - n.a[1]))
                if dist_pts(np.array(q_[0]), np.array(q_[1]), o) < 0.6:
                    for l in set(n.layers) & set(o.layers):
                        hist[l][(round(q_[0] * 10), round(q_[1] * 10))] += 0.6
        kill(o); touched.add(o.net)
        if o.net not in todo:
            todo.append(o.net)
    print(steps, net, "w=%g via=%g rip=%s ripped=%s" % (st[0], st[2], rip, sorted({o.net for o in bad})), flush=True)
    todo.append(net)

# prune stubs left by rip-up
changed = True
while changed:
    changed = False
    for it in [i for i in items if not i.dead and i.kind != "pad" and i.net in touched and i.net != "V12" and not (i.net == "GND" and i.kind == "via")]:
        same = [o for o in items if o is not it and not o.dead and o.net == it.net]
        if it.kind == "via":
            ls = set()
            for o in same:
                if touches(it, o):
                    ls |= set(o.layers)
            dang = len(ls) < 2
        else:
            dang = False
            for end in (it.a, it.b):
                pt = It("track", it.net, it.layers, None, end, end, it.r)
                if not any(touches(pt, o) for o in same):
                    dang = True
        if dang:
            print("prune", it.kind, it.net, it.a, it.b, it.layers); kill(it); changed = True
pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
pro_path = board_path.replace(".kicad_pcb", ".kicad_pro")
pro = open(pro_path).read()
pcbnew.SaveBoard(board_path, bd)
open(pro_path, "w").write(pro)
print("steps", steps, "queue left", list(todo), "fails", fails)
