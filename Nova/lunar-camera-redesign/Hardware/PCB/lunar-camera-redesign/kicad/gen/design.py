"""Netlist source of truth for the Camera Interface Board (CIB) and camera head.

Pin numbers come from manufacturer documents (see ../README.md "Pinout sources").
gen_sch.py turns this into .kicad_sch; kicad-cli exports the netlist; build_pcb.py
builds the board from that netlist, so schematic and PCB cannot diverge.
"""

# pin types: in out bi pas pi(power_in) po(power_out) oc(open_collector) nc
def pins(*spec):
    return [(str(n), name, t) for n, name, t in spec]

SYM = {
    "R": pins((1, "1", "pas"), (2, "2", "pas")),
    "C": pins((1, "1", "pas"), (2, "2", "pas")),
    "L": pins((1, "1", "pas"), (2, "2", "pas")),
    "FB": pins((1, "1", "pas"), (2, "2", "pas")),
    "F": pins((1, "1", "pas"), (2, "2", "pas")),
    "TVS": pins((1, "A1", "pas"), (2, "A2", "pas")),
    "TP": pins((1, "TP", "pas")),
    "MH": pins((1, "PAD", "pas")),
    "CONN2": pins((1, "1", "pas"), (2, "2", "pas")),
    "NFET": pins((1, "G", "in"), (2, "S", "pas"), (3, "D", "pas")),
    "NFET_PWR": pins((1, "S", "pas"), (2, "S", "pas"), (3, "S", "pas"), (4, "G", "in"), (5, "D", "pas")),
    "OSC": pins((1, "EN", "in"), (2, "GND", "pi"), (3, "OUT", "out"), (4, "VDD", "pi")),
    "COAX": pins((1, "CENTER", "pas"), (2, "SHIELD", "pas")),
    "LM74700": pins((1, "VCAP", "pas"), (2, "GND", "pi"), (3, "EN", "in"), (4, "CATHODE", "pas"),
                    (5, "GATE", "out"), (6, "ANODE", "pi")),
    "TPS25940": pins((1, "DEVSLP", "in"), (2, "PGOOD", "oc"), (3, "PGTH", "in"),
                     (4, "OUT", "po"), (5, "OUT", "pas"), (6, "OUT", "pas"), (7, "OUT", "pas"), (8, "OUT", "pas"),
                     (9, "IN", "pi"), (10, "IN", "pi"), (11, "IN", "pi"), (12, "IN", "pi"), (13, "IN", "pi"),
                     (14, "EN_UVLO", "in"), (15, "OVP", "in"), (16, "GND", "pi"), (17, "ILIM", "pas"),
                     (18, "DVDT", "pas"), (19, "IMON", "out"), (20, "FLT_N", "oc"), (21, "EP", "pi")),
    "LMR33630": pins((1, "PGND", "pi"), (2, "VIN", "pi"), (3, "NC_SW", "pas"), (4, "BOOT", "pas"), (5, "VCC", "po"),
                     (6, "AGND", "pi"), (7, "FB", "in"), (8, "PG", "oc"), (9, "EN", "in"), (10, "VIN", "pi"),
                     (11, "PGND", "pi"), (12, "SW", "out")),
    "TPS1H000": pins((1, "IN", "in"), (2, "DIAG_EN", "in"), (3, "FAULT_N", "oc"), (4, "CL", "pas"),
                     (5, "DELAY", "pas"), (6, "GND", "pi"), (7, "OUT", "po"), (8, "VS", "pi"), (9, "EP", "pi")),
    "TLV755": pins((1, "IN", "pi"), (2, "GND", "pi"), (3, "EN", "in"), (4, "NC", "nc"), (5, "OUT", "po")),
    "LVC1G17": pins((1, "NC", "nc"), (2, "A", "in"), (3, "GND", "pi"), (4, "Y", "out"), (5, "VCC", "pi")),
    "UB954": pins(
        (1, "I2C_SDA", "bi"), (2, "I2C_SCL", "bi"), (3, "VDD11_D", "po"), (4, "XOUT", "out"), (5, "XIN_REFCLK", "in"),
        (6, "BISTEN", "in"), (7, "VDDIO", "pi"), (8, "GPIO6", "bi"), (9, "GPIO5", "bi"), (10, "GPIO4", "bi"),
        (11, "CSI_CLK0N", "out"), (12, "CSI_CLK0P", "out"), (13, "CSI_D0N", "out"), (14, "CSI_D0P", "out"),
        (15, "CSI_D1N", "out"), (16, "CSI_D1P", "out"), (17, "VDD18_CSI", "pi"), (18, "CSI_CLK1N", "out"),
        (19, "CSI_CLK1P", "out"), (20, "VDD11_CSI", "po"), (21, "CSI_D2N", "out"), (22, "CSI_D2P", "out"),
        (23, "CSI_D3N", "out"), (24, "CSI_D3P", "out"), (25, "GPIO3_INTB", "bi"), (26, "GPIO2", "bi"),
        (27, "GPIO1", "bi"), (28, "GPIO0", "bi"), (29, "VDDIO", "pi"), (30, "PDB", "in"), (31, "VDD18_FPD1", "pi"),
        (32, "RIN1P", "bi"), (33, "RIN1N", "bi"), (34, "VDD11_FPD1", "po"), (35, "IDX", "in"), (36, "VDD18_P1", "pi"),
        (37, "MODE", "in"), (38, "CMLOUTP", "out"), (39, "CMLOUTN", "out"), (40, "VDD18_FPD0", "pi"),
        (41, "RIN0P", "bi"), (42, "RIN0N", "bi"), (43, "VDD11_FPD0", "po"), (44, "RES", "in"), (45, "VDD18_P0", "pi"),
        (46, "VDD_SEL", "in"), (47, "PASS", "out"), (48, "LOCK", "out"), (49, "DAP", "pi")),
    "UB953A": pins(
        (1, "CSI_D1P", "in"), (2, "CSI_D1N", "in"), (3, "CSI_D0P", "in"), (4, "CSI_D0N", "in"), (5, "CSI_CLKP", "in"),
        (6, "CSI_CLKN", "in"), (7, "RES0", "in"), (8, "PDB", "in"), (9, "LPF1", "pas"), (10, "VDDPLL_CAP", "po"),
        (11, "VDDPLL", "pi"), (12, "LPF2", "pas"), (13, "DOUTN", "bi"), (14, "DOUTP", "bi"),
        (15, "VDDDRV_CAP", "po"), (16, "VDDDRV", "pi"), (17, "GPIO0", "bi"), (18, "GPIO1", "bi"),
        (19, "CLK_OUT_IDX", "bi"), (20, "CLKIN", "in"), (21, "MODE", "in"), (22, "RES1", "nc"), (23, "I2C_SDA", "bi"),
        (24, "I2C_SCL", "bi"), (25, "VDDD", "pi"), (26, "VDDD_CAP", "po"), (27, "GPIO2", "bi"), (28, "GPIO3", "bi"),
        (29, "CSI_D3P", "in"), (30, "CSI_D3N", "in"), (31, "CSI_D2P", "in"), (32, "CSI_D2N", "in"), (33, "DAP", "pi")),
}

