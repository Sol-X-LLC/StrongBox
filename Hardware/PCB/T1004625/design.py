"""T1004625 netlist: the single source for the schematic and the PCB.

Pin numbers come from the CYUSB3314 datasheet 001-73643 Rev.*U (ball map in
cyusb3314_ballmap.json) and the part datasheets listed in design-decisions.md.
"""
import json, os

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

BALLS = json.load(open(os.path.join(HERE, "cyusb3314_ballmap.json")))
BALLS = BALLS if isinstance(BALLS, list) else BALLS["balls"]
if isinstance(BALLS, dict):
    BALLS = list(BALLS.values())


def _ball_type(b):
    n, t = b["name"], b["type"]
    if b["ball"] in ("H2",):          # fed by a divider, not by a supply
        return "input"
    if b["ball"] == "G2":             # fed through a 0R link
        return "passive"
    return {"power_in": "power_in", "input": "input", "output": "output",
            "bidirectional": "bidirectional", "passive": "passive", "nc": "no_connect"}[t]


sym("CYUSB3314-BVXI", [(b["ball"], b["name"], _ball_type(b)) for b in BALLS])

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

sym("TPS2552", [(1, "IN", "power_in"), (2, "GND", "power_in"), (3, "EN#", "input"), (4, "FAULT#", "open_collector"),
                (5, "ILIM", "passive"), (6, "OUT", "power_out")])
sym("74LVC1G32", [(1, "A", "input"), (2, "B", "input"), (3, "GND", "power_in"), (4, "Y", "output"), (5, "VCC", "power_in")])
sym("TPS259251", [(1, "dVdT", "passive"), (2, "EN/UVLO", "input")] + [(i, "VIN", "power_in" if i == 3 else "passive") for i in (3, 4, 5)]
    + [(i, "OUT", "power_out" if i == 6 else "passive") for i in (6, 7, 8)]
    + [(9, "NC", "no_connect"), (10, "ILIM", "passive"), (11, "GND", "power_in")])
sym("AP63201", [(1, "FB", "input"), (2, "EN", "input"), (3, "VIN", "power_in"), (4, "GND", "power_in"),
                (5, "SW", "output"), (6, "BST", "passive")])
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


# Hub signal balls, per port (datasheet Table 4 / Fig.13).
US = dict(TXP="D1", TXM="C1", RXP="G1", RXM="F1", DP="A9", DM="A8")
DS = {1: dict(TXP="F8", TXM="E8", RXP="D10", RXM="C10", DP="C7", DM="C8", OVR="J8", PWREN="J7"),
      2: dict(TXP="H8", TXM="H7", RXP="F10", RXM="G10", DP="A6", DM="A5", OVR="B1", PWREN="B2"),
      3: dict(TXP="K7", TXM="K8", RXP="K10", RXM="J10", DP="C4", DM="C5", OVR="B7", PWREN="A1")}
DECOUPLE = {  # balls -> per-ball cap values (REPORT 5.2)
    "1V2": (["C9", "F9", "H1", "H10", "J2", "B10", "E1", "E10", "K3", "K9"], ["1nF", "10nF"]),
    "1V2X": (["A10"], ["10nF", "100nF"]),
    "1V2C": (["D4", "D6", "D8", "F5", "H3"], ["10nF", "100nF"]),
    "3V3SS": (["F3"], ["10nF", "100nF"]),
    "3V3": (["A4", "A7", "B6"], ["10nF", "100nF"]),
    "3V3IO": (["B4", "E7", "G6"], ["100nF"]),
}
CAP_BALL = {}  # cap ref -> (hub ref, ball), used for placement
MUX_CAP = {}   # cap ref -> (port, "33" | "5" | "bulk"), used for placement


# ---------------------------------------------------------------- USB ports
def usb_connector(j, s, vbus, label, hubdp, hubdm, blk):
    n = f"J{j}"
    pins = {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": vbus, "A9": vbus, "B4": vbus, "B9": vbus,
            "A5": f"{n}_CC1", "B5": f"{n}_CC2", "A6": hubdp, "B6": hubdp, "A7": hubdm, "B7": hubdm,
            "A2": f"{n}_TX1_P", "A3": f"{n}_TX1_N", "B2": f"{n}_TX2_P", "B3": f"{n}_TX2_N",
            "B11": f"{n}_RX1_P", "B10": f"{n}_RX1_N", "A11": f"{n}_RX2_P", "A10": f"{n}_RX2_N", "SH": f"{n}_SHIELD"}
    part(n, "USB_C_Receptacle", "Connector_USB:USB_C_Receptacle_Molex_105450-0101", label, pins,
         mpn="Molex 105450-0101", block=blk)
    res(s, "1M", f"{n}_SHIELD", "GND", R0603, blk)
    cap(s, "100nF 50V", f"{n}_SHIELD", fp=C0603, block=blk)
    cap(s, "10nF 50V", f"{n}_SHIELD", fp=C0603, block=blk)


