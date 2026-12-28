"""T1004625 netlist: the single source for the schematic and the PCB.

Pin numbers come from the CYUSB3314 datasheet 001-73643 Rev.*U (ball map in
cyusb3314_ballmap.json) and the part datasheets listed in design-decisions.md.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = {}  # ref -> dict(sym, fp, value, pins={num: net|None}, mpn, dnp)
SYMS = {}   # symbol name -> {"pins": [(num, name, type)], "ref": prefix}

R = "Resistor_SMD:"
C = "Capacitor_SMD:"
C0201 = C + "C_0201_0603Metric"
C0402 = C + "C_0402_1005Metric"
C0603 = C + "C_0603_1608Metric"
C0805 = C + "C_0805_2012Metric"
R0402 = R + "R_0402_1005Metric"
R0603 = R + "R_0603_1608Metric"
R0805 = R + "R_0805_2012Metric"


def sym(name, pins, ref="U"):
    SYMS[name] = {"pins": [(str(n), nm, t) for n, nm, t in pins], "ref": ref}


def part(ref, symname, fp, value, pins, mpn="", dnp=False, block=""):
    assert ref not in PARTS, ref
    nums = [p[0] for p in SYMS[symname]["pins"]]
    pins = {str(k): v for k, v in pins.items()}
    assert set(pins) <= set(nums), (ref, set(pins) - set(nums))
    PARTS[ref] = dict(sym=symname, fp=fp, value=value, mpn=mpn, dnp=dnp, block=block,
                      pins={n: pins.get(n) for n in nums})


# ---------------------------------------------------------------- symbols
sym("R", [(1, "~", "passive"), (2, "~", "passive")], "R")
sym("C", [(1, "~", "passive"), (2, "~", "passive")], "C")
sym("C_Polarized", [(1, "+", "passive"), (2, "-", "passive")], "C")
sym("L", [(1, "~", "passive"), (2, "~", "passive")], "L")
sym("FerriteBead", [(1, "~", "passive"), (2, "~", "passive")], "FB")
sym("D_TVS", [(1, "K", "passive"), (2, "A", "passive")], "D")
sym("Crystal_GND24", [(1, "1", "passive"), (2, "GND", "passive"), (3, "3", "passive"), (4, "GND", "passive")], "Y")

# CYUSB3314-88LTXS, 88-QFN (001-73643 Rev *W Table 4 removes the 100-ball BGA). Pin names
# from cyusb3314_88qfn_pins.json; pad 89 is the exposed pad.
QFN = {int(k): v for k, v in json.load(open(os.path.join(HERE, "cyusb3314_88qfn_pins.json")))["pins"].items()}
HUB = "CYUSB3314-88LTXS"
_HPWR = {"AVDD12", "DVDD12", "AVDD33", "VDD_IO", "VDD_EFUSE", "GND", "EPAD_GND", "VBUS_US", "VBUS_DS"}


def _hub_type(n):
    if n in _HPWR:
        return "passive" if n == "VBUS_DS" else "input" if n == "VBUS_US" else "power_in"
    if re.match(r"(US|DS\d)_TX[PM]$", n) or n == "SUSPEND":
        return "output"
    if re.match(r"(US|DS\d)_RX[PM]$", n) or n == "RESETN":
        return "input"
    if n.startswith(("XTL", "RREF")):
        return "passive"
    return "bidirectional"


sym(HUB, [(k, "EPAD" if v == "EPAD_GND" else v, _hub_type(v)) for k, v in sorted(QFN.items())])
QPIN = {}                              # signal name -> pin number (power pins repeat: not listed)
for _k, _v in QFN.items():
    if _v not in _HPWR or _v.startswith("VBUS"):
        assert _v not in QPIN, _v
        QPIN[_v] = str(_k)

# HD3SS3212 (TI SLASE74F p4-5, RKS 20-pin VQFN) and TUSB321AI (TI SLLSER2A p3, RWB 12-pin X2QFN): the passive
# SuperSpeed switch and the separate Type-C CC controller that replace the HD3SS3220 on the ports in MUX_3212.
sym("HD3SS3212", [(1, "RSVD1", "passive"), (2, "OEn", "input"), (3, "A0p", "passive"), (4, "A0n", "passive"),
    (5, "GND", "power_in"), (6, "VCC", "power_in"), (7, "A1p", "passive"), (8, "A1n", "passive"), (9, "SEL", "input"),
    (10, "RSVD2", "passive"), (11, "GND", "power_in"), (12, "C1n", "passive"), (13, "C1p", "passive"),
    (14, "C0n", "passive"), (15, "C0p", "passive"), (16, "B1n", "passive"), (17, "B1p", "passive"),
    (18, "B0n", "passive"), (19, "B0p", "passive"), (20, "GND", "power_in"), (21, "EP", "passive")])
sym("TUSB321AI", [(1, "CC1", "bidirectional"), (2, "CC2", "bidirectional"), (3, "CURRENT_MODE", "input"),
    (4, "PORT", "input"), (5, "VBUS_DET", "input"), (6, "VCONN_FAULT_N", "open_collector"),
    (7, "OUT1", "open_collector"), (8, "OUT2", "open_collector"), (9, "ID", "open_collector"),
    (10, "GND", "power_in"), (11, "DIR", "open_collector"), (12, "VDD", "power_in")])
# Ports that carry the HD3SS3212 + TUSB321AI pair. The board file must carry the same set (schematic parity).
MUX_3212 = tuple(int(x) for x in os.environ.get("T1004625_MUX_3212", "3,4,5,6,7,8").split(",") if x)

sym("HD3SS3220", [(1, "CC2", "bidirectional"), (2, "CC1", "bidirectional"), (3, "CURRENT_MODE", "input"),
    (4, "PORT", "input"), (5, "VBUS_DET", "input"), (6, "TXp", "passive"), (7, "TXn", "passive"),
    (8, "VCC33", "power_in"), (9, "RXp", "passive"), (10, "RXn", "passive"), (11, "DIR", "open_collector"),
    (12, "ENn_MUX", "input"), (13, "GND", "power_in"), (14, "RX1n", "passive"), (15, "RX1p", "passive"),
    (16, "TX1n", "passive"), (17, "TX1p", "passive"), (18, "RX2n", "passive"), (19, "RX2p", "passive"),
    (20, "TX2n", "passive"), (21, "TX2p", "passive"), (22, "ADDR", "input"), (23, "INT_N/OUT3", "open_collector"),
    (24, "VCONN_FAULT_N", "open_collector"), (25, "SDA/OUT1", "bidirectional"), (26, "SCL/OUT2", "bidirectional"),
    (27, "ID", "open_collector"), (28, "GND", "power_in"), (29, "ENn_CC", "input"), (30, "VDD5", "power_in"),
    (31, "EP", "passive")])

_usb = {"A1": "GND", "A2": "TX1+", "A3": "TX1-", "A4": "VBUS", "A5": "CC1", "A6": "D+", "A7": "D-", "A8": "SBU1",
        "A9": "VBUS", "A10": "RX2-", "A11": "RX2+", "A12": "GND", "B1": "GND", "B2": "TX2+", "B3": "TX2-",
        "B4": "VBUS", "B5": "CC2", "B6": "D+", "B7": "D-", "B8": "SBU2", "B9": "VBUS", "B10": "RX1-",
        "B11": "RX1+", "B12": "GND", "SH": "SHIELD"}
sym("USB_C_Receptacle", [(k, v, "passive") for k, v in _usb.items()], "J")
# USB 3 Standard-A receptacle option for the upstream ports. Off unless T1004625_USBA lists them ("1,2"). PROVISIONAL.
USBA = tuple(int(x) for x in os.environ.get("T1004625_USBA", "").split(",") if x)
if USBA:
    sym("USB3_A", [(k, v, "passive") for k, v in ((1, "VBUS"), (2, "D-"), (3, "D+"), (4, "GND"), (5, "SSRX-"), (6, "SSRX+"),
                                                  (7, "GND_DRAIN"), (8, "SSTX-"), (9, "SSTX+"), ("SH", "SHIELD"))], "J")

sym("TPS2553-Q1", [(1, "IN", "power_in"), (2, "GND", "power_in"), (3, "EN", "input"), (4, "FAULT#", "open_collector"),
                   (5, "ILIM", "passive"), (6, "OUT", "power_out")])
sym("74LVC1G02", [(1, "A", "input"), (2, "B", "input"), (3, "GND", "power_in"), (4, "Y", "output"), (5, "VCC", "power_in")])
sym("TPS25940A-Q1", [(1, "DEVSLP", "input"), (2, "PGOOD", "open_collector"), (3, "PGTH", "input")]
    + [(i, "OUT", "power_out" if i == 4 else "passive") for i in range(4, 9)]
    + [(i, "IN", "power_in" if i == 9 else "passive") for i in range(9, 14)]
    + [(14, "EN/UVLO", "input"), (15, "OVP", "input"), (16, "GND", "power_in"), (17, "ILIM", "passive"),
       (18, "dVdT", "passive"), (19, "IMON", "output"), (20, "FLT#", "open_collector"), (21, "EP", "passive")])
sym("TPS62813-Q1", [(1, "MODE/SYNC", "input"), (2, "VIN", "power_in"), (3, "SW", "output"), (4, "GND", "power_in"),
                    (5, "FB", "input"), (6, "SS/TR", "passive"), (7, "COMP/FSET", "input"), (8, "EN", "input"),
                    (9, "PG", "open_collector")])
# flow-through ESD arrays: pins 10,9,7,6 are the straight-through partners of 1,2,4,5 (same net)
sym("TPD4E_DQA", [(1, "D1+", "passive"), (2, "D1-", "passive"), (3, "GND", "passive"), (4, "D2+", "passive"),
                  (5, "D2-", "passive"), (6, "NC", "passive"), (7, "NC", "passive"), (8, "GND", "passive"),
                  (9, "NC", "passive"), (10, "NC", "passive")], "D")
sym("TP", [(1, "1", "passive")], "TP")
_244 = [(1, "1OE#", "input"), (2, "1A1", "input"), (3, "2Y4", "tri_state"), (4, "1A2", "input"), (5, "2Y3", "tri_state"),
        (6, "1A3", "input"), (7, "2Y2", "tri_state"), (8, "1A4", "input"), (9, "2Y1", "tri_state"), (10, "GND", "power_in"),
        (11, "2A1", "input"), (12, "1Y4", "tri_state"), (13, "2A2", "input"), (14, "1Y3", "tri_state"), (15, "2A3", "input"),
        (16, "1Y2", "tri_state"), (17, "2A4", "input"), (18, "1Y1", "tri_state"), (19, "2OE#", "input"), (20, "VCC", "power_in")]
sym("SN74LVC244A", _244)
for n in (4, 14, 20):
    sym(f"Conn_{n}", [(i, f"P{i}", "passive") for i in range(1, n + 1)], "J")


# ---------------------------------------------------------------- helpers
class Seq:
    def __init__(self, base):
        self.n = {}
        self.base = base

    def __call__(self, pfx):
        self.n[pfx] = self.n.get(pfx, 0) + 1
        return f"{pfx}{self.base + self.n[pfx]}"


def res(s, value, a, b, fp=R0402, block="", dnp=False):
    part(s("R"), "R", fp, value, {1: a, 2: b}, block=block, dnp=dnp)


def cap(s, value, a, b="GND", fp=C0402, block="", mpn=""):
    r = s("C")
    part(r, "C", fp, value, {1: a, 2: b}, block=block, mpn=mpn)
    return r


# Hub signal pins, per port (datasheet Table 4).
US = {k: QPIN["US_" + k] for k in ("TXP", "TXM", "RXP", "RXM", "DP", "DM")}
DS = {i: dict({k: QPIN[f"DS{i}_{k}"] for k in ("TXP", "TXM", "RXP", "RXM", "DP", "DM")},
              OVR=QPIN[f"DS{i}_OVRCURR"], PWREN=QPIN[f"DS{i}_PWREN"]) for i in (1, 2, 3)}
# power pin -> rail key; per-pin capacitor pairs per AN91378 Table 4 (88-QFN)
RAIL_PINS = {"1V2": ([15, 21, 44, 56, 62, 12, 18, 47, 53, 59], ["1nF", "10nF"]),
             "1V2X": ([67], ["10nF", "100nF"]),
             "1V2C": ([8, 24, 33, 83], ["10nF", "100nF"]),
             "3V3SS": ([9], ["10nF", "100nF"]),
             "3V3": ([70, 75, 80], ["10nF", "100nF"]),
             "3V3IO": ([34, 66, 88], ["10nF", "100nF"])}
CAP_PIN = {}  # cap ref -> (hub ref, pin), used for placement
XTAL_CAPS = {}
MUX_CAP = {}  # cap ref -> (port, "33" | "5" | "bulk"), used for placement


# ---------------------------------------------------------------- USB ports
def usb_connector(j, s, vbus, label, hubdp, hubdm, blk):
    n = f"J{j}"
    pins = {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": vbus, "A9": vbus, "B4": vbus, "B9": vbus,
            "A5": f"{n}_CC1", "B5": f"{n}_CC2", "A6": hubdp, "B6": hubdp, "A7": hubdm, "B7": hubdm,
            "A2": f"{n}_TX1_P", "A3": f"{n}_TX1_N", "B2": f"{n}_TX2_P", "B3": f"{n}_TX2_N",
            "B11": f"{n}_RX1_P", "B10": f"{n}_RX1_N", "A11": f"{n}_RX2_P", "A10": f"{n}_RX2_N", "SH": f"{n}_SHIELD"}
    if j in USBA:   # one SuperSpeed lane, no CC or SBU; hub receive on pins 5/6, hub transmit (through the AC capacitors) on 8/9
        part(n, "USB3_A", "T1004625:USB3_A_Molex_48393-001", label.replace("USB-C", "USB-A"),
             {1: vbus, 2: hubdm, 3: hubdp, 4: "GND", 5: f"{blk}_HRX_N", 6: f"{blk}_HRX_P", 7: "GND",
              8: f"{n}_TX1_N", 9: f"{n}_TX1_P", "SH": f"{n}_SHIELD"}, mpn="Molex 48393-0003", block=blk)
    else:
        part(n, "USB_C_Receptacle", "Connector_USB:USB_C_Receptacle_Molex_105450-0101", label, pins,
             mpn="Molex 105450-0101", block=blk)
    res(s, "1M", f"{n}_SHIELD", "GND", R0603, blk)
    cap(s, "100nF 50V", f"{n}_SHIELD", fp=C0603, block=blk)
    cap(s, "10nF 50V", f"{n}_SHIELD", fp=C0603, block=blk)


USB2_FLIP = (3, 5, 6, 8)       # ports whose hub D+/D- pin order needs D- on channel 1 (no twist in the pair)
ESD_THRU = ((1, 10), (2, 9), (4, 7), (5, 6))


def esd_array(ref, mpn, chans, blk):
    """chans = nets on pins 1, 2, 4, 5 (None = unused)"""
    pins = {3: "GND", 8: "GND"}
    for (a, b), net in zip(ESD_THRU, chans):
        pins[a] = pins[b] = net
    part(ref, "TPD4E_DQA", "T1004625:TI_DQA0010A_USON-10_1x2.5mm", mpn, pins, mpn=mpn, block=blk)


def esd(j, vbus, hubdp, hubdm, blk):
    """ESD at the receptacle: two SuperSpeed arrays (RX1+TX1, RX2+TX2), one D+/D-/CC array, one VBUS diode.
    Channel order follows the mux pin order and the connector's P/N order, so no pair has to cross another."""
    n = f"J{j}"
    if j in USBA:
        esd_array(f"D{j}01", "TPD4E02B04QDQARQ1", (f"{blk}_HRX_P", f"{blk}_HRX_N", f"{n}_TX1_P", f"{n}_TX1_N"), blk)
        esd_array(f"D{j}03", "TPD4E05U06QDQARQ1", ((hubdm, hubdp) if j in USB2_FLIP else (hubdp, hubdm)) + (None, None), blk)
        part(f"D{j}04", "D_TVS", "T1004625:TI_DPY0002A_X1SON-2", "TPD1E10B06QDPYRQ1", {1: vbus, 2: "GND"},
             mpn="TPD1E10B06QDPYRQ1", block=blk)
        return
    esd_array(f"D{j}01", "TPD4E02B04QDQARQ1", (f"{n}_RX1_P", f"{n}_RX1_N", f"{n}_TX1_P", f"{n}_TX1_N"), blk)
    esd_array(f"D{j}02", "TPD4E02B04QDQARQ1", (f"{n}_RX2_N", f"{n}_RX2_P", f"{n}_TX2_N", f"{n}_TX2_P"), blk)
    esd_array(f"D{j}03", "TPD4E05U06QDQARQ1", ((hubdm, hubdp) if j in USB2_FLIP else (hubdp, hubdm)) + (f"{n}_CC1", f"{n}_CC2"), blk)
    part(f"D{j}04", "D_TVS", "T1004625:TI_DPY0002A_X1SON-2", "TPD1E10B06QDPYRQ1", {1: vbus, 2: "GND"},
         mpn="TPD1E10B06QDPYRQ1", block=blk)


