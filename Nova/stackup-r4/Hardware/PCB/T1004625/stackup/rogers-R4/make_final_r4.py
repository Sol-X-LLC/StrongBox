#!/usr/bin/env python3
"""usage: make_final_r4.py DIR SIM_COPY_SHA256 -> marks DIR/STACKUP-ROGERS-R4.json and -R6.json final and writes
DIR/STACKUP-ROGERS-R4.md. Numbers come from solve_results.json, atlc_results.json and census.json in DIR.
Rows are not touched (rows_sha256 is checked)."""
import hashlib, json, math, os, sys
d, sim = sys.argv[1], sys.argv[2]
load = lambda n: json.load(open(os.path.join(d, n)))
R, A, C = load("solve_results.json"), load("atlc_results.json"), load("census.json")

def rows_hash(J):
    rows = [[l["name"], l["type"], l["t_mm"], l.get("material"), l.get("er"), l.get("df")] for l in J["layers"]]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()

def side(rid, kind):
    n = rid + "_" + kind
    a, b, ld = R[n + "_A"], R[n + "_B"], R[n + "_loss_delay"]
    return dict(zdiff_ohm=round(a["extrapolated"], 1), tpd_ps_per_mm=ld["tpd_ps_per_mm"],
                solvers={"A_xs2d": a["extrapolated"], "B_fd2d": b["extrapolated"], "C_atlc": sorted(A[n], key=lambda v: -v["px_um"]), "A_mesh_1um_to_0p5um_pct": a["mesh_1um_to_0p5um_pct"]},
                corners_ohm={bx: {k: R[n + "_tol_" + bx][k] for k in ("rss", "rss_verdict", "rss_plies_added_linearly", "all_worst", "all_worst_verdict", "additive")} for bx in ("published", "fab_note")},
                loss_dB_per_mm_Rq2um_ASSUMED={f: ld[f]["dB_per_mm_Rq2"] for f in ("2.5 GHz", "5.0 GHz")})

docs = {}
for rid in ("R4", "R6"):
    p = os.path.join(d, "STACKUP-ROGERS-%s.json" % rid)
    J = json.load(open(p)); assert rows_hash(J) == J["rows_sha256"]
    g = J["geometry_90ohm"]
    for key, kind in (("outer", "outer"), ("inner", "inner")):
        g[key].update(side(rid, kind))
    if rid == "R6":
        g["outer"]["type"] = "edge-coupled masked microstrip over one 0.203 mm RO4003C core"
        g["outer"]["h_mm"] = 0.203
        g["inner"].update(type="edge-coupled offset stripline: trace on the 0.203 mm core to In3, two RO4450F plies to In1", near_mm=0.203, far_mm=0.183)
    g["note"] = "R4 pair geometry. NOT the routed geometry of any board before the re-route. Nominal and root-sum-square pass; the all-worst corner FAILS."
    g["solver"] = "A xs2d (finite volume, mesh 2/1/0.5 um, extrapolated); B fd2d (finite difference, energy); C atlc 4.6.1; outer %.2f/%.2f, inner %.2f/%.2f ohm (A/B)" % (
        R[rid + "_outer_A"]["extrapolated"], R[rid + "_outer_B"]["extrapolated"], R[rid + "_inner_A"]["extrapolated"], R[rid + "_inner_B"]["extrapolated"])
    J["status"] = "final"
    J["status_scope"] = "Final = the row values, hash and solved numbers design work binds to. The CONSTRUCTION is WORKING: no fabricator has confirmed it. All-worst impedance and thickness corners FAIL. Not a release for any fabrication."
    J["thickness_mm"].update(rss_mm=R["thickness"][rid]["rss_mm"], all_worst_mm=R["thickness"][rid]["all_worst_mm"], all_worst_verdict="FAIL")
    J["board_sha256_solved_against"] = C["board_sha256"]
    docs[rid] = J
