"""Independent intra-pair length measurement (KiCad python). usage: skew.py board.kicad_pcb out.json
Own graph over track segments (split at T junctions) + vias (zero length). Length runs pad centre to
pad centre between the two real ends of each net; ESD parts (D*) and test points are not ends.
Also reports mm of each pair net running where the adjacent reference layer has no filled zone."""
import sys, json, math, heapq, collections, re
import pcbnew as P
b = P.LoadBoard(sys.argv[1]); T = P.ToMM
P.ZONE_FILLER(b).Fill(b.Zones())
tracks, vias, pads = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
for t in b.GetTracks():
    if isinstance(t, P.PCB_VIA):
        vias[t.GetNetname()].append((t.GetPosition().x, t.GetPosition().y))
    else:
        a, c = t.GetStart(), t.GetEnd(); tracks[t.GetNetname()].append((t.GetLayer(), (a.x, a.y), (c.x, c.y)))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname(): pads[p.GetNetname()].append((f.GetReference(), p.GetNumber(), p))

def graph(net):
    segs = tracks[net]; pts = collections.defaultdict(set)
    for l, a, c in segs: pts[l] |= {a, c}
    layers = set(pts) | {P.F_Cu, P.B_Cu}
    for v in vias[net]:
        for l in layers: pts[l].add(v)
    g = collections.defaultdict(list)
    def edge(u, v, d): g[u].append((v, d)); g[v].append((u, d))
    for l, a, c in segs:
        L = math.dist(a, c); on = [(0.0, a), (L, c)]
        if L:
            for q in pts[l]:
                k = ((q[0]-a[0])*(c[0]-a[0]) + (q[1]-a[1])*(c[1]-a[1])) / L
                if 0 < k < L and abs((q[0]-a[0])*(c[1]-a[1]) - (q[1]-a[1])*(c[0]-a[0])) / L < 2000: on.append((k, q))
        on.sort()
        for (k1, p1), (k2, p2) in zip(on, on[1:]): edge((l, p1), (l, p2), k2 - k1)
    for v in vias[net]:
        for l in layers: edge((P.F_Cu, v), (l, v), 0)
    # snap coincident (<0.1 um) endpoints and join layers at vias
    nodes = list(g)
    for i, u in enumerate(nodes):
        for v in nodes[i+1:]:
            if math.dist(u[1], v[1]) < 100 and (u[0] == v[0] or any(math.dist(u[1], w) < 100 for w in vias[net])): edge(u, v, 0)
    # a track ending anywhere on a via land (0.2 mm radius) is connected to it
    for l, a, c in segs:
        for e in (a, c):
            for v in vias[net]:
                if 100 <= math.dist(e, v) < 200000: edge((l, e), (P.F_Cu, v), math.dist(e, v))
    # a pad is itself a conductor: tracks may enter and leave it at different points
    for ref, num, p in pads[net]:
        c = p.GetPosition(); hub = ('pad', (ref, num))
        for n in [n for n in g if n[0] != 'pad']:
            if p.IsOnLayer(n[0]) and p.HitTest(P.VECTOR2I(*n[1])): edge(hub, n, math.dist((c.x, c.y), n[1]))
    return g

def length(net, p1, p2, g):
    def on(p):
        c = p.GetPosition()
        return [(math.dist((c.x, c.y), n[1]), n) for n in g if n[0] != 'pad' and p.IsOnLayer(n[0]) and p.HitTest(P.VECTOR2I(*n[1]))]
    heap = [(d, i, n) for i, (d, n) in enumerate(on(p1))]; cnt = len(heap); goal = {n: d for d, n in on(p2)}
    heapq.heapify(heap); seen = set(); best = None
    while heap:
        d, _, n = heapq.heappop(heap)
        if best is not None and d >= best: break
        if n in seen: continue
        seen.add(n)
        if n in goal and (best is None or d + goal[n] < best): best = d + goal[n]
        for m, w in g[n]:
            if m not in seen: cnt += 1; heapq.heappush(heap, (d + w, cnt, m))
    return None if best is None else T(int(best))

def ends(net):
    """candidate (pad, pad) end pairs: every connector pad to every non-connector, non-ESD pad."""
    r = [x for x in pads[net] if not re.match(r'(D\d|TP)', x[0])]
    j = [x for x in r if re.match(r'J\d', x[0])]; o = [x for x in r if x not in j]
    if j and o: return [(a, c) for a in j for c in o]
    return [(r[i], r[k]) for i in range(len(r)) for k in range(i+1, len(r))]