def mux(j, s, hub, rail5, rail33, vbus, ssnets, dfp, blk):
    """Orientation switch and CC control (HD3SS3212 + TUSB321AI, or HD3SS3220): hub side ssnets=(txp,txn,rxp,rxn); connector side J{j}_*."""
    u, n = f"UM{j}", f"J{j}"
    if j in USBA:   # no orientation to switch: hub transmit goes through its two AC capacitors to the receptacle
        for leg in ("P", "N"):
            cap(s, "100nF", f"{blk}_HTX_{leg}", f"{n}_TX1_{leg}", C0201, blk)
        return
    tx = {}
    for lane in ("TX1_P", "TX1_N", "TX2_P", "TX2_N"):
        tx[lane] = f"{n}_{lane}_M"
        cap(s, "100nF", tx[lane], f"{n}_{lane}", C0201, blk)
    if j in MUX_3212:
        # Switch: port A = hub, SEL low = port B, SEL high = port C (SLASE74F p4). The CC controller's DIR is low for
        # plug position 1 and high for position 2 (SLLSER2A p3) and drives SEL directly. The controller's CC1 pin is on
        # the receptacle's CC2 and its CC2 pin on CC1, so DIR low selects lane 2 on port B and DIR high lane 1 on
        # port C: the eight connector-side pins then run in the same order as the copper already on the board.
        # Lane 1 keeps the P/N exchange the HD3SS3220 pins had (routes.json swaps 17/16 and 15/14).
        pins = {2: "GND", 3: ssnets[0], 4: ssnets[1], 5: "GND", 6: rail33, 7: ssnets[2], 8: ssnets[3], 9: f"{n}_DIR",
                11: "GND", 12: f"{n}_RX1_P", 13: f"{n}_RX1_N", 14: tx["TX1_P"], 15: tx["TX1_N"],
                16: f"{n}_RX2_N", 17: f"{n}_RX2_P", 18: tx["TX2_N"], 19: tx["TX2_P"], 20: "GND", 21: "GND"}
        part(u, "HD3SS3212", "T1004625:TI_RKS0020A_VQFN-20-1EP_2.5x4.5mm_P0.5mm_EP1x3mm", "HD3SS3212IRKSR", pins,
             mpn="HD3SS3212IRKSR", block=blk)
        # CC controller: PORT high = DFP, low = UFP; CURRENT_MODE open = default current; VBUS_DET through 887k;
        # ID and DIR open drain with 200k pull-ups (SLLSER2A p3, p5-6). VCONN comes from VDD (5 V rail).
        part(f"UC{j}", "TUSB321AI", "T1004625:TI_RWB0012A_X2QFN-12_1.6x1.6mm_P0.4mm", "TUSB321AIRWBR",
             {1: f"{n}_CC2", 2: f"{n}_CC1", 4: f"{n}_PORT" if dfp else "GND", 5: f"{n}_VBUSDET",
              9: f"{n}_ID_N" if dfp else None, 10: "GND", 11: f"{n}_DIR", 12: rail5}, mpn="TUSB321AIRWBR", block=blk)
    else:
        _mux3220(j, u, n, tx, rail5, rail33, ssnets, dfp, blk)
    res(s, "887k 0.5%", vbus, f"{n}_VBUSDET", block=blk)
    res(s, "200k", rail33, f"{n}_DIR", block=blk)
    MUX_CAP[cap(s, "100nF", rail33, block=blk)] = (j, "33")
    MUX_CAP[cap(s, "100nF", rail5, block=blk)] = (j, "5")
    if dfp:
        res(s, "4.7k", rail5, f"{n}_PORT", block=blk)
        res(s, "200k", rail33, f"{n}_ID_N", block=blk)
        MUX_CAP[cap(s, "22uF 10V", rail5, fp=C0805, block=blk)] = (j, "bulk")


