#!/usr/bin/env python3
"""Requirement verdicts for the Rogers R1 build, computed from ../results only (pure Python).
IDs and limits: project SI acceptance list v1.1.  Writes ../REQUIREMENTS.md and ../results/requirements.json.
usage: make_req.py"""
import json, math, pathlib, hashlib, re
H = pathlib.Path(__file__).resolve().parents[1]; R = H / "results"
J = lambda n: json.load(open(R / n))
nets, sens, lines = J("nets.json"), J("sens.json"), J("lines_R1.json")
corn = {k: J("corner_%s.json" % k) for k in ("thin", "thick", "lopro")}; zv = {z: J("zvia%d.json" % z) for z in (30, 60)}
# the same cases at 1.0 um roughness (the earlier assumption); the files above are at 2.0 um (the stackup report value)
R1N = J("rq1/nets.json"); R1C = [J("rq1/%s.json" % n) for n in ("corner_thin", "corner_thick", "corner_lopro", "zvia30", "zvia60")]
assert nets["roughness_rq_um"] == 2.0 and R1N["roughness_rq_um"] == 1.0
ROWS = nets["rows_sha256"]; SIMB = nets["board_sha256"]
BRANCH = "db5ba4634317fa20df7ccc6e82698ca82eb3f72e2d5cae1a7019237d1e4448f2"
assert SIMB == BRANCH
real = lambda d: [r for r in d["channels"] if not r["channel"].startswith("CHECK")]
ss = [r for r in real(nets) if not r["usb2"]]; u2 = [r for r in real(nets) if r["usb2"]]
census, xt = nets["census"], nets["crosstalk"]
NOM = {k: v["zdiff_ohm"] for k, v in sens["nominal"].items()}
sl = {p.stem: json.load(open(p)) for p in sorted((R / "slices").glob("*.json"))} if (R / "slices").exists() else {}
rows = []


def row(i, check, value, limit, source, verdict, evidence, note="", marginal=False):
    rows.append(dict(marginal=marginal, id=i, check=check, value=value, limit=limit, limit_source=source, verdict=verdict, rows_sha256=ROWS, board_sha256=BRANCH, evidence=evidence, note=note))


def rng(v, fmt="%.2f"):
    return (fmt + " to " + fmt) % (min(v), max(v))


