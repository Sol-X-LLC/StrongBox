#!/usr/bin/env python3
"""Tables and plots from run_cases.py results. SIMULATION / CALCULATION ONLY; nothing built or measured.
usage: summarize.py board.json loads.json cases.json resdir ref_electrical.json ref_run.log verification.json outdir [res_superseded_board] [board_delta.json]"""
import csv, json, math, os, re, sys
import numpy as np
bj, lj, cj, RES, refe, reflog, verj, OUT = sys.argv[1:9]
RES_OLD = sys.argv[9] if len(sys.argv) > 9 else ""; DELTA = sys.argv[10] if len(sys.argv) > 10 else ""
B = json.load(open(bj)); LOADS = json.load(open(lj)); CFG = json.load(open(cj)); os.makedirs(OUT, exist_ok=True)
from ratings_board import rating
F = B["footprints"]; REF = {f["ref"]: f for f in F}
K = LOADS["constants"]
R = {}
for n in CFG["cases"]:
    p = f"{RES}/{n}.json"
    if os.path.exists(p): R[n] = json.load(open(p))
missing = [n for n in CFG["cases"] if n not in R]
def W(name, header, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
fam = lambda f: rating(f)
# junction-to-board / case figures used for the junction estimate (K/W)
THETA = (("CYUSB33", 1.62, "theta-JC 88-QFN, repo lane-b note (later datasheet revision; the Rev *T figure is 18.9, also reported)"),
         ("TPS628", 25.0, "junction-to-board, recalled, UNVERIFIED"), ("TPS2594", 15.0, "junction-to-board, recalled, UNVERIFIED"),
         ("TPS255", 40.0, "junction-to-board, recalled, UNVERIFIED"), ("HD3SS", 15.0, "junction-to-board, recalled, UNVERIFIED"))
def theta(f):
    return next(((t, s) for k, t, s in THETA if k in f["value"]), (None, ""))

# ------------------------------------------------------------------ power map
src = {"hub": "CYUSB3314 datasheet power table via lane-b-datasheet-power-thermal.md s1.6 (0.644 W at 3 SuperSpeed devices, VENDOR); design case 1.0 W (ASSUMED budget), bound 1.58 W = ICC-max (CALCULATED)",
       "reg": "TPS62813-Q1 loss = P_rail x (1/0.85 - 1), 75 % in the IC (efficiency 85 % ASSUMED in repo; maker efficiency curve not read: UNVERIFIED, conservative for 3.3 V)",
       "ind": "inductor share 25 % of the buck loss (ASSUMED, repo electrothermal.py)",
       "efuse": f"TPS25940-Q1 I^2 x {K['R_EFUSE']*1e3:.0f} mohm typical (recalled in repo; the 12 V budget uses 49 mohm)",
       "sw": f"TPS2553-Q1 I^2 x {K['R_SW']*1e3:.0f} mohm (datasheet maximum, recalled in repo)",
       "mux": "HD3SS3220 15 mW + VCONN 5 V x 20 mA x 50 % on board (ASSUMED in repo electrothermal.py; datasheet active current not re-read)",
       "usb": f"receptacle contact I^2 x {K['R_CONTACT']*1e3:.0f} mohm per contact (ASSUMED; maker contact resistance not read)",
       "j9": f"inlet contacts 2 x (I/2)^2 x {K['R_CONTACT']*1e3:.0f} mohm (ASSUMED)", "bleed": "VBUS bleed resistor 5 V^2 / 1.5 kohm (CALCULATED)",
       "logic": "74LVC244 20 mW (ASSUMED in repo)", "fb": "ferrite bead I^2 x 50 mohm (ASSUMED)"}
def kind(f):
    v, r = f["value"], f["ref"]
    if "CYUSB33" in v.upper(): return "hub"
    if "TPS628" in v: return "reg"
    if "TPS2594" in v or "TPS2592" in v: return "efuse"
    if "TPS255" in v: return "sw"
    if "HD3SS" in v: return "mux"
    if r.startswith("FB"): return "fb"
    if r.startswith("L"): return "ind"
    if r == "J9": return "j9"
    if r.startswith("J"): return "usb"
    if "LVC" in v: return "logic"
    return "bleed"
cases = list(LOADS["cases"])
refs = sorted({r for c in cases for r in LOADS["cases"][c]["heat"]}, key=lambda r: (kind(REF[r]), r))
rows = [[r, REF[r]["value"], kind(REF[r]), round(REF[r]["x"], 2), round(REF[r]["y"], 2)] + [round(LOADS["cases"][c]["heat"].get(r, 0), 5) for c in cases]
        + ["CALCULATED from VENDOR/ASSUMED inputs", src[kind(REF[r])]] for r in refs]
for c0 in ("c_usb900_12V_70", "c_design_12V_70"):
    for s in CFG["cases"].get(c0, {}).get("extra_sources", []):
        rows.append([f"(not on board) {c0}", s["name"], "12 V front end", s["rect"][0], s["rect"][1]] + ["" for _ in cases] +
                    ["CALCULATED (12 V power budget); location ASSUMED", f"{s['W']} W placed on rect {s['rect']} mm; inferred 12 V architecture is NOT applied to the board"])
rows.append(["(copper)", "Joule heat in power-net copper", "I^2R", "", ""] + ["see cases_summary.csv Q_joule_W" for _ in cases] + ["SIMULATED (electroThermalFoam DC solve on board copper)", "this lane"])
rows.append(["(none)", "ESD arrays TPD*, crystals, passives", "negligible", "", ""] + [0 for _ in cases] + ["ASSUMED", "leakage-level dissipation (uW); not modelled"])
rows.append(["(none)", "Orin interface J1/J2 upstream receptacles", "no board power", "", ""] + [0 for _ in cases] + ["DERIVED", "upstream ports draw no VBUS load current from this board; SuperSpeed signal power is inside the hub figure"])
rows.append(["(off board)", "cameras MU051CG-SY", "off-board heat", "", ""] + [f"{LOADS['cases'][c]['params']['cam']*5:.2f} W each x6 leaves through the cables" for c in cases] + ["VENDOR/ASSUMED", "camera heat is not on this board; only its current's I^2R is"])
W("power_map.csv", ["ref", "part", "kind", "x_mm", "y_mm"] + [f"W_{c}" for c in cases] + ["evidence_class", "source"], rows)
tot = {c: round(sum(LOADS["cases"][c]["heat"].values()), 3) for c in cases}

# ------------------------------------------------------------------ per-case summary, per-family worst part
def families(res):
    out = {}
    for ref, (tmax, tmean) in res["part_board_T_C"].items():
        rt = fam(REF[ref])
        if not rt["op"]: continue
        key = rt["family"]
        if key not in out or tmax > out[key][1]: out[key] = (ref, tmax, rt["op"][1], rt["op"][0])
    return out
sumrows, partrows = [], []
for n, r in R.items():
    e = r["energy"]; fm = families(r)
    worst = min(fm.items(), key=lambda kv: kv[1][2] - kv[1][1])
    sumrows.append([n, r.get("stack", "board"), r.get("mesh", CFG["default_mesh"]), r["cells"], r["load"], r["T_plate_C"], r.get("kscale", 1.0), r.get("eps_eff", 0), r.get("h_gas", 0),
                    round(e["Q_parts_W"], 4), round(e["Q_joule_W"], 4), round(e["out_plate_W"], 4), round(e["out_rad_W"], 4), round(e["out_gas_W"], 4), f"{e['closure']:.1e}",
                    r["hub_rise_max_K"], r["hub_rise_mean_K"], r["T_max_C"], r["T_min_C"], f"{worst[0]} {worst[1][0]}", worst[1][1], worst[1][2], round(worst[1][2] - worst[1][1], 1)])
    L = LOADS["cases"][r["load"]]["heat"]
    for key, (ref, tmax, lim, lo) in sorted(fm.items()):
        th, ths = theta(REF[ref]); P = L.get(ref, 0.0)
        tj = round(tmax + P * th, 1) if th else ""
        partrows.append([n, key, ref, REF[ref]["value"], round(P, 4), tmax, lo, lim, round(lim - tmax, 1), "PASS" if lo <= r["T_min_C"] + 0 and tmax <= lim else "FAIL", tj, ths])
W("cases_summary.csv", ["case", "stackup", "mesh", "cells", "load", "T_plate_C", "k_scale", "eps_eff", "h_gas_W_m2K", "Q_parts_W", "Q_joule_W", "out_plate_W", "out_rad_W", "out_gas_W",
                        "energy_closure", "hub_rise_max_K", "hub_rise_mean_K", "T_board_max_C", "T_board_min_C", "least_margin_family", "its_T_C", "its_limit_C", "margin_K"], sumrows)
W("part_temps.csv", ["case", "family", "hottest_ref", "value", "P_W", "board_T_under_part_C", "rated_min_C", "rated_max_C", "margin_to_max_K", "verdict_vs_operating_rating",
                     "junction_estimate_C", "theta_source"], partrows)

# ------------------------------------------------------------------ IR drop per port
ref_e = {(c["case"], c["T_cu_C"]): c for c in json.load(open(refe))} if os.path.exists(refe) else {}
irrows = []
for n in ("E_usb900_70", "E_usb900_70_coarse", "E_design_70", "E_design_70_coarse"):
    if n not in R: continue
    r = R[n]; Lc = LOADS["cases"][r["load"]]; nets = r["nets"]
    for vb, (sw, j) in sorted(Lc["ports"].items(), key=lambda kv: kv[1][1]):
        rail = next(k for k, (ef, a) in Lc["rail5"].items() if sw in Lc["nets"][k]["loads"]); ef, amps = Lc["rail5"][rail]
        i = Lc["nets"][vb]["loads"][j]
        d = dict(inlet_copper=nets[Lc["inlet"][0]]["drop_mV"][ef], efuse=1e3 * amps * K["R_EFUSE"], rail_copper=nets[rail]["drop_mV"][sw], switch=1e3 * i * K["R_SW"],
                 vbus_copper=nets[vb]["drop_mV"][j], ground=nets["GND"]["drop_mV"][j], contacts=1e3 * i * K["R_CONTACT"])
        t = sum(d.values()); cu = d["inlet_copper"] + d["rail_copper"] + d["vbus_copper"] + d["ground"]
        rr = ref_e.get((r["load"], 100), {}).get("ports", {}).get(j)
        irrows.append([n, j, round(i, 3)] + [round(d[k], 1) for k in d] + [round(cu, 1), round(t, 1), round(5.15 - t / 1e3, 3), round(5.31 - t / 1e3, 3),
                      round(sum(rr["drops_mV"][k] for k in ("inlet_copper", "rail_copper", "vbus_copper", "ground")), 1) if rr else "", rr["total_mV"] if rr else "",
                      round(5.15 - rr["total_mV"] / 1e3, 3) if rr else "", round(5.31 - rr["total_mV"] / 1e3, 3) if rr else ""])
W("ir_drop_per_port.csv", ["case", "port", "I_A", "inlet_copper_mV", "efuse_mV", "rail_copper_mV", "switch_mV", "vbus_copper_mV", "ground_mV", "contacts_mV", "copper_total_mV_openfoam",
                           "total_mV_openfoam", "V_receptacle_from_5.15V", "V_receptacle_from_5.31V", "copper_total_mV_network_solver_100C_superseded_board", "total_mV_network_solver_100C_superseded_board",
                           "V_receptacle_network_from_5.15V", "V_receptacle_network_from_5.31V"], irrows)
netrows = []
for n in ("E_usb900_70", "E_usb900_70_coarse", "E_design_70", "E_design_70_coarse"):
    if n not in R: continue
    rn = ref_e.get((R[n]["load"], 100), {}).get("nets", {})
    for net, v in R[n]["nets"].items():
        netrows.append([n, net, v["current_A"], v["joule_mW"], max(v["drop_mV"].values()), rn.get(net, {}).get("joule_mW", ""), rn.get(net, {}).get("max_drop_mV", "")])
_RO = {}
if RES_OLD and os.path.isdir(RES_OLD):
    for fn in os.listdir(RES_OLD):
        if fn.endswith(".json"): _RO[fn[:-5]] = json.load(open(f"{RES_OLD}/{fn}"))
for n in ("old_E_usb900_70_coarse", "old_E_design_70_coarse"):          # like for like: same (superseded) board as the network solver
    if n not in _RO: continue
    rn = ref_e.get((_RO[n]["load"], 100), {}).get("nets", {})
    for net, v in _RO[n]["nets"].items():
        netrows.append([n, net, v["current_A"], v["joule_mW"], max(v["drop_mV"].values()), rn.get(net, {}).get("joule_mW", ""), rn.get(net, {}).get("max_drop_mV", "")])
W("nets_joule.csv", ["case", "net", "current_A", "joule_mW_openfoam", "max_drop_mV_openfoam", "joule_mW_network_solver_copper_100C_superseded_board",
                     "max_drop_mV_network_solver_copper_100C_superseded_board"], netrows)

# ------------------------------------------------------------------ mesh study, cross-check, sink balance
ms = [[n, R[n]["mesh"], R[n]["grid"], R[n]["cells"], R[n]["hub_rise_max_K"], R[n]["hub_rise_mean_K"], R[n]["T_max_C"], f"{R[n]['energy']['closure']:.1e}", R[n]["solver_s"]]
      for n in R if n.startswith("m_")]
W("mesh_study.csv", ["case", "mesh", "grid", "cells", "hub_rise_max_K", "hub_rise_mean_K", "T_board_max_C", "energy_closure", "solver_s"], ms)
reft = []
if os.path.exists(reflog):
    for l in open(reflog):
        if l.startswith("{'case'"): reft.append(eval(l, {"np": np}))
xr = []
RO = {}
if RES_OLD and os.path.isdir(RES_OLD):
    for fn in os.listdir(RES_OLD):
        if fn.endswith(".json"): RO[fn[:-5]] = json.load(open(f"{RES_OLD}/{fn}"))
for case, ks, mine in (("design", 0.5, "old_X_design_70_base_k05"), ("design", 1.0, "old_X_design_70_base_k1"), ("typical", 0.5, "old_X_typical_70_base_k05")):
    rf = [t for t in reft if t["case"] == case and t["kscale"] == ks and t["dx"] == 0.25 and t["hub_source_mm"] == 5.3]
    if mine in RO and rf:
        m = RO[mine]
        xr.append([case, ks, mine, m["hub_rise_max_K"], m["hub_rise_mean_K"], round(m["energy"]["Q_parts_W"] + m["energy"]["Q_joule_W"], 3),
                   rf[0]["hub_rise_K"], rf[0]["hub_mean_rise_K"], rf[0]["heat_W"], round(100 * (m["hub_rise_mean_K"] / rf[0]["hub_mean_rise_K"] - 1), 1),
                   round(100 * (m["hub_rise_max_K"] / rf[0]["hub_rise_K"] - 1), 1)])
W("crosscheck_repo_fv.csv", ["load", "k_scale", "openfoam_case", "openfoam_hub_rise_max_K", "openfoam_hub_rise_mean_K", "openfoam_heat_W", "repo_fv_hub_rise_max_K", "repo_fv_hub_rise_mean_K",
                             "repo_fv_heat_W", "mean_rise_difference_pct", "max_rise_difference_pct"], xr)
# hand network bracket for one hub (per watt), nominal k
hub = next(f for f in F if "CYUSB33" in f["value"].upper())
holes = [p for p in hub["pads"] if p["type"] == "thru_hole" and 0 < p["drill"] <= 0.6]
t = B["thickness"] * 1e-3; kd = 0.4 if "370HR" in json.dumps(B["stack"]) else 0.7; Ae, Ap = 5.3e-3 ** 2, 18e-3 ** 2; H_PAD = 1 / (1.6e-3 / 2.8 + 2e-4)
Gv = sum(385.0 * math.pi * (p["drill"] - 0.02) * 0.02 * 1e-6 / t for p in holes)
R_up = 1 / (Gv + kd * Ae / t) + 1 / (H_PAD * Ae); R_lo = t / (kd * Ap) / 1.0 * 0 + 1 / (Gv + kd * Ap / t) + 1 / (H_PAD * Ap)
hand = dict(thermal_holes=len(holes), drill_mm=sorted({p["drill"] for p in holes}), G_barrels_W_K=round(Gv, 4),
            R_upper_K_W_no_spreading_EPAD_column=round(R_up, 2), R_lower_K_W_full_spreading_to_18mm_pedestal=round(R_lo, 2))
for n in ("c_design_70_condonly_k1",):
    if n in R:
        Ph = LOADS["cases"]["design"]["heat"][hub["ref"]]; hand["openfoam_K_W_k1"] = round(R[n]["hub_rise_mean_K"] / Ph, 2)
        hand["note"] = "openfoam figure includes ~1.2 W of neighbouring heat, so it is an upper estimate of the single-hub resistance"
        hand["inside_bracket"] = bool(R_lo <= hand["openfoam_K_W_k1"] <= R_up)
bal = json.load(open(os.path.join(os.path.dirname(bj) if False else ".", "refit_electrothermal.json")))["balance"] if os.path.exists("refit_electrothermal.json") else dict(G_strap_W_K=0.35, G_parasitic_W_K=0.0841)
Gs, Gp = bal["G_strap_W_K"], bal["G_parasitic_W_K"]
sb = []
for n in ("a_typical_70", "a_design_70", "a_design_70_k1", "c_design_70_condonly", "c_usb900_5V_70", "c_usb900_12V_70", "c_usb900_12V_70_ped", "c_design_12V_70", "c_design_12V_70_ped", "r_rogers_design_70", "r_rogers_design_70_k1"):
    if n not in R: continue
    r = R[n]; Q = r["energy"]["Q_parts_W"] + r["energy"]["Q_joule_W"]; fm = families(r)
    # plate limit: every part's board temperature must stay under its rating with 10 K margin (rise taken as independent of plate temperature)
    lim = min(v[2] - (v[1] - r["T_plate_C"]) - 10 for v in fm.values()); who = min(fm.items(), key=lambda kv: kv[1][2] - (kv[1][1] - r["T_plate_C"]))
    tp = min(70.0, lim)
    sb.append([n, round(Q, 3), r["hub_rise_max_K"], f"{who[0]} {who[1][0]} rise {round(who[1][1]-r['T_plate_C'],1)} K rated {who[1][2]} C", round(tp, 1),
               round(tp - (Q + Gp * (125 - tp)) / Gs, 1), round((Q + Gp * (125 - tp)) / Gs, 1), round(Q / Gs, 1)])
W("sink_balance.csv", ["case", "board_heat_W", "hub_rise_max_K", "plate_limited_by", "plate_max_C", "sink_max_C_at_external_125C", "plate_rise_over_sink_K_at_external_125C",
                       "plate_rise_over_sink_K_board_heat_only"], sb)
plate_spread = dict(note="5 mm 6061 floor, k 167 W/m/K: radial spreading resistance from an 18 mm pedestal to ~80 mm, ln(b/a)/(2 pi k t)",
                    R_K_W=round(math.log(80 / 10.2) / (2 * math.pi * 167 * 5e-3), 3))
json.dump(dict(board_delta=json.load(open(DELTA)) if DELTA and os.path.exists(DELTA) else None, power_totals_W=tot, missing_cases=missing, hand_network=hand, G_strap_W_K=Gs, G_parasitic_W_K=Gp, plate_spreading=plate_spread,
               verification=json.load(open(verj)) if os.path.exists(verj) else None, board_sha256=B["sha256"]), open(f"{OUT}/summary.json", "w"), indent=1)

# ------------------------------------------------------------------ superseded routing vs board of record (coarse mesh, coupled)
dl = []
for o, nw in (("old_E_design_70_coarse", "E_design_70_coarse"), ("old_E_usb900_70_coarse", "E_usb900_70_coarse")):
    if o in RO and nw in R:
        a_, b_ = RO[o], R[nw]
        def vb(x): return {k: max(v["drop_mV"].values()) for k, v in x["nets"].items() if k.startswith("VBUS")}
        va, vbn = vb(a_), vb(b_)
        dl.append([nw, a_["board_sha256"][:12], b_["board_sha256"][:12], a_["hub_rise_max_K"], b_["hub_rise_max_K"], round(a_["energy"]["Q_joule_W"], 4), round(b_["energy"]["Q_joule_W"], 4),
                   a_["T_max_C"], b_["T_max_C"], max(va.values()), max(vbn.values()), round(100 * (max(vbn.values()) / max(va.values()) - 1), 1)])
W("routing_delta.csv", ["case", "old_board(23ebad30,Rogers)", "board_of_record(r3+370HR)", "hub_rise_old_K", "hub_rise_new_K", "joule_old_W", "joule_new_W", "Tmax_old_C", "Tmax_new_C",
                        "worst_vbus_copper_drop_old_mV", "worst_vbus_copper_drop_new_mV", "vbus_drop_change_pct"], dl)

# ------------------------------------------------------------------ heat-sink view (heat-sink view): parts rated below +125 C
hs = []
def rise_of(case, refs):
    if case not in R: return None
    return max(R[case]["part_board_T_C"][r][0] for r in refs if r in R[case]["part_board_T_C"]) - R[case]["T_plate_C"]
groups = {}
for f in F:
    rt = fam(f)
    if rt["op"] and rt["op"][1] < 125 and f["pads"] and "MountingHole" not in f["lib"]: groups.setdefault((rt["family"], rt["op"][0], rt["op"][1]), []).append(f["ref"])
for (name, lo, hi), refs in sorted(groups.items(), key=lambda kv: kv[0][2]):
    P = max(LOADS["cases"]["design"]["heat"].get(r, 0.0) for r in refs)
    rv, rv1, re_, r9 = (rise_of(c, refs) for c in ("a_design_70", "a_design_70_k1", "d_EARTHLAB_design_70_air", "c_usb900_12V_70"))
    need = lambda tp: "IMPOSSIBLE (plate at or above the rating: no heat sink can help)" if tp >= hi else (f"{(hi - tp) / P:.1f} K/W" if P > 0.2 else "self-heating negligible; needs neighbours' heat kept away")
    hs.append([name, len(refs), " ".join(sorted(refs)[:8]), lo, hi, round(P, 3), None if rv is None else round(rv, 1), None if rv1 is None else round(rv1, 1),
               None if re_ is None else round(re_, 1), None if r9 is None else round(r9, 1),
               None if rv is None else round(hi - rv, 1), None if rv is None else round(hi - rv - 10, 1), None if re_ is None else round(hi - re_, 1),
               (f"{rv / P:.1f} K/W" if (rv is not None and P > 0.2) else "n/a (heated mainly by neighbours and copper)"), need(85), need(105), need(125)])
W("heatsink_view.csv", ["part_family", "qty", "refs", "rated_min_C", "rated_max_C", "P_W_design", "rise_over_plate_K_vacuum_k0.5", "rise_over_plate_K_vacuum_k1.0", "rise_over_plate_K_EARTHLAB_air_k0.5",
                        "rise_over_plate_K_vacuum_900mA_12V_k0.5", "max_plate_C_vacuum_zero_margin", "max_plate_C_vacuum_10K_margin", "max_plate_C_EARTHLAB_zero_margin",
                        "effective_part_to_plate_resistance_as_modelled", "resistance_needed_for_plate_85C", "resistance_needed_for_plate_105C", "resistance_needed_for_plate_125C"], hs)

# ------------------------------------------------------------------ plots
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def tmap(n, key, title, fn, cmap="inferno", label="deg C"):
    if not os.path.exists(f"{RES}/{n}.npz"): return
    d = np.load(f"{RES}/{n}.npz"); a = d[key]
    if key == "PjMap": a = a / d["area"] * 1e-4; label = "W/cm2 (all layers summed)"
    fig, ax = plt.subplots(figsize=(8, 6.6))
    m = ax.pcolormesh(d["xe"], d["ye"], a.T, cmap=cmap, shading="flat"); ax.set_aspect("equal"); ax.invert_yaxis()
    fig.colorbar(m, ax=ax, label=label, shrink=0.85); ax.set_xlabel("x, mm (KiCad, board origin)"); ax.set_ylabel("y, mm")
    ax.set_title(title + "\nSIMULATED (electroThermalFoam, OpenFOAM v2412); nothing built or measured", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{OUT}/{fn}", dpi=110); plt.close(fig)
tmap("a_design_70", "Ttop", "Component-side copper temperature: design load, plate +70 C, vacuum (conduction + radiation), k x0.5", "T_top_a_design_70.png")
tmap("c_usb900_12V_70", "Ttop", "Component-side copper temperature: 900 mA/port with the inferred 12 V front end (location ASSUMED), plate +70 C, vacuum", "T_top_c_usb900_12V_70.png")
tmap("b_design_125", "Ttop", "Component-side copper temperature: design load, plate +125 C, vacuum", "T_top_b_design_125.png")
tmap("E_usb900_70", "PjMap", "Joule heating in power-net copper at 900 mA/port (existing copper)", "joule_usb900.png", cmap="viridis")
if ms:
    fig, ax = plt.subplots(figsize=(6, 4)); o = sorted(ms, key=lambda r: r[3])
    ax.plot([r[3] / 1e6 for r in o], [r[4] for r in o], "o-", label="hub rise, max over EPAD"); ax.plot([r[3] / 1e6 for r in o], [r[5] for r in o], "s-", label="hub rise, mean over EPAD")
    for r in o: ax.annotate(r[1], (r[3] / 1e6, r[4]), fontsize=7, xytext=(3, 4), textcoords="offset points")
    ax.set_xlabel("cells, million"); ax.set_ylabel("K over plate"); ax.set_title("Mesh study, design load, k x0.5, conduction only (SIMULATED)", fontsize=9); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(f"{OUT}/mesh_study.png", dpi=110); plt.close(fig)
print("cases", len(R), "missing", missing); print(json.dumps(hand)); print(tot)
