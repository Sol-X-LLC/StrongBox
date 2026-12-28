#!/usr/bin/env python3
"""Judge the thermal cases solved on the composed board against the part ratings in bom.csv (no solve).
Method as audit/promotion-49fd5eef/thermal_rejudge.py: solved board temperature under the part, hubs plus the mesh
correction of the R4 mesh study (carried, not re-derived on this board). Calculation only; nothing built or measured.
usage: therm_judge.py <design-dir> <results dir with runs/, loads.json, board.json hash in loads> > summary.json"""
import csv, json, os, re, sys
D, RUN = sys.argv[1:3]
RATE, MPN = {}, {}
for r in csv.DictReader(open(D + "/bom.csv", newline="")):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", r["temp_c"])
    if r["section"] == "board" and m:
        for ref in r["refs"].split(): RATE[ref] = (int(m[1]), int(m[2])); MPN[ref] = r["mpn"]
corr = json.load(open(D + "/sim/openfoam/results-r4/summary.json"))["hub_mesh_correction_K"]
L = json.load(open(RUN + "/loads.json")); HUB = ("U1", "U2")
out = dict(board_sha256=L["board_sha256"], hub_mesh_correction_K=corr, hub_mesh_correction_source="results-r4/summary.json (R4 mesh study, carried)",
           ratings="bom.csv temp_c per reference; hubs judged against 85 C (data sheet ambient table) and shown against 105 C",
           load_W={k: round(sum(v["heat"].values()), 4) for k, v in L["cases"].items()}, input_A={k: round(v["input_A"], 4) for k, v in L["cases"].items()}, cases={}, not_solved=[])
for case in ("a_design_0", "a_design_70", "a_design_85", "a_design_105", "a_design_125", "a_boundown_70", "a_usb900_5V_70", "a_usb900_5V_85", "pmax_design_70", "m_design_70_h3_250", "g_design_70_u250"):
    p = "%s/runs/%s.json" % (RUN, case)
    if not os.path.exists(p): out["not_solved"].append(case); continue
    T = json.load(open(p)); Tp = T["T_plate_C"]
    t = {ref: v[0] + (corr if ref in HUB else 0) for ref, v in T["part_board_T_C"].items() if ref in RATE}
    mx = lambda ref, hub: hub if ref in HUB else RATE[ref][1]
    def limit(hub): return min((mx(r, hub) - (t[r] - Tp), r) for r in t)
    over = lambda hub: sorted(r for r in t if t[r] > mx(r, hub))
    hot = lambda pre: max(((t[r], r) for r in t if r.startswith(pre)), default=(None, None))
    hubW = L["cases"][T["load"]]["params"]["hub"]
    out["cases"][case] = dict(plate_C=Tp, load=T["load"], U1=round(t["U1"], 2), U2=round(t["U2"], 2),
        hottest_switch=[hot("UM")[1], round(hot("UM")[0], 2)], hottest_cc_controller=[hot("UC")[1], round(hot("UC")[0], 2)],
        connectors={r: round(t[r], 1) for r in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "J11") if r in t},
        over_rating_hub85=len(over(85)), over_refs_hub85=over(85), over_rating_hub105=len(over(105)),
        plate_limit_hub85=[round(limit(85)[0], 2), limit(85)[1]], plate_limit_hub105=[round(limit(105)[0], 2), limit(105)[1]],
        hub_junction_est_C={r: {"theta_6.9": round(t[r] + 6.9 * hubW, 1), "theta_1.62": round(t[r] + 1.62 * hubW, 1)} for r in HUB},
        energy_closure=T["energy"]["closure"], hottest_cell_C=T["T_max_C"], copper_loss_W=T.get("joule_W_reused", T.get("joule_W")))
for plate in (105, 125): out["parts_rated_below_%dC" % plate] = sum(v[1] < plate for v in RATE.values())
out["parts_with_rating"] = len(RATE)
json.dump(out, sys.stdout, indent=1)
