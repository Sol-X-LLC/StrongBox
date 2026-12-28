#!/usr/bin/env python3
"""Centre the differential impedance of necked stretches on construction R4. Rule-based and re-runnable.

usage: r4_zcentre.py BOARD.kicad_pcb [r4_zcentre.json] [--log out.json] [--dry]

Objects are selected by net name, layer and geometry, never by UUID or file order, so the transform composes with
other transforms applied first. Three rules (config file):
  coupled    a P leg and its N leg running parallel at a listed (width, gap) are widened to the first target
             (width, gap) in the list that keeps the clearance; each leg moves outward by half the pitch change.
  spread     a P and N leg at width <= max_width and a gap above min_gap (escape legs beside a via or part) are
             widened in place (centre lines unmoved) to the widest listed width that keeps the clearance.
  single     a leg with no partner within reach, width <= max_width, is widened in place in the same way.
Excluded: anything within hub_mm of a hub pad (references in hubs) or mux_mm of a multiplexer pad (prefix mux_prefix)
of the same net (the multiplexer footprint and its breakout).
Clearance is checked here against tracks, vias, pads and the board edge; KiCad DRC remains the gate.
CALCULATED geometry change only; nothing built or measured."""
import json, math, os, sys, collections
import pcbnew

args = [a for a in sys.argv[1:] if not a.startswith('--')]
board = args[0]
cfg = json.load(open(args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r4_zcentre.json')))
logf = sys.argv[sys.argv.index('--log') + 1] if '--log' in sys.argv else None
if logf in args: args.remove(logf)
b = pcbnew.LoadBoard(board)
M = pcbnew.ToMM
F = lambda v: int(round(v * 1e6))
V = lambda x, y: pcbnew.VECTOR2I(int(round(x)), int(round(y)))
items = list(b.GetTracks())
tracks = [t for t in items if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in items if t.Type() == pcbnew.PCB_VIA_T]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
hubpads = [(p.GetPosition().x, p.GetPosition().y) for f in b.GetFootprints() if f.GetReference() in cfg['hubs'] for p in f.Pads()]
muxpads = collections.defaultdict(list)   # a pair's own breakout: distance to the mux pads of the same net only
for f in b.GetFootprints():
    if f.GetReference().startswith(cfg['mux_prefix']):
        for p in f.Pads(): muxpads[p.GetNetname()].append((p.GetPosition().x, p.GetPosition().y))
net = lambda t: t.GetNetname().lstrip('/')
nets = {net(t) for t in tracks}
PAIRS = []
for n in sorted(nets):
    for a, c in (('_P', '_N'), ('_DP', '_DM')):
        if n.endswith(a) and n[:-len(a)] + c in nets: PAIRS.append((n, n[:-len(a)] + c))


def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - u * dx, py - ay - u * dy)


def ends(t):
    a, c = t.GetStart(), t.GetEnd(); return a.x, a.y, c.x, c.y


def seg_seg(s, t):
    def cross(ox, oy, ax, ay, bx, by): return (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)
    a, b_, c, d = s[:2], s[2:], t[:2], t[2:]
    d1, d2 = cross(*c, *d, *a), cross(*c, *d, *b_); d3, d4 = cross(*a, *b_, *c), cross(*a, *b_, *d)
    if d1 * d2 < 0 and d3 * d4 < 0: return 0
    return min(pt_seg(*a, *t), pt_seg(*b_, *t), pt_seg(*c, *s), pt_seg(*d, *s))


def excluded(t):
    s = ends(t)
    if any(pt_seg(x, y, *s) < F(cfg['hub_mm']) for x, y in hubpads): return 'hub'
    if any(pt_seg(x, y, *s) < F(cfg['mux_mm']) for x, y in muxpads.get(t.GetNetname(), [])): return 'mux'
    return None


anchors = {(q.x, q.y) for q in [v.GetPosition() for v in vias] + [p.GetPosition() for p in pads]}
CLR = F(cfg['clearance_mm']); EDGE = F(0.25); HOLE = F(0.15)
edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
keepouts = [z for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()] if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]


