#!/usr/bin/env python3
"""THM-xx verdicts on the Rogers R1 results. SIMULATION / CALCULATION ONLY; nothing built or measured.
usage: verdicts_rogers.py board.json cases.json resdir meshdir STACKUP-ROGERS.json bom.csv loads.json outdir
Writes part_temps.csv, cases_summary.csv, plate_limits.csv, mesh_study.csv, via_fatigue.csv, verdicts.csv, REQUIREMENTS.md.
Standard library only."""
import csv, hashlib, json, math, os, re, sys
from collections import Counter

bj, cj, RES, MESH, sj, bomf, lj, OUT = sys.argv[1:9]
B = json.load(open(bj)); CFG = json.load(open(cj)); S = json.load(open(sj)); os.makedirs(OUT, exist_ok=True)
ROWS = S["rows_sha256"]; BOARD = B["sha256"]
HEAT = {k: v["heat"] for k, v in json.load(open(lj))["cases"].items()}
load = lambda d, n: json.load(open(f"{d}/{n}.json")) if os.path.exists(f"{d}/{n}.json") else None
R = {n: load(RES, n) for n in CFG["cases"] if not n.startswith("m_")}
M = {n: load(MESH, n) for n in CFG["cases"] if n.startswith("m_")}
missing = [n for n, r in list(R.items()) + list(M.items()) if r is None]
R = {n: r for n, r in R.items() if r}; M = {n: r for n, r in M.items() if r}
for r in list(R.values()) + list(M.values()):
    assert r["rows_sha256"] == ROWS and r["board_sha256"] == BOARD, ("result bound to another stackup/board", r["case"])


def W(name, header, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)


RATING, MPN = {}, {}
for row in csv.DictReader(open(bomf, newline="")):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", row["temp_c"])
    if row["section"] == "board" and m:
        for ref in row["refs"].split():
            RATING[ref] = (int(m[1]), int(m[2])); MPN[ref] = row["mpn"]
onboard = {f["ref"] for f in B["footprints"] if f["pads"] and "MountingHole" not in f["lib"] and "TestPoint" not in f["lib"] and "Fiducial" not in f["lib"]}
unrated = sorted(onboard - set(RATING))

# ---- mesh study: the hub rise still grows with refinement, so hubs carry a correction (finest minus the production-size mesh)
ms = sorted(M.values(), key=lambda r: r["cells"])
W("mesh_study.csv", ["case", "hub_cell_mm", "cells", "hub_rise_max_K", "hub_rise_mean_K", "T_board_max_C", "energy_closure", "solver_s", "rows_sha256", "board_sha256"],
  [[r["case"], CFG["meshes"][r["mesh"]]["dxf"], r["cells"], r["hub_rise_max_K"], r["hub_rise_mean_K"], r["T_max_C"], f"{r['energy']['closure']:.1e}", r["solver_s"], ROWS[:8], BOARD[:8]] for r in ms])
byd = {CFG["meshes"][r["mesh"]]["dxf"]: r["hub_rise_max_K"] for r in ms}
steps = [round(byd[b] - byd[a], 2) for a, b in zip(sorted(byd, reverse=True), sorted(byd, reverse=True)[1:])]
corr = round(byd[min(byd)] - byd[0.25], 2)
last = steps[-1]
HUB = sorted(f["ref"] for f in B["footprints"] if "CYUSB33" in f["value"].upper())


def part_rows(n):
    r = R[n]; out = []
    for ref, (tmax, _) in sorted(r["part_board_T_C"].items()):
        if ref not in RATING: continue
        lo, hi = RATING[ref]; rise = tmax - r["T_plate_C"]
        tc = round(tmax + (corr if ref in HUB else 0.0), 2)        # mesh-corrected
        ok = lo <= r["T_min_C"] and tc <= hi
        out.append(dict(case=n, ref=ref, mpn=MPN[ref], T_plate_C=r["T_plate_C"], board_T_under_part_C=tmax, mesh_corrected_C=tc,
                        rise_K=round(rise + (corr if ref in HUB else 0.0), 2), rated_min_C=lo, rated_max_C=hi, margin_max_K=round(hi - tc, 2),
                        margin_min_K=round(r["T_min_C"] - lo, 2), verdict="PASS" if ok else "FAIL"))
    return out


