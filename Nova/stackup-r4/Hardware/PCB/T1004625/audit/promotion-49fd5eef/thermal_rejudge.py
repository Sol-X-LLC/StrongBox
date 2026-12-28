#!/usr/bin/env python3
"""Judge the committed 36-hole thermal runs against the cited ratings (no solve). Same method as
sim/openfoam/results-r4/citations/reeval.py: solved board temperature under the part, hubs +2.08 K mesh correction.
The runs were solved on board f774f3e4 (same parts, holes, vias, stack; three USB 2.0 pair widths differ).
usage: thermal_rejudge.py <design-dir> > thermal36.json"""
import csv, json, sys
D = sys.argv[1]
R = D + "/sim/openfoam/results-r4"
N = D + "/sim/openfoam/results-r4-holes36/runs"
C = {r["mpn"]: r for r in csv.DictReader(open(R + "/citations/ratings-citations.csv"))}
HUBMPN = "CYUSB3314-88LTXS"
MPN = {r["ref"]: r["mpn"] for r in csv.DictReader(open(R + "/part_temps.csv")) if r["case"] == "a_design_70"}
MAX = {ref: min(int(C[m]["rating_max_C"]), int(C[m]["model_max_C"])) for ref, m in MPN.items()}
LOAD = {k: v["params"]["hub"] for k, v in json.load(open(D + "/sim/openfoam/results-r4-holes36/loads.json"))["cases"].items()}
out = dict(solved_on_board_sha256=json.load(open(D + "/sim/openfoam/results-r4-holes36/candidate-thermal.json"))["board_sha256"],
           parts=len(MPN), cases={})
for case in ("a_design_0", "a_design_70", "a_design_85", "a_boundown_70", "a_usb900_5V_70"):
    T = json.load(open(f"{N}/{case}.json"))
    Tp = T["T_plate_C"]
    t = {ref: T["part_board_T_C"][ref][0] + (2.08 if MPN[ref] == HUBMPN else 0) for ref in MPN}
    over = sorted(r for r in t if t[r] > MAX[r] or t[r] < int(C[MPN[r]]["rating_min_C"]))
    def limit(hub):
        return min(((hub if MPN[r] == HUBMPN else MAX[r]) - (t[r] - Tp), r) for r in t)
    mux = max((t[r], r) for r in t if r.startswith("UM"))
    conn = {r: round(t[r], 1) for r in ("J1", "J8", "J9", "J10", "J11") if r in t}
    out["cases"][case] = dict(plate_C=Tp, U1=round(t["U1"], 2), U2=round(t["U2"], 2), hottest_mux=[mux[1], round(mux[0], 2)],
                              connectors=conn, over_rating=len(over), over_refs=over,
                              hub_junction_est_C={r: {"theta_6.9": round(t[r] + 6.9 * LOAD[T["load"]], 1), "theta_1.62": round(t[r] + 1.62 * LOAD[T["load"]], 1)} for r in ("U1", "U2")},
                              energy_closure=T["energy"]["closure"], hottest_cell_C=T["T_max_C"], copper_loss_W=T["joule_W_reused"],
                              hubs_above_85=[r for r in ("U1", "U2") if t[r] > 85],
                              plate_limit_hub105=[round(limit(105)[0], 2), limit(105)[1]],
                              plate_limit_hub85=[round(limit(85)[0], 2), limit(85)[1]])
for plate in (105, 125):
    out[f"parts_rated_below_{plate}C"] = sum(MAX[r] < plate for r in MPN)
json.dump(out, sys.stdout, indent=1)
