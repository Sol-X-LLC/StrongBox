# independent pair-to-pair neighbour scan (re-audit): same-layer edge gap between tracks of different differential pairs
import pcbnew, sys, re, math, collections, json
b = pcbnew.LoadBoard(sys.argv[1]); MAXG = float(sys.argv[2]) if len(sys.argv) > 2 else 0.70
def base(n):
    m = re.match(r"^(.*?)(_P|_N|_DP|_DM|\+|-|_D_P|_D_N)(_M)?$", n)
    return (m.group(1) + (m.group(3) or "")) if m else None
segs = collections.defaultdict(list); names = set()
for t in b.GetTracks():
    if t.GetClass() not in ("PCB_TRACK", "PCB_ARC"): continue
    nc = t.GetNetClassName()
    if "USB3_SS" not in nc and "USB2_HS" not in nc: continue
    n = t.GetNetname(); bs = base(n) or n; names.add(n)
    s, e = t.GetStart(), t.GetEnd()
    segs[b.GetLayerName(t.GetLayer())].append((bs, n, pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y), pcbnew.ToMM(t.GetWidth()), nc))
def d_pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)
acc = collections.defaultdict(lambda: collections.defaultdict(list)); STEP = 0.1
for layer, ss in segs.items():
    grid = collections.defaultdict(list)
    for i, s in enumerate(ss):
        L = math.hypot(s[4] - s[2], s[5] - s[3]); k = max(1, int(L / 0.5) + 1)
        for j in range(k + 1):
            grid[(int((s[2] + (s[4] - s[2]) * j / k) // 1), int((s[3] + (s[5] - s[3]) * j / k) // 1))].append(i)
    for s in ss:
        L = math.hypot(s[4] - s[2], s[5] - s[3])
        if L < 1e-6: continue
        k = max(1, int(round(L / STEP)))
        for j in range(k):
            x = s[2] + (s[4] - s[2]) * (j + .5) / k; y = s[3] + (s[5] - s[3]) * (j + .5) / k
            best = {}
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    for i in set(grid.get((int(x // 1) + dx, int(y // 1) + dy), [])):
                        o = ss[i]
                        if o[0] == s[0]: continue
                        g = d_pt_seg(x, y, o[2], o[3], o[4], o[5]) - s[6] / 2 - o[6] / 2
                        if g < MAXG and g < best.get(o[0], 9): best[o[0]] = g
            for ob, g in best.items():
                acc[(tuple(sorted((s[0], ob))), layer)][s[1]].append((max(0, g), L / k))
print("pair nets:", len(names), "bases:", len({base(n) or n for n in names}))
out = []
for (key, layer), legs in acc.items():
    leg = max(legs.values(), key=lambda v: sum(x[1] for x in v)); L = sum(x[1] for x in leg); gs = sorted(leg); a = 0
    for g, d in gs:
        a += d
        if a >= L / 2: break
    out.append(dict(a=key[0], b=key[1], layer=layer, mm=round(L, 1), min_gap=round(gs[0][0], 3), median_gap=round(g, 3),
                    mm_under_0p2=round(sum(d for g_, d in leg if g_ < 0.2), 1), mm_under_0p34=round(sum(d for g_, d in leg if g_ < 0.34), 1)))
out.sort(key=lambda c: -c["mm"])
for c in out:
    print(("LISTABLE " if c["mm"] >= 3 else "short    ") + json.dumps(c))
json.dump(out, open(sys.argv[3], "w"), indent=1)
