#!/usr/bin/env python3
"""Same plate energy balance as thermal_budget.py, 150x140 loads, area and board rise."""
import json, math
fvr = json.load(open("fv_150x140.json")); e = json.load(open("enclosure_150x140.json"))
old = json.load(open("thermal_budget.json"))["variants"]["120x90"]["G_parasitic"]
SIG, G_S = 5.670e-8, 0.35
gp = dict(old); gp.pop("total")
gp["mli"] = round(0.03 * SIG * e["envelope_area_m2"] * 4 * 310**3, 4)
Gp = sum(gp.values()); G = G_S + Gp
out = dict(G_parasitic_W_K=round(Gp, 4), G_strap_W_K=G_S, cases={})
for name in ("typ", "bga_limit", "bound"):
    for k in (0.5, 1.0):
        c = next(r for r in fvr if r["case"] == name and r["kscale"] == k and r["vias"] and r["dx"] == 0.5)
        lim = dict(board=85 - c["board_max_rise_K"] - 10, TJ=125 - c["TJ_rise_K"] - 10, receptacle=75.0, zone=70.0)
        tp = min(lim.values()); Q = c["heat_W"]
        out["cases"][f"{name} k x{k}"] = dict(
            Q_W=Q, plate_max_C=round(tp, 1), sink_max_C=round(tp - (Q + Gp * (125 - tp)) / G_S, 1),
            sink_min_C_no_heater=round(-20 - (Q - Gp * 20) / G_S, 1))
dem = G_S * 30 + Gp * 30
P24 = 24**2 / 47
Qt = out["cases"]["typ k x0.5"]["Q_W"]
C = (e["base_mass_g"] + e["lid_mass_g"] + 250) * 0.9          # +250 g populated board ASSUMED
T_inf = -40 + P24 / G
out.update(heater_demand_W_hubs_off=round(dem, 2), heater_demand_W_hubs_on=round(dem - Qt, 2),
           sink_min_C_heater_24V_hubs_off=round(-10 - (P24 - Gp * 30) / G_S, 1),
           sink_min_C_heater_24V_hubs_on=round(-10 - (P24 + Qt - Gp * 30) / G_S, 1),
           heat_capacity_J_K=round(C), warmup_min_24V=round(C / G * math.log((T_inf + 40) / (T_inf + 20)) / 60, 1),
           failed_on_32V_plate_C=round((32**2 / 47 + G_S * out["cases"]["typ k x0.5"]["sink_max_C"] + Gp * 125) / G, 1),
           unpowered_max_sink_for_plate_80C=round((80 * G - Gp * 125) / G_S, 1), tau_h=round(C / G / 3600, 2))
json.dump(out, open("thermal_budget_150x140.json", "w"), indent=1)
print(json.dumps(out, indent=1))
