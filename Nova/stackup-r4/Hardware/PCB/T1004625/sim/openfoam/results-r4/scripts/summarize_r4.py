#!/usr/bin/env python3
"""Tables and verdicts for the R4 thermal run. SIMULATION / CALCULATION ONLY; nothing built or measured.
usage (from sim/openfoam): summarize_r4.py rundir bom.csv STACKUP-ROGERS-R4.json outdir
rundir holds board.json loads.json cases.json cases36.json res/. Standard library only.
Runs the earlier Rogers verdict script on the R4 results (its labels re-pointed to R4), then adds the hub-strap,
hub-power, 36-hole what-if and strapped-mesh rows, and a comparison with the committed R1 results."""
import csv, json, os, re, shutil, subprocess, sys, tempfile

RUN, BOM, STACK, OUT = sys.argv[1:5]
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "..", "..", "scripts")
RES = f"{RUN}/res"
os.makedirs(OUT, exist_ok=True)
CFG = json.load(open(f"{RUN}/cases.json"))
B = json.load(open(f"{RUN}/board.json"))
ROWS = json.load(open(STACK))["rows_sha256"]
BOARD = B["sha256"]
tmp = tempfile.mkdtemp()

# ---- the earlier matrix only, through the earlier verdict script
base_cases = f"{tmp}/matrix.json"
subprocess.run([sys.executable, f"{S}/make_cases_rogers.py", base_cases, STACK], check=True)
src = open(f"{S}/verdicts_rogers.py").read()


def sub(a, b):
    global src
    assert a in src, a
    src = src.replace(a, b)


sub("results-rogers", "results-r4")
sub("construction R1", "construction R4")
sub("(PR #4 head bbe2880 with the R1 stackup applied)", "(the branch default board, routed at R4)")
sub("(design load: passes to plate +105 C)",
    "(design load above 125 C: {', '.join(n for n in over if n.startswith(('a_design', 'c_vac'))) or 'none'})")
sub("bom.csv temp_c (data-sheet document and page not quoted there)",
    "bom.csv temp_c (document and page quoted for U1/U2 and some other lines only)")
sub("theta-JC 1.62 K/W repo note (a later datasheet figure of 18.9 K/W would add about 17 K)",
    "theta-JC 1.62 K/W typ from Infineon 001-73643 Rev *W Table 14 p.41 (-88LTXI sheet; not re-read for -88LTXS)")
subprocess.run([sys.executable, "-c", src, f"{RUN}/board.json", base_cases, RES, RES, STACK, BOM, f"{RUN}/loads.json", OUT], check=True)
shutil.copy(f"{RUN}/cases.json", f"{OUT}/cases.json")
shutil.copy(f"{RUN}/cases36.json", f"{OUT}/cases36.json")
shutil.copy(f"{RUN}/loads.json", f"{OUT}/loads.json")

# ---- every case, including strap / hub power / what-if
corr = json.load(open(f"{OUT}/summary.json"))["hub_mesh_correction_K"]
RATE, MPN = {}, {}
for r in csv.DictReader(open(BOM, newline="")):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", r["temp_c"])
    if r["section"] == "board" and m:
        for ref in r["refs"].split():
            RATE[ref] = (int(m[1]), int(m[2])); MPN[ref] = r["mpn"]
HUB = ("U1", "U2")
names = list(CFG["cases"]) + list(json.load(open(f"{RUN}/cases36.json"))["cases"])
R = {}
for n in names:
    d = json.load(open(f"{RES}/{n}.json"))          # a missing case stops the run
    assert (d["rows_sha256"], d["board_sha256"]) == (ROWS, BOARD), n
    R[n] = d


def temps(d):
    return {ref: t[0] + (corr if ref in HUB else 0) for ref, t in d["part_board_T_C"].items() if ref in RATE}


def judge(d):
    T = temps(d); Tp = d["T_plate_C"]
    hub = max(T[h] for h in HUB)
    lim, who = min((RATE[r][1] - (t - Tp), r) for r, t in T.items())
    over = sorted(r for r, t in T.items() if t > RATE[r][1] or d["T_min_C"] < RATE[r][0])
    wm, wr = min((min(RATE[r][1] - t, d["T_min_C"] - RATE[r][0]), r) for r, t in T.items())
    return dict(hub=round(hub, 2), hub_margin=round(RATE["U1"][1] - hub, 2), lim=round(lim, 1), who=who,
                over=over, worst=wr, worst_margin=round(wm, 2), worst_T=round(T[wr], 2))


