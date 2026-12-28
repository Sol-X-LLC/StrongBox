#!/usr/bin/env python3
"""Markdown requirement tables from results/*.csv (so no number is retyped). usage: requirements_md.py resultsdir > tables.md"""
import csv, json, sys
D = sys.argv[1]
rd = lambda n: list(csv.DictReader(open(f"{D}/{n}")))
S = json.load(open(f"{D}/summary.json")); cs = {r["case"]: r for r in rd("cases_summary.csv")}; pt = rd("part_temps.csv")
P = lambda *a: print(*a)
def table(h, rows):
    P("| " + " | ".join(h) + " |"); P("|" + "---|" * len(h))
    for r in rows: P("| " + " | ".join(str(x) for x in r) + " |")
    P()
ORDER = ["HX3 hub", "USB mux", "USB-C receptacle (Molex 105450-0101)", "Micro-Fit header", "buck Q1", "eFuse Q1", "port switch", "polymer cap Q200 (KEMET T598D157M010ATE045 per bom.csv)",
         "crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv)", "ESD array", "logic", "inductor", "ferrite", "TVS", "chip resistor"]
def matrix(title, cases):
    cases = [c for c in cases if c in cs]
    if not cases: return
    P(f"### {title}\n")
    P("Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated "
      "operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.\n")
    fams = [f for f in ORDER if any(r["family"] == f for r in pt)] + sorted({r["family"] for r in pt} - set(ORDER))
    rows = []
    for f in fams:
        row = [f, next(r["rated_max_C"] for r in pt if r["family"] == f)]
        for c in cases:
            r = next((r for r in pt if r["case"] == c and r["family"] == f), None)
            row.append("-" if not r else f"{float(r['board_T_under_part_C']):.1f} ({float(r['margin_to_max_K']):+.1f}) {'PASS' if float(r['margin_to_max_K']) >= 0 else '**FAIL**'}")
        rows.append(row)
    rows.append(["board maximum (laminate)", "see Tg row"] + [cs[c]["T_board_max_C"] for c in cases])
    rows.append(["heat: parts + Joule, W", ""] + [f"{float(cs[c]['Q_parts_W']):.2f} + {float(cs[c]['Q_joule_W']):.3f}" for c in cases])
    rows.append(["leaves by plate / radiation / gas, W", ""] + [f"{float(cs[c]['out_plate_W']):.2f} / {float(cs[c]['out_rad_W']):.3f} / {float(cs[c]['out_gas_W']):.3f}" for c in cases])
    rows.append(["energy-balance closure", ""] + [cs[c]["energy_closure"] for c in cases])
    table(["part family", "rated max C"] + [f"`{c}`" for c in cases], rows)
matrix("(a) Conditioned enclosure, vacuum (conduction + radiation), 5 V board as built, design load", ["a_design_0", "a_design_25", "a_design_70", "a_design_70_k1", "a_typical_70", "a_INFO_design_m40"])
matrix("(b) Plate at the literal upper temperatures, powered, vacuum", ["b_design_85", "b_design_105", "b_design_125", "b_design_125_k1"])
matrix("(c) Vacuum / lunar variants at plate +70 C: no convection in any of them", ["c_design_70_condonly", "c_design_70_condonly_k1", "c_design_70_rad_black", "c_design_70_noped", "c_design_70_grips"])
matrix("(c) 900 mA per port and the inferred 12 V front end (NOT on the board), vacuum, plate +70 C", ["c_usb900_5V_70", "c_usb900_5V_70_k1", "c_usb900_12V_70", "c_usb900_12V_70_ped", "c_design_12V_70", "c_design_12V_70_ped"])
matrix("(d) EARTH-LAB ONLY: still-air film 5 W/m2/K (ASSUMED) + radiation. Not valid for the Moon.", ["d_EARTHLAB_design_25_air", "d_EARTHLAB_design_25_air_k1", "d_EARTHLAB_design_70_air"])
matrix("Previous stackup (Rogers RO4003C / RO4450F) on the same copper, vacuum, plate +70 C", ["r_rogers_design_70", "r_rogers_design_70_k1", "r_rogers_usb900_12V_70", "a_design_70", "a_design_70_k1"])
P("### Hub rise over the plate and junction estimate\n")
rows = []
for c, r in cs.items():
    if c.startswith(("a_", "b_", "c_", "d_", "r_")):
        h = next((x for x in pt if x["case"] == c and x["family"] == "HX3 hub"), None)
        if h: rows.append([f"`{c}`", r["T_plate_C"], r["k_scale"], r["hub_rise_max_K"], r["hub_rise_mean_K"], h["board_T_under_part_C"], h["junction_estimate_C"],
                           round(float(h["board_T_under_part_C"]) + float(h["P_W"]) * 18.9, 1), "PASS" if float(h["board_T_under_part_C"]) + float(h["P_W"]) * 18.9 <= 125 else "**FAIL**"])
table(["case", "plate C", "k scale", "hub rise max K", "hub rise mean K", "EPAD copper C", "TJ at theta-JC 1.62, C", "TJ at theta-JC 18.9, C", "TJ <= 125 C (worse theta)"], rows)
for name, title in (("ir_drop_per_port.csv", "IR drop per port"), ("nets_joule.csv", "Joule heat and worst copper drop per net"), ("mesh_study.csv", "Mesh study (thermal only, design load, plate +70 C, k x0.5)"),
                    ("crosscheck_repo_fv.csv", "Cross-check against the repo finite-volume model (superseded board 23ebad30, Rogers stackup, conduction only)"),
                    ("routing_delta.csv", "Superseded routing against the board of record (coarse mesh, coupled)"), ("sink_balance.csv", "Plate and sink balance (strap 0.35 W/K, parasitic 0.0841 W/K from thermal-mech)"),
                    ("heatsink_view.csv", "Heat-sink view: parts rated below +125 C"), ("verification.csv", "Closed-form verification")):
    try: r = rd(name)
    except FileNotFoundError: continue
    if not r: continue
    P(f"### {title}\n"); h = list(r[0]); table([x.replace("_", " ") for x in h], [[x[k] for k in h] for x in r])
P("### Hand network bracket for one hub (K/W, nominal conductivity)\n"); P("```"); P(json.dumps(S["hand_network"], indent=1)); P(json.dumps(S["plate_spreading"], indent=1)); P("```")