P = {n: part_rows(n) for n in R if not n.startswith("E_")}
P.update({n: part_rows(n) for n in R if n.startswith("E_")})
flat = [x for n in P for x in P[n]]
W("part_temps.csv", list(flat[0]) + ["rows_sha256", "board_sha256"], [list(x.values()) + [ROWS[:8], BOARD[:8]] for x in flat])
W("cases_summary.csv", ["case", "load", "T_plate_C", "k_scale", "eps_eff", "h_gas_W_m2K", "Q_parts_W", "Q_joule_W", "out_plate_W", "out_rad_W", "out_gas_W", "energy_closure",
                        "hub_rise_max_K", "T_board_max_C", "T_board_min_C", "parts_FAIL", "parts_total", "rows_sha256", "board_sha256"],
  [[n, r["load"], r["T_plate_C"], r.get("kscale", 1.0), r.get("eps_eff", 0), r.get("h_gas", 0)] + [round(r["energy"][k], 4) for k in ("Q_parts_W", "Q_joule_W", "out_plate_W", "out_rad_W", "out_gas_W")]
   + [f"{r['energy']['closure']:.1e}", r["hub_rise_max_K"], r["T_max_C"], r["T_min_C"], sum(x["verdict"] == "FAIL" for x in P[n]), len(P[n]), ROWS[:8], BOARD[:8]] for n, r in R.items()])


def plate_limit(n):
    """Warmest plate that keeps every part inside its rating (rise taken independent of plate temperature)."""
    w = min(P[n], key=lambda x: x["rated_max_C"] - x["rise_K"])
    return round(w["rated_max_C"] - w["rise_K"], 1), w


pl = []
for n in [n for n in ("a_design_70", "a_design_70_k1", "a_typical_70", "c_design_70_noped", "a_usb900_5V_85", "c_vac_design_85", "p12_usb900_70", "p12_usb900_70_ped", "d_EARTHLAB_design_70_air") if n in R]:
    lim, w = plate_limit(n); pl.append([n, lim, round(lim - 10, 1), w["ref"], w["mpn"], w["rise_K"], w["rated_max_C"], ROWS[:8], BOARD[:8]])
W("plate_limits.csv", ["case", "max_plate_C_zero_margin", "max_plate_C_10K_margin", "set_by", "mpn", "its_rise_K", "its_rating_max_C", "rows_sha256", "board_sha256"], pl)

# ---- plated through hole barrel fatigue, IPC-TR-579 (Engelmaier), same code path as stackup/solver/derived.py pth()


def pth(dT, az, h, d, t, EE=3.5e9, ECu=82.7e9, EpCu=0.69e9, Sy=172e6, Su=276e6, Df=0.30, Kd=1.0, aCu=17e-6):
    AE = math.pi / 4 * ((h + d) ** 2 - d ** 2); AC = math.pi / 4 * (d ** 2 - (d - 2 * t) ** 2)
    mis = (az - aCu) * dT
    s = mis * AE * EE * ECu / (AE * EE + AC * ECu)
    if s > Sy:
        s = (mis + Sy * (ECu - EpCu) / (ECu * EpCu)) * AE * EE * EpCu / (AE * EE + AC * EpCu); de = Sy / ECu + (s - Sy) / EpCu
    else:
        de = s / ECu
    de *= Kd
    g = lambda N: N ** -0.6 * Df ** 0.75 + 0.9 * Su / ECu * (math.exp(Df) / 0.36) ** (0.1785 * math.log10(1e5 / N)) - de
    lo, hi = 1.0, 1e9
    if g(hi) > 0: return round(s / 1e6), round(de * 100, 3), 1e9
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if g(mid) > 0: lo = mid
        else: hi = mid
    return round(s / 1e6), round(de * 100, 3), int(float("%.2g" % lo))


ZCTE = {"RO4003C": 46.0, "RO4450F": 50.0}
die = [l for l in S["layers"] if l["type"] in ("core", "prepreg")]
az = sum(l["t_mm"] * ZCTE[l["material"]] for l in die) / sum(l["t_mm"] for l in die)
h = S["thickness_mm"]["sum_with_mask"]
drills = Counter(round(v[3], 3) for v in B["vias"])
CONST = {"A (recalled constants, UNVERIFIED)": {},
         "B (copper E 124 GPa, yield 250 MPa, tangent 1.17 GPa: Brillhart/Hu/Teng IPC 2002)": dict(ECu=124e9, EpCu=1.17e9, Sy=250e6),
         "C (as A, laminate z modulus 7 GPa: ASSUMED sensitivity, not published)": dict(EE=7.0e9)}
