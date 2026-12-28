#!/usr/bin/env python3
"""usage: make_final.py WIDENED.json OUTDIR -> OUTDIR/STACKUP-ROGERS.json (final) and STACKUP-ROGERS.md.
Numbers come from solve_results.json, atlc_results.json, trim_results.json, census.json in OUTDIR."""
import json, sys, os, hashlib, math
src, d = sys.argv[1], sys.argv[2]
J = json.load(open(src)); load = lambda n: json.load(open(os.path.join(d, n)))
R, A, T, C = load("solve_results.json"), load("atlc_results.json"), load("trim_results.json"), load("census.json")
rows = [[l["name"], l["type"], l["t_mm"], l.get("material"), l.get("er"), l.get("df")] for l in J["layers"]]
rsha = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
assert rsha == J["rows_sha256"], rsha
bsha = C["board_sha256"]
atlc = {(a["kind"], a["px_um"]): a for a in A}
def atlc_txt(k): return ", ".join("%.2f at %g um (%+.2f %% vs solver A on the same pixel geometry)" % (a["zdiff"], a["px_um"], a["atlc_vs_xs2d_pct"]) for a in A if a["kind"] == k)
o, i = R["outer_A_xs2d"]["extrapolated"], R["inner_A_xs2d"]["extrapolated"]
od, idl = R["outer_loss_delay"], R["inner_loss_delay"]
J["status"] = "final"
J["status_scope"] = "Final = the row values, hash and solved numbers lanes bind to. The CONSTRUCTION is WORKING: no fabricator has confirmed it, and it fails three ECSS-Q-ST-70-12C reference rules (open owner decision). Not a release for any fabrication."
J["rules"] += [
    {"id": "R1-CU", "text": "Inner layers 0.5 oz only: one RO4450F ply fills at most 0.046 mm of facing copper (PUB 92-005 p.2); R1 uses 0.036 mm on the inner openings. No margin for 1 oz."},
    {"id": "R1-FOIL", "text": "Outer foil type is not chosen. Rows carry CU4000; CU4000 LoPro adds about 0.009 mm (outer pairs %.1f ohm nominal, pressed range 0.090 to 0.126 mm). The fab drawing must name the foil." % R["lopro_outer"]["nominal"]}]
g = J["geometry_90ohm"]
g["note"] = "EXISTING routed width/gap kept (no re-route). Nominal passes on every pair layer; tolerance corners do NOT (see corners)."
g["outer"].update(zdiff_ohm=round(o, 1), tpd_ps_per_mm=od["tpd_ps_per_mm"])
g["inner"].update(zdiff_ohm=round(i, 1), tpd_ps_per_mm=idl["tpd_ps_per_mm"])
g["inner"].pop("zdiff_range_ohm_pressed_0p083_to_0p101", None)
g["inner"]["zdiff_range_ohm_pressed_0p064_to_0p104"] = [R["inner_pressed_sweep"]["0.064"], R["inner_pressed_sweep"]["0.104"]]
g["outer"]["zdiff_range_ohm_pressed_0p081_to_0p117"] = [R["outer_pressed_sweep"]["0.081"], R["outer_pressed_sweep"]["0.117"]]
for k, n in (("outer", "outer"), ("inner", "inner")):
    t = R[n + "_tolerance"]
    g[k]["corners_ohm"] = {m: {"rss": t[m]["rss"], "all_worst": t[m]["all_worst"]} for m in t}
    g[k]["loss_dB_per_mm_Rq2um_ASSUMED"] = {f: R[n + "_loss_delay"][f]["total_dB_per_mm_by_Rq_um"]["2.0"] for f in ("2.5 GHz", "5.0 GHz")}