def _mux3220(j, u, n, tx, rail5, rail33, ssnets, dfp, blk):
    pins = {1: f"{n}_CC2", 2: f"{n}_CC1", 4: f"{n}_PORT" if dfp else "GND", 5: f"{n}_VBUSDET",
            6: ssnets[0], 7: ssnets[1], 8: rail33, 9: ssnets[2], 10: ssnets[3], 11: f"{n}_DIR", 12: "GND", 13: "GND",
            14: f"{n}_RX1_N", 15: f"{n}_RX1_P", 16: tx["TX1_N"], 17: tx["TX1_P"],
            18: f"{n}_RX2_N", 19: f"{n}_RX2_P", 20: tx["TX2_N"], 21: tx["TX2_P"],
            27: f"{n}_ID_N" if dfp else None, 28: "GND", 29: "GND", 30: rail5, 31: "GND"}
    part(u, "HD3SS3220", "Package_DFN_QFN:Texas_RNH0030A_WQFN-30-1EP_2.5x4.5mm_P0.4mm_EP1.2x3.2mm",
         "HD3SS3220IRNHR", pins, mpn="HD3SS3220IRNHR", block=blk)


# ---------------------------------------------------------------- per hub
for hi, H in enumerate(("A", "B"), 1):
    s = Seq(hi * 100)
    U, blk = f"U{hi}", f"HUB{H}"
    V12, V12C, V33, V33S, V5 = (f"+1V2_{H}", f"+1V2C_{H}", f"+3V3_{H}", f"+3V3SS_{H}", f"+5V_{H}")
    vbus_us = f"VBUS_US_{H}"
    nets = {}
    for key, (pins_, _) in RAIL_PINS.items():
        for n_ in pins_:
            nets[str(n_)] = {"1V2": V12, "1V2X": V12, "1V2C": V12C, "3V3SS": V33S, "3V3": V33, "3V3IO": V33}[key]
            assert QFN[n_] in _HPWR, n_
    for k_, v_ in QFN.items():
        if v_ in ("GND", "EPAD_GND"):
            nets[str(k_)] = "GND"
        assert v_ not in ("AVDD12", "DVDD12", "AVDD33", "VDD_IO", "VDD_EFUSE") or str(k_) in nets, (k_, v_)
    # upstream
    nets.update({US["TXP"]: f"US{H}_HTX_P", US["TXM"]: f"US{H}_HTX_N", US["RXP"]: f"US{H}_HRX_P",
                 US["RXM"]: f"US{H}_HRX_N", US["DP"]: f"US{H}_DP", US["DM"]: f"US{H}_DM"})
    ports = [3 * hi, 3 * hi + 1, 3 * hi + 2]
    for k, p in enumerate(ports, 1):
        d = DS[k]
        nets.update({d["TXP"]: f"DS{p}_HTX_P", d["TXM"]: f"DS{p}_HTX_N", d["RXP"]: f"DS{p}_HRX_P",
                     d["RXM"]: f"DS{p}_HRX_N", d["DP"]: f"DS{p}_DP", d["DM"]: f"DS{p}_DM",
                     d["OVR"]: f"DS{p}_OVRCURR_N", d["PWREN"]: f"DS{p}_PWREN_N"})
    # mandatory pulls and pin straps (REPORT 5.6)
    pull_up = ["RESERVED1", "DS4_LED_SS", "US_OVRCURR", "DS4_OVRCURR", "MODE_SEL[0]", "MODE_SEL[1]", "DS3_LED_SS", "DS1_GREEN",
               "I2C_CLK", "I2C_DATA", "DS4_PWREN"]
    pull_dn = ["DS1_LED_SS", "US_PWREN", "DS2_LED_SS", "DS1_AMBER", "DS2_GREEN", "DS2_AMBER"]
    for names_, a_pull in ((pull_up, True), (pull_dn, False)):
        for nm in names_:
            pin = QPIN[nm]
            nets[pin] = f"STRAP_{H}_{re.sub(r'[^A-Z0-9_]', '', nm)}"
            res(s, "10k", V33 if a_pull else nets[pin], nets[pin] if a_pull else "GND", block=blk)
    K = QPIN
    nets.update({K["RREF_USB2"]: f"RREF_USB2_{H}", K["RREF_SS"]: f"RREF_SS_{H}", K["XTL_IN"]: f"XTL_IN_{H}",
                 K["XTL_OUT"]: f"XTL_OUT_{H}", K["RESETN"]: f"RESET_{H}_N", K["VBUS_US"]: f"VBUS_US_SNS_{H}",
                 K["VBUS_DS"]: f"VBUS_DS_{H}"})
    part(U, HUB, "T1004625:QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm", f"{HUB} Hub {H}", nets, mpn=HUB, block=blk)
    res(s, "6.04k 1%", nets[QPIN["RREF_USB2"]], "GND", block=blk)
    res(s, "200 1%", nets[QPIN["RREF_SS"]], "GND", block=blk)
    res(s, "22k 1%", V33, nets[QPIN["RESETN"]], block=blk)
    cap(s, "1uF", nets[QPIN["RESETN"]], fp=C0402, block=blk)
    res(s, "10k 1%", vbus_us, nets[QPIN["VBUS_US"]], block=blk)
    res(s, "10k 1%", nets[QPIN["VBUS_US"]], "GND", block=blk)
    cap(s, "1uF 10V", vbus_us, block=blk)
    res(s, "0R", V5, nets[QPIN["VBUS_DS"]], block=blk)
    res(s, "0R DNP", nets[QPIN["VBUS_DS"]], "GND", block=blk, dnp=True)
    part(f"Y{hi}", "Crystal_GND24", "Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm", "26MHz CL8pF",
         {1: nets[QPIN["XTL_IN"]], 2: "GND", 3: nets[QPIN["XTL_OUT"]], 4: "GND"}, mpn="Murata XRCGE26M000FXA2AR0", block=blk)
    XTAL_CAPS[hi] = (cap(s, "6pF C0G", nets[QPIN["XTL_IN"]], block=blk), cap(s, "6pF C0G", nets[QPIN["XTL_OUT"]], block=blk))
    # ferrites + decoupling
    part(s("FB"), "FerriteBead", "Inductor_SMD:L_0805_2012Metric", "220R@100MHz", {1: V12, 2: V12C},
         mpn="Murata BLM21PG221SN1D", block=blk)
    part(s("FB"), "FerriteBead", "Inductor_SMD:L_0805_2012Metric", "220R@100MHz", {1: V33, 2: V33S},
         mpn="Murata BLM21PG221SN1D", block=blk)
    for key, (pins_, vals) in RAIL_PINS.items():
        for n_ in pins_:
            for v in vals:
                CAP_PIN[cap(s, v, nets[str(n_)], fp=C0201, block=blk)] = (U, str(n_))
    for rail, vals in ((V12, ["100nF", "1uF", "22uF", "100nF", "1uF", "22uF", "1uF"]), (V12C, ["1uF", "10uF"]),
                       (V33S, ["1uF", "10uF"]), (V33, ["1uF", "10uF", "10uF", "100nF", "10nF"])):
        for v in vals:
            cap(s, v, rail, fp=C0805 if v in ("22uF", "10uF") else C0402, block=blk)

    # input eFuse (auto-retry): UV 4.33 V, OV 5.84 V, ILIM 2.01 A typ
    e = f"U{2 + hi}"
    pins = {1: "GND", 3: "GND", 14: f"EF_{H}_EN", 15: f"EF_{H}_OVP", 16: "GND", 17: f"EF_{H}_ILIM", 18: f"EF_{H}_DVDT", 21: "GND"}
    pins.update({i: V5 for i in range(4, 9)})
    pins.update({i: "+5V_IN" for i in range(9, 14)})
    part(e, "TPS25940A-Q1", "Package_DFN_QFN:Texas_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm_EP1.6x2.6mm_ThermalVias",
         "TPS25940AQRVCRQ1", pins, mpn="TPS25940AQRVCRQ1", block=f"PWR{H}")
    res(s, "90.9k 1%", "+5V_IN", f"EF_{H}_EN", block=f"PWR{H}")
    res(s, "6.98k 1%", f"EF_{H}_EN", f"EF_{H}_OVP", block=f"PWR{H}")
    res(s, "20.0k 1%", f"EF_{H}_OVP", "GND", block=f"PWR{H}")
    cap(s, "22nF", f"EF_{H}_DVDT", block=f"PWR{H}")
    res(s, "44.2k 1%", f"EF_{H}_ILIM", "GND", block=f"PWR{H}")
    cap(s, "100nF 25V", "+5V_IN", block=f"PWR{H}")
    cap(s, "10uF 25V", "+5V_IN", fp=C0805, block=f"PWR{H}")
    cap(s, "22uF 10V", V5, fp=C0805, block=f"PWR{H}")
    # bucks (TPS62813-Q1, TI SLVSDU1K Table 9-2): 1.2 V and 3.3 V
    for ref, out, r1, r2, ncout, lref in (
            (f"U{4 + hi}", V12, "68k 1%", "68k 1%", ("22uF 10V", "22uF 10V", "10uF 10V"), f"L{hi}01"),
            (f"U{6 + hi}", V33, "88.7k 1%", "19.6k 1%", ("22uF 10V", "22uF 10V", "22uF 10V"), f"L{hi}02")):
        b = f"PWR{H}"
        part(ref, "TPS62813-Q1", "T1004625:Texas_RWY0009A_VQFN-HR-9_2x3mm_P0.5mm", "TPS62813QWRWYRQ1",
             {1: V5, 2: V5, 3: f"{ref}_SW", 4: "GND", 5: f"{ref}_FB", 6: f"{ref}_SS", 7: "GND", 8: V5},
             mpn="TPS62813QWRWYRQ1", block=b)
        cap(s, "22uF 10V", V5, fp=C0805, block=b)
        cap(s, "10nF", f"{ref}_SS", block=b)
        part(lref, "L", "Inductor_SMD:L_Coilcraft_XAL4030-XXX", "0.47uH", {1: f"{ref}_SW", 2: out},
             mpn="Coilcraft XEL4030-471MEB", block=b)
        for v in ncout:
            cap(s, v, out, fp=C0805, block=b)
        res(s, r1, out, f"{ref}_FB", block=b)
        res(s, r2, f"{ref}_FB", "GND", block=b)
        cap(s, "10pF C0G", out, f"{ref}_FB", block=b)

    # upstream port (UFP)
    j = hi
    s_u = Seq(j * 1000)
    usb_connector(j, s_u, vbus_us, f"USB-C Upstream {H} (Orin)", f"US{H}_DP", f"US{H}_DM", f"US{H}")
    mux(j, s_u, U, V5, V33, vbus_us, (f"US{H}_HTX_P", f"US{H}_HTX_N", f"US{H}_HRX_P", f"US{H}_HRX_N"), False, f"US{H}")
    esd(j, vbus_us, f"US{H}_DP", f"US{H}_DM", f"US{H}")

    # downstream ports (DFP)
    for p in ports:
        sp, blk_p = Seq(p * 1000), f"PORT{p}"
        vbus = f"VBUS_J{p}"
        usb_connector(p, sp, vbus, f"USB-C Cam0{p - 2}", f"DS{p}_DP", f"DS{p}_DM", blk_p)
        mux(p, sp, U, V5, V33, vbus, (f"DS{p}_HTX_P", f"DS{p}_HTX_N", f"DS{p}_HRX_P", f"DS{p}_HRX_N"), True, blk_p)
        esd(p, vbus, f"DS{p}_DP", f"DS{p}_DM", blk_p)
        part(f"UP{p}", "TPS2553-Q1", "Package_TO_SOT_SMD:SOT-23-6", "TPS2553QDBVRQ1",
             {1: V5, 2: "GND", 3: f"DS{p}_EN", 4: f"DS{p}_OVRCURR_N", 5: f"DS{p}_ILIM", 6: vbus},
             mpn="TPS2553QDBVRQ1", block=blk_p)
        part(f"UG{p}", "74LVC1G02", "Package_TO_SOT_SMD:SOT-23-5", "SN74LVC1G02BDBVRQ1",
             {1: f"J{p}_ID_N", 2: f"DS{p}_PWREN_N", 3: "GND", 4: f"DS{p}_EN", 5: V33}, mpn="SN74LVC1G02BDBVRQ1",
             block=blk_p)
        res(sp, "64.9k 1%", f"DS{p}_ILIM", "GND", block=blk_p)
        cap(sp, "100nF", V5, block=blk_p)
        part(sp("C"), "C_Polarized", "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D", "150uF 10V polymer",
             {1: vbus, 2: "GND"}, mpn="KEMET T598D157M010ATE045", block=blk_p)
        cap(sp, "100nF", vbus, block=blk_p)
        res(sp, "1.5k 1%", vbus, "GND", R0805, blk_p)
        cap(sp, "100nF", V33, block=blk_p)
        res(sp, "10k", V33, f"DS{p}_OVRCURR_N", block=blk_p)
        res(sp, "100k", f"DS{p}_EN", "GND", block=blk_p)
        res(sp, "10k", V33, f"DS{p}_PWREN_N", block=blk_p)