J4, J6 = docs["R4"], docs["R6"]
J4["sim_copy"] = {"how": "stackup/apply_stackup.py --stackup rogers-R4/STACKUP-ROGERS-R4.json on a scratch copy of the board above (pairs NOT re-routed)",
                  "apply_check": "written, then --check exit 0", "sim_copy_board_sha256": sim}
for rid, J in docs.items():
    p = os.path.join(d, "STACKUP-ROGERS-%s.json" % rid)
    json.dump(J, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)

o, i = J4["geometry_90ohm"]["outer"], J4["geometry_90ohm"]["inner"]
H = "rows_sha256 `%s`, board sha256 `%s`" % (J4["rows_sha256"], C["board_sha256"])
rng = lambda v: "%.1f to %.1f" % tuple(v)
md = ["# T1004625 Rogers R4 stackup (8 layers, %.3f mm)" % J4["thickness_mm"]["sum_with_mask"], "",
      "Rows and numbers **final**; construction **WORKING** (no fabricator has confirmed it). CALCULATED / SIMULATED (2D solvers), VENDOR (Rogers publications), ASSUMED (pressed thickness, finished copper, mask, etch, roughness), TOOL (board census). Nothing built or measured; not for fabrication. Any fabricator step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed).", "",
      "Binding: " + H + ". R1 (stackup/rogers-R1) stays as the comparison. FR-4 is comparison-only.", "",
      "## Layers", "", "| Layer | Material | mm | Range mm | Dk | Df |", "|---|---|---|---|---|---|"]
for l in J4["layers"]:
    r = "%g to %g" % tuple(l["t_range_mm"]) if "t_range_mm" in l else ("+-%g" % l["t_tol_mm"] if "t_tol_mm" in l else "")
    md.append("| %s | %s | %.3f | %s | %s | %s |" % (l["name"], l.get("material", "copper"), l["t_mm"], r, l.get("er", ""), l.get("df", "")))
t = J4["thickness_mm"]
md += ["", "Thickness: nominal %.3f mm (PASS), root-sum-square %s (PASS), all-worst %s (**FAIL** against 1.44 to 1.76)." % (t["sum_with_mask"], "%.3f to %.3f" % tuple(t["rss_mm"]), "%.3f to %.3f" % tuple(t["all_worst_mm"])), "",
       "## Impedance (90 ohm differential, window 81 to 99)", "",
       "Outer F.Cu/B.Cu 0.30 / 0.17 mm; inner In2.Cu 0.16 / 0.125 mm (width / gap).", "",
       "| Case | Nominal A / B / C | RSS | All-worst | RSS, fab-note box | All-worst, fab-note box |", "|---|---|---|---|---|---|"]
def c(n):
    a = sorted(A[n], key=lambda v: v["px_um"])[0]
    return "%.2f / %.2f / %.2f at %g um" % (R[n + "_A"]["extrapolated"], R[n + "_B"]["extrapolated"], a["zdiff"], a["px_um"])
for n, lab in (("R4_outer", "R4 outer, CU4000"), ("R4_outer_LoPro", "R4 outer, LoPro"), ("R4_inner", "R4 inner"), ("R6_outer", "R6 outer"), ("R6_inner", "R6 inner")):
    p, f = R[n + "_tol_published"], R[n + "_tol_fab_note"]
    md.append("| %s | %s | %s %s | %s %s | %s %s | %s %s |" % (lab, c(n), rng(p["rss"]), p["rss_verdict"], rng(p["all_worst"]), p["all_worst_verdict"], rng(f["rss"]), f["rss_verdict"], rng(f["all_worst"]), f["all_worst_verdict"]))
