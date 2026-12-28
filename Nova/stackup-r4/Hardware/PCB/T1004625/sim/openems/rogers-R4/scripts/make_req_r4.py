#!/usr/bin/env python3
"""Requirement verdicts for construction R4 from one run folder of run_r4.sh (pure Python).
IDs and limits: project SI acceptance list v1.2 (limits unchanged; the skew limit in time is recomputed from the R4 delays).
usage: make_req_r4.py <run folder with nominal/ corner_thin/ corner_thick/ zvia30/ zvia60/> [label]
Writes <run folder>/requirements.json and REQUIREMENTS-R4.md.  CALCULATED / SIMULATED; nothing built or measured."""
import json, math, pathlib, re, sys
R = pathlib.Path(sys.argv[1]); LABEL = sys.argv[2] if len(sys.argv) > 2 else ""
H = pathlib.Path(__file__).resolve().parents[1]; DESIGN = H.parents[2]
J = lambda n: json.load(open(R / n / "nets.json"))
nets = J("nominal"); corn = {k: J("corner_" + k) for k in ("thin", "thick")}; zv = {z: J("zvia%d" % z) for z in (30, 60)}
ROWS, BOARD = nets["rows_sha256"], nets["board_sha256"]
assert all(d["board_sha256"] == BOARD for d in list(corn.values()) + list(zv.values()))
stk = json.load(open(DESIGN / "stackup" / "rogers-R4" / "solve_results.json"))
real = lambda d: [r for r in d["channels"] if not r["channel"].startswith("CHECK") and "error" not in r]
ss = [r for r in real(nets) if not r["usb2"]]; u2 = [r for r in real(nets) if r["usb2"]]
err = [r for r in nets["channels"] if "error" in r]
census, xt, TL = nets["census"], nets["crosstalk"], nets["target_lines"]
rows = []


def row(i, check, value, limit, source, verdict, evidence, note="", marginal=False):
    rows.append(dict(marginal=marginal, id=i, check=check, value=value, limit=limit, limit_source=source, verdict=verdict, rows_sha256=ROWS, board_sha256=BOARD, evidence=evidence, note=note))


def rng(v, fmt="%.2f"):
    return (fmt + " to " + fmt) % (min(v), max(v))


inband = lambda z: 81 <= z <= 99
# SI-01 impedance
zt = {l: TL[l]["zdiff_ohm"] for l in ("F.Cu", "In2.Cu")}
row("SI-01a", "Zdiff of the target geometry, nominal (the target widths of the run, see the geometry class table)", "F.Cu/B.Cu %.2f ohm; In2 %.2f ohm" % (zt["F.Cu"], zt["In2.Cu"]), "81 to 99 ohm", "OWN-PRD D-10",
    "PASS" if all(inband(z) for z in zt.values()) else "FAIL", "nominal/nets.json target_lines; stackup/rogers-R4/solve_results.json (three solvers)")
to, ti = stk["R4_outer_tol_published"], stk["R4_inner_tol_published"]; fo, fi = stk["R4_outer_tol_fab_note"], stk["R4_inner_tol_fab_note"]
for i, name, t, f in (("SI-01b", "outer layers", to, fo), ("SI-01c", "In2", ti, fi)):
    ok = inband(t["rss"][0]) and inband(t["rss"][1]) and inband(t["all_worst"][0]) and inband(t["all_worst"][1])
    row(i, "Zdiff of the target geometry, tolerance corners, " + name, "published tolerances: root-sum-square %s ohm, all-worst %s ohm; proposed fab-note tolerances: root-sum-square %s, all-worst %s ohm" % (rng(t["rss"], "%.1f"), rng(t["all_worst"], "%.1f"), rng(f["rss"], "%.1f"), rng(f["all_worst"], "%.1f")),
        "81 to 99 ohm", "OWN-PRD D-10; corners per STK-07", "PASS" if ok else "FAIL", "stackup/rogers-R4/solve_results.json (stackup work, not re-solved here)",
        "" if ok else "FAIL (corner): nominal and root-sum-square meet the limit, the all-worst corner does not")