g["solver"] = "A xs2d (finite volume, 0.5 um mesh + extrapolation) %.2f/%.2f; B fd2d (finite difference, energy) %.2f/%.2f; C atlc 4.6.1 (third-party) outer/inner, see STACKUP-ROGERS.md; outer/inner ohm" % (o, i, R["outer_B_fd2d"]["extrapolated"], R["inner_B_fd2d"]["extrapolated"])
J["board_sha256_solved_against"] = bsha
J["sim_copy"].pop("sim_copy_board_sha256_for_this_file_status", None)
J["sim_copy"]["sim_copy_board_sha256"] = "@SIMSHA@"
J["sim_copy"]["how"] = J["sim_copy"]["how"].replace("STACKUP-ROGERS.json", "rogers-R1/STACKUP-ROGERS.json")
J["sim_copy"]["apply_check"] = "scratch run of stackup/apply_stackup.py on the bbe2880 board: written, then --check exit 0"
J["note"] = "FINAL by lane rogers-stackup (bt100rg) 2026-12-27. rows_sha256 unchanged from the candidate; t_range_mm widened per the audit lane (Rogers ply 0.102 +/-0.018 mm), so consumers must use the new corners."
J["open_owner_decisions"] = ["Which PCB standard applies. Against ECSS-Q-ST-70-12C Rev.1 (reference only) R1 fails: two prepreg sheets per opening (R1 has 1), 0.100 mm designed dielectric (0.086/0.099), via aspect ratio <=7 (8.1)."]
J["fabricator_confirmation_owed"] = [
    "Pressed thickness of one RO4450F ply over In2/In3 and In4/In5 and under the outer foil on this copper pattern",
    "Foil-bonded outers: CU4000 or CU4000 LoPro foil, and peel strength under connector pads",
    "Single-ply fill at about 750 psi with 0.036 mm facing copper",
    "Rogers technical-service review: more than six metal layers (PUB 92-005 p.2)",
    "Etched width tolerance on 0.11/0.14 mm lines, finished copper, mask product and thickness",
    "Layer registration, 0.20 mm drill in 1.62 mm (aspect 8.1), plating thickness",
    "Bondply shelf life (6 months from shipment) and stock",
    "All of the above only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed); R1 was selected without vendor contact"]
json.dump(J, open(os.path.join(d, "STACKUP-ROGERS.json"), "w"), indent=1)

H = "rows_sha256 `%s`, board sha256 `%s`" % (rsha, bsha)
def tol_table(n):
    t = R[n + "_tolerance"]["plus_etched_width"]
    out = ["| Parameter (low / high) | ohm at low | ohm at high |", "|---|---|---|"]
    for k, v in t["single"].items():
        out.append("| %s: %g / %g | %.1f | %.1f |" % (k, *v["range"], v["zdiff_at_low"], v["zdiff_at_high"]))
    for m, lab in (("material_and_process", "without width"), ("plus_etched_width", "with width +-10 %")):
        v = R[n + "_tolerance"][m]
        out.append("| root-sum-square, %s | %.1f | %.1f |" % (lab, *v["rss"]))
        out.append("| all-worst, %s | %.1f | %.1f |" % (lab, *v["all_worst"]))
    return "\n".join(out)
md = ["# T1004625 Rogers R1 stackup (RO4003C core + RO4450F bondply, 8 layers, 1.620 mm)", "",
 "Status: rows and numbers **final**; construction **WORKING** (no fabricator has confirmed it). Evidence: CALCULATED (2D field solvers), VENDOR (Rogers publications), ASSUMED (pressed thickness, finished copper, mask, etch, roughness), TOOL (board census). Nothing is built or measured; not for fabrication. Any fabricator step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed).", "",
 "Binding: " + H + " (PR #4 head bbe2880). FR-4 / Isola 370HR is comparison-only (kept in stackup/).", "",
 "## Layers", "", "| Layer | Type | Material | mm | Range mm | Dk | Df | Evidence |", "|---|---|---|---|---|---|---|---|"]
for l in J["layers"]:
    rng = "%g to %g" % tuple(l["t_range_mm"]) if "t_range_mm" in l else ("+-%g" % l["t_tol_mm"] if "t_tol_mm" in l else ("0.033 to 0.050" if l["name"] in ("F.Cu", "B.Cu") else ""))
    md.append("| %s | %s | %s | %.3f | %s | %s | %s | %s |" % (l["name"], l["type"], l.get("material", "copper"), l["t_mm"], rng, l.get("er", ""), l.get("df", ""), l["evidence"].split(" ")[0]))