CYC = [("0..+125 C", 125.0), ("-40..+125 C", 165.0)]
vf = []
for d, cnt in sorted(drills.items()):
    for rn, dT in CYC:
        for cn, kw in CONST.items():
            for kd in (1.0, 2.5):
                for t in (0.020, 0.025):
                    s, e, n = pth(dT, az * 1e-6, h, d, t, Kd=kd, **kw)
                    vf.append([d, cnt, rn, cn, kd, int(t * 1000), round(az, 2), h, s, e, int(n), ROWS[:8], BOARD[:8]])
W("via_fatigue.csv", ["drill_mm", "vias_on_board", "cycle", "constant_set", "Kd", "plating_um", "z_cte_dielectric_ppm_C", "board_mm", "barrel_stress_MPa", "strain_range_pct", "cycles_to_failure_calc", "rows_sha256", "board_sha256"], vf)
life = lambda rn: (min(x[10] for x in vf if x[2] == rn), max(x[10] for x in vf if x[2] == rn))

# ---- requirement verdicts, IDs and limits of shared/ACCEPTANCE.md v1.1 section 3 (sub-rows carry a suffix)
V = []


def add(i, req, verdict, number, unit, limit, source, evidence):
    V.append([i, req, verdict, number, unit, limit, source, ROWS, BOARD, evidence])


SRC = "bom.csv temp_c (data-sheet document and page not quoted there); 0 C operating floor: confirmed programme input"
MARG = abs(last)          # K, the method's own residual: the last mesh step


def case_req(i, text, names):
    have = [n for n in names if n in R]
    if len(have) != len(names): return add(i, text, "UNMEASURED", "missing " + " ".join(set(names) - set(have)), "", "", SRC, "")
    rows = [x for n in names for x in P[n]]
    worst = min(rows, key=lambda x: min(x["margin_max_K"], x["margin_min_K"]))
    fails = sorted({x["ref"] for x in rows if x["verdict"] == "FAIL"})
    m = round(min(worst["margin_max_K"], worst["margin_min_K"]), 2)
    # no PASS without a rating quoted to document and page (THM-01): a case with no exceedance stays UNMEASURED
    v = "FAIL" if fails else "UNMEASURED"
    tag = " MARGINAL" if abs(m) < MARG else ""
    note = "" if fails else "; no part exceeds its recorded rating"
    add(i, text, v + tag, f"{len(fails)} parts outside rating; worst {worst['ref']} {worst['mesh_corrected_C']} C, margin {m} K ({worst['case']}){note}",
        "C / K", f"{worst['ref']} rated {worst['rated_min_C']}..+{worst['rated_max_C']} C", SRC, "results-rogers/part_temps.csv")


for tp in (0, 85, 105, 125):
    case_req(f"THM-03-P{tp}", f"Design load (5 V as built), plate +{tp} C, conditioned enclosure (vacuum, conduction + radiation): every part inside rating", [f"a_design_{tp}"])
case_req("THM-03-P70", "Same, plate +70 C (OWN-PRD E-4 hub upper target)", ["a_design_70"])
if "a_design_70_k1" in R:
    nom = max((x for x in part_rows("a_design_70_k1") if x["ref"] in HUB), key=lambda x: x["mesh_corrected_C"])
    for v in V:
        if v[0] == "THM-03-P70" and v[2].startswith("FAIL") and not any(x["verdict"] == "FAIL" for x in part_rows("a_design_70_k1")):
            v[2] = "FAIL (corner)"
            v[3] += f"; nominal conductivity (k x1.0) meets: {nom['ref']} {nom['mesh_corrected_C']} C, margin {nom['margin_max_K']} K"
for tp in (0, 85, 105, 125):
    case_req(f"THM-04-P{tp}", f"Vacuum, conduction only (no radiation credit, no convection term), plate +{tp} C", [f"c_vac_design_{tp}"])
for tp in (0, 85, 105, 125):
    case_req(f"THM-01-900mA-P{tp}", f"5 V input as built, 900 mA on all six ports, plate +{tp} C", [f"a_usb900_5V_{tp}"])
for n, t in (("p12_usb900_0", "plate 0 C"), ("p12_usb900_70", "plate +70 C"), ("p12_usb900_70_ped", "plate +70 C with a gap pad under the assumed buck"), ("p12_usb900_85", "plate +85 C")):
    case_req("THM-01-12V-" + n.replace("p12_usb900_", "P"), f"12 V input, 900 mA per port, ASSUMED front end NOT on the board (12 V fuse + P-FET + eFuse + LM61495 buck to 5 V), {t}", [n])