def clash(t, partner_gap):
    """first object closer than the rule allows to track t, or None"""
    lay, s, w, n = t.GetLayer(), ends(t), t.GetWidth(), t.GetNetname()
    bb = (min(s[0], s[2]) - F(2), min(s[1], s[3]) - F(2), max(s[0], s[2]) + F(2), max(s[1], s[3]) + F(2))
    seg_ = pcbnew.SEG(V(s[0], s[1]), V(s[2], s[3]))
    mate = None
    for a, c in PAIRS:
        if net(t) == a: mate = c
        if net(t) == c: mate = a
    for z in keepouts:
        if z.IsOnLayer(lay) and z.Outline().Collide(seg_, int(w / 2)): return 'keepout'
    for o in tracks:
        if o.GetLayer() != lay or o.GetNetname() == n: continue
        q = ends(o)
        if max(q[0], q[2]) < bb[0] or min(q[0], q[2]) > bb[2] or max(q[1], q[3]) < bb[1] or min(q[1], q[3]) > bb[3]: continue
        need = F(partner_gap) - 1000 if net(o) == mate and partner_gap else CLR
        if seg_seg(s, q) - (w + o.GetWidth()) / 2 < need: return 'track ' + net(o)
    seg = seg_
    for v in vias:
        if v.GetNetname() == n: continue
        q = v.GetPosition()
        if not (bb[0] < q.x < bb[2] and bb[1] < q.y < bb[3]): continue
        d = pt_seg(q.x, q.y, *s)
        if d - w / 2 - v.GetWidth(pcbnew.F_Cu) / 2 < CLR or d - w / 2 - v.GetDrillValue() / 2 < HOLE: return 'via ' + net(v)
    for p in pads:
        if p.GetNetname() == n: continue
        q = p.GetPosition()
        if not (bb[0] - F(6) < q.x < bb[2] + F(6) and bb[1] - F(6) < q.y < bb[3] + F(6)): continue
        if p.IsOnLayer(lay) and p.GetEffectiveShape(lay).Collide(seg, int(w / 2 + CLR)): return 'pad %s.%s' % (p.GetParentFootprint().GetReference(), p.GetNumber())
        if p.HasHole() and pt_seg(q.x, q.y, *s) - w / 2 - max(p.GetDrillSize().x, p.GetDrillSize().y) / 2 < HOLE: return 'hole'
    for e in edges:
        if e.GetEffectiveShape().Collide(seg, int(w / 2 + EDGE)): return 'edge'
    return None


def snapshot(ts): return [(t, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth()) for t in ts]
def restore(snap):
    for t, ax, ay, bx, by, w in snap:
        t.SetStart(V(ax, ay)); t.SetEnd(V(bx, by)); t.SetWidth(w)


log = dict(coupled=[], spread=[], single=[], blocked=collections.Counter(), excluded=collections.Counter())
near = lambda x, y: abs(x - y) < 0.0026
done = set()


def L(t): return M(math.hypot(ends(t)[2] - ends(t)[0], ends(t)[3] - ends(t)[1]))


def parallel_partner(p, ns):
    ax, ay, bx, by = ends(p); dx, dy = bx - ax, by - ay; ln = math.hypot(dx, dy)
    if ln < F(0.03): return None
    ux, uy = dx / ln, dy / ln; best = None
    for o in ns:
        if o.GetLayer() != p.GetLayer(): continue
        cx, cy, ex, ey = ends(o); l2 = math.hypot(ex - cx, ey - cy)
        if l2 < F(0.03) or abs(ux * (ey - cy) - uy * (ex - cx)) / l2 > 0.02: continue
        s0 = (cx - ax) * ux + (cy - ay) * uy; s1 = (ex - ax) * ux + (ey - ay) * uy
        ov = min(ln, max(s0, s1)) - max(0, min(s0, s1))
        if ov < min(F(0.1), 0.5 * min(ln, l2)): continue
        off = (cx - ax) * (-uy) + (cy - ay) * ux          # signed centre distance, +normal = (-uy, ux)
        if best is None or abs(off) < abs(best[1]): best = (o, off, ov)
    return (best[0], best[1], (-uy, ux)) if best else None


def shift(t, dx, dy, layer_tracks):
    """move segment t sideways; joints shared with other segments of its net move with it, via/pad centres stay"""
    touched = [t]
    for which in ('Start', 'End'):
        q = getattr(t, 'Get' + which)()
        if (q.x, q.y) in anchors: continue
        new = V(q.x + dx, q.y + dy); old = (q.x, q.y)
        for o in layer_tracks:
            if o == t: continue
            for w2 in ('Start', 'End'):
                r = getattr(o, 'Get' + w2)()
                if abs(r.x - old[0]) <= 2 and abs(r.y - old[1]) <= 2:
                    getattr(o, 'Set' + w2)(new); touched.append(o)
        getattr(t, 'Set' + which)(new)
    return touched