# ---------------------------------------------------------------- power input + sync
s = Seq(900)
MF = "Connector_Molex:Molex_Micro-Fit_3.0_43045-"
part("J9", "Conn_4", MF + "0412_2x02_P3.00mm_Vertical", "PWR 5.2V IN", {1: "+5V_IN", 2: "+5V_IN", 3: "GND", 4: "GND"},
     mpn="Molex 43045-0412", block="PWRIN")
part("D9", "D_TVS", "Diode_SMD:D_SMB", "SMBJ6.0A", {1: "+5V_IN", 2: "GND"}, mpn="SMBJ6.0A", block="PWRIN")
j10 = {}
for c in range(6):
    b = c * 3 + 1 + (1 if c >= 3 else 0)
    j10.update({b: "GND", b + 1: f"CAM{c + 1}_TRIG", b + 2: f"CAM{c + 1}_STROBE"})
j10.update({10: "GND", 20: "GND"})
part("J10", "Conn_20", MF + "2012_2x10_P3.00mm_Vertical", "SYNC 6x camera", j10, mpn="Molex 43045-2012", block="SYNC")
j11 = {1: "TRIG_IN", **{i + 1: f"RET{i}" for i in range(1, 7)}, **{i: "GND" for i in range(8, 15)}}
part("J11", "Conn_14", MF + "1412_2x07_P3.00mm_Vertical", "SYNC to Orin J30", j11, mpn="Molex 43045-1412", block="SYNC")
TSSOP = "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
a1 = {1: "GND", 19: "GND", 10: "GND", 20: "+3V3_A", 15: "GND", 17: "GND"}
for i, (a, y) in enumerate(((2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7)), 1):
    a1[a], a1[y] = "TRIG_IN", f"TRIG_Y{i}"
    res(s, "68 1%", f"TRIG_Y{i}", f"CAM{i}_TRIG", block="SYNC")