# SI-01 impedance
cp = [r["coupled_pct"] for r in ss]
sF, sI = sens["sweeps"]["F.Cu"], sens["sweeps"]["In2.Cu"]
singles = lambda s: [x for k, v in s["single_zdiff_ohm"].items() for x in v]
iso = {r["layer"]: r["z_single_ohm"] for r in lines["rows"] if r["kind"] == "single" and r["w_mm"] == 0.1}
row("SI-01a", "Zdiff of the coupled routed geometry, nominal", "F.Cu/B.Cu %.2f ohm; In2 %.2f ohm" % (NOM["F.Cu"], NOM["In2.Cu"]), "81 to 99 ohm", "OWN-PRD D-10", "PASS" if all(81 <= NOM[k] <= 99 for k in ("F.Cu", "In2.Cu")) else "FAIL", "results/sens.json, lines_R1.json (CALCULATED)")
row("SI-01b", "Zdiff, tolerance corners, outer layers", "single-parameter %s ohm; root-sum-square %s ohm" % (rng(singles(sF), "%.1f"), rng(sF["rss_ohm"], "%.1f")), "81 to 99 ohm", "OWN-PRD D-10; corners per STK-07 (Rogers ply +/-0.018)", "PASS" if 81 <= min(singles(sF) + sF["rss_ohm"]) and max(singles(sF) + sF["rss_ohm"]) <= 99 else "FAIL", "results/sens.json", "thin ply 80.4, width +10 % 80.1, no mask 94.6")
ok_i = 81 <= min(singles(sI) + sI["rss_ohm"]) and max(singles(sI) + sI["rss_ohm"]) <= 99
row("SI-01c", "Zdiff, tolerance corners, In2", "single-parameter %s ohm; root-sum-square %s ohm" % (rng(singles(sI), "%.1f"), rng(sI["rss_ohm"], "%.1f")), "81 to 99 ohm", "as SI-01b", "PASS" if ok_i else "FAIL", "results/sens.json", "MARGINAL: the low end is within the 1 %% solver error of 81; straight linear stacking of every extreme gives %s; pressed thickness is the deciding unknown" % rng(sI["linear_stack_of_all_ohm"], "%.1f"))
row("SI-01d", "Length of routed SuperSpeed channel outside 81 to 99 ohm (uncoupled 0.10 mm legs)", "%s %% of each channel at about %.0f ohm (F.Cu) / %.0f ohm (In2)" % (rng([100 - x for x in cp], "%.1f"), 2 * iso["F.Cu"], 2 * iso["In2.Cu"]), "0 %", "OWN-PRD D-10", "FAIL" if min(cp) < 100 and not all(81 <= 2 * iso[k] <= 99 for k in iso) else "PASS", "results/nets.json", "breakouts at the connectors and mux; fix in routing")
row("SI-02", "SuperSpeed copper coupled at the solved width/gap, per channel (guideline limit)", "%s %% (32 channels)" % rng(cp, "%.1f"), "100 %", "OWN-PRD D-10 wording", "FAIL" if min(cp) < 100 else "PASS", "results/nets.json")
row("SI-02e", "Same, earlier-run limit", "minimum %.1f %%" % min(cp), "80 %", "earlier run, as recorded in acceptance list v1.2 section 2a", "FAIL" if min(cp) < 80 else "PASS", "results/nets.json", "within 0.5 point of the limit" if abs(min(cp) - 80) < 0.5 else "", marginal=abs(min(cp) - 80) < 0.5)
# SI-03 / 04 loss
il = [-r["sdd21_db"]["2.5GHz"] for r in ss]; il5 = [-r["sdd21_db"]["5GHz"] for r in ss]
ilc = [-r["sdd21_db"]["2.5GHz"] for d in list(corn.values()) + list(zv.values()) for r in real(d) if not r["usb2"]]
il1 = [-r["sdd21_db"]["2.5GHz"] for r in real(R1N) if not r["usb2"]]
ilc1 = [-r["sdd21_db"]["2.5GHz"] for d in R1C for r in real(d) if not r["usb2"]]
loss_text = "%s dB at Rq 2.0 um, worst over corner and via sweeps %.2f dB (at Rq 1.0 um: %s dB, worst %.2f dB)" % (rng(il), max(ilc), rng(il1), max(ilc1))
loss_note = "mux loss is a datasheet-typical model (1.07 dB), not a maximum; connector, hub package and cable are outside the board channel; both roughness values are assumptions"
loss_marg = max(ilc + il) > 0.9 * 2.5
row("SI-03", "SuperSpeed insertion loss at 2.5 GHz, conductor + dielectric + vias + mux model (guideline limit)", loss_text, "<= 2.5 dB", "USB 3.0 budget device-side allocation (secondary source)", "PASS" if max(ilc + il) <= 2.5 else "FAIL", "results/nets.json, corner_*.json, zvia*.json, rq1/", loss_note, marginal=loss_marg)
row("SI-03e", "Same, earlier-run limit", loss_text, "<= 5.0 dB", "earlier run, acceptance v1.2 section 2a", "PASS" if max(ilc + il) <= 5.0 else "FAIL", "results/nets.json", loss_note)
row("SI-04", "Same at 5 GHz", "%s dB" % rng(il5), "none", "none", "UNMEASURED", "results/nets.json", "reported only")
# SI-05 return loss
ssr = lambda d: [r for r in real(d) if not r["usb2"]]
bad = lambda d: [(r["channel"], r["sdd11_worst_db_to_2p5GHz"][0]) for r in ssr(d) if r["sdd11_worst_db_to_2p5GHz"][0] > -10]
allc = [nets] + list(corn.values()) + list(zv.values())
w11n = max(r["sdd11_worst_db_to_2p5GHz"][0] for r in ss); w11c = max(r["sdd11_worst_db_to_2p5GHz"][0] for d in allc for r in ssr(d))
w11_1 = max(r["sdd11_worst_db_to_2p5GHz"][0] for r in ssr(R1N))
w5 = max(r["sdd11_worst_db_to_5GHz"][0] for d in allc for r in ssr(d)); w5n = max(r["sdd11_worst_db_to_5GHz"][0] for r in ss)
chk = {r["channel"]: r["sdd11_worst_db_to_2p5GHz"][0] for r in nets["channels"] if r["channel"].startswith("CHECK")}
rl_note = "model-bound: the mux model alone is %.2f dB, mux+ESD %.2f dB; at Rq 1.0 um the nominal worst is %.2f dB" % (chk["CHECK_MUX_ALONE"], chk["CHECK_MUX_PLUS_ESD_ALONE"], w11_1)
row("SI-05", "Differential return loss 0.1 to 2.5 GHz per channel", "nominal worst %.2f dB; worst over corner and via sweeps %.2f dB" % (w11n, w11c), "<= -10 dB", "WORKING (no board-only USB limit exists)", "FAIL" if w11c > -10 else "PASS (working limit)", "results/nets.json, corner_*.json, zvia*.json", ("FAIL (corner): nominal meets the limit; " if w11n <= -10 < w11c else "") + rl_note, marginal=abs(w11n + 10) < 0.5)
row("SI-05e", "Return loss to 5 GHz, earlier-run second limit", "nominal worst %.2f dB; worst over sweeps %.2f dB" % (w5n, w5), "<= -6 dB to 5 GHz (and -10 dB to 2.5 GHz, row SI-05)", "earlier run, acceptance v1.2 section 2a", "FAIL" if w5 > -6 else "PASS (working limit)", "results/nets.json", "%d of 32 channels above -6 dB; model-bound: the mux model alone is %.2f dB and mux+ESD %.2f dB to 5 GHz, both above the limit, so no board change closes this row in this model; needs vendor S-parameters" % (sum(r["sdd11_worst_db_to_5GHz"][0] > -6 for r in ss), {r["channel"]: r for r in nets["channels"]}["CHECK_MUX_ALONE"]["sdd11_worst_db_to_5GHz"][0], {r["channel"]: r for r in nets["channels"]}["CHECK_MUX_PLUS_ESD_ALONE"]["sdd11_worst_db_to_5GHz"][0]))
# SI-06 skew
lim = lambda r: 0.75 if sum(s["by_layer_p"].get("In2.Cu", 0) for s in r["sections"]) > r["length_p_mm"] / 2 else 0.64
sk = lambda r: max(abs(r["skew_ps_tdt_p_minus_n"]), abs(r["skew_ps_sum_of_delays_p_minus_n"]))
over = [r for r in ss if sk(r) > lim(r)]; near = [r for r in ss if 0.9 * lim(r) < sk(r) <= lim(r)]
pn = max(abs(v) for k, v in census["p_minus_n_copper_mm"].items() if re.search(r"_(RX|TX)[12]|_H[RT]X", k))
row("SI-06", "SuperSpeed intra-pair skew in time, per channel (vias and layers included)", "worst %.2f ps; %d of 32 over limit (%s); %d more within 10 %% of it" % (max(map(sk, ss)), len(over), ", ".join("%s %.2f ps" % (r["channel"], sk(r)) for r in over) or "none", len(near)), "<= 0.64 ps (mostly outer) / 0.75 ps (mostly In2)", "TI SLLU149E 5 mil, converted with final delays", "FAIL" if over else "PASS", "results/nets.json", "each single SuperSpeed pair net is matched within %.3f mm of copper (rule 0.12 mm); the failing channel adds two net mismatches of the same sign; fix in routing" % pn)
row("SI-06e", "Same, earlier-run limit", "worst %.2f ps" % max(map(sk, ss)), "<= 15 ps", "earlier run, acceptance v1.2 section 2a", "PASS" if max(map(sk, ss)) <= 15 else "FAIL", "results/nets.json")
# SI-07 USB2
ul = lambda r: 6.7 if sum(s["by_layer_p"].get("In2.Cu", 0) for s in r["sections"]) < r["length_p_mm"] * 0.95 else 7.8
uf = sorted({r["channel"].split("_")[1] for r in u2 if sk(r) > ul(r)})
tdt = lambda d: [abs(r["skew_ps_tdt_p_minus_n"]) for r in real(d) if r["usb2"] and r["channel"].split("_")[1] in uf]
row("SI-07", "USB 2.0 intra-pair skew, including extra vias and their stubs", "worst %.1f ps (TDT); %d of 8 pairs over (%s), %s ps; copper + barrel length only: %s ps" % (max(map(sk, u2)), len(uf), ", ".join(uf), rng([sk(r) for r in u2 if r["channel"].split("_")[1] in uf], "%.1f"), rng([abs(r["skew_ps_sum_of_delays_p_minus_n"]) for r in u2], "%.2f")), "<= 6.7 ps (legs on two layers) / 7.8 ps (inner)", "50 mil, AN91378 via OWN-PRD D-10", "FAIL" if uf else "PASS", "results/nets.json, zvia*.json",
    "comes from D+ having two more stubbed vias than D- in a lumped via model; worst of the failing pairs is %.1f ps at 30 ohm via and %.1f ps at 60 ohm; USB 2.0 unit interval is 2083 ps (context only); fix in routing" % (max(tdt(zv[30])), max(tdt(zv[60]))))
