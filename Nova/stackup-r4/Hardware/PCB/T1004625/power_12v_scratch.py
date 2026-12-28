#!/usr/bin/env python3
"""Scratch 12 V input / 900 mA-class port design. NOT applied to the board.

Usage (needs KiCad 10 Python):  python3 power_12v_scratch.py OUTDIR
Copies this design directory to OUTDIR, patches design.py with the front end and new limit
resistors, writes the schematic only (no board) and leaves OUTDIR ready for `kicad-cli sch erc`.
The committed design files are not modified. Design notes: power-12v.md.
"""
import os, shutil, sys

FRONT = r'''
# ---------------------------------------------------------------- 12 V front end (scratch, power-12v.md)
sym("F", [(1, "~", "passive"), (2, "~", "passive")], "F")
sym("Q_PMOS_PPAK", [(1, "S", "passive"), (2, "S", "passive"), (3, "S", "passive"), (4, "G", "passive"), (5, "D", "passive")], "Q")
sym("D_Zener", [(1, "K", "passive"), (2, "A", "passive")], "D")
sym("LM61495-Q1", [(1, "PGND2", "power_in"), (2, "VIN2", "power_in"), (3, "RBOOT", "passive"), (4, "CBOOT", "passive"),
                   (5, "BIAS", "power_in"), (6, "VCC", "power_out"), (7, "FB", "input"), (8, "AGND", "power_in"),
                   (9, "RT", "passive"), (10, "RESET", "open_collector"), (11, "SPSP", "input"),
                   (12, "SYNC/MODE", "input"), (13, "EN", "input"), (14, "VIN1", "power_in"),
                   (15, "PGND1", "power_in"), (16, "SW", "output")])
s = Seq(9500)
C1210, C0603, R0603 = "Capacitor_SMD:C_1210_3225Metric", "Capacitor_SMD:C_0603_1608Metric", "Resistor_SMD:R_0603_1608Metric"
part("F1", "F", "Fuse:Fuse_1206_3216Metric", "8A 63V", {1: "+12V_IN", 2: "+12V_F"}, mpn="0440008.WRA", block="PWR12")
part("Q1", "Q_PMOS_PPAK", "", "SQJ407EP", {1: "+12V_RP", 2: "+12V_RP", 3: "+12V_RP", 4: "Q1_G", 5: "+12V_F"},
     mpn="SQJ407EP-T1_GE3", block="PWR12")
part("D10", "D_Zener", "Diode_SMD:D_SOD-123F", "12V zener", {1: "+12V_RP", 2: "Q1_G"}, block="PWR12")
res(s, "100k", "Q1_G", "GND", block="PWR12")
part("D11", "D_TVS", "Diode_SMD:D_SMB", "SZ1SMB13AT3G", {1: "+12V_RP", 2: "GND"}, mpn="SZ1SMB13AT3G", block="PWR12")
pins = {1: "GND", 3: "GND", 14: "EF12_EN", 15: "EF12_OVP", 16: "GND", 17: "EF12_ILIM", 18: "EF12_DVDT", 21: "GND"}
pins.update({i: "+12V_SW" for i in range(4, 9)})
pins.update({i: "+12V_RP" for i in range(9, 14)})
part("U9", "TPS25940A-Q1", "Package_DFN_QFN:Texas_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm_EP1.6x2.6mm_ThermalVias",
     "TPS25940AQRVCRQ1", pins, mpn="TPS25940AQRVCRQ1", block="PWR12")
res(s, "137k 1%", "+12V_RP", "EF12_EN", block="PWR12")
res(s, "6.04k 1%", "EF12_EN", "EF12_OVP", block="PWR12")
res(s, "10.0k 1%", "EF12_OVP", "GND", block="PWR12")
res(s, "16.9k 1%", "EF12_ILIM", "GND", block="PWR12")
cap(s, "22nF", "EF12_DVDT", block="PWR12")
cap(s, "100nF 50V", "+12V_RP", fp=C0603, block="PWR12")
part("U10", "LM61495-Q1", "", "LM61495QRPHRQ1",
     {1: "GND", 2: "+12V_SW", 3: "BK_RBOOT", 4: "BK_CBOOT", 5: "+5V_IN", 6: "BK_VCC", 7: "BK_FB", 8: "GND",
      9: "BK_VCC", 11: "GND", 12: "BK_VCC", 13: "+12V_SW", 14: "+12V_SW", 15: "GND", 16: "BK_SW"},
     mpn="LM61495QRPHRQ1", block="PWR12")
part("L9", "L", "", "2.2uH IHLP5050EZ", {1: "BK_SW", 2: "+5V_IN"}, mpn="IHLP5050EZER2R2M5A", block="PWR12")
res(s, "0R", "BK_RBOOT", "BK_CBOOT", fp=R0603, block="PWR12")
cap(s, "100nF 50V", "BK_CBOOT", "BK_SW", fp=C0603, block="PWR12")
cap(s, "1uF 10V", "BK_VCC", block="PWR12")
cap(s, "100nF 50V", "+5V_IN", fp=C0603, block="PWR12")
for _ in range(4):
    cap(s, "10uF 50V", "+12V_SW", fp=C1210, block="PWR12")
for _ in range(2):
    cap(s, "470nF 50V", "+12V_SW", fp=C0603, block="PWR12")
for _ in range(8):
    cap(s, "22uF 10V", "+5V_IN", fp=C0805, block="PWR12")
part("C9600", "C_Polarized", "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D", "150uF 10V polymer", {1: "+5V_IN", 2: "GND"},
     mpn="KEMET T598D157M010ATE045", block="PWR12")
res(s, "100k 0.1%", "+5V_IN", "BK_FB", block="PWR12")
res(s, "23.2k 0.1%", "BK_FB", "GND", block="PWR12")
res(s, "4.99k 1%", "+5V_IN", "BK_FF", block="PWR12")
cap(s, "10pF C0G", "BK_FF", "BK_FB", block="PWR12")
'''


def sub(text, old, new, count):
    assert text.count(old) == count, (old, text.count(old), count)
    return text.replace(old, new)


def main(out):
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copytree(here, out, dirs_exist_ok=True, ignore=shutil.ignore_patterns("sims", "si", "thermal-mech", "impact-electronics"))
    p = os.path.join(out, "design.py")
    t = open(p).read()
    t = sub(t, '"PWR 5.2V IN", {1: "+5V_IN", 2: "+5V_IN"', '"PWR 12V IN", {1: "+12V_IN", 2: "+12V_IN"', 1)
    t = sub(t, '"64.9k 1%", f"DS{p}_ILIM"', '"26.1k 1%", f"DS{p}_ILIM"', 1)
    t = sub(t, '"44.2k 1%", f"EF_{H}_ILIM"', '"21.0k 1%", f"EF_{H}_ILIM"', 1)
    t = sub(t, "TESTPOINTS = [", FRONT + "\nTESTPOINTS = [", 1)
    t = sub(t, 'FLAGS = ["+5V_IN", "GND"]', 'FLAGS = ["+5V_IN", "+12V_RP", "GND"]', 1)
    open(p, "w").write(t)
    sys.path.insert(0, out)
    import generate_kicad as G
    G.OUT = out
    G.write_footprints(); G.write_schematic(); G.write_project()
    print("parts", len(G.D.PARTS), "nets", len(G.D.nets()),
          "single-pin", [k for k, v in G.D.nets().items() if len(v) < 2])


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