case_req("THM-01-EARTHLAB", "EARTH-LAB ONLY (still air, not lunar-valid), design load, +25 C", ["d_EARTHLAB_design_25_air"])
tj = [x for x in part_rows("a_design_70") if x["ref"] in HUB]
add("THM-02", "Derated junction temperature, informative", "UNMEASURED", "; ".join(
    f"{x['ref']} about {round(x['mesh_corrected_C'] + HEAT['design'].get(x['ref'], 0) * 1.62, 1)} C at plate 70 vs {min(110, x['rated_max_C'] - 40)} C" for x in tj),
    "C", "min(110, rated max - 40)", "REFERENCE recalled, not read; theta-JC 1.62 K/W repo note (a later datasheet figure of 18.9 K/W would add about 17 K)", "results-rogers/part_temps.csv")
hot = {n: round(r["T_max_C"] + corr, 1) for n, r in R.items() if not n.startswith(("E_", "d_", "p12_"))}
over = sorted(n for n, t in hot.items() if t > 125)
w = max(hot, key=hot.get)
p12 = {n: round(r["T_max_C"] + corr, 1) for n, r in R.items() if n.startswith("p12_")}
add("THM-05", "Hottest board cell at or below the 125 C environment limit, all vacuum cases (Tg is not a use limit; long-term use at temperature UNMEASURED)",
    "FAIL" if over else "PASS", f"5 V as built: hottest {hot[w]} C ({w}), {len(over)} of {len(hot)} cases above 125 C (design load: passes to plate +105 C); Tg margin {round(280 - hot[w], 1)} K. ASSUMED 12 V front end: up to {max(p12.values(), default=None)} C",
    "C", "<= 125 C; reported against Tg > 280 C", "OWN-PRD E-1; Rogers PUB 92-004, RO4450F data sheet", "results-rogers/cases_summary.csv")
sens = {n: R[n]["hub_rise_max_K"] for n in ("a_design_70_k1_kd05", "a_design_70_k1", "a_design_70_k1_kd15", "a_design_70") if n in R}
add("THM-06", "Dielectric conductivity stated and its sensitivity reported (in-plane assumed = through-thickness)", "PASS" if len(sens) == 4 else "UNMEASURED",
    f"hub rise dielectric x0.5 / x1 / x1.5: {sens.get('a_design_70_k1_kd05')} / {sens.get('a_design_70_k1')} / {sens.get('a_design_70_k1_kd15')} K; verdict scale (all k x0.5) {sens.get('a_design_70')} K",
    "K", "report required", "Rogers 0.71 / 0.65 W/m.K", "results-rogers/cases_summary.csv")
cl = max(abs(r["energy"]["closure"]) for r in R.values())
add("THM-07", "Energy balance per case", "PASS (working limit)" if cl < 0.01 else "FAIL", f"max closure error {cl:.1e} over {len(R)} cases", "-", "< 1 %", "ACCEPTANCE THM-07 (WORKING)", "results-rogers/cases_summary.csv")
rise = [byd[k] for k in sorted(byd, reverse=True)]
add("THM-08", "Mesh: hottest-part rise changes <= 5 % or <= 2 K between the two finest meshes", "PASS (working limit)" if (abs(last) <= 2 or abs(last) / rise[-1] <= 0.05) else "FAIL",
    f"hub rise {rise} K at {sorted(byd, reverse=True)} mm cells; last step {last} K; still rising, so hub temperatures carry +{corr} K", "K", "<= 2 K", "ACCEPTANCE THM-08 (WORKING)", "results-rogers/mesh_study.csv")
tot = "; ".join(f"{ld} {round(sum(h.values()), 3)} W parts" for ld, h in HEAT.items() if ld in ("typical", "design", "usb900"))
add("THM-09", "Each case names its architecture and dissipation", "PASS", f"{tot}; p12_ cases add 3.41 W assumed front end; per-case totals incl. copper loss in cases_summary", "W", "stated", "ACCEPTANCE THM-09", "results-rogers/cases_summary.csv")
for i, rn in (("THM-10-0C", "0..+125 C"), ("THM-10-40C", "-40..+125 C")):
    lo, hi = life(rn)
    r370 = pth(125.0 if rn.startswith("0") else 165.0, 45e-6, h, 0.2, 0.020)[2]
    r1 = [x[10] for x in vf if x[2] == rn and x[3].startswith("A") and x[4] == 1.0 and x[5] == 20][0]
    add(i, f"PTH via barrel fatigue, {rn}, plating 20/25 um, Kd 1.0/2.5, constant sets A/B/C", "UNMEASURED",
        f"{lo} to {int(hi)} calculated cycles; set A Kd 1 20 um: {r1} vs 370HR {int(r370)} (ratio {round(r1 / r370, 2)}; 370HR comparison-only)", "cycles",
        "no required cycle count exists; no coupon", "IPC-TR-579, constants partly recalled", "results-rogers/via_fatigue.csv")