row("SI-07e", "Same, earlier-run limit", "worst %.1f ps" % max(map(sk, u2)), "<= 100 ps", "earlier run, acceptance v1.2 section 2a", "PASS" if max(map(sk, u2)) <= 100 else "FAIL", "results/nets.json")
row("SI-08", "Delay per mm", "F.Cu/B.Cu pair %.3f, In2 pair %.3f ps/mm; isolated 0.10 mm: %.3f / %.3f ps/mm" % tuple([sens["nominal"]["F.Cu"]["delay_ps_per_mm"], sens["nominal"]["In2.Cu"]["delay_ps_per_mm"]] + [next(r["tpd_ps_per_mm"] for r in lines["rows"] if r["layer"] == l and r["kind"] == "single" and r["w_mm"] == 0.1) for l in ("F.Cu", "In2.Cu")]), "none", "none", "UNMEASURED", "results/lines_R1.json", "reported; constant Dk, so identical at 2.5 and 5 GHz")
# SI-09 crosstalk
ssx = [c for c in xt["cases"] if c["judged"] != "USB2 both, to 0.48 GHz" and any(n.endswith(("HRX", "HTX")) or "_RX" in n or "_TX" in n for n in (c["a"], c["b"]))]
ux = [c for c in xt["cases"] if c["judged"].startswith("USB2")]
row("SI-09a", "Crosstalk onto SuperSpeed pairs (DS5/DS8 side-by-side first)", "no SuperSpeed pair within 0.70 mm of another SuperSpeed pair (r3 had DS5 -22.2 dB, DS8 -22.6 dB); only case: %s, %.1f dB" % ("; ".join("USB2 %s beside %s %.1f mm at %.2f mm" % (c["a"], c["b"], c["parallel_mm"], c["median_edge_gap_mm"]) for c in ssx) or "none", max([c["judged_db"] for c in ssx] or [-999])), "<= -34 dB", "WORKING, derived from HD3SS3220 crosstalk (same limit as the r3 FAIL)", "FAIL" if any(c["judged_db"] > -34 for c in ssx) else "PASS (working limit)", "results/nets.json crosstalk; control_r3_xtalk.json (same code finds the r3 failure)", "SuperSpeed beside VBUS / ID / control nets not solved")
row("SI-09b", "Crosstalk between USB2 pairs", "; ".join("%s beside %s, %.1f mm at %.2f mm on %s: %.1f dB to 0.48 GHz" % (c["a"], c["b"], c["parallel_mm"], c["median_edge_gap_mm"], c["layer"], c["judged_db"]) for c in ux), "<= -34 dB", "WORKING, borrowed from the SuperSpeed limit (no USB2 board limit exists)", "FAIL" if any(c["judged_db"] > -34 for c in ux) else "PASS (working limit)", "results/nets.json", "also on the r3 routing (-27.9 dB); fix in routing")
bias = sF["single_zdiff_ohm"]["mask 0..0.025"][0] - NOM["F.Cu"]
# SI-10 mesh: per case the two finest meshes available (file suffix "", "_fine", "_finer" = coarse to fine)
need = ("J1_RX1", "J1_RX2", "J1_TX1", "J1_TX2", "USA_HTX")
mesh = {k: [k + x for x in ("", "_fine", "_finer") if k + x in sl] for k in need}
conv = {}
for k in need:
    if len(mesh[k]) < 2: continue
    na, nb = mesh[k][-2:]; a, b = sl[na], sl[nb]
    d_il = abs(a["sdd21_db"]["2.5GHz"] - b["sdd21_db"]["2.5GHz"])
    za, zb = a["tdr_zdiff_ohm_50ps"], b["tdr_zdiff_ohm_50ps"]
    d_z = max(abs(za[x] - zb[x]) / zb[x] * 100 for x in za)
    d_sk = abs(a["intra_pair_skew_ps_tdt"] - b["intra_pair_skew_ps_tdt"])
    conv[k] = dict(meshes=[na, nb], d_il_db=round(d_il, 3), d_z_pct=round(d_z, 2), d_skew_ps=round(d_sk, 2), ok=d_il <= 0.1 and d_z <= 2.0, skew_ok=d_il <= 0.1 and d_z <= 2.0 and d_sk <= 0.3)
