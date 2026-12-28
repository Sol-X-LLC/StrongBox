#!/usr/bin/env python3
"""Print the results table of README.md from summary.json (no solve). usage: therm_table.py <results dir> <holes36 candidate-thermal.json>"""
import json, sys
S = json.load(open(sys.argv[1] + "/summary.json")); B = json.load(open(sys.argv[2]))["cases"]; C = S["cases"]
names = [("a_design_0", "design load, plate 0 C"), ("a_design_70", "design load, plate +70 C"), ("a_design_85", "design load, plate +85 C (soft case)"),
         ("a_design_105", "design load, plate +105 C"), ("a_design_125", "design load, plate +125 C"), ("a_boundown_70", "bound load, plate +70 C"),
         ("a_usb900_5V_70", "900 mA on six ports, plate +70 C (soft case)"), ("a_usb900_5V_85", "900 mA on six ports, plate +85 C (soft case)"),
         ("pmax_design_70", "design load, plate +70 C, maximum part power"), ("m_design_70_h3_250", "mesh check h3_250: design load, plate +70 C, part heat only"),
         ("g_design_70_u250", "mesh check u250 (5.0 million cells): design load, plate +70 C, part heat only")]
print("Board temperature under the part, C. \"Earlier board\" is `../results-r4-holes36/` (board `f774f3e4...`, HD3SS3220 on all eight ports, construction R4).\n")
print("| Case | Hubs U1 / U2 | Earlier board | Warmest switch | Warmest Type-C controller | Parts over rating (hubs at 85 / at 105) | Warmest plate with every part in rating, hubs at 85 / at 105 (set by) | Energy closure |")
print("|---|---|---|---|---|---|---|---|")
for k, n in names:
    if k not in C: print("| %s | UNMEASURED ON THIS BOARD (case not solved in the time available) | | | | | | |" % n); continue
    c = C[k]; b = B.get(k, {}).get("after_36_holes")
    print("| %s | %.1f / %.1f | %s | %s %.1f | %s %.1f | %d / %d | %.1f (%s) / %.1f (%s) | %.1e |" % (n, c["U1"], c["U2"], "%.1f / %.1f" % (b["U1"], b["U2"]) if b else "-",
        c["hottest_switch"][0], c["hottest_switch"][1], c["hottest_cc_controller"][0], c["hottest_cc_controller"][1], c["over_rating_hub85"], c["over_rating_hub105"],
        c["plate_limit_hub85"][0], c["plate_limit_hub85"][1], c["plate_limit_hub105"][0], c["plate_limit_hub105"][1], c["energy_closure"]))
if "a_design_70" in C:
    d = C["a_design_70"]; l85, l105 = d["plate_limit_hub85"], d["plate_limit_hub105"]
    print("\nVerdict against the +63 C plate design target, design load, calculation only:\n")
    print("| Basis | Warmest allowed plate, zero margin | With 10 K margin | Limit | Verdict |\n|---|---|---|---|---|")
    for lab, l in (("hubs against the 85 C of their ambient table (conservative)", l85), ("hubs against 105 C", l105)):
        print("| %s | %.1f C (set by %s) | %.1f C | 63 C | %s |" % (lab, l[0], l[1], l[0] - 10, "PASS" if l[0] - 10 >= 63 else ("PASS at zero margin, FAIL with 10 K margin" if l[0] >= 63 else "FAIL")))
    print("\nParts with a rating in `bom.csv`: %d; rated below +105 C: %d; below +125 C: %d (those plates cannot be met whatever the solve says)." % (S["parts_with_rating"], S["parts_rated_below_105C"], S["parts_rated_below_125C"]))
if S["not_solved"]: print("\nNot solved on this board in the time available (UNMEASURED ON THIS BOARD): " + ", ".join("`%s`" % x for x in S["not_solved"]) + ".")
