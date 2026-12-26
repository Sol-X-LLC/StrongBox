#!/usr/bin/env python3
"""Generate T1004625 harness.json in harness.design JSON v1.3 format (rev v1.4-fix).

Fixes vs repo copy: schema-allowed widths; no cable "label"; A-end has no CC (Rp 56k is inside
the Newnex A-to-C C plug, drawing U3HLA01C12-010 rev A); core colours match cable parts and
Newnex drawings; no shells on Mega-Fit/Datamate (plastic housings); W15 unshielded; sync and
trunk shields terminate at hub end only; SHIELD_DRAIN is the shield, not a 10th core of W16.

Format reference: https://docs.harness.design/feature/local-files/json-format
Per-cable objects: W01-W02 upstream A-to-C, W03-W08 downstream locking
C-to-C, W09-W14 camera sync (18 conductors total into J10), W15 power
feed into reselected J9, W16 Orin GPIO sync trunk into J17.
This models functional conductors; USB-C second SuperSpeed lane / SBU are
not modelled because the board has no orientation mux yet (see
power-thermal-environment.md). Import into harness.design and verify
before release -- this generator validates structure, not the app.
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
conn_part("part_usbc_rec", "USB-C screw-lock receptacle (exact P/N TBD)",
          "TBD (Molex 205714 class -30..+85C in lane-c)",
          "Board J1-J8 USB-C screw-lock receptacle; thread compatibility with cable screws MUST be sample-verified; -40..+125C NOT met", 9)
conn_part("part_cam_usbc", "MU051CG-SY USB-C adapter (verify)",
          "Ximea", "Camera USB-C port via adapter; camera operating 0..50C, housing <=65C, storage -25..+70C", 9)
conn_part("part_cam_m5", "Binder M5 3-pole panel (09 3105 81 03 class)",
          "Binder", "Camera sync M5 male panel, IP67 screw lock, -25..+80C (lane-c S29); pin numbering verify by continuity", 3)
conn_part("part_j10", "M80-5102042 (board half; cable mate TBD)",
          "Harwin", "J10 sync distribution, -55..+125C, 3A/contact family rating; 18 sync conductors + shield drain + spare", 20, shell=False)
conn_part("part_j17", "Datamate J-Tek 10-pos (5+5) jackscrew, exact P/N TBD",
          "Harwin", "J17 / Orin GPIO sync trunk, -55..+125C family; exact mating P/Ns TBD verify", 10, shell=False)
conn_part("part_j9", "76829-0004 Mega-Fit vertical header 4-pos tin",
          "Molex", "J9 RESELECTED power inlet, dual-row 4-pos, -40..+105C tin (gold family -40..+120C, exact gold P/N TBD), family up to 23A/circuit; design limit 6A/circuit imposed here; latch + P-clamp, not screw-lock", 4, shell=False)
conn_part("part_pwrsrc", "Mega-Fit receptacle housing 4-pos + crimps (exact P/N TBD)",
          "Molex", "Power source mating housing, 14 AWG crimps; exact housing/terminal P/Ns TBD verify against 76829-0004", 4, shell=False)
conn_part("part_orin_gpio", "Orin 40-pin expansion header mating housing (TBD)", "TBD",
          "Carrier-side end of W16. Pin numbers, GPIO assignment, 3.3V drive capability through the carrier level shifters and retention are UNVERIFIED; 2.54mm header has no positive lock", 9, shell=False)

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

J10_SIGNALS = []
for i in range(1, 7):
    J10_SIGNALS += [f"TRIG{i}", f"STROBE{i}", f"GND{i}"]
J10_SIGNALS += ["SHIELD_DRAIN", "SPARE"]
connector("J10", "J10 SYNC DIST 20P", "part_j10", J10_SIGNALS, 90, shell=False)

J17_SIGNALS = ["TRIG_IN"] + [f"STROBE{i}" for i in range(1, 7)] + \
              ["GND_A", "GND_B", "SHIELD_DRAIN"]
connector("J17", "J17 SYNC IN 10P", "part_j17", J17_SIGNALS, 1710, shell=False)
connector("ORIN_GPIO", "ORIN GPIO (40P HDR, PINS TBD)", "part_orin_gpio", J17_SIGNALS[:-1], 90, shell=False)

PWR_SIGNALS = ["P5V_1", "P5V_2", "GND_1", "GND_2"]
connector("J9", "J9 PWR IN 5V", "part_j9", PWR_SIGNALS, 1710, shell=False)
connector("PWR_SRC", "PWR SOURCE 5V", "part_pwrsrc", PWR_SIGNALS, 90, shell=False)

for _c in connectors:
    for _x in _c["cavities"]:
        if _x["id"] == "J10_SPARE":
            del _x["signal"]; _x["notConnected"] = True

splices = [{"id": "SP_SHLD", "schematicPosition": {"x": 450, "y": 120 * 60},
            "layoutPosition": {"x": 450, "y": 120 * 60}}]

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
           "5.0m shielded M5 3-pole sync pigtail, keep untrimmed equal length (~25ns); free end crimped into J10 mating plug; core colours are PLACEHOLDERS, verify pinout/colours by continuity",
           [("Black", None, False), ("White", None, False), ("Blue", None, False)])
cable_part("part_cable_pwr", "CUSTOM-PWR-14AWG-1M (spec, not a vendor P/N)",
           "Custom assembly",
           "1.0m max, unshielded, 4x 14AWG (2x +5V parallel, 2x GND parallel), Mega-Fit crimps both ends as applicable, P-clamp/strain relief; wire insulation temp rating spec >=105C, exact wire P/N TBD",
           [("Red", 14, False), ("Red", 14, False),
            ("Black", 14, False), ("Black", 14, False)], shielded=False)
cable_part("part_cable_trunk", "CUSTOM-SYNC-TRUNK-1M (spec, not a vendor P/N)",
           "Custom assembly",
           "1.0m max Orin GPIO to J17, 9 conductors 26AWG spec + overall shield (drain to J17 only); Datamate jackscrew at J17, Orin-end header housing TBD; exact wire P/N TBD, spec -40..+125C insulation",
           [(COLORS[i % len(COLORS)], 26, False) for i in range(9)])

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
wires = [{"id": "WD1", "color": "Black", "identLabel": "SYNC SHIELD DRAIN",
          "source": {"id": "SP_SHLD", "handle": "Splice"},
          "target": {"id": "J10", "handle": "J10_SHIELD_DRAIN"}}]
cable("W15", "W15 PWR>J9", "part_cable_pwr", [
    ("+5V_1", ("PWR_SRC", "P5V_1"), ("J9", "P5V_1")),
    ("+5V_2", ("PWR_SRC", "P5V_2"), ("J9", "P5V_2")),
    ("GND_1", ("PWR_SRC", "GND_1"), ("J9", "GND_1")),
    ("GND_2", ("PWR_SRC", "GND_2"), ("J9", "GND_2")),
], 1.0, shield=None)
cable("W16", "W16 ORIN GPIO>J17", "part_cable_trunk", [
    (s, ("ORIN_GPIO", s), ("J17", s)) for s in J17_SIGNALS[:-1]
], 1.0, shield=("J17", "J17_SHIELD_DRAIN"))

for i, text in enumerate([
    "T1004625 harness v1.3 per-cable model. NOT fab/flight release. Verify import in harness.design.",
    "J9 reselected Mega-Fit 4-pos (2x+5V,2xGND), design limit 6A/circuit. Old Binder M5 1A/contact deleted.",
    "J10 Datamate 20-pos carries 18 sync conductors (6x TRIG/STROBE/GND) + shield drain + spare. Old 12P deleted.",
    "Downstream W03-W08 locking C-to-C both ends. Upstream Type-A ends have no lock: P-clamp mandatory.",
    "No CC Rp/Rd or orientation mux on board yet: CC core modelled, plug-flip behaviour unresolved. Label orientation.",
    "Temperature: external -40..+125C is NOT met by frozen camera/hub/cables. See power-thermal-environment.md engineered zones.",
    "Sync pigtails keep 5.0m untrimmed equal length. Verify M5 pinout by continuity before power.",
]):
    notes.append({"id": f"note_{i+1}", "text": text,
                  "schematicPosition": {"x": 90, "y": 30 + i * 90},
                  "color": "Yellow", "width": 270})

doc = {
    "version": 1.3,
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
# endpoint/handle resolution is checked by validate_harness.py (schema + editing-guide rules)
assert len(cables) == 16, len(cables)
sync_cores = sum(len(c["cores"]) for c in cables
                 if c["id"] in {f"W{i:02d}" for i in range(9, 15)})
assert sync_cores == 18, sync_cores
for c in connectors + cables:
    for k in ("schematicPosition", "layoutPosition"):
        if k in c:
            assert c[k]["x"] % 30 == 0 and c[k]["y"] % 30 == 0, c["id"]

out = Path(__file__).with_name("harness.json")
out.write_text(json.dumps(doc, indent=2) + "\n")
print(f"wrote {out}: {len(connectors)} connectors, {len(cables)} cables, "
      f"{len(bundles)} bundles, {sync_cores} sync conductors, "
      f"{len(ids)} unique ids")