def W(name, head, rows):
    with open(f"{OUT}/{name}", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(head + ["rows_sha256", "board_sha256"])
        w.writerows([list(r) + [ROWS, BOARD] for r in rows])


rows = []
for n, d in R.items():
    if n.startswith(("m_", "ms_", "g_", "E_")): continue
    j = judge(d)
    rows.append([n, d["load"], d["T_plate_C"], d.get("kscale", 1.0), d.get("hub_top_R_KW", ""),
                 "; ".join(f"{k}={v}" for k, v in CFG["cases"].get(n, {}).get("heat_override", {}).items()),
                 len(d.get("extra_pedestals", [])), d.get("whatif", ""), j["hub"], j["hub_margin"], j["lim"], j["who"],
                 len(j["over"]), " ".join(j["over"][:40]), f"{d['energy']['closure']:.1e}"])
W("sweep.csv", ["case", "load", "T_plate_C", "k_scale", "hub_strap_K_per_W", "heat_override_W", "extra_pedestals", "whatif",
                "hub_C_mesh_corrected", "hub_margin_K", "max_plate_C_all_parts", "set_by", "parts_over", "over_refs_first40",
                "energy_closure"], rows)

# mesh, strapped case
ms = {n: R[f"ms_design_70_h3_{n}"]["hub_rise_max_K"] for n in ("250", "0313")}
W("mesh_strapped.csv", ["hub_cell_mm", "hub_rise_max_K"], [[0.25, ms["250"]], [0.03125, ms["0313"]]])

# mesh away from the hubs: same thermal-only case on three meshes
REFS = ("UM7", "UM8", "UM5", "J8", "U1", "U2")
g = {m: R[n] for m, n in (("base", "m_design_70_h3_250"), ("whole board 0.25 mm", "g_design_70_u250"),
                          ("2 cells per dielectric", "g_design_70_z2"))}
W("mesh_global.csv", ["mesh", "cells"] + [f"{r}_C" for r in REFS],
  [[m, d["cells"]] + [d["part_board_T_C"][r][0] for r in REFS] for m, d in g.items()])
dg = max(abs(d["part_board_T_C"][r][0] - g["base"]["part_board_T_C"][r][0]) for d in g.values() for r in REFS if r.startswith(("UM", "J")))

# load cases
L = json.load(open(f"{RUN}/loads.json"))["cases"]
jw = {k: R[f"E_{k}_70"]["energy"]["Q_joule_W"] for k in ("typical", "design", "bound", "usb900")}
W("load_cases.csv", ["load", "input_A", "part_heat_W", "copper_loss_W_solved"],
  [[k, round(v["input_A"], 3), round(sum(v["heat"].values()), 3), round(jw[k], 4)] for k, v in L.items()])

# R1 (committed results, PR #4 copper) against R4, same case names
old = {r["case"]: r for r in csv.DictReader(open(f"{HERE}/../../results-rogers/cases_summary.csv"))}
W("r1_vs_r4.csv", ["case", "hub_rise_K_R1_db_a1aa48c4", "hub_rise_K_R4", "T_board_max_C_R1", "T_board_max_C_R4"],
  [[n, o["hub_rise_max_K"], R[n]["hub_rise_max_K"], o["T_board_max_C"], R[n]["T_max_C"]] for n, o in old.items() if n in R])

# ---- added verdict rows
V = list(csv.reader(open(f"{OUT}/verdicts.csv")))
SRC = "bom.csv temp_c; hubs -88LTXS -40..+105 C (Infineon 002-11899 Rev *E p2, p41, p45)"


def add(i, req, verdict, number, unit, limit, source, evidence):
    V.append([i, req, verdict, number, unit, limit, source, ROWS, BOARD, evidence])


def case_row(i, text, n, note):
    j = judge(R[n])
    add(i, text, "FAIL" if j["over"] else "UNMEASURED",
        f"hubs {j['hub']} C; {len(j['over'])} parts outside rating; worst {j['worst']} {j['worst_T']} C, margin {j['worst_margin']} K ({n}){note}",
        "C / K", "every part inside rating", SRC, "results-r4/sweep.csv")


STRAP = "; strap assumed, not designed"
for tp in (0, 70, 85):
    case_row(f"THM-03-P{tp}-STRAP", f"Design load, plate +{tp} C, 22 K/W hub-top strap", f"s22_design_{tp}", STRAP)
case_row("THM-03-P70-PMAX", "Plate +70 C, 1.573 W per hub, no strap", "pmax_design_70", "")
case_row("THM-03-P70-PMAX-STRAP", "Plate +70 C, 1.573 W per hub, 22 K/W strap", "pmax_s22_design_70", STRAP)
case_row("THM-01-900mA-P70", "900 mA per port, plate +70 C, as designed", "a_usb900_5V_70", "")
case_row("THM-01-900mA-P70-STRAP", "900 mA per port, plate +70 C, 22 K/W strap", "s22_usb900_70", STRAP)


def thm15(i, text, n, note):
    j = judge(R[n])
    add(i, text, "FAIL" if j["lim"] < 70 else "UNMEASURED", f"{j['lim']} C zero margin, set by {j['who']}{note}", "C",
        ">= +70 C (E-4)", "OWN-PRD E-4; " + SRC, f"results-r4/sweep.csv {n}")


thm15("THM-15-STRAP22", "Warmest plate, 22 K/W hub-top strap", "s22_design_70", STRAP)
thm15("THM-15-STRAP10", "Warmest plate, 10 K/W hub-top strap", "s10_design_70", STRAP)
thm15("THM-15-STRAP22-MUX", "Warmest plate, strap plus multiplexer pads", "s22_mux_design_70", "; neither is in the design")
thm15("THM-15-36H-WHATIF", "WHAT-IF: 36-hole hub field (NOT on the board), no strap", "h36_design_70", "; not creditable")
thm15("THM-15-36H-STRAP-WHATIF", "WHAT-IF: 36-hole hub field (NOT on the board) with 22 K/W strap", "h36_s22_design_70", "; not creditable")
d_ms = round(ms["0313"] - ms["250"], 2)
add("THM-08-STRAP", "Mesh check of the strapped case (0.25 to 0.031 mm hub cells)",
    "PASS (working limit)" if abs(d_ms) <= 2 else "FAIL",
    f"hub rise {ms['250']} -> {ms['0313']} K, change {d_ms} K (tables use the unstrapped correction +{corr} K)", "K", "<= 2 K",
    "ACCEPTANCE THM-08 (WORKING)", "results-r4/mesh_strapped.csv")
add("THM-08-GLOBAL", "Mesh check of the multiplexer and receptacle temperatures (whole board 0.25 mm; 2 cells per dielectric)",
    "PASS (working limit)" if dg <= 2 else "FAIL", f"largest change {dg:.2f} K (UM5, UM7, UM8, J8)", "K", "<= 2 K",
    "ACCEPTANCE THM-08 (WORKING)", "results-r4/mesh_global.csv")
# the plate limit is set by parts outside the refined hub window: add each part's whole-board-refinement change
fine, coarse = g["whole board 0.25 mm"]["part_board_T_C"], g["base"]["part_board_T_C"]
T = temps(R["a_design_70"])
lim_m, who_m = min((RATE[r][1] - (t + (max(fine[r][0] - coarse[r][0], 0) if r not in HUB else 0) - 70), r) for r, t in T.items())
add("THM-15-MESH", "Warmest plate as designed, with the whole-board mesh change added part by part (quote this one)",
    "FAIL" if lim_m < 70 else "UNMEASURED", f"{lim_m:.1f} C zero margin, set by {who_m}; {lim_m - 10:.1f} C with a 10 K part margin", "C",
    ">= +70 C (E-4)", "OWN-PRD E-4; " + SRC, "results-r4/mesh_global.csv")
thm15("THM-15-MUX", "Warmest plate, multiplexer pads without a strap", "mux_design_70", "; pads are not in the design")
for i, text, n in (("THM-15-ENV", "Warmest plate, stepped hub pedestal and 8 mm multiplexer lands (envelope proposal, not designed)", "env_design_70"),
                   ("THM-15-ENV-BOUND", "Same pedestal, bound load", "env_boundown_70"),
                   ("THM-15-BOUND", "Warmest plate as designed, bound load", "a_boundown_70"),
                   ("THM-15-ENV-36H-WHATIF", "WHAT-IF: envelope pedestal with the 36-hole field (NOT on the board)", "h36_env_design_70")):
    thm15(i, text, n, "; not creditable to this board" if "h36" in n else "")
drills = [p["drill"] for f in B["footprints"] if f["ref"] == "U1" for p in f["pads"] if p["type"] == "thru_hole"]
add("THM-HOLES", "36-hole hub footprint on the board", "FAIL", f"{len(drills)} holes under U1 as drawn, not 36", "holes",
    "36 (envelope recommendation)", "board file", "board sha256")
with open(f"{OUT}/verdicts.csv", "w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows(V)
md = open(f"{OUT}/REQUIREMENTS.md").read().split("| ID |")[0]
md += ("Hub strap rows assume an undesigned part. The 36-hole rows are what-ifs: that footprint is not on the board.\n\n"
       "| ID | Requirement | Verdict | Number | Limit | Limit source | Evidence |\n|---|---|---|---|---|---|---|\n")
md += "".join("| " + " | ".join(str(x).replace("|", "/") for x in (v[0], v[1], v[2], v[3], v[5], v[6], v[9])) + " |\n" for v in V[1:])
open(f"{OUT}/REQUIREMENTS.md", "w").write(md)
for v in V[-24:]: print(v[0], v[2], v[3])