names = set(tracks) | set(pads); pairs = []
for n in sorted(names):
    for a, c in (('_P', '_N'), ('_P_M', '_N_M'), ('_DP', '_DM')):
        if n.endswith(a) and n[:-len(a)] + c in names: pairs.append((n, n[:-len(a)] + c, 'USB2' if a == '_DP' else 'SS'))

zones = collections.defaultdict(list)
for z in b.Zones():
    if not z.GetIsRuleArea():
        for l in z.GetLayerSet().Seq(): zones[l].append(z)
L = {n: getattr(P, n.replace('.', '_')) for n in ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu')}
REF = {L['F.Cu']: ['In1.Cu'], L['In2.Cu']: ['In1.Cu', 'In3.Cu'], L['In5.Cu']: ['In4.Cu', 'In6.Cu'], L['B.Cu']: ['In6.Cu']}
def plane(layer, pt):
    for z in zones[L[layer]]:
        if z.HitTestFilledArea(L[layer], P.VECTOR2I(int(pt[0]), int(pt[1])), 0): return z.GetNetname()

def voids(net):
    total = 0.0; bad = collections.Counter(); split = collections.Counter()
    via = vias[net]
    for l, a, c in tracks[net]:
        d = math.dist(a, c); total += T(int(d)); N = max(1, int(d / 100000))
        for i in range(N):
            q = (a[0] + (c[0]-a[0])*(i+.5)/N, a[1] + (c[1]-a[1])*(i+.5)/N)
            if any(math.dist(q, v) < 600000 for v in via): continue   # own via antipad region
            if any(math.dist(q, (p.GetPosition().x, p.GetPosition().y)) < 1000000 for _, _, p in pads[net]): continue
            for r in REF.get(l, []):
                if plane(r, q) is None: bad[f'{b.GetLayerName(l)}:{r}'] += d / N / 1e6
    return total, bad

out = {'pairs': [], 'planes': {}}
for p, n, kind in pairs:
    res = []
    for net in (p, n):
        g = graph(net)
        res.append({(a[0]+'.'+a[1], c[0]+'.'+c[1]): length(net, a[2], c[2], g) for a, c in ends(net)})
        total, bad = voids(net)
        out['planes'][net] = dict(mm=round(total, 2), unreferenced={k: round(v, 2) for k, v in bad.items() if v > 0.05})
    vp = [v for v in res[0].values()]; vn = [v for v in res[1].values()]
    open_ = not res[0] or not res[1] or any(v is None for v in vp + vn)
    rec = dict(pair=p, kind=kind, open=open_, p_mm={'>'.join(k): v and round(v, 3) for k, v in res[0].items()},
               n_mm={'>'.join(k): v and round(v, 3) for k, v in res[1].items()})
    # match orientations by end component
    comp = lambda k: tuple(sorted(re.sub(r'^([CR])\d+$', r'\1', x.split('.')[0]) for x in k))
    key = lambda d: {comp(k): [] for k in d}
    kp, kn = key(res[0]), key(res[1])
    for d, kk in ((res[0], kp), (res[1], kn)):
        for k, v in d.items():
            if v is not None: kk[comp(k)].append(v)
    sk = []
    for k in set(kp) & set(kn):
        if kp[k] and kn[k]:
            x, y = sorted(kp[k]), sorted(kn[k])
            sk += [abs(u - v) for u, v in zip(x, y)]
    rec['skew_mm'] = round(max(sk), 3) if sk and not open_ else None
    out['pairs'].append(rec)
json.dump(out, open(sys.argv[2], 'w'), indent=1)
for kind, lim in (('SS', 0.127), ('USB2', 0.635)):
    r = [x for x in out['pairs'] if x['kind'] == kind]
    m = [x['skew_mm'] for x in r if x['skew_mm'] is not None]
    print(kind, 'net pairs', len(r), 'measured', len(m), 'open/unmeasured', len(r)-len(m), 'max skew', max(m, default=None),
          'over0.12', sum(v > 0.12 for v in m), f'over{lim}', sum(v > lim for v in m))
u = {k: v for k, v in out['planes'].items() if v['unreferenced']}
print('pair nets with copper over missing reference:', len(u), 'mm', round(sum(sum(v['unreferenced'].values()) for v in u.values()), 1))