def mux(j, s, hub, rail5, rail33, vbus, ssnets, dfp, blk):
    """HD3SS3220: hub side ssnets=(txp,txn,rxp,rxn); connector side J{j}_*."""
    u, n = f"UM{j}", f"J{j}"
    tx = {}
    for lane in ("TX1_P", "TX1_N", "TX2_P", "TX2_N"):
        tx[lane] = f"{n}_{lane}_M"
        cap(s, "100nF", tx[lane], f"{n}_{lane}", C0201, blk)
    pins = {1: f"{n}_CC2", 2: f"{n}_CC1", 4: f"{n}_PORT" if dfp else "GND", 5: f"{n}_VBUSDET",
            6: ssnets[0], 7: ssnets[1], 8: rail33, 9: ssnets[2], 10: ssnets[3], 11: f"{n}_DIR", 12: "GND", 13: "GND",
            14: f"{n}_RX1_N", 15: f"{n}_RX1_P", 16: tx["TX1_N"], 17: tx["TX1_P"],
            18: f"{n}_RX2_N", 19: f"{n}_RX2_P", 20: tx["TX2_N"], 21: tx["TX2_P"],
            27: f"{n}_ID_N" if dfp else None, 28: "GND", 29: "GND", 30: rail5, 31: "GND"}
    part(u, "HD3SS3220", "Package_DFN_QFN:Texas_RNH0030A_WQFN-30-1EP_2.5x4.5mm_P0.4mm_EP1.2x3.2mm",
         "HD3SS3220IRNHR", pins, mpn="HD3SS3220IRNHR", block=blk)
    res(s, "887k 0.5%", vbus, f"{n}_VBUSDET", block=blk)
    res(s, "200k", rail33, f"{n}_DIR", block=blk)
    MUX_CAP[cap(s, "100nF", rail33, block=blk)] = (j, "33")
    MUX_CAP[cap(s, "100nF", rail5, block=blk)] = (j, "5")
    if dfp:
        res(s, "4.7k", rail5, f"{n}_PORT", block=blk)
        res(s, "200k", rail33, f"{n}_ID_N", block=blk)
        MUX_CAP[cap(s, "22uF 10V", rail5, fp=C0805, block=blk)] = (j, "bulk")


