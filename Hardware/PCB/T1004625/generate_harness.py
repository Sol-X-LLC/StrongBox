#!/usr/bin/env python3
"""Generate T1004625 harness.json in harness.design JSON v1.3 format.

Format reference: https://docs.harness.design/feature/local-files/json-format
Per-cable objects: W01-W02 upstream A-to-C, W03-W08 downstream locking
C-to-C, W09-W14 camera sync (18 conductors total into J10), W15 power
feed into J9, W16 Orin GPIO sync trunk into J11.
Connector selections and pinouts follow the board netlist (design.py).
This models functional conductors; the second SuperSpeed lane and SBU are
not modelled (a C-to-C cable carries one lane set; the board's HD3SS3220
muxes select it by CC). Import into harness.design and verify
before release -- this generator validates structure, not the app.
See HARNESS.md for the locking table, camera GPIO pinout and import status.
harness.json is the full model (read by generate_bom.py); harness-usb.json and
harness-sync-power.json are the same data split to stay under the free plan's
100 connections per harness.
"""
import json
from pathlib import Path

connectors = []
cables = []
bundles = []
connector_parts = []
cable_parts = []
notes = []

_y = [0]
def next_y(step=600):
    y = _y[0]
    _y[0] += step
    return y

def conn_part(pid, part_number, manufacturer, description, cavities, shell=True):
    connector_parts.append({
        "id": pid, "partNumber": part_number, "manufacturer": manufacturer,
        "description": description, "numberOfCavities": cavities,
        "hasShell": shell,
        "designationStrategy": {"type": "sequential"},
    })

def connector(cid, label, part_id, signals, x, shell=True):
    y = next_y()
    c = {
        "id": cid, "label": label,
        "schematicPosition": {"x": x, "y": y},
        "layoutPosition": {"x": x, "y": y},
        "cavities": [{"id": f"{cid}_{s}", "signal": s} for s in signals],
        "width": 150,
    }
    if part_id:
        c["partId"] = part_id
    if shell:
        c["shell"] = {"id": f"{cid}_SHELL", "signal": "SHIELD"}
    connectors.append(c)
    return c

def cable_part(pid, part_number, manufacturer, description, cores, shielded=True):
    """cores: list of (color, gauge_awg_or_None, twisted_with_next)"""
    cp = {"id": pid, "partNumber": part_number, "manufacturer": manufacturer,
          "description": description, "shielded": shielded,
          "cores": []}
    for i, (color, gauge, twisted) in enumerate(cores):
        core = {"id": f"{pid}_core{i+1}", "color": color}
        if gauge:
            core["gauge"] = {"value": gauge, "unit": "AWG"}
        if twisted:
            core["twistedWithNext"] = True
        cp["cores"].append(core)
    cable_parts.append(cp)
    PART_COLORS[pid] = [c["color"] for c in cp["cores"]]

COLORS = ["Red", "Black", "White", "Green", "Blue", "Yellow",
          "Orange", "Violet", "Gray", "Brown", "Pink", "Tan"]

PART_COLORS = {}

def cable(cid, label, part_id, core_defs, length_m, shield="both"):
    """shield: "both" (shell to shell), None, or (conn_or_splice_id, handle) = one end only."""
    """core_defs: list of (ident_label, (src_conn, src_sig), (tgt_conn, tgt_sig))"""
    y = next_y()
    cores = []
    for i, (ident, src, tgt) in enumerate(core_defs):
        cores.append({
            "id": f"{cid}_core{i+1}", "color": PART_COLORS[part_id][i],
            "identLabel": ident,
            "source": {"id": src[0], "handle": f"{src[0]}_{src[1]}"},
            "target": {"id": tgt[0], "handle": f"{tgt[0]}_{tgt[1]}"},
        })
    c = {"id": cid, "partId": part_id,
         "schematicPosition": {"x": 900, "y": y}, "cores": cores}
    if shield is not None:
        sh = {"id": f"{cid}_shield", "color": "Shield", "identLabel": "SHIELD"}
        if shield == "both":
            s0, t0 = core_defs[0][1][0], core_defs[0][2][0]
            sh["source"] = {"id": s0, "handle": f"{s0}_SHELL"}
            sh["target"] = {"id": t0, "handle": f"{t0}_SHELL"}
        else:
            sh["source"] = {"id": shield[0], "handle": shield[1]}
        c["shield"] = sh
    cables.append(c)
    bundles.append({
        "id": f"bundle_{cid}", "label": f"{label} {length_m} m",
        "sourceId": core_defs[0][1][0], "targetId": core_defs[0][2][0],
        "length": {"value": length_m, "unit": "m"},
    })

