#!/usr/bin/env python3
"""Pair widths for construction R4B (top-to-In2 blind vias, thicker F.Cu and In2 copper). Re-runnable.

usage: r4b_widths.py BOARD.kicad_pcb [r4b_widths.json] [--dry]

Rule table (config): for a layer, a P and N leg running parallel at (width, gap) both take a new width. The pitch is
unchanged (centre lines do not move), so every new width is narrower and no clearance can get smaller.
Objects are selected by net name, layer and geometry, never by UUID. Zones are refilled before saving.
Apply after any transform that adds or reshapes pair copper. CALCULATED; nothing built or measured."""
import json, math, os, sys, collections
import pcbnew

args = [a for a in sys.argv[1:] if not a.startswith('--')]
cfg = json.load(open(args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r4b_widths.json')))
b = pcbnew.LoadBoard(args[0]); M = pcbnew.ToMM
tracks = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
net = lambda t: t.GetNetname().lstrip('/')
by = collections.defaultdict(list)
for t in tracks: by[net(t)].append(t)
pairs = [(n, n[:-len(a)] + c) for n in sorted(by) for a, c in (('_P', '_N'), ('_DP', '_DM')) if n.endswith(a) and n[:-len(a)] + c in by]
new, done = {}, collections.Counter()


def gap_to(p, o):
    """edge gap if o runs parallel to and overlaps p, else None"""
    a, c, d, e = p.GetStart(), p.GetEnd(), o.GetStart(), o.GetEnd()
    ux, uy = c.x - a.x, c.y - a.y; ln = math.hypot(ux, uy); l2 = math.hypot(e.x - d.x, e.y - d.y)
    if ln < 3e4 or l2 < 3e4: return None
    ux, uy = ux / ln, uy / ln
    if abs(ux * (e.y - d.y) - uy * (e.x - d.x)) / l2 > 0.02: return None
    s0 = (d.x - a.x) * ux + (d.y - a.y) * uy; s1 = (e.x - a.x) * ux + (e.y - a.y) * uy
    if min(ln, max(s0, s1)) - max(0, min(s0, s1)) < min(1e5, 0.5 * min(ln, l2)): return None
    return M(abs((d.x - a.x) * -uy + (d.y - a.y) * ux)) - (M(p.GetWidth()) + M(o.GetWidth())) / 2


for pn, nn in pairs:
    for p in by[pn]:
        for o in by[nn]:
            if o.GetLayer() != p.GetLayer(): continue
            g = gap_to(p, o)
            if g is None: continue
            layer = b.GetLayerName(p.GetLayer())
            for r in cfg['rules']:
                if r['layer'] == layer and abs(M(p.GetWidth()) - r['width']) < 0.0026 and abs(M(o.GetWidth()) - r['width']) < 0.0026 and abs(g - r['gap']) <= 0.0061:
                    for t in (p, o): new[t.m_Uuid.AsString()] = (t, r['new_width'])
                    break
for t, w in new.values():
    done['%s %.3f->%.3f mm' % (b.GetLayerName(t.GetLayer()), M(t.GetWidth()), w)] += M(math.hypot(t.GetEnd().x - t.GetStart().x, t.GetEnd().y - t.GetStart().y))
    t.SetWidth(int(round(w * 1e6)))
print(json.dumps(dict(changed_segments=len(new), mm={k: round(v, 1) for k, v in sorted(done.items())}, nets=len({net(t) for t, _ in new.values()}))))
if '--dry' not in sys.argv and new:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(args[0], b)