# J509 (NVIDIA SP-10900-001 v1.1 Table 3-1); only the pins this board uses.
J509_SIG = {
    # port 1 (CSI0+CSI1, x4)
    7: "CSIA_CLK_P", 9: "CSIA_CLK_N", 1: "CSIA_D0_P", 3: "CSIA_D0_N", 13: "CSIA_D1_P", 15: "CSIA_D1_N",
    2: "CSIA_D2_P", 4: "CSIA_D2_N", 14: "CSIA_D3_P", 16: "CSIA_D3_N",
    # port 2 (CSI2+CSI3)
    25: "CSIC_CLK_P", 27: "CSIC_CLK_N", 19: "CSIC_D0_P", 21: "CSIC_D0_N", 31: "CSIC_D1_P", 33: "CSIC_D1_N",
    20: "CSIC_D2_P", 22: "CSIC_D2_N", 32: "CSIC_D3_P", 34: "CSIC_D3_N",
    # port 3 (CSI4+CSI5)
    43: "CSIE_CLK_P", 45: "CSIE_CLK_N", 37: "CSIE_D0_P", 39: "CSIE_D0_N", 49: "CSIE_D1_P", 51: "CSIE_D1_N",
    59: "CSIE_D2_P", 61: "CSIE_D2_N", 71: "CSIE_D3_P", 73: "CSIE_D3_N",
    75: "CAM_SCL", 77: "CAM_SDA", 85: "SYNC_ORIN", 102: "DEV_1V8",
    95: "DES1_PDB", 92: "DES2_PDB", 90: "DES3_PDB",
    96: "DES1_PWROFF", 97: "DES2_PWROFF", 98: "DES3_PWROFF",
    117: "DES1_INTB", 106: "DES2_INTB", 103: "DES3_INTB",
}
J509_GND = [5, 11, 17, 23, 29, 35, 41, 47, 53, 63, 69, 79, 99, 115,
            6, 12, 18, 24, 30, 36, 42, 48, 54, 64, 70, 80, 100, 116] + list(range(121, 129))
J509_NAMES = {n: J509_SIG.get(n, "GND" if n in J509_GND else "NC%d" % n) for n in range(1, 129)}
SYM["J509"] = [(str(n), J509_NAMES[n], "pas") for n in range(1, 129)]
SYM["SENSOR"] = [(str(n), str(n), "pas") for n in range(1, 31)]

FP = {
    "R0402": "Resistor_SMD:R_0402_1005Metric", "C0402": "Capacitor_SMD:C_0402_1005Metric",
    "C0603": "Capacitor_SMD:C_0603_1608Metric", "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1210": "Capacitor_SMD:C_1210_3225Metric", "FB0603": "Inductor_SMD:L_0603_1608Metric",
    "BSS138": "Package_TO_SOT_SMD:SOT-23", "TP": "TestPoint:TestPoint_Pad_D1.0mm",
    "LPOC": "Inductor_SMD:L_1210_3225Metric", "LBUCK": "Inductor_SMD:L_Coilcraft_XAL4030-XXX",
    "FAKRA": "lunar:Rosenberger_59S2AQ-40MT5_UNVERIFIED_LAND",
}