drill = min(drills)
add("THM-11", "Via aspect ratio (as-designed thickness / drill)", "FAIL" if h / drill > 7 else "PASS", f"{round(h / drill, 1)} ({h} mm / {drill} mm); plating thickness is the fabricator's",
    "ratio", "<= 7", "REFERENCE ECSS-Q-ST-70-12C Rev.1 7.3.5 (not an adopted project standard)", "results-rogers/summary.json")
add("THM-12a", "Outgassing, RO4003C core", "PASS", "TML 0.06, CVCM 0.00", "%", "TML <= 1.0, CVCM <= 0.10", "NASA database GSC24339 (csv sha256 8f61c99a)", "https://data.nasa.gov/docs/legacy/Outgassing_Db/Outgassing_Db_rows.csv")
add("THM-12b", "Outgassing, RO4450F bondply", "UNMEASURED", "no NASA row; vendor states TML 0.37, CVCM 0.05", "%", "TML <= 1.0, CVCM <= 0.10", "Rogers PUB 92-304 (vendor only)", "same csv")
add("THM-12c", "Outgassing, solder mask, legend ink, finish, gap pad, coatings", "UNMEASURED", "no product selected", "%", "TML <= 1.0, CVCM <= 0.10", "ASTM E595 screen", "stackup/STACKUP.md")
add("THM-13", "Moisture absorption; bake before assembly (fabrication note)", "UNMEASURED", "RO4003C 0.06, RO4450F 0.04 (D24/23); report only", "%", "none", "Rogers data sheets", "-")
add("THM-14", "Flammability (risk, not a verdict)", "UNMEASURED", "RO4003C has no UL 94 rating; RO4450F V-0", "-", "no project limit", "Rogers data sheets", "-")
lim, wp = plate_limit("a_design_70")
add("THM-15", "Warmest plate for the parts as fitted (design load, vacuum + radiation)", "UNMEASURED" if lim >= 70 else "FAIL", f"{lim} C zero margin, set by {wp['ref']}", "C", ">= +70 C (E-4)", "OWN-PRD E-4; " + SRC, "results-rogers/plate_limits.csv")
add("THM-16", "Solder joint / in-plane CTE fatigue over thermal cycles", "UNMEASURED", "not modelled", "-", "no cycle-count requirement", "-", "-")
add("THM-17", "Unpowered survival and cold start below 0 C", "UNMEASURED", "not modelled (steady state only)", "-", "OWN-PRD E-3 (ASSUMED)", "-", "-")
W("verdicts.csv", ["id", "requirement", "verdict", "number", "unit", "limit", "limit_source", "stackup_rows_sha256", "board_sha256", "evidence"], V)
md = ["# THM requirements on Rogers RO4003C + RO4450F construction R1", "",
      "Generated by `scripts/verdicts_rogers.py`. SIMULATION / CALCULATION ONLY: nothing built or measured, not fab-ready.",
      f"Stackup rows sha256 `{ROWS}` (WORKING construction, no fabricator has confirmed it). Board solved sha256 `{BOARD}`",
      "(PR #4 head bbe2880 with the R1 stackup applied). Part temperature = hottest board cell under the part, hubs mesh-corrected.",
      "Export classification (EAR 9A515 / ITAR) is unresolved and counsel is owed before any fab or vendor step.", "",
      "| ID | Requirement | Verdict | Number | Limit | Limit source | Evidence |", "|---|---|---|---|---|---|---|"]
md += ["| " + " | ".join(str(x).replace("|", "/") for x in (v[0], v[1], v[2], v[3], v[5], v[6], v[9])) + " |" for v in V]
open(f"{OUT}/REQUIREMENTS.md", "w").write("\n".join(md) + "\n")
json.dump(dict(rows_sha256=ROWS, board_sha256=BOARD, hub_mesh_correction_K=corr, mesh_steps_K=steps, missing_cases=missing, unrated_refs=unrated,
               z_cte_dielectric_ppm_C=round(az, 2), via_drills_mm=dict(drills)), open(f"{OUT}/summary.json", "w"), indent=1)
for v in V: print(v[0], v[2], v[3])
print("missing", missing, "unrated", unrated, "corr", corr, steps)