cls = nets["classes"]; other = [c for c in cls if not c["target"]]
ply = {}
for k, d in corn.items():
    for c in d["classes"]: ply.setdefault((c["layer"], c["w_mm"], c["gap_mm"]), {})[k] = c["zdiff_ohm"]
big = sorted(other, key=lambda c: -c["mm_p_leg_all_channels"])[:8]
row("SI-01f", "Zdiff of the other coupled geometries on the board (compact stretches and routed necks), nominal and ply corners",
    "; ".join("%s %.3f/%.3f: %.1f ohm (thin/thick ply %s), %.0f mm" % (c["layer"], c["w_mm"], c["gap_mm"], c["zdiff_ohm"], "/".join("%.1f" % ply.get((c["layer"], c["w_mm"], c["gap_mm"]), {}).get(k, float("nan")) for k in ("thin", "thick")), c["mm_p_leg_all_channels"]) for c in big),
    "81 to 99 ohm", "OWN-PRD D-10", "FAIL" if any(not inband(c["zdiff_ohm"]) for c in other) else "UNMEASURED", "nominal/nets.json classes; corner_thin, corner_thick",
    "only the ply-thickness corner is solved for these geometries: width, copper, mask and Dk corners are UNMEASURED, so no geometry here can be PASS; mm = P-leg length summed over the modelled channels (shared stretches counted once per channel)")
out_pct = [r["share_pct"]["coupled_out_of_band"] + r["share_pct"]["uncoupled"] for r in ss]
row("SI-01d", "Length of each SuperSpeed channel outside 81 to 99 ohm (coupled out-of-band geometry + uncoupled legs)", "%s %% of each channel; of which coupled out of band %s %%, uncoupled %s %%" % (rng(out_pct, "%.1f"), rng([r["share_pct"]["coupled_out_of_band"] for r in ss], "%.1f"), rng([r["share_pct"]["uncoupled"] for r in ss], "%.1f")),
    "0 %", "OWN-PRD D-10", "FAIL" if max(out_pct) > 0 else "PASS", "nominal/nets.json share_pct", "uncoupled legs are modelled as two isolated 0.10 mm traces (%.0f ohm differential on F.Cu, %.0f on In2), as in the R1 run" % (2 * TL["F.Cu"]["isolated_0p10_z_ohm"], 2 * TL["In2.Cu"]["isolated_0p10_z_ohm"]))
tg = [r["share_pct"]["target"] for r in ss]; ib = [r["share_pct"]["other_in_band"] for r in ss]
row("SI-02", "SuperSpeed copper coupled at the solved target width/gap, per channel (guideline limit)", "target geometry %s %%; other geometry inside 81 to 99 ohm nominal %s %%; coupled out of band %s %%; uncoupled %s %% (%d channels)" % (rng(tg, "%.1f"), rng(ib, "%.1f"), rng([r["share_pct"]["coupled_out_of_band"] for r in ss], "%.1f"), rng([r["share_pct"]["uncoupled"] for r in ss], "%.1f"), len(ss)),
    "100 %", "OWN-PRD D-10 wording", "FAIL" if min(tg) < 100 else "PASS", "nominal/nets.json share_pct (table below)")
row("SI-02e", "Same, earlier-run limit (coupled at the target geometry)", "minimum %.1f %%" % min(tg), "80 %", "earlier run, acceptance v1.2 section 2a", "FAIL" if min(tg) < 80 else "PASS", "nominal/nets.json", "coupled at any geometry: minimum %.1f %%" % min(r["coupled_pct"] for r in ss))
# loss
allc = [nets] + list(corn.values()) + list(zv.values()); ssr = lambda d: [r for r in real(d) if not r["usb2"]]
il = [-r["sdd21_db"]["2.5GHz"] for r in ss]; il5 = [-r["sdd21_db"]["5GHz"] for r in ss]; ilc = [-r["sdd21_db"]["2.5GHz"] for d in allc for r in ssr(d)]
wil = max(ss, key=lambda r: -r["sdd21_db"]["2.5GHz"])
row("SI-03", "SuperSpeed insertion loss at 2.5 GHz, conductor + dielectric + vias + mux model (guideline limit)", "%s dB at Rq %.1f um, worst over ply-corner and via sweeps %.2f dB; worst channel %s" % (rng(il), nets["roughness_rq_um"], max(ilc), wil["channel"]), "<= 2.5 dB", "USB 3.0 budget device-side allocation (secondary source)",
    "PASS" if max(ilc) <= 2.5 else "FAIL", "nominal, corner_*, zvia*/nets.json", "mux loss is a datasheet-typical model (1.07 dB), not a maximum; roughness is an assumption; one roughness value run", marginal=max(ilc) > 0.9 * 2.5)