part("US1", "SN74LVC244A", TSSOP, "SN74LVC244AQPWRQ1", a1, mpn="SN74LVC244AQPWRQ1", block="SYNC")
a2 = {1: "GND", 19: "GND", 10: "GND", 20: "+3V3_A", 15: "GND", 17: "GND"}
for i, (a, y) in enumerate(((2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7)), 1):
    a2[a], a2[y] = f"CAM{i}_STROBE", f"RET_Y{i}"
    res(s, "100k", f"CAM{i}_STROBE", "GND", block="SYNC")
    res(s, "1k", f"RET_Y{i}", f"RET{i}", block="SYNC")
part("US2", "SN74LVC244A", TSSOP, "SN74LVC244AQPWRQ1", a2, mpn="SN74LVC244AQPWRQ1", block="SYNC")
res(s, "100k", "TRIG_IN", "GND", block="SYNC")
cap(s, "100nF", "+3V3_A", block="SYNC")
cap(s, "100nF", "+3V3_A", block="SYNC")

TESTPOINTS = ["+5V_IN", "+5V_A", "+5V_B", "+3V3_A", "+3V3_B", "+1V2_A", "+1V2_B"] + [f"VBUS_J{p}" for p in range(3, 9)] + \
    ["RESET_A_N", "RESET_B_N", "STRAP_A_I2C_CLK", "STRAP_A_I2C_DATA", "STRAP_B_I2C_CLK", "STRAP_B_I2C_DATA", "TRIG_IN"] + \
    [f"RET{i}" for i in range(1, 7)] + ["GND"] * 4
