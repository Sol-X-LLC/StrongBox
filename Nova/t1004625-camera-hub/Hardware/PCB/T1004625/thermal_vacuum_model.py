#!/usr/bin/env python3
"""Vacuum conduction/radiation thermal model for T1004625 (analytic only).

No convection term: lunar vacuum. Heat moves by conduction to a cold
plate / sink and by radiation. thetaJA (still air) is deliberately NOT
used. All conductances/emissivities/areas/masses below are stated
ASSUMPTIONS for sizing and sensitivity, not measurements. Replace with
measured enclosure conductance and sink temperature before any claim.
"""
import math

SIGMA = 5.670374419e-8  # W/m2/K4

# Sourced loads (lane-b): camera 0.96W typ / 0.98W max, hub 0.644W typ
# (3 SS devices), 1.0W BGA active-power limit.
CAM_TYP, CAM_MAX = 0.96, 0.98
HUB_TYP, HUB_MAX = 0.644, 1.0
EFF = 0.85  # ASSUMPTION regulator efficiency, unmeasured

def board_heat(hub_w):
    rail = 2 * hub_w
    reg_loss = rail * (1 / EFF - 1)
    switch_loss = 0.02  # ASSUMPTION eFuse + per-port switch I^2R total
    return rail + reg_loss + switch_loss

print("== Internal heat loads (calculated from lane-b sourced loads) ==")
for name, hub in [("typical", HUB_TYP), ("hub at 1W BGA limit", HUB_MAX)]:
    print(f"hub board heat {name}: {board_heat(hub):.2f} W "
          f"(2 hubs + regulator loss @85% eff ASSUMPTION + 0.02W switches)")
print(f"each camera: {CAM_TYP:.2f} W typ / {CAM_MAX:.2f} W max; "
      f"6 cameras {6*CAM_TYP:.2f} W typ (separate thermal zones)")

print("\n== Hub junction via conduction only ==")
print("TJ = Tcoldplate + P_hub*(thetaJC 12 C/W sourced + R_interface ASSUMPTION)")
for r_if in (2.0, 5.0, 10.0):
    for p in (HUB_TYP, HUB_MAX):
        for tcp in (40.0, 60.0, 70.0):
            tj = tcp + p * (12.0 + r_if)
            print(f"R_if={r_if:4.1f} C/W P={p:.3f}W Tplate={tcp:.0f}C "
                  f"-> TJ={tj:.1f}C (limit 125C, ambient rating 85C is the "
                  f"tighter constraint on local environment)")

print("\n== Enclosure parasitic leak vs external temperature ==")
print("Q_leak = G_par*(T_ext - T_int); G_par ASSUMPTION scenarios")
for g in (0.02, 0.05, 0.10, 0.20):
    for text, tint in [(125, 70), (125, 40), (-40, 10), (-40, -10)]:
        print(f"G={g:.2f} W/K Text={text:+4d}C Tint={tint:+4d}C "
              f"Q={g*(text-tint):+.2f} W (+ into enclosure)")

print("\n== Cold-plate conductance required (hot case) ==")
print("G_plate >= (Q_board + Q_leak) / (T_int - T_sink)")
qb = board_heat(HUB_TYP)
for g in (0.02, 0.05, 0.10):
    q = qb + g * (125 - 70)
    for tsink in (0.0, 20.0, 40.0):
        print(f"G_par={g:.2f} Q_total={q:.2f}W Tint=70C Tsink={tsink:.0f}C "
              f"G_plate>={q/(70-tsink):.3f} W/K")
print("Copper strap sizing G=kA/L, k=400 W/mK ASSUMPTION, L=0.10m:")
for gplate in (0.05, 0.10, 0.20):
    print(f"G={gplate:.2f} W/K -> A={gplate*0.10/400*1e6:.0f} mm2 copper "
          f"(aluminium k=167: {gplate*0.10/167*1e6:.0f} mm2)")

print("\n== Radiation (vacuum) ==")
def qrad(eps, area, t1_c, t2_c):
    return eps * SIGMA * area * ((t1_c + 273.15) ** 4 - (t2_c + 273.15) ** 4)
for eps, label in [(0.03, "MLI effective ASSUMPTION"),
                   (0.85, "painted radiator ASSUMPTION")]:
    print(f"eps={eps} ({label}) A=0.05m2 125C->70C: "
          f"{qrad(eps,0.05,125,70):.2f} W; 70C->0C sink: "
          f"{qrad(eps,0.05,70,0):.2f} W; 40C->-40C: "
          f"{qrad(eps,0.05,40,-40):.2f} W")

print("\n== Heater sizing (cold case, steady state) ==")
print("Q_heater = G_par*(T_int - T_ext) - Q_internal, floor 0")
for g in (0.02, 0.05, 0.10):
    for tint, qint, label in [(10, qb, "hub enclosure"),
                              (10, CAM_TYP, "one camera enclosure")]:
        qh = max(0.0, g * (tint - (-40)) - qint)
        print(f"G={g:.2f} {label} Tint={tint}C Text=-40C "
              f"Q_int={qint:.2f}W heater={qh:.2f} W")
print("Cold-soak startup energy ASSUMPTION: heat 0.5kg Al (cp 900) "
      "-40->10C = "
      f"{0.5*900*50/3600:.1f} Wh before losses; camera 0.2kg Al "
      f"-25->5C = {0.2*900*30/3600:.1f} Wh")

print("\n== Unpowered survival transient (insulation only delays) ==")
print("tau=C/G; t to limit in 125C soak from 40C: "
      "t=-tau*ln((125-Tlim)/(125-40))")
for mass, g, tlim, label in [(0.2, 0.01, 70, "camera storage limit 70C"),
                             (0.2, 0.02, 70, "camera, leakier"),
                             (2.0, 0.05, 85, "hub enclosure ambient limit 85C")]:
    c = mass * 900  # J/K ASSUMPTION aluminium-dominated
    tau_h = c / g / 3600
    t_h = -tau_h * math.log((125 - tlim) / (125 - 40))
    print(f"{label}: m={mass}kg G={g} W/K tau={tau_h:.1f}h "
          f"time 40C->{tlim}C at 125C soak = {t_h:.2f} h")
print("\nConclusion: passive insulation cannot meet unpowered -40..+125C "
      "survival with frozen camera (storage -25..+70C). Survival must be "
      "redefined, shortened to a bounded transient, or keep-alive "
      "thermal control must stay powered.")