md += ["", "RSS treats the two plies of an opening as independent (+/-0.0255 mm); with the plies added linearly (+/-0.036 mm) R4 gives outer %s, inner %s. Mask Dk 3.3 to 3.9 is in the box." % (rng(R["R4_outer_tol_published"]["rss_plies_added_linearly"]), rng(R["R4_inner_tol_published"]["rss_plies_added_linearly"])),
       "The fab-note box (dielectric +/-0.015, width +/-0.010 outer / +/-0.008 inner, outer copper 0.038 to 0.048, mask 0.010 to 0.025) is a PROPOSAL no fabricator has accepted.", "",
       "## Tolerance drivers, R4, published box", ""]
for n in ("R4_outer", "R4_inner"):
    md += ["| %s: parameter | range | ohm at low | ohm at high |" % n, "|---|---|---|---|"]
    md += ["| %s | %g to %g | %.1f | %.1f |" % (k, *v["range"], v["zdiff_at_low"], v["zdiff_at_high"]) for k, v in R[n + "_tol_published"]["single"].items()] + [""]
md += ["Pressed-thickness sweep, ohm: outer %s; inner %s." % (json.dumps(R["R4_outer_pressed_sweep"]), json.dumps(R["R4_inner_pressed_sweep"])), "",
       "## One-ply geometries raised by an outside review (R1 outer dielectric)", "", "| Width / gap on dielectric | Zdiff ohm | On the board? |", "|---|---|---|"]
for k, lab, on in (("0p30_0p17_on_0p099", "0.30 / 0.17 on 0.099", "no"), ("0p30_0p17_on_0p101", "0.30 / 0.17 on 0.101", "no"), ("0p20_0p20_on_0p099", "0.20 / 0.20 on 0.099", "no"),
                   ("0p16_0p17_on_0p099", "0.16 / 0.17 on 0.099", "no"), ("0p14_0p11_on_0p099_routed", "0.14 / 0.11 on 0.099", "yes (routed)")):
    md.append("| %s | %.1f | %s |" % (lab, R["oneply_" + k], on))
md += ["", "## Delay and loss (Rq 2.0 um ASSUMED)", "", "| Layers | ps/mm | 2.5 GHz dB/mm | 5 GHz dB/mm |", "|---|---|---|---|"]
for lab, v in (("R4 outer", o), ("R4 inner", i)):
    md.append("| %s | %.3f | %.4f | %.4f |" % (lab, v["tpd_ps_per_mm"], v["loss_dB_per_mm_Rq2um_ASSUMED"]["2.5 GHz"], v["loss_dB_per_mm_Rq2um_ASSUMED"]["5.0 GHz"]))
pv = C["pair_vias"]
md += ["", "## Board census (before the re-route)", "",
       "Pair copper by layer, mm: %s. In5: %.3f (PASS). Pair vias %d. Longest unused barrel on R4 heights %.3f mm, quarter wave about %.0f GHz (pad capacitance ignored)." % (
           json.dumps({k: v for k, v in C["pair_copper_mm_by_layer"].items() if v}), C["pair_copper_on_In5_mm"], pv["total"],
           max(max(v["stub_top_mm"], v["stub_bottom_mm"]) for v in pv["by_transition"].values()),
           299.79 / (4 * max(max(v["stub_top_mm"], v["stub_bottom_mm"]) for v in pv["by_transition"].values()) * math.sqrt(3.52))), "",
       "## Fabricator must confirm (none done)", ""] + ["- " + x for x in J4["fabricator_confirmation_owed"]]
md += ["", "## Alternative to offer: R6 core-cap", "", "`STACKUP-ROGERS-R6.json`, rows_sha256 `%s`, %.3f mm: four 0.203 mm cores, two-ply openings In1-In2, In3-In4, In5-In6. Same pair geometry. Its In3-In4 bondply sits between two planes (Rogers asks to be contacted)." % (J6["rows_sha256"], J6["thickness_mm"]["sum_with_mask"])]
open(os.path.join(d, "STACKUP-ROGERS-R4.md"), "w").write("\n".join(md) + "\n")
print(J4["rows_sha256"], J6["rows_sha256"])