for _i, _net in enumerate(TESTPOINTS, 1):
    part(f"TP{_i}", "TP", "TestPoint:TestPoint_Pad_D1.0mm", _net, {1: _net}, block="TP")

# Rails that need a PWR_FLAG (driven through passives or from a connector).
FLAGS = ["+5V_IN", "GND"] + [f"{r}_{h}" for h in "AB" for r in ("+1V2", "+1V2C", "+3V3", "+3V3SS")]

# SuperSpeed differential pairs: (name, netP, netN)
SS_PAIRS = []
for _n in sorted({v[:-2] for p in PARTS.values() for v in p["pins"].values() if v and v.endswith("_P")}):
    SS_PAIRS.append((_n, _n + "_P", _n + "_N"))
for _j in range(1, 9):
    for _l in ("TX1", "TX2"):
        SS_PAIRS.append((f"J{_j}_{_l}_M", f"J{_j}_{_l}_P_M", f"J{_j}_{_l}_N_M"))

# P/N exchanges chosen by the pair router (USB 3 receivers correct SuperSpeed
# polarity, so either lane order is legal): [ref, pinP, pinN].
_routes = os.path.join(HERE, "routes.json")
SWAPS = json.load(open(_routes)).get("swaps", []) if os.path.exists(_routes) else []


def apply_swaps(swaps):
    for ref, a, b in swaps:
        if ref not in PARTS or PARTS[ref]["sym"] == "HD3SS3212":      # routes.json swaps name HD3SS3220 pins; the new part's are in mux()
            continue
        pins = PARTS[ref]["pins"]
        pins[a], pins[b] = pins[b], pins[a]


apply_swaps(SWAPS)


def nets():
    out = {}
    for ref, p in PARTS.items():
        for num, net in p["pins"].items():
            if net:
                out.setdefault(net, []).append((ref, num))
    return out


if __name__ == "__main__":
    n = nets()
    single = [k for k, v in n.items() if len(v) < 2]
    print("parts", len(PARTS), "nets", len(n), "single-pin nets", single, "ss pairs", len(SS_PAIRS))
