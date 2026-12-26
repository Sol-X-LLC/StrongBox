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