class Board:
    def __init__(self, name):
        self.name = name
        self.parts = []   # dict(ref,value,sym,fp,nets,mpn,group,place)
        self.n = {}

    def ref(self, prefix):
        self.n[prefix] = self.n.get(prefix, 0) + 1
        return "%s%d" % (prefix, self.n[prefix])

    def add(self, prefix, value, sym, fp, nets, mpn, group, xy, rot=0, side="F", ref=None, near=None):
        ref = ref or self.ref(prefix)
        nets = {str(k): v for k, v in nets.items()}
        known = {p[0] for p in SYM[sym]}
        assert set(nets) <= known, (ref, set(nets) - known)
        self.parts.append(dict(ref=ref, value=value, sym=sym, fp=FP.get(fp, fp), nets=nets, mpn=mpn,
                               group=group, x=xy[0], y=xy[1], rot=rot, side=side, near=near))
        return ref

    def R(self, val, a, b, group, xy, mpn="Generic thick film 1% 0402 AEC-Q200", rot=0, fp="R0402"):
        return self.add("R", val, "R", fp, {1: a, 2: b}, mpn, group, xy, rot)

    def C(self, val, a, b, group, xy, fp="C0402", mpn=None, rot=0, near=None):
        volt = "50V" if fp == "C0402" else ("25V" if fp != "C0603" else "50V")
        return self.add("C", val, "C", fp, {1: a, 2: b},
                        mpn or "X7R %s %s AEC-Q200 (%s)" % (val, volt, fp[1:]), group, xy, rot, near=near)


def poc_network(b, g, coax, vpoc, x, y):
    """SIMS.md change 2: 3 x BLM18HE152 + 4.7uH||2k + 10uH||4.02k (TI Fig. 8-2 plus one damped stage)."""
    n1, n2, n3, n4 = coax + "_P1", coax + "_P2", coax + "_P3", coax + "_P4"
    for a, c, k in ((coax, n1, 0), (n1, n2, 1), (n2, n3, 2)):
        b.add("FB", "1k5@1GHz", "FB", "FB0603", {1: a, 2: c}, "Murata BLM18HE152SZ1", g, (x, y + 2.3 * k), 90)
    b.add("L", "4u7 SRF>=160MHz", "L", "lunar:L_Coilcraft_1008PS_UNVERIFIED_LAND", {1: n3, 2: n4},
          "Coilcraft 1008PS-472KL (from TI Table 8-2; land pattern to verify)", g, (x, y + 8.3), 90)
    b.R("2k", n3, n4, g, (x + 3.5, y + 8.3), rot=90)
    b.add("L", "10uH", "L", "LPOC", {1: n4, 2: vpoc}, "TDK NLCV32T-100K-EFD", g, (x, y + 13), 90)
    b.R("4k02", n4, vpoc, g, (x + 3.5, y + 13), rot=90)
    b.add("D", "ESD_TBD DNP", "TVS", "Diode_SMD:D_0402_1005Metric", {1: coax, 2: "GND"},
          "OPEN: low-capacitance ESD/TVS, part TBD", g, (x + 3, y - 0.5))