# ---- connector parts (temperature in description; format has no temp field)
conn_part("part_orin_a", "ORIN-USB-A (carrier TBD)", "NVIDIA / carrier",
          "Jetson AGX Orin USB 3.2 Type-A receptacle; no lock, P-clamp required; carrier temp rating UNVERIFIED", 9)
conn_part("part_usbc_rec", "105450-0101", "Molex",
          "Board J1-J8 USB-C receptacle as fitted: NO screw lock, -30..+85C. Selected screw-lock part MUSBRM1CBQ0 is not on this board; cable screws have nothing to engage", 9)
conn_part("part_cam_usbc", "MU051CG-SY USB-C adapter (verify)",
          "Ximea", "Camera USB-C port via adapter; camera operating 0..50C, housing <=65C, storage -25..+70C", 9)
conn_part("part_cam_m5", "Binder M5 3-pole panel (09 3105 81 03 class)",
          "Binder", "Camera sync M5 male panel, IP67 screw lock, -25..+80C (lane-c S29); pin numbering verify by continuity", 3)
conn_part("part_j10", "43045-2012 Micro-Fit 3.0 vertical header 2x10",
          "Molex", "J10 camera sync, -40..+105C, latching; 18 sync conductors + 2 GND/drain pins; 26 AWG terminals", 20, shell=False)
conn_part("part_j11", "43045-1412 Micro-Fit 3.0 vertical header 2x7",
          "Molex", "J11 Orin sync, -40..+105C, latching; 1 trigger in, 6 strobe returns, 7 GND", 14, shell=False)
conn_part("part_orin_j30", "2x20 2.54mm housing (Harwin M20-1072000, UNVERIFIED P/N)",
          "Harwin", "Orin 40-pin J30 end; no latch, strain-relieve; only the 14 used pins are modelled", 14, shell=False)
conn_part("part_j9", "43045-0412 Micro-Fit 3.0 vertical header 2x2",
          "Molex", "J9 power inlet, -40..+105C including 30C rise, latching; 2x +5V, 2x GND; 6.5A/contact used (conservative)", 4, shell=False)
conn_part("part_pwrsrc", "43025-0400 receptacle + 43030 terminals (18 AWG)",
          "Molex", "Power source mating housing", 4, shell=False)

USB_SIGNALS = ["VBUS", "GND", "CC", "DP", "DM",
               "SSTX_P", "SSTX_N", "SSRX_P", "SSRX_N"]
# NOTE SSTX/SSRX crossover is applied in core_defs, not in cavity signals.

A_SIGNALS = ["GND_DRAIN" if x == "CC" else x for x in USB_SIGNALS]
connector("ORIN_A1", "ORIN USB-A1", "part_orin_a", A_SIGNALS, 90)
connector("ORIN_A2", "ORIN USB-A2", "part_orin_a", A_SIGNALS, 90)
connector("J1", "J1 HUB-A US", "part_usbc_rec", USB_SIGNALS, 1710)
connector("J2", "J2 HUB-B US", "part_usbc_rec", USB_SIGNALS, 1710)
for i in range(3, 9):
    connector(f"J{i}", f"J{i} DS CAM{i-2}", "part_usbc_rec", USB_SIGNALS, 90)
for i in range(1, 7):
    connector(f"CAM{i}_USB", f"CAM{i} USB-C", "part_cam_usbc", USB_SIGNALS, 1710)
for i in range(1, 7):
    connector(f"CAM{i}_M5", f"CAM{i} M5 SYNC", "part_cam_m5",
              ["GPIO_GND", "IN", "OUT"], 1710)

J10_SIGNALS = []   # cavity order = J10 pin 1..20 on the board
for i in range(1, 7):
    J10_SIGNALS += [f"GND{i}", f"TRIG{i}", f"STROBE{i}"]
    if i in (3, 6):
        J10_SIGNALS += [f"GND_D{i // 3}"]
connector("J10", "J10 SYNC DIST 2x10", "part_j10", J10_SIGNALS, 90, shell=False)

# J11 pin 1..14 on the board; Orin J30 pin numbers in the signal names
J11_SIGNALS = ["TRIG_IN"] + [f"STROBE{i}" for i in range(1, 7)] + [f"GND_{i}" for i in range(1, 8)]
J30_PINS = [15, 16, 22, 29, 32, 37, 36, 6, 9, 14, 20, 25, 30, 34]
connector("J11", "J11 SYNC IN 2x7", "part_j11", J11_SIGNALS, 1710, shell=False)
connector("ORIN_GPIO", "ORIN J30 (pins 15,16,22,29,32,37,36 + GND)", "part_orin_j30", J11_SIGNALS, 90, shell=False)

