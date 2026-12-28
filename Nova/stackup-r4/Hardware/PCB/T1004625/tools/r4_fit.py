"""How much of the committed pair copper takes the R4 width/gap in place (same centreline) without breaking 0.09 mm
clearance to other nets. usage: fit.py <board> <out.json>. Legs with a parallel partner are moved apart to the new pitch."""
import json, math, re, sys, collections
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM
NEW = {"F.Cu": (0.30, 0.17), "B.Cu": (0.30, 0.17), "In2.Cu": (0.16, 0.125)}
def mate(n):
    if n.endswith("_DP"): return n[:-1] + "M"
    if n.endswith("_DM"): return n[:-1] + "P"
    s = "_M" if n.endswith("_M") else ""
    base = n[:-2] if s else n
    return base[:-1] + {"P": "N", "N": "P"}.get(base[-1], "?") + s
fp = {f.GetReference(): (T(f.GetPosition().x), T(f.GetPosition().y)) for f in b.GetFootprints()}
classes = {}
segs, vias = collections.defaultdict(list), []
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        vias.append((n, (T(t.GetPosition().x), T(t.GetPosition().y)), 0.2)); continue
    segs[b.GetLayerName(t.GetLayer())].append((n, (T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y)), T(t.GetWidth())))
    if re.search(r"_[HS]?[RT]X\d?_[PN](_M)?$|_D[PM]$", n): classes[n] = 1
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); r = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
        for l in NEW:
            if p.IsOnLayer(b.GetLayerID(l)): pads[l].append((p.GetNetname(), r))
def pt_seg(p, a, c):
    dx, dy = c[0]-a[0], c[1]-a[1]; L = dx*dx+dy*dy
    k = 0 if not L else max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L))
    return math.hypot(p[0]-a[0]-k*dx, p[1]-a[1]-k*dy), (a[0]+k*dx, a[1]+k*dy)
def grid(items, box):
    g = collections.defaultdict(list)
    for it in items:
        x0, y0, x1, y1 = box(it)
        for i in range(int((x0-1)//2), int((x1+1)//2)+1):
            for j in range(int((y0-1)//2), int((y1+1)//2)+1): g[i, j].append(it)
    return g
res = collections.defaultdict(lambda: [0.0, 0.0])
refs = [(r, c) for r, c in fp.items() if re.match(r"(J[1-8]$|UM\d|U[12]$)", r)]
def region(p):
    for r, c in refs:
        lim = 9 if r.startswith("J") else 6 if r.startswith("UM") else 9
        if math.dist(p, c) < lim: return "receptacle" if r[0] == "J" else "mux" if r[:2] == "UM" else "hub"
    return "open run"
for layer, (w, g) in NEW.items():
    S = grid(segs[layer], lambda s: (min(s[1][0], s[2][0]), min(s[1][1], s[2][1]), max(s[1][0], s[2][0]), max(s[1][1], s[2][1])))
    P = grid(pads[layer], lambda q: q[1]); V = grid(vias, lambda v: (v[1][0], v[1][1], v[1][0], v[1][1]))
    for n, a, c, wid in segs[layer]:
        if n not in classes: continue
        m = mate(n); L = math.dist(a, c)
        if L < 1e-6: continue
        N = max(1, int(L/0.1))
        for i in range(N):
            x = (a[0]+(c[0]-a[0])*(i+.5)/N, a[1]+(c[1]-a[1])*(i+.5)/N); cell = (int(x[0]//2), int(x[1]//2))
            best = min((pt_seg(x, s[1], s[2]) for s in S.get(cell, []) if s[0] == m), default=(9, None))
            y = x
            if best[0] < wid + 0.16:           # coupled here: move the leg away from its partner to the new pitch
                d = best[0] or 1; shift = max(0, (w+g - d)/2)
                y = (x[0]+(x[0]-best[1][0])/d*shift, x[1]+(x[1]-best[1][1])/d*shift)
            need = w/2 + 0.09 - 1e-3
            ok = all(s[0] in (n, m) or pt_seg(y, s[1], s[2])[0] - s[3]/2 >= need for s in S.get(cell, []))
            ok = ok and all(q[0] == n or math.hypot(max(q[1][0]-y[0], 0, y[0]-q[1][2]), max(q[1][1]-y[1], 0, y[1]-q[1][3])) >= need for q in P.get(cell, []))
            ok = ok and all(v[0] in (n, m) or math.dist(y, v[1]) - v[2] >= need for v in V.get(cell, []))
            r = res[layer, region(x)]; r[0] += L/N; r[1] += L/N*ok
out = [{"layer": l, "region": r, "pair_copper_mm": round(t, 1), "fits_mm": round(f, 1), "fits_pct": round(100*f/t, 1)} for (l, r), (t, f) in sorted(res.items())]
tot, fit = sum(x["pair_copper_mm"] for x in out), sum(x["fits_mm"] for x in out)
json.dump({"pair_nets": len(classes), "total_mm": round(tot), "fits_mm": round(fit), "rows": out}, open(sys.argv[2], "w"), indent=1)
print(len(classes), "nets", round(tot), "mm, fits", round(100*fit/tot, 1), "%")
for x in out: print(x)
