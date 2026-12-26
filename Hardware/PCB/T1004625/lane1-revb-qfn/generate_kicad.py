#!/usr/bin/env python3
"""T1004625 generator, rev B (KiCad 10.0.9).  Deterministic: uuid5 everywhere, sorted output.

Step 1 (plain python3):   python3 generate_kicad.py sch      -> .kicad_sch, .kicad_sym, sym/fp-lib-table, .kicad_pro, footprints
Step 2 (kicad-cli):        kicad-cli sch export netlist --format kicadxml -o build/netlist.xml T1004625-Orin-Camera-Connection.kicad_sch
Step 3 (KiCad python):     python3 generate_kicad.py pcb      -> placed, unrouted .kicad_pcb (zones, stitching vias)
Step 4 (KiCad python+java): python3 route_board.py            -> Specctra DSN -> freerouting -> SES import -> zone fill

Sources for every part/pin are in PARTS below and in parts-sources.md.  Hub = CYUSB3314-88LTXI (88-QFN), because
datasheet 001-73643 Rev *W (2026-08-13) removes the CYUSB3314-BVXI BGA (see Notes.md).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kicad_writer import Symbol, Schematic, write_symbol_lib, G  # noqa: E402
import fp_writer  # noqa: E402

PROJECT = "T1004625-Orin-Camera-Connection"
DATE = "2026-12-25"
REV = "B-PRELIM"


def P(num, name, typ, side):
    return dict(num=str(num), name=name, type=typ, side=side)


# ----------------------------------------------------------------------------------------------
# Part library (pin numbers/names from the cited datasheets; footprints = KiCad 10 stock unless T1004625:)
# ----------------------------------------------------------------------------------------------
HUB_PINS = json.load(open(os.path.join(HERE, "cyusb3314_88qfn_pins.json")))["pins"]
_PWR = {"AVDD12", "DVDD12", "AVDD33", "VDD_IO", "VDD_EFUSE"}
_GND = {"GND", "EPAD_GND"}
_OUT = {"US_TXP", "US_TXM", "SUSPEND"} | {f"DS{i}_TX{s}" for i in range(1, 5) for s in "PM"}
_IN = {"US_RXP", "US_RXM", "RESETN", "MODE_SEL[0]", "MODE_SEL[1]", "RESERVED1", "US_OVRCURR"} | \
      {f"DS{i}_RX{s}" for i in range(1, 5) for s in "PM"} | {f"DS{i}_OVRCURR" for i in range(1, 5)}


def hub_symbol():
    pins = []
    for num, name in sorted(HUB_PINS.items(), key=lambda kv: int(kv[0])):
        if name in _PWR or name in ("VBUS_US", "VBUS_DS"):
            t = "power_in"
        elif name in _GND:
            t = "power_in"
        elif name in _OUT:
            t = "output"
        elif name in _IN:
            t = "input"
        elif name in ("XTL_IN", "XTL_OUT", "RREF_USB2", "RREF_SS"):
            t = "passive"
        else:
            t = "bidirectional"
        pins.append(P(num, name if name != "EPAD_GND" else "EPAD", t, "L" if int(num) <= 44 else "R"))
    return Symbol("CYUSB3314-88LTXI", pins, "U", fp_writer.qfn88_name(),
                  "https://www.infineon.com/assets/row/public/documents/30/49/infineon-hx3-usb-3-0-hub-consumer-industrial-datasheet-en.pdf",
                  "EZ-USB HX3 4-port USB 3.2 Gen1 hub, 88-QFN, 001-73643 Rev *W Table 4")


SYMS = {}


def sym(name, pins, ref, fp, ds="", desc=""):
    SYMS[name] = Symbol(name, pins, ref, fp, ds, desc)
    return SYMS[name]


def build_library():
    SYMS["CYUSB3314-88LTXI"] = hub_symbol()
    sym("R", [P(1, "~", "passive", "L"), P(2, "~", "passive", "R")], "R", "Resistor_SMD:R_0402_1005Metric")
    sym("C", [P(1, "~", "passive", "L"), P(2, "~", "passive", "R")], "C", "Capacitor_SMD:C_0402_1005Metric")
    sym("C_0805", [P(1, "~", "passive", "L"), P(2, "~", "passive", "R")], "C", "Capacitor_SMD:C_0805_2012Metric")
    sym("C_POLY_7343", [P(1, "+", "passive", "L"), P(2, "-", "passive", "R")], "C", "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D",
        desc="150uF 10V polymer tantalum (no liquid electrolyte: vacuum)")
    sym("FB", [P(1, "~", "passive", "L"), P(2, "~", "passive", "R")], "FB", "Inductor_SMD:L_0603_1608Metric", desc="ferrite bead, AN91378 Fig.2 isolation")
    sym("L", [P(1, "~", "passive", "L"), P(2, "~", "passive", "R")], "L", "Inductor_SMD:L_1210_3225Metric", desc="0.47uH buck inductor (SLVSDU1K)")
    sym("XTAL_26M", [P(1, "X1", "passive", "L"), P(2, "GND", "passive", "R"), P(3, "X2", "passive", "R"), P(4, "GND", "passive", "L")], "Y",
        "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", desc="26 MHz +/-150ppm fundamental, CL 10pF (001-73643 p.24, AN91378 p.6)")
    sym("TPS25940-Q1", [P(1, "DEVSLP", "input", "L"), P(2, "PGOOD", "open_collector", "R"), P(3, "PGTH", "input", "L"),
                        *[P(n, "OUT", "power_out" if n == 4 else "passive", "R") for n in range(4, 9)], *[P(n, "IN", "power_in", "L") for n in range(9, 14)],
                        P(14, "EN/UVLO", "input", "L"), P(15, "OVP", "input", "L"), P(16, "GND", "power_in", "L"), P(17, "ILIM", "passive", "R"),
                        P(18, "dVdT", "passive", "R"), P(19, "IMON", "passive", "R"), P(20, "~{FLT}", "open_collector", "R"), P(21, "EP", "power_in", "L")],
        "U", "Package_DFN_QFN:Texas_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm_EP1.6x2.6mm_ThermalVias",
        "https://www.ti.com/lit/ds/symlink/tps25940-q1.pdf", "TPS25940LQRVCRQ1 eFuse, SLVSDJ0E p.3-4")
    sym("TPS62813-Q1", [P(1, "MODE/SYNC", "input", "L"), P(2, "VIN", "power_in", "L"), P(3, "SW", "power_out", "R"), P(4, "GND", "power_in", "L"),
                        P(5, "FB", "input", "R"), P(6, "SS/TR", "passive", "R"), P(7, "COMP/FSET", "passive", "L"), P(8, "EN", "input", "L"),
                        P(9, "PG", "open_collector", "R")],
        "U", fp_writer.rwy9_name(), "https://www.ti.com/lit/ds/symlink/tps62813-q1.pdf", "TPS62813QWRWYRQ1 buck, SLVSDU1K p.3")
    sym("TPS2553-Q1", [P(1, "IN", "power_in", "L"), P(2, "GND", "power_in", "L"), P(3, "EN", "input", "L"), P(4, "~{FAULT}", "open_collector", "R"),
                       P(5, "ILIM", "passive", "R"), P(6, "OUT", "power_out", "R")],
        "U", "Package_TO_SOT_SMD:SOT-23-6", "https://www.ti.com/lit/ds/symlink/tps2553-q1.pdf", "TPS2553QDBVRQ1 per-port switch, SLVSBD0B p.3")
    sym("SN74LVC1G02-Q1", [P(1, "A", "input", "L"), P(2, "B", "input", "L"), P(3, "GND", "power_in", "L"), P(4, "Y", "output", "R"),
                           P(5, "VCC", "power_in", "R")],
        "U", "Package_TO_SOT_SMD:SOT-23-5", "https://www.ti.com/lit/ds/symlink/sn74lvc1g02-q1.pdf",
        "2-in NOR, DBV pinout per KiCad 74xGxx:74LVC1G02 (TI -Q1 datasheet fetch blocked)")
    sym("SN74LVC244A-Q1", [P(1, "~{1OE}", "input", "L"), P(2, "1A1", "input", "L"), P(3, "2Y4", "tri_state", "R"), P(4, "1A2", "input", "L"),
                           P(5, "2Y3", "tri_state", "R"), P(6, "1A3", "input", "L"), P(7, "2Y2", "tri_state", "R"), P(8, "1A4", "input", "L"),
                           P(9, "2Y1", "tri_state", "R"), P(10, "GND", "power_in", "L"), P(11, "2A1", "input", "L"), P(12, "1Y4", "tri_state", "R"),
                           P(13, "2A2", "input", "L"), P(14, "1Y3", "tri_state", "R"), P(15, "2A3", "input", "L"), P(16, "1Y2", "tri_state", "R"),
                           P(17, "2A4", "input", "L"), P(18, "1Y1", "tri_state", "R"), P(19, "~{2OE}", "input", "L"), P(20, "VCC", "power_in", "R")],
        "U", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "https://www.ti.com/lit/ds/symlink/sn74lvc244a-q1.pdf", "SN74LVC244AQPWRQ1, SCAS790D p.4")
    sym("HD3SS3220", [P(1, "CC2", "bidirectional", "R"), P(2, "CC1", "bidirectional", "R"), P(3, "CURRENT_MODE", "input", "L"),
                      P(4, "PORT", "input", "L"), P(5, "VBUS_DET", "input", "L"), P(6, "TXp", "passive", "L"), P(7, "TXn", "passive", "L"),
                      P(8, "VCC33", "power_in", "L"), P(9, "RXp", "passive", "L"), P(10, "RXn", "passive", "L"), P(11, "DIR", "open_collector", "L"),
                      P(12, "~{ENn_MUX}", "input", "L"), P(13, "GND", "power_in", "L"), P(14, "RX1n", "passive", "R"), P(15, "RX1p", "passive", "R"),
                      P(16, "TX1n", "passive", "R"), P(17, "TX1p", "passive", "R"), P(18, "RX2n", "passive", "R"), P(19, "RX2p", "passive", "R"),
                      P(20, "TX2n", "passive", "R"), P(21, "TX2p", "passive", "R"), P(22, "ADDR", "input", "L"), P(23, "~{INT}_OUT3", "open_collector", "R"),
                      P(24, "~{VCONN_FAULT}", "open_collector", "R"), P(25, "SDA_OUT1", "bidirectional", "R"), P(26, "SCL_OUT2", "bidirectional", "R"),
                      P(27, "~{ID}", "open_collector", "R"), P(28, "GND", "power_in", "L"), P(29, "~{ENn_CC}", "input", "L"),
                      P(30, "VDD5", "power_in", "L"), P(31, "EP", "power_in", "L")],
        "U", "Package_DFN_QFN:Texas_RNH0030A_WQFN-30-1EP_2.5x4.5mm_P0.4mm_EP1.2x3.2mm_ThermalVias",
        "https://www.ti.com/lit/ds/symlink/hd3ss3220.pdf", "HD3SS3220IRNHR Type-C CC + SS 2:1 mux, SLLSES1E p.3-4")
    usb = [P("A1", "GND", "passive", "L"), P("A12", "GND", "passive", "L"), P("B1", "GND", "passive", "L"), P("B12", "GND", "passive", "L"),
           P("A4", "VBUS", "passive", "L"), P("A9", "VBUS", "passive", "L"), P("B4", "VBUS", "passive", "L"), P("B9", "VBUS", "passive", "L"),
           P("A5", "CC1", "bidirectional", "L"), P("B5", "CC2", "bidirectional", "L"), P("A6", "D+", "bidirectional", "L"), P("B6", "D+", "bidirectional", "L"),
           P("A7", "D-", "bidirectional", "L"), P("B7", "D-", "bidirectional", "L"), P("A8", "SBU1", "passive", "L"), P("B8", "SBU2", "passive", "L"),
           P("A2", "TX1+", "passive", "R"), P("A3", "TX1-", "passive", "R"), P("B2", "TX2+", "passive", "R"), P("B3", "TX2-", "passive", "R"),
           P("B11", "RX1+", "passive", "R"), P("B10", "RX1-", "passive", "R"), P("A11", "RX2+", "passive", "R"), P("A10", "RX2-", "passive", "R"),
           P("SH", "SHIELD", "passive", "R")]
    sym("USB_C_24P", usb, "J", "Connector_USB:USB_C_Receptacle_Molex_105450-0101",
        desc="USB-C 24-pin receptacle (Type-C R2.0 Table 3-4 pinout) + 2x M2 screw-lock holes 15.00mm (Locking Spec Fig 3-4); exact screw-lock PN UNVERIFIED")
    sym("MEGAFIT_2x2", [P(1, "+5V_1", "passive", "L"), P(2, "+5V_2", "passive", "L"), P(3, "GND_1", "passive", "L"), P(4, "GND_2", "passive", "L")],
        "J", "Connector_Molex:Molex_Mega-Fit_76829-0004_2x02_P5.70mm_Vertical", desc="Molex Mega-Fit 76829-0004, pins 1,2 +5V / 3,4 GND")
    sym("DATAMATE_2x10", [P(n, f"P{n}", "passive", "L" if n <= 10 else "R") for n in range(1, 21)] + [P("MH", "SHELL", "passive", "R")],
        "J", fp_writer.datamate_name(20), desc="Harwin Datamate J-Tek M80-5102042 2x10 2.00mm, jackscrews (DRG M80-510XXXX iss.4)")
    sym("DATAMATE_2x5", [P(n, f"P{n}", "passive", "L" if n <= 5 else "R") for n in range(1, 11)] + [P("MH", "SHELL", "passive", "R")],
        "J", fp_writer.datamate_name(10), desc="Harwin Datamate J-Tek M80-5101042 2x5 2.00mm (PN derived from order-code rule)")
    sym("MOUNT_M2", [P(1, "MH", "passive", "L")], "H", "T1004625:MountingHole_M2_2.2mm_Pad3.0mm", desc="M2 screw-lock / mounting hole, plated, GND")
    SYMS["PWR_FLAG"] = Symbol("PWR_FLAG", [P(1, "pwr", "power_out", "L")], power_flag=True)


# ----------------------------------------------------------------------------------------------
# Netlist construction
# ----------------------------------------------------------------------------------------------
class Design:
    def __init__(self):
        self.parts = []  # (ref, symname, value, pinnets, group)
        self.counters = {}
        # explicitly-assigned designators (hubs, eFuses, connectors) are reserved before any auto-numbering
        self.used = {"U1", "U2", "U3", "U4", "J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "J17"}

    def ref(self, prefix):
        while True:
            self.counters[prefix] = self.counters.get(prefix, 0) + 1
            r = f"{prefix}{self.counters[prefix]}"
            if r not in self.used:
                self.used.add(r)
                return r

    def add(self, symname, value, pinnets, group, ref=None):
        s = SYMS[symname]
        r = ref or self.ref(s.ref_prefix)
        assert all(p["ref"] != r for p in self.parts), f"duplicate designator {r}"
        full = {p["num"]: pinnets.get(p["num"], pinnets.get(p["name"], None)) for p in s.pins}
        self.parts.append(dict(ref=r, sym=symname, value=value, pins=full, group=group))
        return r

    def R(self, val, a, b, group):
        return self.add("R", val, {"1": a, "2": b}, group)

    def C(self, val, a, b="GND", group="", big=False):
        return self.add("C_0805" if big else "C", val, {"1": a, "2": b}, group)


def build_design():
    d = Design()
    # --- J9 power in, Mega-Fit, pins 1,2 = +5V; 3,4 = GND (harness.json J9_P5V_1/2, GND_1/2)
    d.add("MEGAFIT_2x2", "Mega-Fit 76829-0004 5V IN", {"1": "VIN_5V", "2": "VIN_5V", "3": "GND", "4": "GND"}, "PWR", ref="J9")
    d.C("10uF 10V X7R", "VIN_5V", group="PWR", big=True)
    d.C("10uF 10V X7R", "VIN_5V", group="PWR", big=True)
    for h, hub_ref, us_ref, ds_refs in (("A", "U1", "J1", ["J3", "J4", "J5"]), ("B", "U2", "J2", ["J6", "J7", "J8"])):
        g = "HUB" + h
        v5, v33, v33s, v12, v12s, v12x = f"5V_{h}", f"3V3_{h}", f"3V3S_{h}", f"1V2_{h}", f"1V2S_{h}", f"1V2X_{h}"
        # ---- eFuse TPS25940-Q1 (lane D: RILIM 59.0k -> 1.39-1.63 A; dVdT 22nF; UV/OV 90.9k/6.98k/20.0k -> 4.33/5.84 V)
        en, ovp = f"EFUSE_EN_{h}", f"EFUSE_OVP_{h}"
        d.add("TPS25940-Q1", "TPS25940LQRVCRQ1 1.5A", {"1": "GND", "2": None, "3": "GND", **{str(n): v5 for n in range(4, 9)},
                                                     **{str(n): "VIN_5V" for n in range(9, 14)}, "14": en, "15": ovp, "16": "GND",
                                                     "17": f"EFUSE_ILIM_{h}", "18": f"EFUSE_DVDT_{h}", "19": f"EFUSE_IMON_{h}", "20": None, "21": "GND"},
              g + "_PWR", ref="U" + ("3" if h == "A" else "4"))
        gp = g + "_PWR"
        d.R("90.9k 1%", "VIN_5V", en, gp)
        d.R("6.98k 1%", en, ovp, gp)
        d.R("20.0k 1%", ovp, "GND", gp)
        d.R("59.0k 1%", f"EFUSE_ILIM_{h}", "GND", gp)
        d.R("10k 1%", f"EFUSE_IMON_{h}", "GND", gp)
        d.C("22nF", f"EFUSE_DVDT_{h}", group=gp)
        d.C("1uF", "VIN_5V", group=gp)
        d.C("22uF 10V", v5, group=gp, big=True)
        # ---- bucks TPS62813-Q1: 3.3 V (150k/33.2k) and 1.2 V (100k/100k), L=0.47uH (lane D design-calcs; SLVSDU1K)
        for vout, rt, rb, tag in ((v33, "150k 1%", "33.2k 1%", "3V3"), (v12, "100k 1%", "100k 1%", "1V2")):
            sw, fb, ss = f"SW{tag}_{h}", f"FB{tag}_{h}", f"SS{tag}_{h}"
            d.add("TPS62813-Q1", f"TPS62813QWRWYRQ1 {tag}", {"1": "GND", "2": v5, "3": sw, "4": "GND", "5": fb, "6": ss, "7": "GND",
                                                             "8": f"BUCK_EN_{h}", "9": None}, gp)
            d.add("L", "0.47uH", {"1": sw, "2": vout}, gp)
            d.R(rt, vout, fb, gp)
            d.R(rb, fb, "GND", gp)
            d.C("4.7nF", ss, group=gp)
            d.C("10uF 10V", v5, group=gp, big=True)
            d.C("22uF 6.3V", vout, group=gp, big=True)
            d.C("22uF 6.3V", vout, group=gp, big=True)
        d.R("100k", v5, f"BUCK_EN_{h}", gp)
        # ---- ferrite-bead isolated analog rails (AN91378 Rev *B Fig.2 note: required for compliance)
        d.add("FB", "FB 600R@100MHz", {"1": v33, "2": v33s}, gp)
        d.add("FB", "FB 600R@100MHz", {"1": v12, "2": v12s}, gp)
        d.add("FB", "FB 600R@100MHz", {"1": v12, "2": v12x}, gp)
        # ---- hub pins
        pn = {}
        for num, name in HUB_PINS.items():
            n = int(num)
            if name in ("GND", "EPAD_GND"):
                pn[num] = "GND"
            elif name == "AVDD12":
                pn[num] = v12x if n == 67 else v12s
            elif name == "DVDD12":
                pn[num] = v12 if n in (8, 33, 83) else v12s
            elif name == "VDD_EFUSE":
                pn[num] = v12
            elif name == "AVDD33":
                pn[num] = v33s if n == 9 else v33
            elif name == "VDD_IO":
                pn[num] = v33
        p = f"{h}"
        pn.update({"7": f"RREF_USB2_{p}", "32": f"RREF_SS_{p}", "68": f"XO_{p}", "69": f"XI_{p}", "37": f"RESETN_{p}",
                   "28": f"MODESEL0_{p}", "29": f"MODESEL1_{p}", "27": f"RSVD1_{p}", "39": f"US_OC_{p}", "26": f"DS4LED_{p}",
                   "40": f"SCL_{p}", "41": f"SDA_{p}", "22": f"VBUS_US_{p}", "23": v5, "35": f"DS4_PWREN_{p}", "36": f"DS4_OC_{p}",
                   "11": f"US_TXP_HUB_{p}", "10": f"US_TXM_HUB_{p}", "14": f"US_RXP_{p}", "13": f"US_RXM_{p}", "71": f"US_DP_{p}", "72": f"US_DM_{p}"})
        ds_pins = {1: dict(TXP=57, TXM=58, RXP=61, RXM=60, DP=74, DM=73, OC=42, EN=38),
                   2: dict(TXP=51, TXM=52, RXP=55, RXM=54, DP=76, DM=77, OC=1, EN=86),
                   3: dict(TXP=48, TXM=49, RXP=45, RXM=46, DP=79, DM=78, OC=65, EN=87)}
        for i, m in ds_pins.items():
            q = f"{h}{i}"
            pn.update({str(m["TXP"]): f"DS{q}_TXP_HUB", str(m["TXM"]): f"DS{q}_TXM_HUB", str(m["RXP"]): f"DS{q}_RXP",
                       str(m["RXM"]): f"DS{q}_RXM", str(m["DP"]): f"DS{q}_DP", str(m["DM"]): f"DS{q}_DM",
                       str(m["OC"]): f"OC_{q}", str(m["EN"]): f"PWREN_{q}"})
        # unused: DS4 SS/HS (16,17,19,20,81,82), US_PWREN 31 (float: no pin-strap), LED/strap pins, SUSPEND 25 -> no_connect
        for num in ("16", "17", "19", "20", "81", "82", "31", "25", "2", "3", "4", "5", "6", "84", "85", "63", "64", "30", "43"):
            pn[num] = None
        d.add("CYUSB3314-88LTXI", "CYUSB3314-88LTXI", pn, g, ref=hub_ref)
        # hub support (001-73643 Rev *T/W Table 4, p.24; AN91378 Rev *B)
        d.R("6.04k 1%", f"RREF_USB2_{p}", "GND", g)
        d.R("200R 1%", f"RREF_SS_{p}", "GND", g)
        d.add("XTAL_26M", "26MHz 10pF +/-150ppm", {"1": f"XI_{p}", "3": f"XO_{p}", "2": "GND", "4": "GND"}, g)
        d.C("10pF C0G", f"XI_{p}", group=g)
        d.C("10pF C0G", f"XO_{p}", group=g)
        d.R("10k", v33, f"RESETN_{p}", g)
        d.C("1.5uF", f"RESETN_{p}", group=g)
        for net in (f"MODESEL0_{p}", f"MODESEL1_{p}", f"RSVD1_{p}", f"US_OC_{p}", f"DS4LED_{p}", f"SCL_{p}", f"SDA_{p}",
                    f"DS4_PWREN_{p}", f"DS4_OC_{p}"):
            d.R("10k", v33, net, g)
        # decoupling per AN91378 Rev *B Table 4 (88-QFN): per-pin caps + group bulk
        groups = [([15, 21, 44, 56, 62], v12s, ["0.1uF", "1uF", "22uF"], ["1nF", "10nF"]),
                  ([12, 18, 47, 53, 59], v12s, ["0.1uF", "1uF", "22uF"], ["1nF", "10nF"]),
                  ([67], v12x, ["1uF"], ["10nF", "0.1uF"]),
                  ([8, 24, 33, 83], v12, ["1uF", "10uF"], ["10nF", "0.1uF"]),
                  ([70, 75, 80], v33, ["1uF", "10uF"], ["10nF", "0.1uF"]),
                  ([9], v33s, ["1uF", "10uF"], ["10nF", "0.1uF"]),
                  ([34, 66, 88], v33, ["10uF"], ["10nF", "0.1uF"])]
        for pins, net, bulk, per in groups:
            for b in bulk:
                d.C(b, net, group=g + "_DEC", big=b in ("22uF", "10uF"))
            for _ in pins:
                for c in per:
                    d.C(c, net, group=g + "_DEC")
        # VBUS_US: detection only (USB device side: no bulk), 1uF
        d.C("1uF", f"VBUS_US_{p}", group=g + "_US")
        # ---- upstream USB-C (UFP) + HD3SS3220 in UFP mode (PORT=L, GPIO mode ADDR=NC)
        mux_port(d, g + "_US", us_ref, f"US{p}", ufp=True, v5=v5, v33=v33, vbus=f"VBUS_US_{p}",
                 tx_hub=(f"US_TXP_HUB_{p}", f"US_TXM_HUB_{p}"), rx_hub=(f"US_RXP_{p}", f"US_RXM_{p}"),
                 dp=f"US_DP_{p}", dm=f"US_DM_{p}")
        # ---- downstream ports
        for i, jref in enumerate(ds_refs, 1):
            q = f"{h}{i}"
            vb = f"VBUS_{q}"
            mux_port(d, g + f"_DS{i}", jref, f"DS{q}", ufp=False, v5=v5, v33=v33, vbus=vb,
                     tx_hub=(f"DS{q}_TXP_HUB", f"DS{q}_TXM_HUB"), rx_hub=(f"DS{q}_RXP", f"DS{q}_RXM"),
                     dp=f"DS{q}_DP", dm=f"DS{q}_DM")
            gg = g + f"_DS{i}"
            # VBUS gate: EN = NOR(PWREN#, ID#)  (HX3 default active-LOW PWREN/OVRCURR; TPS2553-Q1 EN active-HIGH, FAULT# active-LOW)
            d.add("SN74LVC1G02-Q1", "SN74LVC1G02QDBVRQ1", {"1": f"PWREN_{q}", "2": f"ID_{q}", "3": "GND", "4": f"SWEN_{q}", "5": v33}, gg)
            d.C("0.1uF", v33, group=gg)
            d.R("10k", v33, f"PWREN_{q}", gg)   # AN91378 p.7: 10k pull on PWREN (off while tristated)
            d.R("10k", v33, f"OC_{q}", gg)      # AN91378 p.7: 10k pull-up on open-drain FAULT#
            d.R("10k", v33, f"ID_{q}", gg)
            d.add("TPS2553-Q1", "TPS2553QDBVRQ1 0.36-0.46A", {"1": v5, "2": "GND", "3": f"SWEN_{q}", "4": f"OC_{q}", "5": f"ILIM_{q}", "6": vb}, gg)
            d.R("64.9k 1%", f"ILIM_{q}", "GND", gg)
            d.C("1uF", v5, group=gg)
            d.add("C_POLY_7343", "150uF 10V polymer", {"1": vb, "2": "GND"}, gg)
            d.C("0.1uF", vb, group=gg)
    # ---- sync: J17 (from Orin) -> SN74LVC244A-Q1 -> J10 (to cameras); strobes back.  Pin order = harness.json v1.3 cavity order.
    j10 = {}
    for k in range(6):
        j10[str(3 * k + 1)] = f"TRIG{k + 1}_OUT"
        j10[str(3 * k + 2)] = f"STROBE{k + 1}_IN"
        j10[str(3 * k + 3)] = "GND"
    j10["19"] = "GND"     # SHIELD_DRAIN
    j10["20"] = None      # SPARE
    j10["MH"] = "GND"
    d.add("DATAMATE_2x10", "Datamate J-Tek M80-5102042 SYNC DIST", j10, "SYNC", ref="J10")
    d.add("DATAMATE_2x5", "Datamate J-Tek M80-5101042 SYNC IN", {"1": "TRIG_IN", "2": "STROBE1_OUT", "3": "STROBE2_OUT", "4": "STROBE3_OUT",
                                                                 "5": "STROBE4_OUT", "6": "STROBE5_OUT", "7": "STROBE6_OUT", "8": "GND",
                                                                 "9": "GND", "10": "GND", "MH": "GND"}, "SYNC", ref="J17")
    d.R("10k", "TRIG_IN", "GND", "SYNC")
    for h, cams in (("A", (1, 2, 3)), ("B", (4, 5, 6))):
        v33 = f"3V3_{h}"
        # trigger buffer: 1A1..1A3 <- TRIG_IN (fan-out), 1Y1..1Y3 -> series 33R -> TRIGn_OUT
        tp = {"1": "GND", "19": "GND", "10": "GND", "20": v33, "2": "TRIG_IN", "4": "TRIG_IN", "6": "TRIG_IN", "8": "GND",
              "11": "GND", "13": "GND", "15": "GND", "17": "GND", "18": f"TRIG{cams[0]}_Y", "16": f"TRIG{cams[1]}_Y", "14": f"TRIG{cams[2]}_Y",
              "12": None, "9": None, "7": None, "5": None, "3": None}
        d.add("SN74LVC244A-Q1", "SN74LVC244AQPWRQ1 TRIG", tp, "SYNC_" + h)
        d.C("0.1uF", v33, group="SYNC_" + h)
        for c in cams:
            d.R("33R", f"TRIG{c}_Y", f"TRIG{c}_OUT", "SYNC_" + h)
        # strobe buffer: 1A1..1A3 <- STROBEn_IN (10k pull-up: camera output type UNVERIFIED), 1Yx -> 33R -> STROBEn_OUT
        sp = {"1": "GND", "19": "GND", "10": "GND", "20": v33, "2": f"STROBE{cams[0]}_IN", "4": f"STROBE{cams[1]}_IN", "6": f"STROBE{cams[2]}_IN",
              "8": "GND", "11": "GND", "13": "GND", "15": "GND", "17": "GND", "18": f"STROBE{cams[0]}_Y", "16": f"STROBE{cams[1]}_Y",
              "14": f"STROBE{cams[2]}_Y", "12": None, "9": None, "7": None, "5": None, "3": None}
        d.add("SN74LVC244A-Q1", "SN74LVC244AQPWRQ1 STROBE", sp, "SYNC_" + h)
        d.C("0.1uF", v33, group="SYNC_" + h)
        for c in cams:
            d.R("10k", v33, f"STROBE{c}_IN", "SYNC_" + h)
            d.R("33R", f"STROBE{c}_Y", f"STROBE{c}_OUT", "SYNC_" + h)
    # ---- mounting holes (M3 corners, plated -> GND) are board features; screw-lock M2 holes are per USB-C port
    for j in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8"):
        for s in "LR":
            d.add("MOUNT_M2", "M2 screw-lock " + j + s, {"1": "GND"}, "USB_" + j)
    return d


def mux_port(d, g, jref, tag, ufp, v5, v33, vbus, tx_hub, rx_hub, dp, dm):
    """USB-C receptacle + HD3SS3220 (CC + SS orientation mux). Receptacle TX pins carry the local transmitter
    (Type-C R2.0 Table 3-4): hub TX -> 0.1uF AC cap -> mux TXp/n -> TX1/TX2; RX1/RX2 -> mux RXp/n -> hub RX
    (RX AC caps sit at the far-end transmitter)."""
    txp, txn = f"{tag}_TXP", f"{tag}_TXN"
    d.C("0.1uF 0201-class AC", tx_hub[0], txp, group=g)
    d.C("0.1uF 0201-class AC", tx_hub[1], txn, group=g)
    c = {k: f"{tag}_{k}" for k in ("TX1P", "TX1N", "TX2P", "TX2N", "RX1P", "RX1N", "RX2P", "RX2N", "CC1", "CC2")}
    d.add("HD3SS3220", "HD3SS3220IRNHR " + ("UFP" if ufp else "DFP"),
          {"1": c["CC2"], "2": c["CC1"], "3": "GND", "4": "GND" if ufp else f"{tag}_PORT", "5": f"{tag}_VDET", "6": txp, "7": txn, "8": v33,
           "9": rx_hub[0], "10": rx_hub[1], "11": None, "12": "GND", "13": "GND", "14": c["RX1N"], "15": c["RX1P"], "16": c["TX1N"],
           "17": c["TX1P"], "18": c["RX2N"], "19": c["RX2P"], "20": c["TX2N"], "21": c["TX2P"], "22": None, "23": None, "24": None,
           "25": None, "26": None, "27": None if ufp else f"ID_{tag[2:]}", "28": "GND", "29": "GND", "30": v5, "31": "GND"}, g)
    d.R("900k 1%", vbus, f"{tag}_VDET", g)   # SLLSES1E: VBUS_DET via 900k
    if not ufp:
        d.R("4.7k", v5, f"{tag}_PORT", g)     # PORT = H (DFP) via 4.7k to VDD5
    d.C("0.1uF", v33, group=g)
    d.C("0.1uF", v5, group=g)
    d.add("USB_C_24P", "USB-C screw-lock " + ("UFP upstream" if ufp else "DFP camera"),
          {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": vbus, "A9": vbus, "B4": vbus, "B9": vbus,
           "A5": c["CC1"], "B5": c["CC2"], "A6": dp, "B6": dp, "A7": dm, "B7": dm, "A8": None, "B8": None,
           "A2": c["TX1P"], "A3": c["TX1N"], "B2": c["TX2P"], "B3": c["TX2N"], "B11": c["RX1P"], "B10": c["RX1N"],
           "A11": c["RX2P"], "A10": c["RX2N"], "SH": "GND"}, g, ref=jref)


def write_schematic(d, outdir):
    s = Schematic(PROJECT, "T1004625 Orin Camera Connection - dual CYUSB3314-88LTXI USB3 hub", REV, DATE, "StrongBox / Lunar Lander GNC",
                  ["Preliminary, not fab-ready: see Notes.md", "Hub CYUSB3314-88LTXI (BGA removed in 001-73643 Rev *W)",
                   "HD3SS3220 CC+SS mux per port; TPS2553-Q1 per port gated by NOR(PWREN#,ID#)"])
    # simple column packing on A0 by group
    x, y, colw, ymax = 25.4, 25.4, 0, 800
    order = sorted(d.parts, key=lambda p: (p["group"], p["ref"][0], int("".join(ch for ch in p["ref"][1:] if ch.isdigit()) or 0), p["ref"]))
    for part in order:
        sy = SYMS[part["sym"]]
        hgt = sy.top - sy.bottom + 4 * G
        wid = 2 * sy.hw + 12 * G
        if y + hgt > ymax:
            x += colw
            y, colw = 25.4, 0
        gy = round((y + sy.top + 2 * G) / G) * G
        gx = round((x + sy.hw + 5 * G) / G) * G
        s.place(part["ref"], sy, part["value"], gx, gy, part["pins"])
        y = gy - sy.bottom + 3 * G
        colw = max(colw, round(wid / G) * G)
    flagged = s.write(os.path.join(outdir, PROJECT + ".kicad_sch"), SYMS["PWR_FLAG"], (round((x + colw + 10) / G) * G, 25.4))
    return flagged


def write_project(outdir, ss):
    """ss: dict from SI lane (solved geometry) -> net classes."""
    pro = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "silk_line_width": 0.12, "silk_text_size_h": 0.8,
                         "silk_text_size_v": 0.8, "silk_text_thickness": 0.12},
            "diff_pair_dimensions": [{"gap": ss["gap"], "via_gap": ss["gap"], "width": ss["width"]}],
            "meta": {"version": 2},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "ignore",
                                "text_height": "ignore", "text_thickness": "ignore", "lib_footprint_mismatch": "warning"},
            "rules": {"min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.45, "min_through_hole_diameter": 0.2,
                      "min_via_annular_width": 0.1, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3,
                      "min_connection": 0.1, "solder_mask_to_copper_clearance": 0.0, "allow_blind_buried_vias": False, "allow_microvias": False},
            "track_widths": [0.0, 0.1, 0.15, 0.25, 0.4, 0.6, 1.0],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.45, "drill": 0.2}, {"diameter": 0.6, "drill": 0.3}],
        }},
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {"classes": [
            {"name": "Default", "clearance": 0.1, "track_width": 0.15, "via_diameter": 0.45, "via_drill": 0.2,
             "diff_pair_width": 0.15, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3, "microvia_drill": 0.1,
             "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647},
            {"name": "USB3_SS_90R", "clearance": 0.1, "track_width": ss["width"], "via_diameter": 0.45, "via_drill": 0.2,
             "diff_pair_width": ss["width"], "diff_pair_gap": ss["gap"], "diff_pair_via_gap": ss["gap"], "microvia_diameter": 0.3,
             "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 1},
            {"name": "USB2_90R", "clearance": 0.15, "track_width": 0.15, "via_diameter": 0.45, "via_drill": 0.2, "diff_pair_width": 0.15,
             "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6,
             "bus_width": 12, "line_style": 0, "priority": 3},
            {"name": "PWR", "clearance": 0.15, "track_width": 0.4, "via_diameter": 0.6, "via_drill": 0.3, "diff_pair_width": 0.2,
             "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6,
             "bus_width": 12, "line_style": 0, "priority": 2}],
            "meta": {"version": 4},
            "netclass_patterns": [
                {"netclass": "USB3_SS_90R", "pattern": "*_TX*"}, {"netclass": "USB3_SS_90R", "pattern": "*_RX*"},
                {"netclass": "USB2_90R", "pattern": "*_DP"}, {"netclass": "USB2_90R", "pattern": "*_DM"},
                {"netclass": "PWR", "pattern": "/VIN_5V"}, {"netclass": "PWR", "pattern": "/5V_*"}, {"netclass": "PWR", "pattern": "/VBUS_*"},
                {"netclass": "PWR", "pattern": "/3V3_*"}, {"netclass": "PWR", "pattern": "/1V2_*"}, {"netclass": "PWR", "pattern": "/SW*"}]},
        "schematic": {"meta": {"version": 1}},
        "sheets": [["", ""]],
        "text_variables": {"STACKUP": "8L 1.600mm RO4003C/RO4450F", "REV": REV},
    }
    json.dump(pro, open(os.path.join(outdir, PROJECT + ".kicad_pro"), "w"), indent=2, sort_keys=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "sch"
    out = HERE
    build_library()
    d = build_design()
    if mode == "sch":
        fp_writer.write_all(os.path.join(out, "T1004625.pretty"))
        fp_writer.write_fp_lib_table(out)
        fp_writer.write_sym_lib_table(out)
        write_symbol_lib(os.path.join(out, "T1004625.kicad_sym"), {k: v for k, v in SYMS.items()})
        flagged = write_schematic(d, out)
        ss = json.load(open(os.path.join(HERE, "si-geometry.json")))["F.Cu_microstrip"]
        write_project(out, ss)
        print("parts", len(d.parts), "pwr_flags", flagged)
    elif mode == "pcb":
        import place_board
        place_board.build(d, out)
    elif mode == "bom":
        import collections
        import re as _re
        c = collections.defaultdict(list)
        for p in d.parts:
            c[(p["sym"], p["value"])].append(p["ref"])
        for (s, v), refs in sorted(c.items()):
            refs.sort(key=lambda r: (_re.sub(r"\d", "", r), int(_re.sub(r"\D", "", r) or 0)))
            print(f"{len(refs):4d}  {s:20s} {v:45s} {' '.join(refs)}")


if __name__ == "__main__":
    main()