th = R["thickness"]
md += ["", "Thickness: nominal %.3f mm; root-sum-square %s; all-worst %s; window 1.44 to 1.76 mm (all-worst is outside at both ends)." % (th["nominal_mm"], th["rss_mm"], th["all_worst_mm"]), "",
 "## Reference planes", "", "| Signal layer | Nearest plane | Far plane | Pair copper on bbe2880 | Rule |", "|---|---|---|---|---|",
 "| F.Cu | In1 GND, 0.099 mm | none | %s mm | routed 0.14 / 0.11 |" % C["pair_copper_mm_by_layer"]["F.Cu"],
 "| In2.Cu | In3 GND, 0.086 mm | In1 GND, 0.305 mm | %s mm | routed 0.11 / 0.13 |" % C["pair_copper_mm_by_layer"]["In2.Cu"],
 "| In5.Cu | In4 split POWER, 0.086 mm | In6 GND, 0.305 mm | %s mm | R1-IN5: pairs forbidden |" % C["pair_copper_mm_by_layer"]["In5.Cu"],
 "| B.Cu | In6 GND, 0.099 mm | none | %s mm | routed 0.14 / 0.11 |" % C["pair_copper_mm_by_layer"]["B.Cu"]]
s = C["in5_single_ended"]
md += ["", "Single-ended In5 nets (%d nets, %s mm): %d touch two or more In4 islands; %d have a split or void under them (%s mm over no In4 copper, own-via antipads within %s mm excluded). No owner limit; listed, not passed." % (s["nets_on_In5"], s["in5_track_mm"], s["nets_touching_two_or_more_islands"], s["nets_with_split_or_void"], s["over_no_In4_copper_mm"], s["own_via_exclusion_radius_mm"]), "",
 "| In5 net | In5 mm | mm over no In4 copper | In4 islands under it |", "|---|---|---|---|"]
md += ["| %s | %s | %s | %s |" % (r["net"], r["in5_mm"], r["over_no_In4_copper_mm"], " ".join(r["In4_islands_under"])) for r in s["rows"] if len(r["In4_islands_under"]) > 1 or r["over_no_In4_copper_mm"] > 0.2]
md += ["", "## Differential impedance, routed geometry, nominal (target 90, window 81 to 99 ohm)", "",
 "| Layers | A xs2d (mesh 2/1/0.5 um, extrapolated) | B fd2d | C atlc | Verdict nominal |", "|---|---|---|---|---|"]
for n, k, lab in (("outer", "ms", "F.Cu, B.Cu"), ("inner", "sl", "In2.Cu")):
    a = R[n + "_A_xs2d"]
    md.append("| %s | %s, %.2f | %.2f | %s | PASS |" % (lab, "/".join("%.2f" % v for v in a["zdiff"]), a["extrapolated"], R[n + "_B_fd2d"]["extrapolated"], atlc_txt(k)))
md += ["", "A and B are separate codes from the same project; C is the independent third-party solver. Tolerance runs use a 2 um mesh (about 0.25 % below the extrapolated value). Pour beside pairs: none within 0.5 mm on all but 1.1 mm of F.Cu pair copper, so no coplanar correction.", "",
 "## Tolerance: outer pairs", "", tol_table("outer"), "", "## Tolerance: inner pairs", "", tol_table("inner"), "",
 "Pressed-thickness sweep, ohm: inner " + json.dumps(R["inner_pressed_sweep"]) + "; outer " + json.dumps(R["outer_pressed_sweep"]) + " (0.108 and 0.126 are the LoPro cases).", "",
 "**Corner verdict: FAIL on both pair classes.** Nominal is inside the window; the stated corners are not. Outer low corner: %.1f ohm root-sum-square, %.1f all-worst (with width)." % (R["outer_tolerance"]["plus_etched_width"]["rss"][0], R["outer_tolerance"]["plus_etched_width"]["all_worst"][0]), "",
 "## Width trim OPTION for the routing owner (not applied)", "",
 "| Layers | width / gap for 90 ohm at the same pitch |", "|---|---|"]
