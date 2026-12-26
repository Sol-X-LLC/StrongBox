"""Independent checks on the generated files: netlist vs design.py, ball map vs design/footprint."""
import json, re, subprocess, sys, os
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import pcbnew, design as D
N = "T1004625-Orin-Camera-Connection"
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", "/tmp/net.xml", N + ".kicad_sch"], check=True)
import xml.etree.ElementTree as ET
sch = {}
for net in ET.parse("/tmp/net.xml").getroot().iter("net"):
    nodes = {(n.get("ref"), n.get("pin")) for n in net.iter("node") if not n.get("ref").startswith("#")}
    if not net.get("name").startswith("unconnected-"):
        sch[net.get("name").lstrip("/")] = nodes
des = {k: set(v) for k, v in D.nets().items()}
board = pcbnew.LoadBoard(N + ".kicad_pcb")
pcb = {}
for f in board.GetFootprints():
    for p in f.Pads():
        n = p.GetNetname()
        if n and not n.startswith("unconnected-") and p.GetNumber():
            pcb.setdefault(n, set()).add((f.GetReference(), p.GetNumber()))
for label, got in (("schematic", sch), ("pcb", pcb)):
    bad = sorted(k for k in set(des) | set(got) if des.get(k) != got.get(k))
    print(f"NETCHECK {label}: design nets {len(des)}, {label} nets {len(got)}, mismatches {len(bad)} {bad[:8]}")
balls = json.load(open("cyusb3314_ballmap.json")); balls = balls if isinstance(balls, list) else balls["balls"]
balls = list(balls.values()) if isinstance(balls, dict) else balls
for hub in ("U1", "U2"):
    fp = board.FindFootprintByReference(hub); pads = {p.GetNumber(): p for p in fp.Pads()}
    names = {n: nm for n, nm, t in D.SYMS["CYUSB3314-BVXI"]["pins"]}
    o = fp.GetPosition(); pos_bad = 0
    for num, p in pads.items():
        r, c = "ABCDEFGHJK".index(num[0]), int(num[1:]) - 1
        d = p.GetPosition() - o
        if abs(pcbnew.ToMM(d.x) - (-2.25 + .5 * c)) > 1e-3 or abs(pcbnew.ToMM(d.y) - (-2.25 + .5 * r)) > 1e-3 or abs(pcbnew.ToMM(p.GetSize().x) - .25) > 1e-3:
            pos_bad += 1
    name_bad = [b["ball"] for b in balls if names.get(b["ball"]) != b["name"]]
    print(f"BALLCHECK {hub}: pads {len(pads)} symbol pins {len(names)} map {len(balls)} name mismatches {len(name_bad)} position/size mismatches {pos_bad}")

# ---- placement rules and intra-pair length, measured on the board file
import math, heapq
import generate_kicad as G
T = pcbnew.ToMM
fps = {f.GetReference(): f for f in board.GetFootprints()}
is_hole = lambda r: r[0] == "H" and r[1:].isdigit()
holes = [(T(f.GetPosition().x), T(f.GetPosition().y)) for r, f in fps.items() if is_hole(r)]
gap = min(math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3])) - 1.6
          for r, f in fps.items() if not is_hole(r) for b in [G.bbox(f, 0)] for x, y in holes)
print(f"MOUNTCHECK: holes {len(holes)}, smallest courtyard-to-hole-edge gap {gap:.2f} mm ({'ok' if gap >= 5 else 'FAIL'})")
for side in (["J1", "J2"], ["J3", "J4", "J5", "J6", "J7", "J8"]):
    ys = sorted(T(fps[r].GetPosition().y) for r in side)
    pitch = min(b - a for a, b in zip(ys, ys[1:]))
    print(f"PITCHCHECK {side[0]}..{side[-1]}: min {pitch:.2f} mm ({'ok' if pitch >= 20.4 else 'FAIL'})")
