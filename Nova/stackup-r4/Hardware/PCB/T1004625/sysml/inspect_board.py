#!/usr/bin/env python3
"""Read facts for the requirements trace straight from the board file. Standard library only.

usage (from anywhere): inspect_board.py <design-dir> [out.json]
"""
import collections, csv, hashlib, json, math, pathlib, re, sys

D = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else D / "sysml/evidence/r4-inspection.json"
BOARD = D / "T1004625-Orin-Camera-Connection.kicad_pcb"


def parse(text):
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    stack, cur = [], []
    for t in toks:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t[0] == '"' else t)
    return cur[0]


def kids(n, key):
    return [c for c in n if isinstance(c, list) and c and c[0] == key]


def one(n, key, default=None):
    k = kids(n, key)
    return k[0][1:] if k else default


B = parse(BOARD.read_text())
fps = []
for f in kids(B, "footprint"):
    at = [float(x) for x in one(f, "at")]
    x, y, rot = at[0], at[1], math.radians(at[2] if len(at) > 2 else 0)
    props = {p[1]: p[2] for p in kids(f, "property")}
    pads = []
    for p in kids(f, "pad"):
        a = [float(v) for v in one(p, "at")]
        px = x + a[0] * math.cos(rot) + a[1] * math.sin(rot)
        py = y - a[0] * math.sin(rot) + a[1] * math.cos(rot)
        net = one(p, "net", [""])[-1]
        drill = one(p, "drill")
        pads.append(dict(num=p[1], type=p[2], net=net, x=px, y=py, drill=float(drill[0]) if drill and drill[0] != "oval" else None))
    fps.append(dict(ref=props.get("Reference", ""), value=props.get("Value", ""), lib=f[1], x=x, y=y, pads=pads,
                    layer=one(f, "layer")[0]))
R = {f["ref"]: f for f in fps}
vias = [dict(x=float(one(v, "at")[0]), y=float(one(v, "at")[1]), size=float(one(v, "size")[0]), drill=float(one(v, "drill")[0]),
             net=one(v, "net", [""])[-1]) for v in kids(B, "via")]
segs = kids(B, "segment") + kids(B, "arc")
netlayers = collections.defaultdict(set)
for s in segs:
    netlayers[one(s, "net", [""])[-1]].add(one(s, "layer")[0])
netpads = collections.defaultdict(list)
for f in fps:
    for p in f["pads"]:
        netpads[p["net"]].append(f["ref"])

out = {"board_sha256": hashlib.sha256(BOARD.read_bytes()).hexdigest()}
tb = kids(B, "title_block")[0]
out["title_rev"] = one(tb, "rev")[0]
out["title_comments"] = [c[2] for c in kids(tb, "comment")]

st = json.loads((D / "stackup/rogers-R4/STACKUP-ROGERS-R4.json").read_text())
lay = st["layers"]
core = [l for l in lay if l["name"] not in ("F.Mask", "B.Mask")]
out["copper_layers"] = sum(l["type"] == "copper" for l in lay)
out["dielectric_materials"] = sorted({l["material"] for l in core if l["type"] != "copper"})
key = [(l["type"], l["t_mm"], l.get("material") if l["type"] != "copper" else None) for l in core]
out["stackup_symmetric"] = key == key[::-1]
out["inner_copper_t_mm"] = sorted({l["t_mm"] for l in core[1:-1] if l["type"] == "copper"})
out["inner_copper_weights"] = sorted({l.get("weight", "") for l in core[1:-1] if l["type"] == "copper"})

out["min_via_annular_ring_mm"] = round(min((v["size"] - v["drill"]) / 2 for v in vias), 4)
out["via_sizes"] = sorted({f'{v["size"]}/{v["drill"]}' for v in vias})

holes = [f for f in fps if "MountingHole_3.4mm" in f["lib"]]
out["m3_holes"] = len(holes)
out["fiducials"] = sorted(f["ref"] for f in fps if "fiducial" in (f["lib"] + f["value"]).lower())

usb = [R[f"J{i}"] for i in range(1, 9)]
xs = collections.defaultdict(list)
for f in usb:
    xs[(f["layer"], round(f["y"], 0))].append(("x", f["x"], f["ref"]))
cols = collections.defaultdict(list)
for f in usb:
    cols[round(f["x"], 0)].append(f["y"])
pitch = []
for grp in list(xs.values()):
    v = sorted(a[1] for a in grp)
    pitch += [b - a for a, b in zip(v, v[1:])]
for v in cols.values():
    v.sort()
    pitch += [b - a for a, b in zip(v, v[1:])]