# ---------------------------------------------------------------- per hub
for hi, H in enumerate(("A", "B"), 1):
    s = Seq(hi * 100)
    U, blk = f"U{hi}", f"HUB{H}"
    V12, V12C, V33, V33S, V5 = (f"+1V2_{H}", f"+1V2C_{H}", f"+3V3_{H}", f"+3V3SS_{H}", f"+5V_{H}")
    vbus_us = f"VBUS_US_{H}"
    nets = {}
    power = dict(AVDD12=V12, AVDD33=V33, VDD_IO=V33, GND="GND", VDD_EFUSE=V12C)
    for b in BALLS:
        nm, ball = b["name"], b["ball"]
        if nm == "DVDD12":
            nets[ball] = V12C if ball in DECOUPLE["1V2C"][0] else V12
        elif nm == "AVDD33":
            nets[ball] = V33S if ball == "F3" else V33
        elif nm in power:
            nets[ball] = power[nm]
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
    pull_up = ["G4", "H4", "K6", "F6", "G5", "F4", "B9", "D3"]
    pull_dn = ["D2", "J5", "C3", "C2", "E3", "E4"]
    for ball in pull_up:
        nets[ball] = f"STRAP_{H}_{ball}"
        res(s, "10k", V33, nets[ball], block=blk)
    for ball in pull_dn:
        nets[ball] = f"STRAP_{H}_{ball}"
        res(s, "10k", nets[ball], "GND", block=blk)
    nets.update(E2=f"RREF_USB2_{H}", H5=f"RREF_SS_{H}", E5=f"XTL_IN_{H}", E6=f"XTL_OUT_{H}",
                F7=f"RESET_{H}_N", H2=f"VBUS_US_SNS_{H}", G2=f"VBUS_DS_{H}")
    part(U, "CYUSB3314-BVXI", "T1004625:Infineon_VFBGA-100_6x6mm_P0.5mm", f"CYUSB3314-BVXI Hub {H}", nets,
         mpn="CYUSB3314-BVXI", block=blk)
    res(s, "6.04k 1%", nets["E2"], "GND", block=blk)
    res(s, "200 1%", nets["H5"], "GND", block=blk)
    res(s, "10k", V33, nets["F7"], block=blk)
    cap(s, "1.5uF", nets["F7"], fp=C0402, block=blk)
    res(s, "10k 1%", vbus_us, nets["H2"], block=blk)
    res(s, "10k 1%", nets["H2"], "GND", block=blk)
    cap(s, "1uF 10V", vbus_us, block=blk)
    res(s, "0R", V5, nets["G2"], block=blk)
    res(s, "0R DNP", nets["G2"], "GND", block=blk, dnp=True)
    part(f"Y{hi}", "Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "26MHz CL8pF 200uW",
         {1: nets["E5"], 2: "GND", 3: nets["E6"], 4: "GND"}, mpn="NDK NX3225GA-26.000M-STD-CRG-2", block=blk)
    cap(s, "6pF C0G", nets["E5"], block=blk)
    cap(s, "6pF C0G", nets["E6"], block=blk)
    # ferrites + decoupling
    part(s("FB"), "FerriteBead", "Inductor_SMD:L_0805_2012Metric", "220R@100MHz", {1: V12, 2: V12C},
         mpn="Murata BLM21PG221SN1D", block=blk)
    part(s("FB"), "FerriteBead", "Inductor_SMD:L_0805_2012Metric", "220R@100MHz", {1: V33, 2: V33S},
         mpn="Murata BLM21PG221SN1D", block=blk)
    for key, (balls, vals) in DECOUPLE.items():
        for ball in balls:
            for v in vals:
                CAP_BALL[cap(s, v, nets[ball], fp=C0201, block=blk)] = (U, ball)
    for rail, vals in ((V12, ["100nF", "1uF", "22uF", "100nF", "1uF", "22uF", "1uF"]), (V12C, ["1uF", "10uF"]),
                       (V33S, ["1uF", "10uF"]), (V33, ["1uF", "10uF", "10uF", "100nF", "10nF"])):
        for v in vals:
            cap(s, v, rail, fp=C0805 if v in ("22uF", "10uF") else C0402, block=blk)

    # input eFuse
    part(f"U{2 + hi}", "TPS259251", "Package_SON:VSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm", "TPS259251DRCR",
         {1: f"EF_{H}_DVDT", 2: f"EF_{H}_EN", 3: "+5V_IN", 4: "+5V_IN", 5: "+5V_IN", 6: V5, 7: V5, 8: V5,
          10: f"EF_{H}_ILIM", 11: "GND"}, mpn="TPS259251DRCR", block=f"PWR{H}")
    res(s, "1M 1%", "+5V_IN", f"EF_{H}_EN", block=f"PWR{H}")
    cap(s, "1nF", f"EF_{H}_DVDT", block=f"PWR{H}")
    res(s, "100k 1%", f"EF_{H}_ILIM", "GND", block=f"PWR{H}")
    cap(s, "100nF 25V", "+5V_IN", block=f"PWR{H}")
    cap(s, "10uF 25V", "+5V_IN", fp=C0805, block=f"PWR{H}")
    cap(s, "22uF 10V", V5, fp=C0805, block=f"PWR{H}")
    # bucks
    for ref, out, l, lfp, lmpn, r1 in (
            (f"U{4 + hi}", V12, "2.2uH", "Inductor_SMD:L_Coilcraft_XAL4020-XXX", "Coilcraft XAL4020-222ME", "30.9k 1%"),
            (f"U{6 + hi}", V33, "6.8uH", "Inductor_SMD:L_Coilcraft_XAL4030-XXX", "Coilcraft XAL4030-682ME", "196k 1%")):
        b = f"PWR{H}"
        part(ref, "AP63201", "Package_TO_SOT_SMD:TSOT-23-6", "AP63201WU-7",
             {1: f"{ref}_FB", 2: V5, 3: V5, 4: "GND", 5: f"{ref}_SW", 6: f"{ref}_BST"}, mpn="AP63201WU-7", block=b)
        cap(s, "10uF 25V", V5, fp=C0805, block=b)
        cap(s, "100nF", f"{ref}_BST", f"{ref}_SW", block=b)
        part(s("L"), "L", lfp, l, {1: f"{ref}_SW", 2: out}, mpn=lmpn, block=b)
        cap(s, "22uF 10V", out, fp=C0805, block=b)
        cap(s, "22uF 10V", out, fp=C0805, block=b)
        res(s, r1, out, f"{ref}_FB", block=b)
        res(s, "62k 1%", f"{ref}_FB", "GND", block=b)
        cap(s, "100pF C0G", out, f"{ref}_FB", block=b)

    # upstream port (UFP)
    j = hi
    s_u = Seq(j * 1000)
    usb_connector(j, s_u, vbus_us, f"USB-C Upstream {H} (Orin)", f"US{H}_DP", f"US{H}_DM", f"US{H}")
    mux(j, s_u, U, V5, V33, vbus_us, (f"US{H}_HTX_P", f"US{H}_HTX_N", f"US{H}_HRX_P", f"US{H}_HRX_N"), False, f"US{H}")

    # downstream ports (DFP)
    for p in ports:
        sp, blk_p = Seq(p * 1000), f"PORT{p}"
        vbus = f"VBUS_J{p}"
        usb_connector(p, sp, vbus, f"USB-C Cam0{p - 2}", f"DS{p}_DP", f"DS{p}_DM", blk_p)
        mux(p, sp, U, V5, V33, vbus, (f"DS{p}_HTX_P", f"DS{p}_HTX_N", f"DS{p}_HRX_P", f"DS{p}_HRX_N"), True, blk_p)
        part(f"UP{p}", "TPS2552", "Package_TO_SOT_SMD:SOT-23-6", "TPS2552DBVR",
             {1: V5, 2: "GND", 3: f"DS{p}_EN_N", 4: f"DS{p}_OVRCURR_N", 5: f"DS{p}_ILIM", 6: vbus},
             mpn="TPS2552DBVR", block=blk_p)
        part(f"UG{p}", "74LVC1G32", "Package_TO_SOT_SMD:SOT-23-5", "SN74LVC1G32DBVR",
             {1: f"J{p}_ID_N", 2: f"DS{p}_PWREN_N", 3: "GND", 4: f"DS{p}_EN_N", 5: V33}, mpn="SN74LVC1G32DBVR",
             block=blk_p)
        res(sp, "24.9k 1%", f"DS{p}_ILIM", "GND", block=blk_p)
        cap(sp, "100nF", V5, block=blk_p)
        part(sp("C"), "C_Polarized", "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D", "150uF 10V polymer",
             {1: vbus, 2: "GND"}, mpn="KEMET T520D157M010ATE055", block=blk_p)
        cap(sp, "100nF", vbus, block=blk_p)
        res(sp, "1.5k 1%", vbus, "GND", R0805, blk_p)
        cap(sp, "100nF", V33, block=blk_p)
        res(sp, "10k", V33, f"DS{p}_OVRCURR_N", block=blk_p)
        res(sp, "100k", V5, f"DS{p}_EN_N", block=blk_p)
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
part("US1", "SN74LVC244A", TSSOP, "SN74LVC244APW", a1, mpn="SN74LVC244APWR", block="SYNC")
a2 = {1: "GND", 19: "GND", 10: "GND", 20: "+3V3_A", 15: "GND", 17: "GND"}
for i, (a, y) in enumerate(((2, 18), (4, 16), (6, 14), (8, 12), (11, 9), (13, 7)), 1):
    a2[a], a2[y] = f"CAM{i}_STROBE", f"RET_Y{i}"
    res(s, "100k", f"CAM{i}_STROBE", "GND", block="SYNC")
    res(s, "1k", f"RET_Y{i}", f"RET{i}", block="SYNC")
part("US2", "SN74LVC244A", TSSOP, "SN74LVC244APW", a2, mpn="SN74LVC244APWR", block="SYNC")
res(s, "100k", "TRIG_IN", "GND", block="SYNC")
cap(s, "100nF", "+3V3_A", block="SYNC")
cap(s, "100nF", "+3V3_A", block="SYNC")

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