def make_cib():
    b = Board("camera_interface_board")
    W, H = 190.0, 140.0
    b.size = (W, H)
    # ---------------- input protection ----------------
    g = "input"
    b.add("J", "12V_IN", "CONN2", "Connector_Molex:Molex_Micro-Fit_3.0_43045-0212_2x01_P3.00mm_Vertical",
          {1: "VIN_RAW", 2: "GND"}, "Molex 43045-0212 (latching; not flight qualified)", g, (10, 119), ref="J1")
    b.add("F", "5A", "F", "Fuse:Fuse_1206_3216Metric", {1: "VIN_RAW", 2: "VIN_F"}, "5A 32V fast 1206 (MPN TBD)", g, (19, 122))
    b.add("D", "SMBJ12CA", "TVS", "Diode_SMD:D_SMB", {1: "VIN_F", 2: "GND"}, "SMBJ12CA AEC-Q101 (MPN TBD)", g, (19, 130))
    b.add("Q", "NFET_60V", "NFET_PWR", "Package_SO:PowerPAK_SO-8_Single",
          {1: "VIN_F", 2: "VIN_F", 3: "VIN_F", 4: "IDEAL_GATE", 5: "VIN_RP"},
          "PLACEHOLDER 60V N-FET AEC-Q101 PowerPAK SO-8", g, (29, 122), ref="Q1")
    b.add("U", "LM74700-Q1", "LM74700", "Package_TO_SOT_SMD:SOT-23-6",
          {1: "IDEAL_VCAP", 2: "GND", 3: "VIN_F", 4: "VIN_RP", 5: "IDEAL_GATE", 6: "VIN_F"},
          "TI LM74700QDBVRQ1", g, (29, 130), ref="U1")
    b.C("100n", "IDEAL_VCAP", "VIN_F", g, (33, 130))
    b.add("U", "TPS25940-Q1", "TPS25940", "Package_DFN_QFN:QFN-20-1EP_3x4mm_P0.5mm_EP1.65x2.65mm_ThermalVias",
          dict({k: "VIN_RP" for k in range(9, 14)}, **{str(k): "V12" for k in range(4, 9)}, **{
              "1": "GND", "3": "V12", "14": "EFUSE_UVLO", "15": "EFUSE_OVP", "16": "GND", "17": "EFUSE_ILIM",
              "18": "EFUSE_DVDT", "19": "EFUSE_IMON", "20": "EFUSE_FLTN", "21": "GND"}),
          "TI TPS25940AQRVCRQ1", g, (42, 124), ref="U2") if False else None
    nets = {}
    for k in range(9, 14):
        nets[k] = "VIN_RP"
    for k in range(4, 9):
        nets[k] = "V12"
    nets.update({1: "GND", 3: "V12", 14: "EFUSE_UVLO", 15: "EFUSE_OVP", 16: "GND", 17: "EFUSE_ILIM",
                 18: "EFUSE_DVDT", 19: "EFUSE_IMON", 20: "EFUSE_FLTN", 21: "GND"})
    b.add("U", "TPS25940-Q1", "TPS25940", "Package_DFN_QFN:QFN-20-1EP_3x4mm_P0.5mm_EP1.65x2.65mm_ThermalVias",
          nets, "TI TPS25940AQRVCRQ1", g, (44, 124), ref="U2")
    b.R("82k", "VIN_RP", "EFUSE_UVLO", g, (50, 118)); b.R("10k", "EFUSE_UVLO", "GND", g, (50, 120))
    b.R("130k", "VIN_RP", "EFUSE_OVP", g, (50, 122)); b.R("10k", "EFUSE_OVP", "GND", g, (50, 124))
    b.R("30k1", "EFUSE_ILIM", "GND", g, (50, 126)); b.C("10n", "EFUSE_DVDT", "GND", g, (50, 128))
    b.R("10k", "EFUSE_IMON", "GND", g, (50, 130))
    b.add("TP", "IMON", "TP", "TP", {1: "EFUSE_IMON"}, "pad", g, (53, 130))
    b.add("TP", "FLTn", "TP", "TP", {1: "EFUSE_FLTN"}, "pad", g, (53, 127))
    b.C("10u", "VIN_RP", "GND", g, (38, 119), "C1210"); b.C("100n", "VIN_RP", "GND", g, (38, 128))
    b.C("22u", "V12", "GND", g, (44, 116), "C1210"); b.C("22u", "V12", "GND", g, (48, 112), "C1210")
    b.C("100n", "V12", "GND", g, (41, 116))

    # ---------------- compute connector ----------------
    b.add("J", "J509_MATE", "J509", "lunar:Samtec_QTH-060-01-H-D-A",
          {n: (nm if nm != "GND" else "GND") for n, nm in J509_NAMES.items() if not nm.startswith("NC")},
          "Samtec QTH-060-01-H-D-A (mates devkit J509 QSH-060-01-H-D-A)", "host", (105, 121), 0, "B", ref="J2")
    for net, x in (("CAM_SCL", 128), ("CAM_SDA", 131)):
        b.R("4k7", net, "DEV_1V8", "host", (x, 116))
    b.C("1u", "DEV_1V8", "GND", "host", (134, 116), "C0603")

    # ---------------- sync / trigger ----------------
    g = "sync"
    b.add("J", "TRIG_IN", "CONN2", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
          {1: "TRIG_EXT", 2: "GND"}, "1x2 header (bench only; flight needs locking part)", g, (181, 97), ref="J3")
    b.R("1k", "TRIG_EXT", "TRIG_A", g, (175, 112))
    b.add("D", "ESD_5V", "TVS", "Diode_SMD:D_SOD-323", {1: "TRIG_A", 2: "GND"}, "5V bidirectional ESD SOD-323 (MPN TBD)", g, (171, 115))
    b.R("10k", "TRIG_A", "GND", g, (171, 111))
    b.add("U", "SN74LVC1G17-Q1", "LVC1G17", "Package_TO_SOT_SMD:SOT-23-5",
          {2: "TRIG_A", 3: "GND", 4: "TRIG_BUF", 5: "DEV_1V8"}, "TI SN74LVC1G17QDBVRQ1", g, (164, 112), ref="U3")
    b.C("100n", "DEV_1V8", "GND", g, (164, 108))
    b.R("0R", "SYNC_ORIN", "SYNC_BUS", g, (157, 110))
    b.R("0R DNP", "TRIG_BUF", "SYNC_BUS", g, (157, 114))
    b.R("100k", "SYNC_BUS", "GND", g, (153, 112))

    # ---------------- three deserializer channels ----------------
    for d in range(1, 4):
        cx = (34.2, 95.0, 155.8)[d - 1]
        g = "des%d" % d
        p = "DES%d_" % d
        v18 = "1V8_D%d" % d
        port = "ACE"[d - 1]
        csi = lambda s: "CSI%s_%s" % (port, s)
        U = "U%d0" % d
        ux, uy = cx, 40.0
        nets = {
            1: "CAM_SDA", 2: "CAM_SCL", 3: p + "VDD11_D", 5: p + "REFCLK", 6: "GND", 7: p + "VDDIO",
            9: "CAM%d_ON" % (2 * d), 10: "CAM%d_ON" % (2 * d - 1),
            11: csi("CLK_N"), 12: csi("CLK_P"), 13: csi("D0_N"), 14: csi("D0_P"), 15: csi("D1_N"), 16: csi("D1_P"),
            17: p + "VDD18_CSI", 20: p + "VDD11_CSI", 21: csi("D2_N"), 22: csi("D2_P"), 23: csi("D3_N"), 24: csi("D3_P"),
            25: p + "INTB", 26: "CAM%d_FLTN" % (2 * d), 27: "CAM%d_FLTN" % (2 * d - 1), 28: p + "SYNC", 29: p + "VDDIO",
            30: p + "PDB", 31: p + "VDD18_FPD", 32: p + "RIN1P", 33: p + "RIN1N", 34: p + "VDD11_FPD1",
            35: p + "IDX", 36: p + "VDD18_P", 37: p + "MODE", 38: p + "CMLP", 39: p + "CMLN", 40: p + "VDD18_FPD",
            41: p + "RIN0P", 42: p + "RIN0N", 43: p + "VDD11_FPD0", 44: "GND", 45: p + "VDD18_P", 46: "GND",
            47: p + "PASS", 48: p + "LOCK", 49: "GND",
        }
        b.add("U", "DS90UB954-Q1", "UB954", "Package_DFN_QFN:Texas_RGZ0048A_VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm_ThermalVias",
              nets, "TI DS90UB954TRGZRQ1", g, (ux, uy), 90, ref=U)
        # ferrite feeds
        for k, (dst, fx, fy) in enumerate((("VDD18_P", -11, 9), ("VDD18_CSI", 11, 9), ("VDD18_FPD", -11, -9), ("VDDIO", 11, -9))):
            b.add("FB", "120R@100MHz", "FB", "FB0603", {1: v18, 2: p + dst},
                  "120R@100MHz 0603 DCR<=25mR (MPN TBD)", g, (ux + fx, uy + fy))
        # decoupling (TI Fig. 8-4)
        dec = [("10u", "VDD18_P", "C0805", -11, 6), ("100n", "VDD18_P", "C0402", -8, 6),
               ("10n", "VDD18_P", "C0402", -7, -2.5), ("10n", "VDD18_P", "C0402", -2.5, -7),
               ("10u", "VDD18_CSI", "C0805", 11, 6), ("100n", "VDD18_CSI", "C0402", 7, 1),
               ("10u", "VDD18_FPD", "C0805", -11, -6), ("100n", "VDD18_FPD", "C0402", -8, -6),
               ("10n", "VDD18_FPD", "C0402", 1, -7), ("10n", "VDD18_FPD", "C0402", -7, -4),
               ("1u", "VDDIO", "C0603", 10, -6), ("100n", "VDDIO", "C0402", 7, -6),
               ("10n", "VDDIO", "C0402", 4, -7), ("10n", "VDDIO", "C0402", -2, 8),
               ("100n", "VDD11_D", "C0402", -2, 6.5), ("4u7", "VDD11_D", "C0603", -5, 9),
               ("100n", "VDD11_CSI", "C0402", 7, -1.5), ("4u7", "VDD11_CSI", "C0603", 10, -1.5),
               ("100n", "VDD11_FPD0", "C0402", -7, 0), ("4u7", "VDD11_FPD0", "C0603", -10, 0),
               ("100n", "VDD11_FPD1", "C0402", -0.5, -8.5), ("4u7", "VDD11_FPD1", "C0603", -4, -9)]
        pin_of = {"VDD18_P": [45, 36], "VDD18_CSI": [17], "VDD18_FPD": [40, 31], "VDDIO": [7, 29],
                  "VDD11_D": [3], "VDD11_CSI": [20], "VDD11_FPD0": [43], "VDD11_FPD1": [34]}
        seen = {}
        for val, net, fp, dx, dy in dec:
            small = fp == "C0402"
            k = seen.get((net, small), 0)
            seen[(net, small)] = k + 1
            pl = pin_of[net]
            b.C(val, p + net, "GND", g, (ux + dx, uy + dy), fp, near=(U, str(pl[k % len(pl)]), 2.6 if small else 5.2))
        # REFCLK oscillator, one per deserializer (no shared clock)
        b.add("Y", "25MHz", "OSC", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
              {1: p + "VDDIO", 2: "GND", 3: p + "OSC", 4: p + "VDDIO"},
              "PLACEHOLDER 25MHz 1.8V LVCMOS +/-50ppm -40..105C 3.2x2.5", g, (ux - 13, uy + 13), ref="Y%d" % d)
        b.C("100n", p + "VDDIO", "GND", g, (ux - 10, uy + 13))
        b.R("33R", p + "OSC", p + "REFCLK", g, (ux - 9, uy + 10))
        # straps
        idx = {1: (None, "10k"), 2: ("88k7", "23k2"), 3: ("75k", "35k7")}[d]
        if idx[0]:
            b.R(idx[0], p + "VDD18_P", p + "IDX", g, (ux + 4, uy - 10))
        b.R(idx[1], p + "IDX", "GND", g, (ux + 4, uy - 12))
        b.C("100n", p + "IDX", "GND", g, (ux + 2, uy - 10))
        b.R("78k7", p + "VDD18_P", p + "MODE", g, (ux - 12, uy + 2))
        b.R("97k6", p + "MODE", "GND", g, (ux - 12, uy + 3.5))
        b.C("100n", p + "MODE", "GND", g, (ux - 12, uy + 5))
        b.R("10k", p + "PDB", "GND", g, (ux + 8, uy - 9))
        b.R("4k7", p + "INTB", p + "VDDIO", g, (ux + 9, uy - 3.5))
        b.R("33R", "SYNC_BUS", p + "SYNC", g, (ux + 9, uy - 5))
        b.R("100R", p + "CMLP", p + "CMLN", g, (ux - 9, uy - 2))
        for k, s in enumerate(("CMLP", "CMLN", "PASS", "LOCK")):
            b.add("TP", s, "TP", "TP", {1: p + s}, "pad", g, (ux - 17, uy - 4 + 2.5 * k))
        for c in (2 * d - 1, 2 * d):
            b.R("10k", "CAM%d_FLTN" % c, p + "VDDIO", g, (ux + 13, uy - 2 + 1.5 * (c % 2)))

        # ----- buck: 12 V -> 1.8 V, one per deserializer -----
        g = "buck%d" % d
        bx, by = cx - 8, 68.0
        q = "BK%d_" % d
        b.add("U", "LMR33630A-Q1", "LMR33630", "Package_DFN_QFN:Texas_RNX0012C_VQFN-14-11-1EP_2x3mm_P0.5mm_EP0.25x1.825mm",
              {1: "GND", 2: "V12", 3: q + "SW", 4: q + "BOOT", 5: q + "VCC", 6: "GND", 7: q + "FB", 9: q + "EN",
               10: "V12", 11: "GND", 12: q + "SW"}, "TI LMR33630AQRNXRQ1", g, (bx, by), ref="U%d1" % d)
        b.C("10u", "V12", "GND", g, (bx - 4.5, by - 1), "C1210")
        b.C("10u", "V12", "GND", g, (bx + 4.5, by - 1), "C1210")
        b.C("100n", "V12", "GND", g, (bx - 2.5, by - 2.5))
        b.C("100n", "V12", "GND", g, (bx + 2.5, by - 2.5))
        b.C("100n", q + "BOOT", q + "SW", g, (bx - 2.5, by + 1))
        b.C("1u", q + "VCC", "GND", g, (bx - 2, by + 3.5), "C0603")
        b.add("L", "4u7", "L", "LBUCK", {1: q + "SW", 2: v18}, "Coilcraft XAL4030-472ME", g, (bx, by - 7))
        b.C("22u", v18, "GND", g, (bx + 5, by - 7), "C1210")
        b.C("22u", v18, "GND", g, (bx + 9, by - 7), "C1210")
        b.R("100k", v18, q + "FB", g, (bx + 3, by + 3)); b.R("124k", q + "FB", "GND", g, (bx + 3, by + 4.5))
        b.R("100k", "V12", q + "EN", g, (bx + 6, by + 2)); b.R("22k", q + "EN", "GND", g, (bx + 6, by + 3.5))
        b.add("Q", "BSS138", "NFET", "BSS138", {1: p + "PWROFF", 2: "GND", 3: q + "EN"},
              "BSS138 AEC-Q101 (MPN TBD)", g, (bx + 10, by + 3), ref="Q%d1" % d)
        b.R("100k", p + "PWROFF", "GND", g, (bx + 10, by + 6))
        b.add("TP", v18, "TP", "TP", {1: v18}, "pad", g, (bx + 13, by - 4))

    # ---------------- six camera channels ----------------
    for c in range(1, 7):
        d = (c + 1) // 2
        port = (c - 1) % 2
        cx = 19.0 + 30.4 * (c - 1)
        ux = (34.2, 95.0, 155.8)[d - 1]
        g = "cam%d" % c
        coax, vpoc = "COAX%d" % c, "VPOC%d" % c
        b.add("J", "CAM%d" % c, "COAX", "FAKRA", {1: coax, 2: "GND"},
              "Rosenberger 59S2AQ-40MT5 (coding per channel)", g, (cx, 3.5), ref="J%d" % (10 + c))
        rin = "DES%d_RIN%d" % (d, port)
        # AC coupling at the deserializer pins (RIN0 left side, RIN1 top side of the rotated QFN)
        U = "U%d0" % d
        b.C("33n", coax, rin + "P", g, (ux - 8, 34), mpn="33nF 50V X7R 0402 AEC-Q200", near=(U, "41" if port == 0 else "32", 4.0))
        b.C("15n", rin + "N", coax + "_TN", g, (ux - 8, 36), mpn="15nF 50V X7R 0402 AEC-Q200", near=(U, "42" if port == 0 else "33", 4.0))
        b.R("49R9", coax + "_TN", "GND", g, (ux - 8, 37), )
        b.parts[-1]["near"] = (U, "42" if port == 0 else "33", 6.0)
        poc_network(b, g, coax, vpoc, cx, 13.6)
        b.C("10n", vpoc, "GND", g, (cx + 6, 27))
        b.C("22u", vpoc, "GND", g, (cx + 9, 27), "C1210")
        # protected high-side switch; OFF at power-up so software can stagger the enables (>=3 ms)
        u = "U%d" % (40 + c)
        innode, on, flt, inv = "CAM%d_IN" % c, "CAM%d_ON" % c, "CAM%d_FLTN" % c, "CAM%d_INV" % c
        b.add("U", "TPS1H000-Q1", "TPS1H000", "Package_SO:Texas_DGN0008D_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x2.94mm_Mask1.57x1.89mm_ThermalVias",
              {1: innode, 2: innode, 3: flt, 4: "CAM%d_CL" % c, 5: "CAM%d_DLY" % c, 6: "GND", 7: vpoc, 8: "V12", 9: "GND"},
              "TI TPS1H000AQDGNRQ1", g, (cx + 9, 17), ref=u)
        b.C("1u", "V12", "GND", g, (cx + 13, 17), "C0603")
        b.R("1k2", "CAM%d_CL" % c, "GND", g, (cx + 7, 21))
        b.C("100n", "CAM%d_DLY" % c, "GND", g, (cx + 11, 21))
        b.R("47k", "V12", innode, g, (cx - 5, 15))
        b.R("15k", innode, "GND", g, (cx - 5, 17))
        b.add("Q", "BSS138", "NFET", "BSS138", {1: inv, 2: "GND", 3: innode}, "BSS138 AEC-Q101 (MPN TBD)",
              g, (cx - 8, 20), ref="Q%d" % (40 + c))
        b.R("100k", "V12", inv, g, (cx - 5, 23))
        b.R("47k", inv, "GND", g, (cx - 5, 25))
        b.add("Q", "BSS138", "NFET", "BSS138", {1: on, 2: "GND", 3: inv}, "BSS138 AEC-Q101 (MPN TBD)",
              g, (cx - 8, 27), ref="Q%d" % (50 + c))
        b.R("100k", on, "GND", g, (cx - 11, 27))
        b.add("TP", vpoc, "TP", "TP", {1: vpoc}, "pad", g, (cx + 12, 27))

    # ---------------- mounting: M3 (SIMS.md: >=12, 20 preferred) ----------------
    holes = [(4, 16), (64.6, 16), (125.4, 16), (186, 16), (4, 53), (64.6, 53), (125.4, 53), (186, 53),
             (4, 82), (64.6, 82), (125.4, 82), (186, 82), (4, 108), (186, 108),
             (4, 135.5), (50, 135.5), (73, 108), (140, 108), (140, 135.5), (186, 135.5)]
    for i, xy in enumerate(holes):
        b.add("H", "M3", "MH", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", {1: "GND"}, "M3 mounting hole", "mech", xy,
              ref="H%d" % (i + 1))
    return b