row("SI-03e", "Same, earlier-run limit", "worst %.2f dB" % max(ilc), "<= 5.0 dB", "earlier run, acceptance v1.2 section 2a", "PASS" if max(ilc) <= 5.0 else "FAIL", "nominal/nets.json")
row("SI-04", "Same at 5 GHz", "%s dB" % rng(il5), "none", "none", "UNMEASURED", "nominal/nets.json", "reported only")
w11n = max(r["sdd11_worst_db_to_2p5GHz"][0] for r in ss); w11c = max(r["sdd11_worst_db_to_2p5GHz"][0] for d in allc for r in ssr(d))
nbad = sum(r["sdd11_worst_db_to_2p5GHz"][0] > -10 for r in ss); wrl = max(ss, key=lambda r: r["sdd11_worst_db_to_2p5GHz"][0])
chk = {r["channel"]: r["sdd11_worst_db_to_2p5GHz"][0] for r in nets["channels"] if r["channel"].startswith("CHECK")}
row("SI-05", "Differential return loss 0.1 to 2.5 GHz per channel", "nominal worst %.2f dB (%s); %d of %d channels above -10 dB; worst over ply-corner and via sweeps %.2f dB" % (w11n, wrl["channel"], nbad, len(ss), w11c), "<= -10 dB", "WORKING (no board-only USB limit exists)",
    "FAIL" if w11c > -10 else "PASS (working limit)", "nominal, corner_*, zvia*/nets.json", "model-bound: the mux model alone is %.2f dB and mux + ESD %.2f dB, so this limit cannot be met by copper changes alone" % (chk["CHECK_MUX_ALONE"], chk["CHECK_MUX_PLUS_ESD_ALONE"]), marginal=abs(w11c + 10) < 0.5)
# skew: 0.12 mm (5 mil) times the delay of the target line
LO, LI = round(0.12 * TL["F.Cu"]["delay_ps_per_mm"], 3), round(0.12 * TL["In2.Cu"]["delay_ps_per_mm"], 3)
lim = lambda r: LI if sum(s["by_layer_p"].get("In2.Cu", 0) for s in r["sections"]) > r["length_p_mm"] / 2 else LO
sk = lambda r: max(abs(r["skew_ps_tdt_p_minus_n"]), abs(r["skew_ps_sum_of_delays_p_minus_n"]))
over = [r for r in ss if sk(r) > lim(r)]; near = [r for r in ss if 0.9 * lim(r) < sk(r) <= lim(r)]
row("SI-06", "SuperSpeed intra-pair skew in time, per channel (vias and layers included)", "worst %.2f ps; %d of %d over limit (%s); %d more within 10 %% of it" % (max(map(sk, ss)), len(over), len(ss), ", ".join("%s %.2f ps" % (r["channel"], sk(r)) for r in over) or "none", len(near)),
    "<= %.3f ps (mostly outer) / %.3f ps (mostly In2)" % (LO, LI), "TI SLLU149E 5 mil (0.12 mm) x the solved R4 delay %.4f / %.4f ps/mm" % (TL["F.Cu"]["delay_ps_per_mm"], TL["In2.Cu"]["delay_ps_per_mm"]), "FAIL" if over else "PASS", "nominal/nets.json",
    "larger of the sum-of-delays and the time-domain (TDT) figure per channel; copper length mismatch over 0.12 mm by net: %s" % (census["ss_over_0p12mm"] or "none"))
