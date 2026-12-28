"""Candidate-board plate limits with the summarize_r4.py method (same rating source, hub mesh correction, whole-board
mesh change), beside the committed R4 rows for the 16-hole board. usage: therm_sum.py RUN_DIR DESIGN_DIR"""
import csv, json, re, sys
RUN, D = sys.argv[1:3]
RATE = {}
for r in csv.DictReader(open(f"{D}/bom.csv", newline="")):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", r["temp_c"])
    if r["section"] == "board" and m:
        for ref in r["refs"].split(): RATE[ref] = (int(m[1]), int(m[2]))
HUB = ("U1", "U2")
OLD = f"{D}/sim/openfoam/results-r4/runs"
corr = json.load(open(f"{D}/sim/openfoam/results-r4/summary.json"))["hub_mesh_correction_K"]
def load(p): 
    try: return json.load(open(p))
    except OSError: return None
def judge(d):
    T = {ref: t[0] + (corr if ref in HUB else 0) for ref, t in d["part_board_T_C"].items() if ref in RATE}; Tp = d["T_plate_C"]
    lim, who = min((RATE[r][1] - (t - Tp), r) for r, t in T.items())
    return dict(U1=round(T["U1"], 2), U2=round(T["U2"], 2), lim=round(lim, 1), who=who, over=sorted(r for r, t in T.items() if t > RATE[r][1])), T
out = dict(hub_mesh_correction_K=corr, board_sha256=json.load(open(f"{RUN}/board.json"))["sha256"], cases={})
for n in "a_design_0 a_design_70 a_design_85 a_boundown_70 a_usb900_5V_70 pmax_design_70 s22_design_70 mux_design_70 env_design_70 m_design_70_h3_250 g_design_70_u250".split():
    new, old = load(f"{RUN}/res/{n}.json"), load(f"{OLD}/{n}.json")
    if new is None: print(n, "NOT SOLVED"); continue
    j, _ = judge(new); o = judge(old)[0] if old else None
    out["cases"][n] = dict(before_16_holes=o, after_36_holes=j)
    print(n, "| before", o and (o["U1"], o["U2"], o["lim"], o["who"], len(o["over"])), "| after", (j["U1"], j["U2"], j["lim"], j["who"], len(j["over"])))
for tag, base in (("before", OLD), ("after", f"{RUN}/res")):
    a, g, m = (load(f"{base}/{n}.json") for n in ("a_design_70", "g_design_70_u250", "m_design_70_h3_250"))
    if a and g and m:
        T = judge(a)[1]; f_, c_ = g["part_board_T_C"], m["part_board_T_C"]
        lim, who = min((RATE[r][1] - (t + (max(f_[r][0] - c_[r][0], 0) if r not in HUB else 0) - 70), r) for r, t in T.items())
        out[f"plate_limit_mesh_{tag}"] = dict(zero_margin_C=round(lim, 1), with_10K_C=round(lim - 10, 1), set_by=who)
        print("plate limit with whole-board mesh", tag, out[f"plate_limit_mesh_{tag}"])
json.dump(out, open(f"{RUN}/candidate-thermal.json", "w"), indent=1)