def make_head():
    b = Board("camera_head")
    b.size = (56.0, 62.0)
    g = "coax"
    b.add("J", "COAX", "COAX", "FAKRA", {1: "COAX", 2: "GND"}, "Rosenberger 59S2AQ-40MT5", g, (15, 3.5), ref="J1")
    b.C("33n", "COAX", "DOUTP", g, (16, 24), mpn="33nF 50V X7R 0402 AEC-Q200")
    b.parts[-1].update(x=14.4, y=24.6, rot=90)
    b.C("15n", "DOUTN", "DOUT_TN", g, (14, 24), mpn="15nF 50V X7R 0402 AEC-Q200")
    b.parts[-1].update(x=16.6, y=24.6, rot=90)
    b.R("49R9", "DOUT_TN", "GND", g, (11, 23))
    poc_network(b, g, "COAX", "VPOC", 21, 12)
    b.C("100n", "VPOC", "GND", g, (26, 25))
    b.add("D", "SMBJ12CA", "TVS", "Diode_SMD:D_SMB", {1: "VPOC", 2: "GND"}, "SMBJ12CA AEC-Q101 (MPN TBD)", g, (27, 17))
    # buck VPOC -> 3V8
    g = "power"
    b.add("U", "LMR33630A-Q1", "LMR33630", "Package_DFN_QFN:Texas_RNX0012C_VQFN-14-11-1EP_2x3mm_P0.5mm_EP0.25x1.825mm",
          {1: "GND", 2: "VPOC", 3: "SW", 4: "BOOT", 5: "VCC", 6: "GND", 7: "FB", 9: "VPOC", 10: "VPOC", 11: "GND",
           12: "SW"}, "TI LMR33630AQRNXRQ1", g, (38, 20), ref="U2")
    b.C("22u", "VPOC", "GND", g, (33, 19), "C1210", mpn="22uF 25V X7R 1210 AEC-Q200"); b.C("100n", "VPOC", "GND", g, (36, 16))
    b.C("100n", "VPOC", "GND", g, (41, 17))
    b.C("100n", "BOOT", "SW", g, (35, 22)); b.C("1u", "VCC", "GND", g, (36, 24), "C0603")
    b.add("L", "8u2", "L", "LBUCK", {1: "SW", 2: "3V8"}, "Coilcraft XAL4030-822ME", g, (42, 25))
    b.C("22u", "3V8", "GND", g, (42, 30), "C1210"); b.C("22u", "3V8", "GND", g, (38, 30), "C1210")
    b.R("100k", "3V8", "FB", g, (40, 14)); b.R("35k7", "FB", "GND", g, (43, 14))
    # 1V8 by its own buck (an SOT-23-5 LDO would dissipate ~0.55 W here: too hot), 2V8 analog by LDO from 3V8
    b.add("U", "LMR33630A-Q1", "LMR33630", "Package_DFN_QFN:Texas_RNX0012C_VQFN-14-11-1EP_2x3mm_P0.5mm_EP0.25x1.825mm",
          {1: "GND", 2: "VPOC", 3: "SW2", 4: "BOOT2", 5: "VCC2", 6: "GND", 7: "FB2", 9: "VPOC", 10: "VPOC", 11: "GND",
           12: "SW2"}, "TI LMR33630AQRNXRQ1", g, (37, 38), ref="U3")
    b.C("10u", "VPOC", "GND", g, (33, 37), "C1210"); b.C("100n", "VPOC", "GND", g, (35, 35))
    b.C("100n", "VPOC", "GND", g, (40, 35))
    b.C("100n", "BOOT2", "SW2", g, (34, 40)); b.C("1u", "VCC2", "GND", g, (35, 42), "C0603")
    b.add("L", "4u7", "L", "LBUCK", {1: "SW2", 2: "1V8"}, "Coilcraft XAL4030-472ME", g, (42, 40))
    b.C("22u", "1V8", "GND", g, (47, 38), "C1210"); b.C("22u", "1V8", "GND", g, (47, 43), "C1210")
    b.R("100k", "1V8", "FB2", g, (39, 43)); b.R("124k", "FB2", "GND", g, (42, 43))
    b.add("U", "TLV75528", "TLV755", "Package_TO_SOT_SMD:SOT-23-5", {1: "3V8", 2: "GND", 3: "3V8", 5: "2V8"},
          "TI TLV75528PDBVR (not AEC-Q100)", g, (49, 27), ref="U4")
    b.C("1u", "3V8", "GND", g, (46, 27), "C0603"); b.C("10u", "2V8", "GND", g, (52, 27), "C0805")
    # thermostatic heater (~1.1 W at 11.4 V), fed from PoC; DNP until the thermal design selects the thermostat
    b.add("J", "THERMOSTAT DNP", "CONN2", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
          {1: "VPOC", 2: "HTR"}, "PLACEHOLDER: normally-closed-below-setpoint thermostat (TBD)", "heater", (50, 12), ref="J3")
    for k in range(4):
        b.add("R", "470R 1W DNP", "R", "Resistor_SMD:R_2512_6332Metric", {1: "HTR", 2: "GND"},
              "470R 1% 1W 2512 AEC-Q200 heater", "heater", (31 + 6.5 * k, 7), 90)
    # serializer
    g = "serializer"
    ux, uy = 16.0, 30.0
    b.add("U", "DS90UB953A-Q1", "UB953A", "Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm_ThermalVias",
          {1: "CSI_D1_P", 2: "CSI_D1_N", 3: "CSI_D0_P", 4: "CSI_D0_N", 5: "CSI_CLK_P", 6: "CSI_CLK_N", 7: "GND",
           8: "PDB", 9: "LPF1", 10: "PLLCAP", 11: "VDDPLL", 12: "LPF2", 13: "DOUTN", 14: "DOUTP", 15: "DRVCAP",
           16: "VDDDRV", 17: "SENS_TRIG", 18: "SENS_XSHUT", 19: "CLKOUT", 21: "MODE", 23: "I2C_SDA", 24: "I2C_SCL",
           25: "VDDD", 26: "DCAP", 27: "SENS_GPIO2", 28: "SENS_GPIO3", 29: "CSI_D3_P", 30: "CSI_D3_N",
           31: "CSI_D2_P", 32: "CSI_D2_N", 33: "GND"}, "TI DS90UB953ATRHBRQ1", g, (ux, uy), 180, ref="U1")
    for i, (net, dx, dy) in enumerate((("VDDD", -11, 4), ("VDDDRV", -11, -4), ("VDDPLL", 2, -13))):
        b.add("FB", "1k@100MHz", "FB", "FB0603", {1: "1V8", 2: net}, "1k@100MHz 0603 DCR<0.5R AEC-Q200 (MPN TBD)", g,
              (ux + dx, uy + dy))
    at = lambda pin, d: ("U1", str(pin), d)
    b.C("10n", "VDDD", "GND", g, (10, 34), near=None); b.C("1u", "VDDD", "GND", g, (8, 34), "C0603")
    b.C("10n", "DCAP", "GND", g, (10, 36)); b.C("100n", "DCAP", "GND", g, (8, 36)); b.C("10u", "DCAP", "GND", g, (8, 39), "C0805")
    b.C("10n", "VDDDRV", "GND", g, (16, 25), near=at(16, 2.0)); b.C("1u", "VDDDRV", "GND", g, (16, 25), "C0603", near=at(16, 4.0))
    b.C("10n", "DRVCAP", "GND", g, (16, 25), near=at(15, 2.0)); b.C("100n", "DRVCAP", "GND", g, (16, 25), near=at(15, 3.5))
    b.C("10u", "DRVCAP", "GND", g, (16, 25), "C0805", near=at(15, 6.0))
    b.C("22n", "LPF1", "VDDPLL", g, (16, 25), near=at(9, 2.0)); b.C("100n", "LPF2", "GND", g, (16, 25), near=at(12, 2.5))
    b.C("10n", "PLLCAP", "GND", g, (16, 25), near=at(10, 2.0)); b.C("100n", "PLLCAP", "GND", g, (16, 25), near=at(10, 3.5))
    b.C("10u", "PLLCAP", "GND", g, (16, 25), "C0805", near=at(10, 6.0))
    b.C("10n", "VDDPLL", "GND", g, (16, 25), near=at(11, 2.0)); b.C("1u", "VDDPLL", "GND", g, (16, 25), "C0603", near=at(11, 4.0))
    b.R("10k", "PDB", "1V8", g, (26, 25)); b.C("10u", "PDB", "GND", g, (26, 22), "C0805")
    b.R("10k", "MODE", "GND", g, (10, 31))
    b.R("40k2", "CLKOUT", "GND", g, (9, 29)); b.R("33R", "CLKOUT", "SENS_XCLK", g, (7, 29))
    b.R("4k7", "I2C_SDA", "1V8", g, (9, 27)); b.R("4k7", "I2C_SCL", "1V8", g, (7, 27))
    # sensor connector (placeholder interface)
    conn = {2: "GND", 4: "CSI_D3_P", 6: "CSI_D3_N", 8: "GND", 10: "CSI_D2_P", 12: "CSI_D2_N", 14: "GND",
            16: "CSI_D1_P", 18: "CSI_D1_N", 20: "GND", 22: "CSI_D0_P", 24: "CSI_D0_N", 26: "CSI_CLK_P", 28: "CSI_CLK_N",
            30: "GND", 1: "3V8", 3: "3V8", 5: "GND", 7: "2V8", 9: "2V8", 11: "GND", 13: "1V8", 15: "1V8", 17: "GND",
            19: "I2C_SDA", 21: "I2C_SCL", 23: "SENS_XCLK", 25: "SENS_TRIG", 27: "SENS_GPIO2", 29: "SENS_XSHUT"}
    b.add("J", "SENSOR_PLACEHOLDER", "SENSOR", "Connector_PinHeader_1.27mm:PinHeader_2x15_P1.27mm_Vertical_SMD", conn,
          "PLACEHOLDER sensor-board connector (sensor not frozen)", "sensor", (19, 50), 90, ref="J2")
    b.add("TP", "GPIO3", "TP", "TP", {1: "SENS_GPIO3"}, "pad", "sensor", (36, 55))
    for i, xy in enumerate([(3.5, 16), (52.5, 3.5), (3.5, 58.5), (52.5, 58.5)]):
        b.add("H", "M2.5", "MH", "MountingHole:MountingHole_2.7mm_M2.5_Pad_Via", {1: "GND"}, "M2.5 mounting hole",
              "mech", xy, ref="H%d" % (i + 1))
    return b


BOARDS = {"camera_interface_board": make_cib, "camera_head": make_head}
