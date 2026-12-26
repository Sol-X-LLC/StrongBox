#!/usr/bin/env python3
"""Lumped plate energy balance: allowable sink temperature, heater, thermostat, strap, warm-up.
Inputs: fv_pedestal.json (board rise), enclosure.json (mass, area). Everything marked ASSUMED is a
design assumption to be measured in a thermal-balance test. No convection."""
import json, math
fvj = json.load(open("fv_pedestal.json")); enc = json.load(open("enclosure.json"))
SIG = 5.670e-8
# worst design case: vias present, regulator pedestals, k x0.5, hubs 1.0 W
design = [c for c in fvj["cases"] if c.get("reg_pedestals") and c["kscale"] == 0.5]
dT_board = max(c["board_max_K"] for c in design); dT_J = max(c["TJ_rise_K"] for c in design)
novia = max(c["TJ_rise_K"] for c in fvj["cases"] if not c["vias"])
Q = max(c["heat_W"] for c in fvj["cases"])                  # board heat, hubs 1 W
Q_typ = 1.735
TEXT_HOT, TEXT_COLD = 125.0, -40.0
MARGIN = 10.0
G_S = 0.35                                                    # plate->sink conductance, design target W/K

def g_parasitic(area):
    Tm = 310.0
    mli = 0.03 * SIG * area * 4 * Tm**3                       # eff. emissivity 0.03 ASSUMED
    g10 = 4 * 0.3 * math.pi / 4 * (10e-3**2 - 4.3e-3**2) / 10e-3
    screws = 4 * 6.7 * 8.8e-6 / 13e-3                         # Ti M4 (k 6.7), 13 mm
    usb = 8 * 390 * 3e-6 / 0.3                                # 3 mm2 Cu each, 0.3 m to environment
    sync_gpio = 390 * (6 * 0.6e-6 + 1.3e-6) / 0.3             # ASSUMED copper sections
    pwr = 390 * 4 * 2.08e-6 / 0.3                             # 4 x 14 AWG
    d = dict(mli=mli, g10=g10, ti_screws=screws, usb_cables=usb, sync_gpio=sync_gpio, power_14awg=pwr)
    d["total"] = sum(d.values())
    return {k: round(v, 4) for k, v in d.items()}

out = dict(design_board_rise_K=dT_board, design_TJ_rise_K=dT_J, no_via_worst_TJ_rise_K=novia,
           Q_board_W=Q, G_strap_W_K=G_S, margin_K=MARGIN)
# plate temperature limits (operating)
limits = {"board local <= 85 (hub ambient rating)": 85 - dT_board - MARGIN,
          "TJ <= 125": 125 - dT_J - MARGIN,
          "USB-C receptacle <= 85": 85 - MARGIN,
          "A-to-C cable end <= 80": 80 - MARGIN,
          "zone target <= 70": 70.0}
Tp_max = min(limits.values()); Tp_min = -20.0                 # hub zone -20..+70 from the design doc
out["plate_limits_C"] = limits; out["plate_max_C"] = round(Tp_max, 1); out["plate_min_C"] = Tp_min
out["variants"] = {}
for name, e in enc.items():
    gp = g_parasitic(e["envelope_area_m2"]); G_P = gp["total"]
    row = dict(G_parasitic=gp)
    def sink_max(gs, gpar, q=Q):
        return Tp_max - (q + gpar * (TEXT_HOT - Tp_max)) / gs
    def sink_min_noheat(gs, gpar, q):
        return Tp_min - (q + gpar * (TEXT_COLD - Tp_min)) / gs
    row["sink_max_C_hot"] = round(sink_max(G_S, G_P), 1)
    row["sink_min_C_no_heater_hubs_on"] = round(sink_min_noheat(G_S, G_P, Q_typ), 1)
    row["sensitivity_sink_max_C"] = {f"Gs={gs} Gp={k}xbase": round(sink_max(gs, k * G_P), 1)
                                     for gs in (0.2, 0.35, 0.6) for k in (0.5, 1, 2)}
    # heater demand to hold plate at -10 C with external and sink both at -40 C
    T_hold = -10.0
    demand_off = G_S * (T_hold + 40) + G_P * (T_hold - TEXT_COLD)
    row["heater_demand_W_hubs_off"] = round(demand_off, 2)
    row["heater_demand_W_hubs_on"] = round(demand_off - Q_typ, 2)
    R = 47.0
    row["heater_ohm"] = R
    row["heater_W_at_24_28_32V"] = [round(v * v / R, 1) for v in (24, 28, 32)]
    row["heater_A_at_32V"] = round(32 / R, 2)
    hx, hy = 7.0, 4.0
    row["watt_density_W_cm2_at_32V"] = round(32**2 / R / (hx * hy), 2)
    P24 = 24**2 / R
    row["sink_min_C_heater_24V_hubs_off"] = round(T_hold - (P24 - G_P * (T_hold - TEXT_COLD)) / G_S, 1)
    # warm-up -40 -> -20 C with sink -40: exponential approach
    C = (e["base_mass_g"] + e["lid_mass_g"] + 60) * 1e-3 * 900   # +60 g board/connectors ASSUMED
    G = G_S + G_P; T_inf = -40 + P24 / G
    row["heat_capacity_J_K"] = round(C)
    row["warmup_min_-40_to_-20_at_24V"] = (round(C / G * math.log((T_inf + 40) / (T_inf + 20)) / 60, 1)
                                           if T_inf > -20 else None)
    # failed-on heater (32 V), thermostat bypassed: steady plate rise above sink
    row["failed_on_plate_C_sink_at_max"] = round((32**2 / R + G_S * row["sink_max_C_hot"] + G_P * TEXT_HOT) / G, 1)
    # unpowered soak equilibrium at external +125 C
    row["unpowered_eq_plate_C"] = {f"sink={ts}": round((G_S * ts + G_P * TEXT_HOT) / G, 1) for ts in (-40, 20, 40, 70, 125)}
    row["unpowered_max_sink_for_plate_80C"] = round((80 * G - G_P * TEXT_HOT) / G_S, 1)
    row["tau_h"] = round(C / G / 3600, 2)
    out["variants"][name] = row
# strap: G_S = 1 / (R_braid + 2 R_joint); R_joint 0.5 K/W ASSUMED; braid k_eff = 0.7*390
R_braid = 1 / G_S - 2 * 0.5
A = 0.10 / (0.7 * 390 * R_braid)
out["strap"] = dict(length_m=0.10, R_braid_K_W=round(R_braid, 2), area_mm2=round(A * 1e6),
                    mass_g=round(A * 0.10 * 8900 * 1000))
out["radiator_area_m2_if_no_cold_plate_sink"] = dict(
    note="eps 0.85, deep-space view only, no solar/regolith load (ASSUMED); radiator at sink_max",
    **{n: round((r["sink_max_C_hot"] is not None) and
                (Q + r["G_parasitic"]["total"] * (125 - Tp_max)) /
                (0.85 * SIG * ((r["sink_max_C_hot"] + 273.15)**4 - 4**4)), 4)
       for n, r in out["variants"].items()})
nom = max(c["board_max_K"] for c in fvj["cases"] if c.get("reg_pedestals") and c["kscale"] == 1.0)
tp = min(70.0, 85 - nom - MARGIN)
out["nominal_k_case"] = dict(board_rise_K=nom, plate_max_C=round(tp, 1), **{
    n: round(tp - (Q + r["G_parasitic"]["total"] * (TEXT_HOT - tp)) / G_S, 1) for n, r in out["variants"].items()})
json.dump(out, open("thermal_budget.json", "w"), indent=1)
print(json.dumps(out, indent=1))