PWR_SIGNALS = ["P5V_1", "P5V_2", "GND_1", "GND_2"]
connector("J9", "J9 PWR IN 5V", "part_j9", PWR_SIGNALS, 1710, shell=False)
connector("PWR_SRC", "PWR SOURCE 5V", "part_pwrsrc", PWR_SIGNALS, 90, shell=False)

# ---- connector-shell designations and exact ends (labels are not read by generate_bom.py)
_by_id = {c["id"]: c for c in connectors}
for i in range(1, 7):
    _by_id[f"CAM{i}_USB"]["label"] = f"CAM{i} USB-C (ADPT-MU-17x17-CX3-TC-V, NO screw holes)"
    _m5 = _by_id[f"CAM{i}_M5"]
    _m5["label"] = f"CAM{i} M5 I/O (Binder 09 3105 81 03, screw lock)"
    # Ximea xiMU manual v260909 p.50: 1 GPIO_GND, 3 INOUT (trigger), 4 OUT (strobe)
    for cav, pin in zip(_m5["cavities"], ("1", "3", "4")):
        cav["designation"] = pin
for cav, pin in zip(_by_id["ORIN_GPIO"]["cavities"], J30_PINS):
    cav["designation"] = str(pin)
_by_id["J9"]["label"] = "J9 PWR IN 5V (cable end 43025-0400, latch)"
_by_id["J10"]["label"] = "J10 SYNC 2x10 (cable end 43025-2000, latch)"
_by_id["J11"]["label"] = "J11 SYNC 2x7 (cable end 43025-1400, latch)"

# ---- cable parts
cable_part("part_cable_ac", "U3HLA01C12-010", "Newnex",
           "1.0m USB-A to USB-C dual screw-lock (C end), OD 6.3mm, min bend 12xOD (drawing rev A), Rp 56k in C plug, 10Gbps@1m, 5V/3A, -30..+80C (reseller figure, not on drawing); P-clamp A end; VBUS/GND gauge verify with vendor, spec >=22AWG",
           [("Red", 22, False), ("Black", 22, False), ("Black", None, False),
            ("Green", None, True), ("White", None, False),
            ("Yellow", None, True), ("Blue", None, False),
            ("Orange", None, True), ("Violet", None, False)])
cable_part("part_cable_cc", "U4S5C02C02-010", "Newnex",
           "1.0m USB-C to USB-C BOTH ends dual screw-lock, USB 3.2, 60W 20V/3A, OD 4.6mm TPE (drawing rev A); second SS lane pair, SBU not modelled; VCONN NC; operating temperature UNVERIFIED - vendor confirmation required, do not assume -30..+80C",
           [("Red", 22, False), ("Black", 22, False), ("White", None, False),
            ("Green", None, True), ("White", None, False),
            ("Blue", None, True), ("White", None, False),
            ("Yellow", None, True), ("White", None, False)])
cable_part("part_cable_sync", "CBL-S-M5-3P-PT-5M0-S", "Ximea",
           "5.0m shielded M5 3-pole sync pigtail, keep untrimmed equal length (~25ns); free end crimped into J10 mating plug (26 AWG); core colours are PLACEHOLDERS, verify pinout/colours by continuity",
           [("Black", None, False), ("White", None, False), ("Blue", None, False)])
cable_part("part_cable_pwr", "CUSTOM-PWR-18AWG-1M (spec, not a vendor P/N)",
           "Custom assembly",
           "1.0m max, unshielded, 4x 18AWG (2x +5V parallel, 2x GND parallel), Micro-Fit terminals, P-clamp/strain relief; wire insulation spec >=105C, exact wire P/N TBD",
           [("Red", 18, False), ("Red", 18, False),
            ("Black", 18, False), ("Black", 18, False)], shielded=False)
cable_part("part_cable_trunk", "CUSTOM-SYNC-TRUNK-1M (spec, not a vendor P/N)",
           "Custom assembly",
           "1.0m max J11 to Orin J30, 14 conductors 26AWG spec, shielded; exact wire P/N TBD, spec -40..+125C insulation",
           [(COLORS[i % len(COLORS)], 26, False) for i in range(14)])