for pn, nn in PAIRS:
    P = [t for t in tracks if net(t) == pn]; N = [t for t in tracks if net(t) == nn]
    bylay = collections.defaultdict(list)
    for t in P + N: bylay[(net(t), t.GetLayer())].append(t)
    for p in sorted(P, key=ends):
        r = parallel_partner(p, N)
        if not r: continue
        o, off, (nx, ny) = r
        w = M(p.GetWidth()); g = M(abs(off)) - (w + M(o.GetWidth())) / 2
        layer = b.GetLayerName(p.GetLayer())
        for rule in cfg['coupled']:
            if layer not in rule['layers'] or not near(w, rule['from'][0]) or not near(M(o.GetWidth()), rule['from'][0]) or abs(g - rule['from'][1]) > 0.0051: continue
            if min(L(p), L(o)) < rule.get('min_len', 0.3): break
            why = excluded(p) or excluded(o)
            if why: log['excluded'][why] += 1; break
            blocker = None
            for w2, g2 in rule['to']:
                half = (F(w2 + g2) - abs(off)) / 2
                sign = 1 if off > 0 else -1
                pre_n = bylay[(pn, p.GetLayer())]; nre = bylay[(nn, o.GetLayer())]
                snap = snapshot(pre_n + nre)
                t1 = shift(p, -sign * nx * half, -sign * ny * half, pre_n)
                t2 = shift(o, sign * nx * half, sign * ny * half, nre)
                p.SetWidth(F(w2)); o.SetWidth(F(w2))
                touched = list({id(t): t for t in t1 + t2}.values())
                blocker = next((c for c in (clash(t, min(g2, g) if t in (p, o) else None) for t in touched) if c), None)
                if blocker: restore(snap); continue
                s = ends(p)
                log['coupled'].append(dict(net=pn[:-2] if pn.endswith('_P') else pn[:-3], layer=layer, from_=[rule['from'][0], round(g, 3)], to=[w2, g2], mm=round(L(p), 3), at=[round(M(s[0]), 3), round(M(s[1]), 3)]))
                break
            else:
                log['blocked']['coupled %s %.2f/%.2f: %s' % (layer, rule['from'][0], rule['from'][1], blocker)] += 1
            break

for kind in ('spread', 'single'):
    rule = cfg.get(kind)
    if not rule: continue
    for pn, nn in PAIRS:
        P = [t for t in tracks if net(t) == pn]; N = [t for t in tracks if net(t) == nn]
        for t, others in [(t, N) for t in P] + [(t, P) for t in N]:
            w = M(t.GetWidth())
            if w > rule['max_width'] + 1e-6 or L(t) < rule['min_len']: continue
            r = parallel_partner(t, others)
            g = M(abs(r[1])) - (w + M(r[0].GetWidth())) / 2 if r else None
            if kind == 'spread' and (g is None or g < rule['min_gap'] or g > rule['reach']): continue
            if kind == 'single' and g is not None and g <= rule['reach']: continue
            why = excluded(t)
            if why: log['excluded'][why] += 1; continue
            layer = b.GetLayerName(t.GetLayer())
            if layer not in rule['layers']: continue
            snap = snapshot([t]); blocker = None
            for w2 in rule['widths'][layer]:
                if w2 <= w: continue
                if g is not None and g - (w2 - w) < rule['keep_gap'] - 1e-6: continue
                t.SetWidth(F(w2))
                blocker = clash(t, None)
                if blocker: restore(snap); continue
                s = ends(t)
                log[kind].append(dict(net=net(t), layer=layer, from_=w, to=w2, gap=None if g is None else round(g, 3), mm=round(L(t), 3), at=[round(M(s[0]), 3), round(M(s[1]), 3)]))
                break
            else:
                log['blocked']['%s %s %.2f: %s' % (kind, layer, w, (blocker or 'no width fits').split()[0])] += 1

summary = {k: dict(segments=len(log[k]), mm=round(sum(e['mm'] for e in log[k]), 1)) for k in ('coupled', 'spread', 'single')}
summary['nets'] = sorted({e['net'] for k in ('coupled', 'spread', 'single') for e in log[k]})
summary['blocked'] = dict(log['blocked']); summary['excluded'] = dict(log['excluded'])
print(json.dumps(dict(summary=summary)))
if logf: json.dump(dict(summary=summary, changes={k: log[k] for k in ('coupled', 'spread', 'single')}), open(logf, 'w'), indent=1)
if '--dry' not in sys.argv:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(board, b)