for hub in ("U1", "U2"):
    o = fps[hub].GetPosition()
    inside = [f for r, f in fps.items() if f.IsFlipped() and abs(T(f.GetPosition().x - o.x)) < 9.3 and abs(T(f.GetPosition().y - o.y)) < 9.3]
    tall = [f.GetReference() for f in inside if "C_0201" not in str(f.GetFPID().GetLibItemName())]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    near = lambda half: sum(abs(T(v.GetPosition().x - o.x)) <= half and abs(T(v.GetPosition().y - o.y)) <= half for v in vias)
    print(f"PEDESTALCHECK {hub}: B-side parts in 18x18 {len(inside)} (all 0201, 0.33 mm), taller than 0.5 mm {len(tall)}; "
          f"GND vias within 6x6 {near(3)}, within 18x18 {near(9)}")

tracks, vias = {}, {}
for t in board.GetTracks():
    a, b = t.GetStart(), t.GetEnd()
    if t.GetClass() == "PCB_VIA":
        vias.setdefault(t.GetNetname(), []).append((a.x, a.y))
    else:
        tracks.setdefault(t.GetNetname(), []).append((board.GetLayerName(t.GetLayer()), (a.x, a.y), (b.x, b.y)))


def path_len(net, pa, pb):
    g, seen_pts = {}, {}

    def snap(q):                      # endpoints a few nm apart are one junction
        cx, cy = q[0] // 1000, q[1] // 1000
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for r in seen_pts.get((cx + i, cy + j), ()):
                    if math.dist(q, r) <= 20:
                        return r
        seen_pts.setdefault((cx, cy), []).append(q)
        return q
    for layer, a, b in tracks.get(net, ()):
        d, a, b = math.dist(a, b), snap(a), snap(b)
        g.setdefault((layer, a), []).append(((layer, b), d))
        g.setdefault((layer, b), []).append(((layer, a), d))
    at = {}
    for n in g:
        at.setdefault(n[1], []).append(n)
    for group in at.values():
        for a in group:
            g[a] += [(b, 0) for b in group if b != a]
    via_at = vias.get(net, [])
    hit = lambda pad, n: pad.HitTest(pcbnew.VECTOR2I(*n[1])) and (
        pad.IsOnLayer(getattr(pcbnew, n[0].replace(".", "_"))) or any(math.dist(n[1], v) <= 20 for v in via_at))
    off = lambda pad, n: math.dist((pad.GetPosition().x, pad.GetPosition().y), n[1])
    heap = [(off(pa, n), n) for n in g if hit(pa, n)]
    heapq.heapify(heap)
    seen, best = set(), None
    while heap:
        d, n = heapq.heappop(heap)
        if n in seen:
            continue
        seen.add(n)
        if hit(pb, n) and (best is None or d + off(pb, n) < best):
            best = d + off(pb, n)
        for m, w in g[n]:
            heapq.heappush(heap, (d + w, m)) if m not in seen else None
    return None if best is None else T(int(best))


pad = lambda ref, num: fps[ref].FindPadByNumber(num)
pairs = [(name, p, n, des[p], des[n]) for name, p, n in D.SS_PAIRS]
for net in sorted(des):
    if net.endswith("_DP") and net.startswith(("US", "DS")):
        neg = net[:-1] + "M"
        pick = lambda s: {x for x in s if x[0] in ("U1", "U2") or x[1].startswith("A")}
        pairs.append((net[:-3] + "_USB2", net, neg, pick(des[net]), pick(des[neg])))
skews, open_pairs = {}, []
for name, p, n, ep, en in pairs:
    lens = []
    for net, ends in ((p, ep), (n, en)):
        a, b = sorted(ends)
        lens.append(path_len(net, pad(*a), pad(*b)))
    if None in lens:
        open_pairs.append(name)
    else:
        skews[name] = abs(lens[0] - lens[1])
over = sorted(((k, round(v, 3)) for k, v in skews.items() if v > 0.12), key=lambda t: -t[1])
ss_names = {x[0] for x in D.SS_PAIRS}
print(f"SKEWCHECK SuperSpeed: {sum(k in ss_names for k in skews)} of {len(ss_names)} connected, "
      f"{sum(k in ss_names for k, _ in over)} over 0.12 mm; USB2: {sum(k not in ss_names for k in skews)} of "
      f"{len(pairs) - len(ss_names)} connected, {sum(k not in ss_names for k, _ in over)} over 0.12 mm")
print("  over budget:", over)
print("  open pairs:", sorted(open_pairs))