def usb_cores(src, tgt, a_end=False):
    # SS crossover: source TX -> target RX and vice versa.
    return [
        ("VBUS", (src, "VBUS"), (tgt, "VBUS")),
        ("GND", (src, "GND"), (tgt, "GND")),
        ("GND_DRAIN (A pin 7)", (src, "GND_DRAIN"), (tgt, "GND")) if a_end else
        ("CC", (src, "CC"), (tgt, "CC")),
        ("D+", (src, "DP"), (tgt, "DP")),
        ("D-", (src, "DM"), (tgt, "DM")),
        ("SSTX+>SSRX+", (src, "SSTX_P"), (tgt, "SSRX_P")),
        ("SSTX->SSRX-", (src, "SSTX_N"), (tgt, "SSRX_N")),
        ("SSRX+<SSTX+", (src, "SSRX_P"), (tgt, "SSTX_P")),
        ("SSRX-<SSTX-", (src, "SSRX_N"), (tgt, "SSTX_N")),
    ]

cable("W01", "W01 ORIN-A1>J1", "part_cable_ac", usb_cores("ORIN_A1", "J1", True), 1.0)
cable("W02", "W02 ORIN-A2>J2", "part_cable_ac", usb_cores("ORIN_A2", "J2", True), 1.0)
for i in range(1, 7):
    cable(f"W{2+i:02d}", f"W{2+i:02d} J{2+i}>CAM{i}",
          "part_cable_cc", usb_cores(f"J{2+i}", f"CAM{i}_USB"), 1.0)
for i in range(1, 7):
    cable(f"W{8+i:02d}", f"W{8+i:02d} J10>CAM{i} SYNC", "part_cable_sync", [
        (f"GND{i}", ("J10", f"GND{i}"), (f"CAM{i}_M5", "GPIO_GND")),
        (f"TRIG{i}", ("J10", f"TRIG{i}"), (f"CAM{i}_M5", "IN")),
        (f"STROBE{i}", ("J10", f"STROBE{i}"), (f"CAM{i}_M5", "OUT")),
    ], 5.0, shield=("SP_SHLD", "Splice"))
for _c in connectors:   # A-to-C cables carry no CC core: Rp is inside the C plug
    for _x in _c["cavities"]:
        if _x["id"] in ("J1_CC", "J2_CC"):
            del _x["signal"]
            _x["notConnected"] = True
splices = [{"id": "SP_SHLD", "schematicPosition": {"x": 450, "y": 7200},
            "layoutPosition": {"x": 450, "y": 7200}}]
wires = [{"id": f"WD{n}", "color": "Black", "identLabel": "SYNC SHIELD DRAIN",
          "source": {"id": "SP_SHLD", "handle": "Splice"},
          "target": {"id": "J10", "handle": f"J10_GND_D{n}"}} for n in (1, 2)]
cable("W15", "W15 PWR>J9", "part_cable_pwr", [
    ("+5V_1", ("PWR_SRC", "P5V_1"), ("J9", "P5V_1")),
    ("+5V_2", ("PWR_SRC", "P5V_2"), ("J9", "P5V_2")),
    ("GND_1", ("PWR_SRC", "GND_1"), ("J9", "GND_1")),
    ("GND_2", ("PWR_SRC", "GND_2"), ("J9", "GND_2")),
], 1.0, shield=None)
cable("W16", "W16 ORIN J30>J11", "part_cable_trunk", [
    (f"{s} (J30 pin {p})", ("ORIN_GPIO", s), ("J11", s)) for s, p in zip(J11_SIGNALS, J30_PINS)
], 1.0, shield=("SP_SHLD", "Splice"))

for i, text in enumerate([
    "T1004625 harness per-cable model. NOT fab/flight release. Schema-checked; not imported into the harness.design app.",
    "J9 Micro-Fit 43045-0412 (pins 1,2 +5V; 3,4 GND). Load 2.11A max, 2.95A at 1.4x (calculated before the 88-QFN and regulator swaps). The 7A figure is unsubstantiated.",
    "Camera sync: M5 3-contact, numbered 1 GND, 3 INOUT (trigger, set as GPI index 2), 4 OUT (strobe, GPO index 1, TTL >4.5V). No 4th contact. Pigtail colours unverified: continuity-check before power.",
    "Locked both ends: W09-W14, W15 board end only, W16 board end only. No USB link is locked: J1-J8 and the camera adapter have no screw holes; Orin Type-A and J30 have no latch. P-clamp every end.",
    "CC Rp/Rd and orientation are inside the eight HD3SS3220 muxes on the board; no discrete resistors.",
    "Temperature: external -40..+125C is NOT met by frozen camera/hub/cables. See power-thermal-environment.md engineered zones.",
    "Sync pigtails keep 5.0m untrimmed equal length.",
]):
    notes.append({"id": f"note_{i+1}", "text": text,
                  "schematicPosition": {"x": 90, "y": 30 + i * 90},
                  "color": "Yellow", "width": 270})