row("SI-10", "3D mesh convergence, each headline slice (two finest meshes)", "; ".join(["%s: loss %.3f dB, Z %.2f %% (%s)" % (k, v["d_il_db"], v["d_z_pct"], "converged" if v["ok"] else "NOT converged") for k, v in conv.items()] + ["%s: no mesh pair" % k for k in need if k not in conv]), "loss <= 0.1 dB and Z <= 2 %", "WORKING", "PASS (working limit)" if len(conv) == len(need) and all(v["ok"] for v in conv.values()) else "FAIL" if conv else "UNMEASURED", "results/slices/*.json", "numbers from a slice that is not converged count as UNMEASURED", marginal=any(v["d_il_db"] > 0.09 or v["d_z_pct"] > 1.8 for v in conv.values()))
# 3D additions (need the convergence result above)
if sl:
    have = [k for k in need if mesh[k]]
    fin = {k: sl[mesh[k][-1]] for k in have}
    ok = [k for k in have if conv.get(k, {}).get("ok")]
    stable = [k for k in have if conv.get(k, {}).get("skew_ok")]
    skl = lambda k: 0.75 if k == "USA_HTX" else 0.64
    hit = [k for k in stable if min(abs(sl[x]["intra_pair_skew_ps_tdt"]) for x in conv[k]["meshes"]) > skl(k)]
    row("SI-06b", "Intra-pair skew of each 3D slice (breakout or via transition alone)", "; ".join("%s %s ps%s" % (k, " / ".join("%.2f" % abs(sl[x]["intra_pair_skew_ps_tdt"]) for x in mesh[k]), "" if k in stable else " (UNMEASURED: skew differs between meshes)" if k in ok else " (UNMEASURED: mesh not converged)") for k in have) + " (coarse to fine)", "<= 0.64 ps outer / 0.75 ps In2, for the whole channel", "as SI-06", "FAIL" if hit else "UNMEASURED" if len(stable) < len(need) else "PASS", "results/slices/*.json (SIMULATED)", "a slice over the limit by itself puts every channel that uses that breakout shape at risk; the 2D per-channel figure in SI-06 cannot see pad and launch asymmetry; port placement at the pads has not been separated out", marginal=any(abs(abs(fin[k]["intra_pair_skew_ps_tdt"]) - skl(k)) < 0.3 for k in stable))
    z = {k: (min(v["tdr_zdiff_ohm_50ps"]["near_min"], v["tdr_zdiff_ohm_50ps"]["far_min"]), max(v["tdr_zdiff_ohm_50ps"]["near_max"], v["tdr_zdiff_ohm_50ps"]["far_max"])) for k, v in fin.items()}
    low = [k for k in ok if z[k][0] < 81 or z[k][1] - (bias if k != "USA_HTX" else 0) > 99]
    row("SI-01e", "Zdiff along each 3D slice (finest mesh), 50 ps TDR", "; ".join("%s %.1f to %.1f ohm%s" % (k, z[k][0], z[k][1], "" if k in ok else " (mesh not shown converged)") for k in have), "81 to 99 ohm", "OWN-PRD D-10", "FAIL" if low else "UNMEASURED", "results/slices/*.json (SIMULATED)", "no solder mask in 3D (outer layers read about %.1f ohm high), so no PASS is taken from 3D alone" % bias)