md += ["| %s | %.4f / %.4f mm (pitch %g) |" % (lab, R[n + "_trim_option_90ohm"]["width_mm"], R[n + "_trim_option_90ohm"]["gap_mm"], R[n + "_trim_option_90ohm"]["pitch_mm"]) for n, lab in (("outer", "F.Cu, B.Cu"), ("inner", "In2.Cu"))]
tt = T["plus_etched_width"]; tm = T["material_and_process"]
md += ["", "Trimmed outer (0.1316 / 0.1184): root-sum-square %s without width error, %s with; all-worst %s. It lifts the low corner inside the window and pushes the high corner out. The root-sum-square spread is wider than the 18 ohm window, so no single width passes every corner; tighter pressed thickness, mask and etch control from a fabricator would be needed. The inner pairs are already centred." % (tm["rss"], tt["rss"], tt["all_worst"]), "",
 "## Delay and loss", "", "| Layers | delay ps/mm | 2.5 GHz dB/mm (dielectric + conductor) | 5 GHz dB/mm | Rq bracket 1.0 to 2.8 um at 2.5 / 5 GHz |", "|---|---|---|---|---|"]
for lab, v in (("F.Cu, B.Cu", od), ("In2.Cu", idl)):
    f = lambda q: v[q]["total_dB_per_mm_by_Rq_um"]
    md.append("| %s | %.3f | %.4f (%.4f + %.4f) | %.4f | %.4f-%.4f / %.4f-%.4f |" % (lab, v["tpd_ps_per_mm"], f("2.5 GHz")["2.0"], v["2.5 GHz"]["dielectric_dB_per_mm"], f("2.5 GHz")["2.0"] - v["2.5 GHz"]["dielectric_dB_per_mm"], f("5.0 GHz")["2.0"], f("2.5 GHz")["1.0"], f("2.5 GHz")["2.8"], f("5.0 GHz")["1.0"], f("5.0 GHz")["2.8"]))
md += ["", "Layer velocity difference %.3f ps/mm. Roughness Rq 2.0 um is ASSUMED (Hammerstad). Dk has no dispersion model; core Df 0.0021 at 2.5 GHz, 0.0023 at 5 GHz (interpolated), bondply 0.004 (10 GHz value, ASSUMED). Conductor loss by Wheeler's rule." % (idl["tpd_ps_per_mm"] - od["tpd_ps_per_mm"]), "",
 "## Via stubs (through vias on pair nets, %d total)" % C["pair_vias"]["total"], "", "| Transition | count | unused barrel mm | quarter-wave GHz (er 3.52) |", "|---|---|---|---|"]
for k, v in C["pair_vias"]["by_transition"].items():
    st = max(v.get("stub_top_mm", 0), v.get("stub_bottom_mm", 0))
    md.append("| %s | %d | %.3f | %s |" % (k, v["count"], st, "%.0f" % (299.79 / (4 * st * math.sqrt(3.52))) if st else "no stub"))
md += ["", "The quarter-wave figure ignores pad and antipad capacitance, which lowers it.", "", "## Fabricator must confirm (none done)", ""] + ["- " + x for x in J["fabricator_confirmation_owed"]]
md += ["", "## Open owner decision", "", "- " + J["open_owner_decisions"][0], "",
 "Thermal, CTE, via fatigue and outgassing: lane rogers-thermal (bt100rg-thermal).", "", "## Files", "",
 "STACKUP-ROGERS.json; census.py + census.json; solve.py, atlc_run.py, trim_check.py, make_final.py and their results. solve.py needs xs2d.py, fd2d_ref.py, stack.py from ../solver. Sources: Rogers PUB 92-004, 92-005 and the RO4400 data sheet (hashes in the JSON rows)."]
open(os.path.join(d, "STACKUP-ROGERS.md"), "w").write("\n".join(md) + "\n")
print(rsha)
