#!/usr/bin/env python3
"""Read the 150x140 .kicad_pcb (read only) into board_150x140.json: positions, courtyards, vias,
stackup, B-side parts under the pedestals, and candidate positions for extra mounting holes.
usage: extract_150x140.py board.kicad_pcb . Coordinates are KiCad (y down)."""
import collections, json, math, re, sys

def blocks(s, tok):
    i, pat = 0, re.compile(r'\(' + tok + r'[\s\n]')
    while True:
        m = pat.search(s, i)
        if not m: return
        i = j = m.start(); d = 0; q = False
        while True:
            c = s[j]
            if q:
                if c == '\\': j += 1
                elif c == '"': q = False
            elif c == '"': q = True
            elif c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            j += 1
        yield s[i:j + 1]; i = j + 1

s = open(sys.argv[1]).read()
F = {}
for b in blocks(s, "footprint"):
    ref = re.search(r'\(property "Reference" "([^"]+)"', b)[1]
    at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
    x, y, r = float(at[1]), float(at[2]), math.radians(float(at[3] or 0))
    G = lambda a, c: (x + a * math.cos(r) + c * math.sin(r), y - a * math.sin(r) + c * math.cos(r))
    pts = []
    for m in re.finditer(r'\(fp_(?:line|rect)\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)'
                         r'(?:(?!\(fp_)[\s\S])*?\(layer "[FB]\.CrtYd"\)', b):
        a0, b0, a1, b1 = map(float, m.groups())
        pts += [G(a0, b0), G(a1, b1), G(a0, b1), G(a1, b0)]
    th = 0
    for m in re.finditer(r'\(pad "[^"]*" (?:np_)?thru_hole \w+\s+\(at ([-\d.]+) ([-\d.]+)', b):
        pts.append(G(float(m[1]), float(m[2]))); th += 1
    pts = pts or [(x, y)]
    F[ref] = dict(name=re.match(r'\(footprint "([^"]+)"', b)[1], x=x, y=y, th=th,
                  layer=re.search(r'\(layer "([^"]+)"', b)[1],
                  box=[round(f(p[i] for p in pts), 2) for f, i in ((min, 0), (min, 1), (max, 0), (max, 1))])
vias = [(float(a), float(c), float(d)) for a, c, _, d in re.findall(
    r'\(via\s+\(at ([-\d.]+) ([-\d.]+)\)\s+\(size ([\d.]+)\)\s+\(drill ([\d.]+)\)', s)]
segs = [tuple(map(float, m)) for m in re.findall(
    r'\(segment\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)\s+\(width ([\d.]+)\)', s)]
stack = []
st = next(blocks(s, "stackup"))
for b in blocks(st, "layer"):
    name = re.match(r'\(layer "([^"]+)"', b)[1]
    th = re.findall(r'\(thickness ([\d.]+)', b)
    if th and (name.endswith(".Cu") or name.startswith("dielectric")):
        stack.append([name, sum(map(float, th))])
keepouts = [re.search(r'\(layers? "([^"]+)"', z)[1] for z in blocks(s, "zone") if "(keepout" in z]

under = {}
for ref, half in [("U1", 9), ("U2", 9), ("U5", 5), ("U6", 5), ("U7", 5), ("U8", 5)]:
    cx, cy = F[ref]["x"], F[ref]["y"]
    bp = [f["name"].split(":")[1] for f in F.values()
          if f["layer"] == "B.Cu" and abs(f["x"] - cx) < half and abs(f["y"] - cy) < half]
    under[ref] = dict(B_side_parts=dict(collections.Counter(bp)),
                      vias_within_3mm=sum(abs(a - cx) <= 3 and abs(b - cy) <= 3 for a, b, _ in vias))

# extra hole candidates: distance from point to every courtyard / THT pad / via / track (all layers)
def d_seg(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)
boxes = [f["box"] for r, f in F.items() if not re.match(r"H\d", r)]
def clearance(px, py):
    d = min(math.hypot(max(b[0] - px, 0, px - b[2]), max(b[1] - py, 0, py - b[3])) for b in boxes)
    d = min([d] + [math.hypot(px - a, py - b) - 0.2 for a, b, _ in vias if abs(px - a) < 8 and abs(py - b) < 8])
    return min([d] + [d_seg(px, py, *g[:4]) - g[4] / 2 for g in segs
                      if min(g[0], g[2]) - 8 < px < max(g[0], g[2]) + 8 and min(g[1], g[3]) - 8 < py < max(g[1], g[3]) + 8])
NEED = 3.3   # M3 washer / boss radius 3.2
cand = {}
for name, (ix, iy) in dict(top_right=(146, 4), top_mid=(75, 4), left_mid=(4, 65), centre=(75, 65),
                           right_mid=(146, 65), bottom_mid=(75, 136), inner_left=(40, 65),
                           inner_right=(110, 65)).items():
    pts = sorted(((math.hypot(gx - ix, gy - iy), gx, gy) for gx in range(max(4, ix - 20), min(146, ix + 20) + 1)
                  for gy in range(max(4, iy - 20), min(136, iy + 20) + 1)))
    hit = next(((d, gx, gy) for d, gx, gy in pts if clearance(gx, gy) >= NEED), None)
    cand[name] = dict(ideal=[ix, iy], found=hit and [hit[1], hit[2]], offset_mm=hit and round(hit[0], 1))
json.dump(dict(footprints={r: f for r, f in F.items() if re.match(r"(J|U|H|UM|UP)\d", r)}, vias=vias,
               stack=stack, keepout_layers=keepouts, under_pedestals=under, extra_hole_candidates=cand),
          open("board_150x140.json", "w"))
print(len(F), len(vias), len(segs), stack, collections.Counter(keepouts))
print(json.dumps(under)); print(json.dumps(cand))