# SI-11 reference
un = census["reference_uncovered_mm"]; opn = sum(e["mm"] for e in un if e["where"] == "open" and e["ref"] in ("In1.Cu", "In3.Cu", "In6.Cu"))
near_ = {}
for e in un:
    if e["where"] != "open" and e["ref"] in ("In1.Cu", "In3.Cu", "In6.Cu"): near_[e["layer"]] = max(near_.get(e["layer"], 0), e["mm"])
row("SI-11", "Solid ground as the nearest plane under every pair segment", "%.2f mm over plane splits or open gaps; %s mm (summed over all pair nets) inside via or pad anti-pads; no pair copper on In5" % (opn, ", ".join("%s %.1f" % kv for kv in sorted(near_.items()))), "0 mm", "stackup rule R1-IN5 / OWN-PRD D-10", "FAIL" if (opn > 0 or near_) else "PASS", "results/nets.json census (TOOL: KiCad zone fills, 0.1 mm samples)", "the FAIL is by the letter of the limit: every uncovered sample is within 0.6 mm of a via or pad; anti-pad exclusion is a reviewer decision")
row("SI-12", "Dielectric constants used", "RO4003C 3.55 / Df 0.0027; RO4450F 3.52 / Df 0.004 (10 GHz values; 2.5 GHz RO4450F UNMEASURED, bracketed 3.42 to 3.62); 3.33 core process low case in sens.json", "as stated", "Rogers data sheets via stackup/rogers-R1/STACKUP-ROGERS.json", "PASS", "results/sens.json")
row("SI-13", "Solder mask in the 3D model", "not modelled; outer-layer 3D impedance biased high by about %.1f ohm (2D %.2f with 20 um mask, %.2f without)" % (bias, NOM["F.Cu"], NOM["F.Cu"] + bias), "bias stated; no outer PASS from 3D alone", "3D tool limit", "PASS", "results/sens.json", "no outer-layer impedance verdict here rests on 3D")
eyes = [r["eye_full_link_7dB_cable_6p5dB_far"] for r in ss]
row("SI-14", "Eye, jitter, BER, compliance", "ISI-only ESTIMATE, full link: %s mV, %s UI" % (rng([e["mV"] for e in eyes], "%.0f"), rng([e["UI"] for e in eyes], "%.2f")), "needs hardware", "none", "UNMEASURED", "results/nets.json")
spec = H / "coupon" / "COUPON-SPEC.md"
row("SI-15", "Test coupon specification", "coupon/COUPON-SPEC.md + KiCad 10 coupon on R1 rows, DRC 0 violations", "layer, width, gap, reference, 90 ohm +/-10 %, pressed thickness", "WORKING", "PASS (working limit)" if spec.exists() else "UNMEASURED", "coupon/")
v = census["vias"]
row("SI-16", "Via stub length, vendor layout rule", "SuperSpeed: %d of %d signal vias over 0.38 mm (max %.3f mm); USB2: %d of %d" % (v["SS"]["over_0p38mm"], v["SS"]["count"], v["SS"]["max_stub_mm"], v["USB2"]["over_0p38mm"], v["USB2"]["count"]), "< 0.38 mm", "TI SLLSES1E 9.1 / SPRAAR7J (15 mil)", "FAIL" if v["SS"]["over_0p38mm"] or v["USB2"]["over_0p38mm"] else "PASS", "results/nets.json", "fix is back-drill (fab option; export classification EAR 9A515 / ITAR unresolved, counsel owed before any fab step) or outer-layer routing")
er = 3.533; f_q = 299792458 / (4 * v["SS"]["max_stub_mm"] * 1e-3 * math.sqrt(er)) / 1e9
row("STK-11", "Via stub quarter-wave resonance, SuperSpeed nets", "%.0f GHz (bare stub, %.3f mm)" % (f_q, v["SS"]["max_stub_mm"]), ">= 12.5 GHz", "WORKING", "PASS (working limit)" if f_q >= 12.5 else "FAIL", "results/nets.json", "pad capacitance lowers the real resonance; see the 3D USA_HTX slice")
row("STK-11e", "Same, earlier-run limit", "%.0f GHz" % f_q, ">= 7.5 GHz", "earlier run, acceptance v1.2 section 2a", "PASS" if f_q >= 7.5 else "FAIL", "results/nets.json", "bare stub")
row("STK-09", "Pair copper on In5", "%.3f mm" % census["in5_pair_copper_mm"], "0.000 mm", "rule R1-IN5", "PASS" if census["in5_pair_copper_mm"] == 0 else "FAIL", "results/nets.json census")