doc = {
    "version": 1,
    "lengthUnit": "m",
    "gaugeUnit": "AWG",
    "connectors": connectors,
    "wires": wires,
    "splices": splices,
    "cables": cables,
    "bundles": bundles,
    "schematicNotes": notes,
    "connectorParts": connector_parts,
    "cableParts": cable_parts,
}

# ---- structural validation (own checks; not an app import test)
ids = []
def collect(obj):
    # Element/part/cavity/core ids only: source/target/bundle endpoint
    # fields are references to ids, not new ids.
    if isinstance(obj, dict):
        if "id" in obj and "handle" not in obj:
            ids.append(obj["id"])
        for k, v in obj.items():
            if k not in ("source", "target"):
                collect(v)
    elif isinstance(obj, list):
        for v in obj:
            collect(v)
collect(doc)
_dup = sorted({i for i in ids if ids.count(i) > 1})
assert len(ids) == len(set(ids)), f"duplicate ids: {_dup}"
# endpoint/handle resolution is checked by thermal-mech/harness-schema-fix/validate_harness.py
assert len(cables) == 16, len(cables)
sync_cores = sum(len(c["cores"]) for c in cables
                 if c["id"] in {f"W{i:02d}" for i in range(9, 15)})
assert sync_cores == 18, sync_cores
for c in connectors + cables:
    for k in ("schematicPosition", "layoutPosition"):
        if k in c:
            assert c[k]["x"] % 30 == 0 and c[k]["y"] % 30 == 0, c["id"]

# ---- J9/J10/J11 cavity order must match the pad nets on the board
import generate_bom as kicad
_board = kicad.parse(Path(__file__).with_name(kicad.NAME + ".kicad_pcb").read_text())
_nets = {}
for fp in kicad.kids(_board, "footprint"):
    ref = kicad.props(fp).get("Reference")
    if ref in ("J9", "J10", "J11"):
        _nets[ref] = {p[1]: kicad.kids(p, "net")[0][-1] for p in kicad.kids(fp, "pad") if p[1]}

def net_of(ref, signal):
    if signal.startswith("GND"):
        return "GND"
    if signal.startswith("P5V"):
        return "+5V_IN"
    for prefix, fmt in (("TRIG_IN", "TRIG_IN"), ("TRIG", "CAM{}_TRIG"), ("STROBE", "CAM{}_STROBE" if ref == "J10" else "RET{}")):
        if signal.startswith(prefix):
            return fmt.format(signal[len(prefix):])
    raise ValueError(signal)

for c in connectors:
    if c["id"] in _nets:
        for pin, cav in enumerate(c["cavities"], 1):
            want = net_of(c["id"], cav["signal"])
            assert _nets[c["id"]][str(pin)] == want, (c["id"], pin, want, _nets[c["id"]][str(pin)])

out = Path(__file__).with_name("harness.json")
out.write_text(json.dumps(doc, indent=2) + "\n")
print(f"wrote {out}: {len(connectors)} connectors, {len(cables)} cables, "
      f"{len(bundles)} bundles, {sync_cores} sync conductors, "
      f"{len(ids)} unique ids")


def conductors(d):
    return len(d["wires"]) + sum(len(c["cores"]) + ("shield" in c) for c in d["cables"])


def subset(cable_ids, with_splice):
    """Self-contained view of doc holding only these cables and what they touch."""
    cabs = [c for c in cables if c["id"] in cable_ids]
    ends = {w[e]["id"] for c in cabs for w in c["cores"] for e in ("source", "target")}
    conns = [c for c in connectors if c["id"] in ends]
    cpids = {c["partId"] for c in conns}
    kpids = {c["partId"] for c in cabs}
    return dict(doc, connectors=conns, cables=cabs,
                wires=wires if with_splice else [],
                splices=splices if with_splice else [],
                bundles=[b for b in bundles if b["id"][len("bundle_"):] in cable_ids],
                connectorParts=[p for p in connector_parts if p["id"] in cpids],
                cableParts=[p for p in cable_parts if p["id"] in kpids])


usb_ids = {f"W{i:02d}" for i in range(1, 9)}
parts_out = {
    "harness-usb.json": subset(usb_ids, False),
    "harness-sync-power.json": subset({c["id"] for c in cables} - usb_ids, True),
}
assert sum(conductors(d) for d in parts_out.values()) == conductors(doc)
for name, d in parts_out.items():
    assert conductors(d) <= 100, (name, conductors(d))
    Path(__file__).with_name(name).write_text(json.dumps(d, indent=2) + "\n")
    print(f"wrote {name}: {len(d['connectors'])} connectors, {conductors(d)} connections")
print(f"harness.json: {conductors(doc)} connections")