row("SI-06e", "Same, earlier-run limit", "worst %.2f ps" % max(map(sk, ss)), "<= 15 ps", "earlier run, acceptance v1.2 section 2a", "PASS" if max(map(sk, ss)) <= 15 else "FAIL", "nominal/nets.json")
UO, UI = round(1.25 * TL["F.Cu"]["delay_ps_per_mm"], 2), round(1.25 * TL["In2.Cu"]["delay_ps_per_mm"], 2)
ul = lambda r: UO if sum(s["by_layer_p"].get("In2.Cu", 0) for s in r["sections"]) < r["length_p_mm"] * 0.95 else UI
uf = sorted({r["channel"].split("_")[1] for r in u2 if sk(r) > ul(r)})
row("SI-07", "USB 2.0 intra-pair skew, including extra vias and their stubs", "worst %.1f ps; %d of %d pairs over (%s); copper + barrel length only: %s ps" % (max(map(sk, u2)), len(uf), len({r["channel"].split("_")[1] for r in u2}), ", ".join(uf) or "none", rng([abs(r["skew_ps_sum_of_delays_p_minus_n"]) for r in u2])),
    "<= %.2f ps (legs on two layers) / %.2f ps (inner)" % (UO, UI), "50 mil (1.25 mm), AN91378 as quoted in OWN-PRD D-10, x the solved R4 delay", "FAIL" if uf else "PASS", "nominal/nets.json", "USB 2.0 unit interval is 2083 ps (context only)")
row("SI-08", "Delay per mm", "target pair F.Cu/B.Cu %.4f, In2 %.4f ps/mm" % (TL["F.Cu"]["delay_ps_per_mm"], TL["In2.Cu"]["delay_ps_per_mm"]), "none", "none", "UNMEASURED", "nominal/nets.json target_lines", "reported only; 5 GHz value not separately solved (quasi-static)")
ssx = [c for c in xt["cases"] if not c["judged"].startswith("USB2")]; ux = [c for c in xt["cases"] if c["judged"].startswith("USB2")]
fmt = lambda c: "%s beside %s, %.1f mm on %s, edge gap min %.2f / median %.2f mm: %.1f dB" % (c["a"], c["b"], c["parallel_mm"], c["layer"], c["min_edge_gap_mm"], c["median_edge_gap_mm"], c["judged_db"])
row("SI-09a", "Crosstalk onto SuperSpeed pairs (same-layer runs closer than 0.70 mm edge to edge, 3 mm or longer)", "; ".join(map(fmt, ssx)) or "no case", "<= -37 dB", "WORKING (borrowed from the USB Type-C R1.4 3.7.2.1.3 mated-connector mask, informative; no board-level limit found)",
    "FAIL" if any(c["judged_db"] > -37 for c in ssx) else "PASS (working limit)", "nominal/nets.json crosstalk", "both pairs solved at the target geometry, cascaded over the routed gap profile (2D, ordered along the run's long axis)", marginal=any(abs(c["judged_db"] + 37) < 0.5 for c in ssx))
row("SI-09b", "Crosstalk between USB2 pairs", "; ".join(map(fmt, ux)) or "no case", "<= -37 dB", "WORKING, borrowed from the SuperSpeed limit", "FAIL" if any(c["judged_db"] > -37 for c in ux) else "PASS (working limit)", "nominal/nets.json crosstalk", "judged to 0.48 GHz")
row("SI-10", "3D mesh convergence on each headline slice", "no 3D slice has been run on this board", "loss <= 0.1 dB and Z <= 2 %", "WORKING", "UNMEASURED", "none", "the R1 slices describe another board and other rows")
un = census["reference_uncovered_mm"]; opn = sum(e["mm"] for e in un if e["where"] == "open" and e["ref"] in ("In1.Cu", "In3.Cu", "In6.Cu"))
near_ = {}
for e in un:
    if e["where"] != "open" and e["ref"] in ("In1.Cu", "In3.Cu", "In6.Cu"): near_[e["layer"]] = max(near_.get(e["layer"], 0), e["mm"])
