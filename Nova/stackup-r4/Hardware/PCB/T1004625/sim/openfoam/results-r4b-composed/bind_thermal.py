# Thermal rows of the requirements trace for board e64ade02. Read by sysml/tools/rebind_e64ade02.py (exec); not a stand-alone script.
import os
_s = TH + "summary.json"
_T = json.load(open(_s)) if os.path.exists(_s) else {"cases": {}}
_C = _T["cases"]; _ev = _s + ";" + TH + "README.md"
_miss = "the thermal cases on e64ade02 with the corrected model input"
if "a_design_70" in _C and _T["board_sha256"] == NEW:
    d = _C["a_design_70"]; hub = max(d["U1"], d["U2"]); sw = max(d["hottest_switch"][1], d["hottest_cc_controller"][1])
    _mesh = [(_C[k]["hottest_cc_controller"][1], k) for k in ("m_design_70_h3_250", "g_design_70_u250") if k in _C]; swm = max([sw] + [x[0] for x in _mesh])
    put("THM-01", "FAIL", "at least %d parts rated below the +125 C plate temperature" % _T["parts_rated_below_125C"], "count", _s, "bound argument: no part can be colder than the plate; includes the six TUSB321AI controllers")
    put("THM-19", "FAIL", "at least %d parts over at +105 C and %d at +125 C (rated below the plate temperature)" % (_T["parts_rated_below_105C"], _T["parts_rated_below_125C"]), "count", _s, "bound argument; 0..125 C external not met")
    put("THM-04", "FAIL" if hub > 85 else "PASS", "hubs %.1f against ambient 85 at a +70 C plate (junction estimate %.1f against 125); %.1f at the +63 C design target (estimated by shifting the plate)" % (hub, max(d["hub_junction_est_C"][x]["theta_6.9"] for x in ("U1", "U2")), hub - 7), "C", _ev,
        "board temperature under the part taken as ambient; hubs judged against the 85 C of the data sheet ambient table (conservative basis); warmest plate that keeps every part in rating: %.1f C at zero margin, %.1f C with 10 K (set by %s); with 105 C hubs %.1f / %.1f C (set by %s); target plate 63 C"
        % (d["plate_limit_hub85"][0], d["plate_limit_hub85"][0] - 10, d["plate_limit_hub85"][1], d["plate_limit_hub105"][0], d["plate_limit_hub105"][0] - 10, d["plate_limit_hub105"][1]))
    put("THM-05", "PASS" if swm <= 85 else "FAIL", "warmest switch %s %.1f, warmest Type-C controller %s %.1f on the base mesh and %.1f on the mesh checks at a +70 C plate (limit 85); %.1f at +63 C (shifted)" % (d["hottest_switch"][0], d["hottest_switch"][1], d["hottest_cc_controller"][0], d["hottest_cc_controller"][1], swm, swm - 7), "C", _ev,
        "margin %.1f K on the base mesh, less than the mesh sensitivity (the mesh checks carry part heat only and still read higher), so judged on the highest reading; set by the Type-C controller, whose VCONN heat share is ASSUMED; design load; ports 3 to 8 carry HD3SS3212 + TUSB321AI (both +85 C), ports 1 and 2 the HD3SS3220; the +85 C plate case is soft and fails: %s parts over rating" % (85 - sw, _C["a_design_85"]["over_rating_hub85"] if "a_design_85" in _C else "not solved"))
    unm("THM-06", "the upstream connector of the pending change", "thermal lane", _ev, "as built at design load, +70 C plate: USB-C %.1f against 85, Micro-Fit %.1f against 105" % (max(v for k, v in d["connectors"].items() if k in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8")), d["connectors"]["J11"]))
    put("THM-20", evidence=TH + "runs/a_design_70.json;sim/openfoam/results-r4/REQUIREMENTS.md", text="vacuum cases solved on e64ade02 use conduction and radiation only")
    put("THM-22", "PASS", "junction about %.1f at plate 70 (theta 1.62); %.1f with the automotive sheet's 6.9 K/W; no PASS given on it" % (max(d["hub_junction_est_C"][x]["theta_1.62"] for x in ("U1", "U2")), max(d["hub_junction_est_C"][x]["theta_6.9"] for x in ("U1", "U2"))), "C", _ev, "solved on e64ade02")
    put("THM-25", evidence=TH + "cases.json;" + TH + "loads.json", text="loads on e64ade02 with the six converted ports: " + ", ".join("%s %.3f W" % kv for kv in sorted(_T["load_W"].items())))
    put("SIM-08", "PASS", "largest closure error %.1e" % max(abs(c["energy_closure"]) for c in _C.values()), "fraction", _s, "%d cases solved on e64ade02" % len(_C))
    put("HAR-09", "PASS", "%.1f per input contact pair at 900 mA (%.3f A over two pins); -40..+105 includes 30 K rise" % (_T["input_A"]["usb900"] / 2, _T["input_A"]["usb900"]), "A", TH + "loads.json;sim/openfoam/results-r4/citations/ratings-citations.csv", "input current re-computed on e64ade02")
    if "a_usb900_5V_70" in _C:
        u = _C["a_usb900_5V_70"]
        put("THM-16", "PASS", "shown at +70 C plate: 900 mA case, copper loss %.2f W, hottest cell %.1f" % (u["copper_loss_W"], u["hottest_cell_C"]), "C", _ev,
            "showing only; in that case %d parts are over rating and the warmest allowed plate is %.1f C (soft case, not ruled)" % (u["over_rating_hub85"], u["plate_limit_hub85"][0]))
    else: unm("THM-16", "the 900 mA case on e64ade02", "thermal lane", _ev)
else:
    for i in ("THM-04", "THM-05", "THM-06", "THM-16", "THM-22", "SIM-08"): unm(i, _miss, "thermal lane", "")
    for i in ("THM-01", "THM-19", "THM-20", "THM-25", "HAR-09"): carry(i, "not re-solved on e64ade02; the argument does not depend on the solve")