json.dump(dict(rows_sha256=ROWS, board_sha256=BRANCH, sim_copy_sha256=SIMB, mesh=conv, rows=rows), open(R / "requirements.json", "w"), indent=1)
md = ["# T1004625 signal integrity on Rogers R1: requirement verdicts", "",
      "**Simulation and calculation only. Nothing was built or measured. Working construction, not confirmed by any fabricator. Not ready for fabrication.**", "",
      "- Stackup rows sha256 `%s` (status: %s)" % (ROWS, nets["stackup_status"]),
      "- Board sha256 `%s` (branch commit d7bcd52: PR #4 head bbe2880 copper on the R1 rows; simulated directly). The branch board was later changed by the routing lane; these rows do NOT describe that newer board." % BRANCH,
      "- Generated by `scripts/make_req.py` from `results/`. IDs and limits from the project SI acceptance list v1.2. Rows ending in \"e\" judge the same result against the earlier-run limit: a guideline FAIL is not a specification FAIL, and an earlier-limit PASS does not hide a guideline FAIL. Roughness Rq 2.0 um (stackup report value, assumed); 1.0 um results in results/rq1/.",
      "- Isola 370HR results elsewhere in `sim/openems/` are **NONCOMPLIANT stackup / comparison-only**.", "",
      "| ID | Check | Value | Limit | Limit source | Verdict | Evidence | Note |", "|---|---|---|---|---|---|---|---|"]