row("SI-11", "Solid ground as the nearest plane under every pair segment", "%.2f mm over plane splits or open gaps; %s mm (summed over all pair nets) inside via or pad anti-pads" % (opn, ", ".join("%s %.1f" % kv for kv in sorted(near_.items())) or "0"), "0 mm", "stackup rule / OWN-PRD D-10",
    "FAIL" if (opn > 0 or near_) else "PASS", "nominal/nets.json census (TOOL: KiCad zone fills, 0.1 mm samples)")
row("SI-12", "Dielectric constants used", "RO4003C 3.55 / Df 0.0027; RO4450F 3.52 / Df 0.004 (10 GHz values; 2.5 GHz RO4450F UNMEASURED, bracketed 3.42 to 3.62 in the stackup corner solve)", "as stated", "Rogers data sheets via stackup/rogers-R4/STACKUP-ROGERS-R4.json", "PASS", "board stackup block = published rows (checked by nets_r4.py before it writes the hash)")
row("SI-13", "Solder mask in the 3D model", "no 3D model on this board", "bias stated", "3D tool limit", "UNMEASURED", "none")
eyes = [r["eye_full_link_7dB_cable_6p5dB_far"] for r in ss]
row("SI-14", "Eye, jitter, BER, compliance", "ISI-only ESTIMATE, full link: %s mV, %s UI" % (rng([e["mV"] for e in eyes], "%.0f"), rng([e["UI"] for e in eyes], "%.2f")), "needs hardware", "none", "UNMEASURED", "nominal/nets.json")
row("SI-15", "Test coupon specification", "the coupon in sim/openems/rogers-R1/coupon is drawn for construction R1 widths and rows", "layer, width, gap, reference, 90 ohm +/-10 %, pressed thickness", "WORKING", "UNMEASURED", "none", "an R4 coupon (0.30/0.17 outer, 0.16/0.125 In2) is owed")
v = census["vias"]; g = lambda k, f: v.get(k, {}).get(f, 0)
row("SI-16", "Via stub length, vendor layout rule", "SuperSpeed: %d of %d signal vias over 0.38 mm (max %.3f mm); USB2: %d of %d" % (g("SS", "over_0p38mm"), g("SS", "count"), g("SS", "max_stub_mm"), g("USB2", "over_0p38mm"), g("USB2", "count")), "< 0.38 mm", "TI SLLSES1E 9.1 / SPRAAR7J (15 mil)",
    "FAIL" if g("SS", "over_0p38mm") or g("USB2", "over_0p38mm") else "PASS", "nominal/nets.json census", "nets: %s" % ", ".join(v.get("SS", {}).get("nets_over", [])))
if g("SS", "max_stub_mm"):
    f_q = 299792458 / (4 * g("SS", "max_stub_mm") * 1e-3 * math.sqrt(nets["via_model"]["er"])) / 1e9
    row("STK-11", "Via stub quarter-wave resonance, SuperSpeed nets", "%.0f GHz (bare stub, %.3f mm)" % (f_q, g("SS", "max_stub_mm")), ">= 12.5 GHz", "WORKING", "PASS (working limit)" if f_q >= 12.5 else "FAIL", "nominal/nets.json", "pad capacitance lowers the real resonance")
row("STK-09", "Pair copper on In5", "%.3f mm" % census["in5_pair_copper_mm"], "0.000 mm", "rule R1-IN5 (kept for R4)", "PASS" if census["in5_pair_copper_mm"] == 0 else "FAIL", "nominal/nets.json census")
if err:
    row("SI-00", "Channels with no copper path in the model", "; ".join(r["channel"] for r in err), "0", "tool", "FAIL", "nominal/nets.json")

json.dump(dict(label=LABEL, rows_sha256=ROWS, board_sha256=BOARD, skew_limit_ps=dict(outer=LO, in2=LI), rows=rows,
               channels=[dict(channel=r["channel"], mm=r["length_p_mm"], share_pct=r["share_pct"], il_2p5_db=-r["sdd21_db"]["2.5GHz"], rl_worst_db=r["sdd11_worst_db_to_2p5GHz"][0], skew_ps=sk(r)) for r in real(nets)]), open(R / "requirements.json", "w"), indent=1)
