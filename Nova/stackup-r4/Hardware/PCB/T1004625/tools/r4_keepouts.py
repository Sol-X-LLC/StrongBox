#!/usr/bin/env python3
"""B.Cu rule areas for the R4 envelope (KiCad 10 pcbnew): no parts, mask kept; tracks, vias and pour stay allowed.
8 x 8 mm under each of UM1-UM8 (pedestal lands), 11 x 11 mm under each hub, 3.5 mm circle at each of the 10
floor posts (thermal-mech/supports.json). Idempotent; also prints the GND via count inside each mux land.
usage: r4_keepouts.py <board.kicad_pcb>
"""
import json, math, pathlib, sys
import pcbnew

p = pathlib.Path(sys.argv[1]); pro = p.with_suffix(".kicad_pro"); keep = pro.read_bytes()
b = pcbnew.LoadBoard(str(p))
T, mm = pcbnew.ToMM, pcbnew.FromMM
for z in list(b.Zones()):
    if z.GetZoneName().startswith("R4_LAND_"):
        b.Remove(z)
fp = {f.GetReference(): (T(f.GetPosition().x), T(f.GetPosition().y)) for f in b.GetFootprints()}


def square(c, side):
    h = side / 2
    return [(c[0] - h, c[1] - h), (c[0] + h, c[1] - h), (c[0] + h, c[1] + h), (c[0] - h, c[1] + h)]


def circle(c, d, n=32):
    return [(c[0] + d / 2 * math.cos(2 * math.pi * k / n), c[1] + d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


areas = [(f"R4_LAND_UM{n}", square(fp[f"UM{n}"], 8.0)) for n in range(1, 9)]
areas += [(f"R4_LAND_{u}", square(fp[u], 11.0)) for u in ("U1", "U2")]
posts = json.loads((p.parent / "thermal-mech" / "supports.json").read_text())["posts"]
areas += [(f"R4_LAND_POST{n}", circle(tuple(c), 3.5)) for n, c in enumerate(posts, 1)]
for name, pts in areas:
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetLayer(pcbnew.B_Cu)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowZoneFills(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(True)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x), mm(y))
    b.Add(z)
# at least 9 ground vias inside each mux land: add the missing ones where every layer is clear (0.4/0.2 mm via)
VIA, DRILL, CLR = 0.4, 0.2, 0.12
tracks = [t for t in b.GetTracks()]
pads = [q for f in b.GetFootprints() for q in f.Pads()]


def gnd_in_land(c):
    pts = [(T(v.GetPosition().x), T(v.GetPosition().y)) for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
    pts += [(T(q.GetPosition().x), T(q.GetPosition().y)) for q in pads if q.GetNetname() == "GND" and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    return sum(abs(x - c[0]) <= 4 and abs(y - c[1]) <= 4 for x, y in pts)


def seg_dist(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L = dx * dx + dy * dy
    k = 0 if not L else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy)


def clear(p):
    for t in b.GetTracks():
        a, c = (T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))
        if t.GetClass() == "PCB_VIA":
            if math.dist(p, a) < VIA + CLR:
                return False
        elif seg_dist(p, a, c) < VIA / 2 + T(t.GetWidth()) / 2 + CLR:
            return False
    for q in pads:
        bb = q.GetBoundingBox()
        if math.hypot(max(T(bb.GetLeft()) - p[0], 0, p[0] - T(bb.GetRight())), max(T(bb.GetTop()) - p[1], 0, p[1] - T(bb.GetBottom()))) < VIA / 2 + CLR:
            return False
    return True


gnd = b.FindNet("GND")
for n in range(1, 9):
    cx, cy = fp[f"UM{n}"]
    before = gnd_in_land((cx, cy))
    cand = sorted(((cx + i * 0.25, cy + j * 0.25) for i in range(-14, 15) for j in range(-14, 15)), key=lambda q: math.dist(q, (cx, cy)))
    for q in cand:
        if gnd_in_land((cx, cy)) >= 9:
            break
        if clear(q):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(q[0]), mm(q[1]))); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetNet(gnd)
            b.Add(v)
    print(f"UM{n} GND vias in 8x8 land: {before} -> {gnd_in_land((cx, cy))}")
print("rule areas", len(areas))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(str(p), b)
pro.write_bytes(keep)
p.with_suffix(".kicad_prl").unlink(missing_ok=True)
