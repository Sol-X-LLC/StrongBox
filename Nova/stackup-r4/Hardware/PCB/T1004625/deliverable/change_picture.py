#!/usr/bin/env python3
"""change_picture.py OLD NEW OUT.svg [COUNTS.txt] - old-vs-new picture of a board change that adds or removes vias and
rule areas (same scale, same orientation, annotated). Needs KiCad's pcbnew. Counts go to stdout / COUNTS.txt."""
import hashlib, sys
import pcbnew
T = pcbnew.ToMM


def load(p):
    b = pcbnew.LoadBoard(p)
    seg, via = [], []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            via.append((t.GetNetname(), t.GetPosition().x, t.GetPosition().y))
        else:
            a, c = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
            seg.append((b.GetLayerName(t.GetLayer()), t.GetNetname(), a, c, t.GetWidth()))
    areas = []
    for z in b.Zones():
        if z.GetIsRuleArea():
            bb = z.GetBoundingBox()
            areas.append((b.GetLayerName(z.GetFirstLayer()), T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetWidth()), T(bb.GetHeight())))
    e = b.GetBoardEdgesBoundingBox()
    val = {f.GetReference(): f.GetValue() for f in b.GetFootprints()}
    return dict(seg=seg, via=via, areas=areas, box=(T(e.GetLeft()), T(e.GetTop()), T(e.GetWidth()), T(e.GetHeight())), val=val,
                sha=hashlib.sha256(open(p, "rb").read()).hexdigest())


o, n = load(sys.argv[1]), load(sys.argv[2])
so, sn, vo, vn = set(o["seg"]), set(n["seg"]), set(o["via"]), set(n["via"])
ao, an = set(o["areas"]), set(n["areas"])
nets = sorted({s[1] for s in so ^ sn} | {v[0] for v in vo ^ vn})
vals = sorted((r, o["val"].get(r), v) for r, v in n["val"].items() if o["val"].get(r) != v)
lines = ["file sha256 %s (old)" % o["sha"], "file sha256 %s (new)" % n["sha"],
         "segments: %d -> %d (%d removed, %d added)" % (len(o["seg"]), len(n["seg"]), len(so - sn), len(sn - so)),
         "vias: %d -> %d (%d removed, %d added)" % (len(o["via"]), len(n["via"]), len(vo - vn), len(vn - vo)),
         "rule areas: %d -> %d (%d removed, %d added)" % (len(o["areas"]), len(n["areas"]), len(ao - an), len(an - ao)),
         "nets changed (%d): %s" % (len(nets), " ".join(nets)),
         "footprint values changed (%d): %s" % (len(vals), "; ".join("%s: %s -> %s" % v for v in vals))]
print("\n".join(lines))
if len(sys.argv) > 4:
    open(sys.argv[4], "w").write("\n".join(lines) + "\n")
x0, y0, w, h = n["box"]
S, M = 4.0, 30
W, H = 2 * (w * S + M) + M, h * S + 3 * M + 40
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="sans-serif">' % (W, H, W, H),
       '<rect width="100%" height="100%" fill="white"/>',
       '<text x="%d" y="20" font-size="15">T1004625 board change, same scale and orientation (top view, mm): %s... to %s...</text>' % (M, o["sha"][:8], n["sha"][:8])]
for k, (d, title) in enumerate(((o, "OLD %s" % o["sha"][:8]), (n, "NEW %s" % n["sha"][:8]))):
    ox = M + k * (w * S + M)
    X = lambda v: ox + (T(v) - x0) * S
    Y = lambda v: 2 * M + (T(v) - y0) * S
    out.append('<text x="%.1f" y="%d" font-size="13">%s: %d vias, %d rule areas, %d track segments</text>' % (ox, 2 * M - 8, title, len(d["via"]), len(d["areas"]), len(d["seg"])))
    out.append('<rect x="%.1f" y="%d" width="%.1f" height="%.1f" fill="none" stroke="black"/>' % (ox, 2 * M, w * S, h * S))
    other = an if d is o else ao
    for a in d["areas"]:
        new = a not in other
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="1"/>' % (
            ox + (a[1] - x0) * S, 2 * M + (a[2] - y0) * S, a[3] * S, a[4] * S, "#ffd9b3" if new and d is n else "none", "#d2691e" if new else "#bbbbbb"))
    ov = vn if d is o else vo
    for v in d["via"]:
        new = v not in ov
        out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (X(v[1]), Y(v[2]), 2.2 if new else 0.8, "#cc0000" if new else "#999999"))
y = 2 * M + h * S + 22
out.append('<text x="%d" y="%.1f" font-size="13">Grey: unchanged vias and rule areas. Red dots: vias only on that side (%d added, %d removed). Orange: rule areas only on that side (%d added, %d removed).</text>' % (M, y, len(vn - vo), len(vo - vn), len(an - ao), len(ao - an)))
out.append('<text x="%d" y="%.1f" font-size="13">Track segments removed %d, added %d. Nets changed: %s. Part values changed: %s.</text>' % (M, y + 18, len(so - sn), len(sn - so), " ".join(nets) or "none", "; ".join("%s %s to %s" % v for v in vals) or "none"))
out.append("</svg>")
open(sys.argv[3], "w").write("\n".join(out) + "\n")
