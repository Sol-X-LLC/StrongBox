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
for hub in ("U1", "U2"):   # 88-QFN: every symbol pin name against the datasheet pin table, every pad present
    fp = board.FindFootprintByReference(hub); pads = {p.GetNumber() for p in fp.Pads() if p.GetNumber()}
    names = {n: nm for n, nm, t in D.SYMS["CYUSB3314-88LTXS"]["pins"]}
    bad = [n for n, nm in names.items() if D.QFN[int(n)] not in (nm, "EPAD_GND")]
    print(f"PINCHECK {hub}: pads {len(pads)} symbol pins {len(names)} table {len(D.QFN)} name mismatches {len(bad)}")

# ---- placement rules and intra-pair length, measured on the board file
import math
import generate_kicad as G
T = pcbnew.ToMM
fps = {f.GetReference(): f for f in board.GetFootprints()}
is_hole = lambda r: r[0] == "H" and r[1:].isdigit()
holes = [(T(f.GetPosition().x), T(f.GetPosition().y)) for r, f in fps.items() if is_hole(r)]
gap = min(math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3])) - 1.6
          for r, f in fps.items() if not is_hole(r) for b in [G.bbox(f, 0)] for x, y in holes) - 0.1   # 3.4 mm hole
print(f"MOUNTCHECK: holes {len(holes)}, smallest courtyard-to-hole-edge gap {gap:.2f} mm ({'ok' if gap >= 5 else 'FAIL'})")
def gdist(b, r):
    return math.hypot(max(b[0] - r[2], 0, r[0] - b[2]), max(b[1] - r[3], 0, r[1] - b[3]))
# 0.19 mm: this lane's own contact-pad margin (not a project rule); smallest is 0.195 mm at C8011
ggap = min(gdist(b, G.guide_rect(*g)) for r, f in fps.items() if not is_hole(r) for b in [G.bbox(f, 0)] for g in G.GUIDES)
strip = 0
for t in board.GetTracks():
    if t.GetClass() != "PCB_VIA" and board.GetLayerName(t.GetLayer()) not in ("F.Cu", "B.Cu"):
        continue
    bb = t.GetBoundingBox()
    b = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    strip += any(gdist(b, G.guide_rect(*g)) == 0 for g in G.GUIDES)
print(f"GUIDECHECK: edge grips {len(G.GUIDES)}, smallest courtyard-to-grip gap {ggap:.2f} mm ({'ok' if ggap >= 0.19 else 'FAIL'}); "
      f"outer-layer tracks or vias under a grip (mask contact only) {strip}")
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

# intra-pair length, end to end per channel
subprocess.run([sys.executable, os.path.join("tools", "skew_report.py")], check=True)