md = ["# T1004625 signal integrity on Rogers R4: requirement verdicts" + (" (%s)" % LABEL if LABEL else ""), "",
      "**Simulation and calculation only. Nothing was built or measured. Working construction, not confirmed by any fabricator. Not ready for fabrication.**", "",
      "- Stackup rows sha256 `%s` (status: %s)" % (ROWS, nets["stackup_status"]),
      "- Board sha256 `%s`" % BOARD + (" - %s" % LABEL if LABEL else ""),
      "- Generated by `scripts/make_req_r4.py` from one `run_r4.sh` run. IDs and limits from the project SI acceptance list v1.2. Rows ending in \"e\" judge the same result against the earlier-run limit. Roughness Rq %.1f um (assumed)." % nets["roughness_rq_um"],
      "- Method: every 0.05 mm of pair copper takes its own geometry class (track width, edge gap to the partner leg), each class is solved on these rows; see `scripts/nets_r4.py`. Cases run: nominal, pressed-ply thin (0.164 / 0.147 mm) and thick (0.236 / 0.223 mm), via impedance 30 and 60 ohm.",
      "- Isola 370HR results elsewhere in `sim/openems/` are **NONCOMPLIANT stackup / comparison-only**.", "",
      "| ID | Check | Value | Limit | Limit source | Verdict | Rows | Board | Evidence | Note |", "|---|---|---|---|---|---|---|---|---|---|"]
md += ["| %s | %s | %s | %s | %s | **%s** | %s | %s | %s | %s |" % tuple([str(r[k] + (" MARGINAL" if k == "verdict" and r["marginal"] else "")).replace("|", "/") for k in ("id", "check", "value", "limit", "limit_source", "verdict")] + [ROWS[:8], BOARD[:8]] + [str(r[k]).replace("|", "/") for k in ("evidence", "note")]) for r in rows]
md += ["", "## Geometry classes found on the board (CALCULATED on these rows)", "", "| Layer | width mm | gap mm | Zdiff ohm | thin / thick ply ohm | delay ps/mm | P-leg mm over all channels | target |", "|---|---|---|---|---|---|---|---|"]
md += ["| %s | %.3f | %.3f | %.2f | %s | %.4f | %.1f | %s |" % (c["layer"], c["w_mm"], c["gap_mm"], c["zdiff_ohm"], " / ".join("%.1f" % ply.get((c["layer"], c["w_mm"], c["gap_mm"]), {}).get(k, float("nan")) for k in ("thin", "thick")), c["delay_ps_per_mm"], c["mm_p_leg_all_channels"], "yes" if c["target"] else "no") for c in sorted(cls, key=lambda c: -c["mm_p_leg_all_channels"])]
md += ["", "## Every channel (CALCULATED)", "", "| Channel | mm | target % | other in band % | coupled out of band % | uncoupled % | vias P/N | IL 2.5 GHz dB | IL 5 GHz dB | RL worst dB | skew ps | eye full link mV |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
md += ["| %s | %.1f | %.1f | %.1f | %.1f | %.1f | %d/%d | %.2f | %.2f | %.2f | %.2f | %s |" % (r["channel"], r["length_p_mm"], r["share_pct"]["target"], r["share_pct"]["other_in_band"], r["share_pct"]["coupled_out_of_band"], r["share_pct"]["uncoupled"], r["vias_p"], r["vias_n"], -r["sdd21_db"]["2.5GHz"], -r["sdd21_db"]["5GHz"], r["sdd11_worst_db_to_2p5GHz"][0], sk(r), r.get("eye_full_link_7dB_cable_6p5dB_far", {}).get("mV", "-")) for r in real(nets)]
(R / "REQUIREMENTS-R4.md").write_text("\n".join(md) + "\n")
for r in rows: print(r["id"], r["verdict"] + (" MARGINAL" if r["marginal"] else ""), "|", r["value"][:150])