out["usb_receptacle_positions"] = {f["ref"]: [round(f["x"], 2), round(f["y"], 2)] for f in usb}
out["usb_min_pitch_mm"] = round(min(pitch), 2) if pitch else None

gndv = [(v["x"], v["y"]) for v in vias if v["net"] == "GND"] + [(p["x"], p["y"]) for f in fps for p in f["pads"]
                                                               if p["type"] == "thru_hole" and p["net"] == "GND"]
hs = re.compile(r"(HTX|HRX|HSTX|HSRX|_TX\d|_RX\d|TXP|TXN|RXP|RXN|_D[PN]\b|_DP|_DM)")
pairnets = sorted({v["net"] for v in vias if hs.search(v["net"])} | {n for n in netlayers if hs.search(n)})
sig = [v for v in vias if v["net"] in pairnets]
dist = [min(math.dist((v["x"], v["y"]), g) for g in gndv) for v in sig]
out["hs_signal_vias"] = len(sig)
out["hs_via_nearest_gnd_max_mm"] = round(max(dist), 3)
out["hs_vias_over_1mm_from_gnd"] = sum(d > 1.0 for d in dist)


def mate(n):
    for a, b in ((r"_P\b", "_N"), (r"_DP", "_DN"), (r"_DP", "_DM"), (r"TXP", "TXN"), (r"RXP", "RXN"), (r"_P_", "_N_")):
        m = re.sub(a, b, n)
        if m != n and m in netlayers:
            return m


vc = collections.Counter(v["net"] for v in vias)
legs = [(n, mate(n)) for n in pairnets]
legs = [(a, b) for a, b in legs if b]
out["hs_pairs_found"] = len(legs)
out["hs_pairs_unequal_vias"] = [a for a, b in legs if vc[a] != vc[b]]
out["hs_pairs_unequal_layers"] = [a for a, b in legs if netlayers[a] != netlayers[b]]


def farad(value):
    m = re.match(r"([\d.]+)\s*([pnu])F", value)
    return float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6}[m[2]] if m else 0.0


def ohm(value):
    m = re.match(r"([\d.]+)\s*([kMR]?)", value)
    return float(m[1]) * {"k": 1e3, "M": 1e6, "R": 1, "": 1}[m[2]] if m else 0.0


def nets_of(ref):
    return {p["net"] for p in R[ref]["pads"]}


def on_net(net, prefix):
    return sorted({r for r in netpads[net] if re.match(prefix + r"\d", r)})


out["hubs"] = {r: R[r]["value"] for r in ("U1", "U2")}
# camera ports: VBUS capacitance per receptacle J3..J8
caps = {}
for i in range(3, 9):
    n = f"VBUS_J{i}"
    caps[n] = round(sum(farad(R[c]["value"]) for c in on_net(n, "C")) * 1e6, 2)
out["camera_vbus_uF"] = caps
out["upstream_caps"] = {c: R[c]["value"] for c in ("C102", "C202")}
cc = sorted(n for n in netpads if re.search(r"_CC[12]?$|_CC\d", n))
out["cc_nets"] = len(cc)
out["cc_nets_with_resistor"] = [n for n in cc if on_net(n, "R")]
rst = {}
for n in netpads:
    if re.search(r"RESET", n, re.I):
        rs, cs = on_net(n, "R"), on_net(n, "C")
        rst[n] = {"R": {r: R[r]["value"] for r in rs}, "C": {c: R[c]["value"] for c in cs}}
out["reset_nets"] = rst
out["connector_J9_J10_J11"] = {r: R[r]["lib"].split(":")[-1] for r in ("J9", "J10", "J11")}
out["J10_pads"] = len({p["num"] for p in R["J10"]["pads"] if p["num"]})
out["sync_buffers"] = {r: R[r]["value"] for r in ("US1", "US2")}
out["esd_on_receptacle"] = {f"J{i}": sorted({r for n in nets_of(f"J{i}") if n not in ("GND",) for r in on_net(n, "D")})
                            for i in range(1, 9)}

bom = list(csv.DictReader(open(D / "bom.csv", newline="")))
out["j9_bom_value"] = next(r["value"] for r in bom if r["refs"] == "J9")
cables = {r["refs"]: f'{r["mpn"]}: {r["value"][:90]}' for r in bom if r["section"] == "cable"}
out["cables"] = cables
h = {}
for f in sorted(D.glob("harness*.json")):
    j = json.loads(f.read_text())
    h[f.name] = {k: len(v) for k, v in j.items() if isinstance(v, list)}
out["harness_counts"] = h
OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
print(json.dumps({k: v for k, v in out.items() if k not in ("cables", "usb_receptacle_positions")}, indent=1))