md += ["| %s | %s | %s | %s | %s | **%s** | %s | %s |" % tuple(str(r[k] + (" MARGINAL" if k == "verdict" and r["marginal"] else "")).replace("|", "/") for k in ("id", "check", "value", "limit", "limit_source", "verdict", "evidence", "note")) for r in rows]
if sl:
    md += ["", "## 3D slices (SIMULATED, openEMS; patches 0001 z-grid, 0002 dielectric loss, 0004 thick copper; PEC copper with thickness, dielectric loss modelled, no conductor loss, no solder mask)", "",
           "| Slice | cells | SDD21 2.5 GHz dB | SDD11 worst to 2.5 GHz dB | TDR Zdiff 50 ps, near/far ohm | skew TDT ps | SCD21 2.5 GHz dB | converged | energy decay dB | runtime s |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in sl.items():
        z = s["tdr_zdiff_ohm_50ps"]; base = k.replace("_finer", "").replace("_fine", "")
        md.append("| %s | %s | %.3f | %.2f | %.1f..%.1f / %.1f..%.1f | %.2f | %.1f | %s | %s | %s |" % (k, s["mesh"]["cells"], s["sdd21_db"]["2.5GHz"], s["sdd11_worst_db_to_2p5GHz"][0], z["near_min"], z["near_max"], z["far_min"], z["far_max"], s["intra_pair_skew_ps_tdt"], s["scd21_db"]["2.5GHz"], ("yes" if conv[base]["ok"] else "no") if base in conv else "no pair", s["mesh"]["final_energy_db"], s["mesh"]["runtime_s"]))
md += ["", "## Every channel (CALCULATED)", "", "| Channel | mm | coupled % | vias P/N | IL 2.5 GHz dB | IL 5 GHz dB | RL worst dB | skew TDT ps | eye full link mV |", "|---|---|---|---|---|---|---|---|---|"]
md += ["| %s | %.1f | %.1f | %d/%d | %.2f | %.2f | %.2f | %.2f | %s |" % (r["channel"], r["length_p_mm"], r["coupled_pct"], r["vias_p"], r["vias_n"], -r["sdd21_db"]["2.5GHz"], -r["sdd21_db"]["5GHz"], r["sdd11_worst_db_to_2p5GHz"][0], r["skew_ps_tdt_p_minus_n"], r.get("eye_full_link_7dB_cable_6p5dB_far", {}).get("mV", "-")) for r in real(nets)]
(H / "REQUIREMENTS.md").write_text("\n".join(md) + "\n")
for r in rows: print(r["id"], r["verdict"], "|", r["value"][:110])
