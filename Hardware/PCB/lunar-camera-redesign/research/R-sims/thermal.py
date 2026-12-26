#!/usr/bin/env python3
"""Vacuum lumped-node thermal model (stdlib). Nodes: Orin TTP - box/capture board - radiator; camera head."""
SIG, S = 5.670e-8, 1361.0
ALB, EPS_R, EPS_MOON = 0.12, 0.85, 0.95
G_OB, G_BR = 3.0, 2.0          # W/K  Orin->box (TIM+bolts), box->radiator (strap / heat pipe)
MLI_A, MLI_E = 0.25, 0.03      # box blanket area m2, effective emittance
C_O, C_B = 0.7*900, 2.5*900    # J/K
RAD_KGM2 = 5.0

# case: (sun flux factor on radiator = cos incidence, view factor to surface, surface T [K], albedo sun sin(elev))
CASES = {
 "noon equator, zenith rad":      (1.00, 0.00, 394, 0.00),
 "noon equator, vertical rad":    (0.00, 0.50, 394, 1.00),
 "polar, vertical anti-sun 200K": (0.00, 0.50, 200, 0.10),
 "polar, vertical sunlit 200K":   (0.99, 0.50, 200, 0.10),
 "polar, zenith rad (sun 7 deg)": (0.12, 0.00, 200, 0.00),
 "low orbit over subsolar, zenith(space)": (1.00, 0.00, 394, 0.0),
 "low orbit, radiator nadir-facing": (0.00, 0.90, 394, 1.0),
}
def absorbed(case, alpha):   # W/m2
    cs, vf, tm, alb = CASES[case]
    return alpha*S*cs + vf*EPS_R*EPS_MOON*SIG*tm**4 + vf*alpha*ALB*S*alb
def q_net(case, alpha, T):   # W/m2 rejected at radiator temperature T
    return EPS_R*SIG*T**4 - absorbed(case, alpha)

def radiator_area(case, Q_orin, Q_box, alpha=0.3, T_ttp_max=70.0):
    Q = Q_orin+Q_box
    # radiator temperature allowed by the conduction chain (ignore small MLI leak)
    T_box = T_ttp_max+273.15 - Q_orin/G_OB
    T_rad = T_box - Q/G_BR
    q = q_net(case, alpha, T_rad)
    return (Q/q if q > 0 else None), T_rad-273.15

def heater_power(T_hold, T_moon, A_rad, heat_switch, T_struct=None, G_mount=0.05, vf=0.5):
    """steady heater W to hold box at T_hold [K] in darkness"""
    sink4 = vf*EPS_MOON*T_moon**4
    leak = MLI_E*MLI_A*SIG*(T_hold**4-sink4)
    leak += G_mount*(T_hold-(T_struct or max(T_moon, 120)))
    if heat_switch:    # loop-heat-pipe / gas-gap off conductance
        leak += 0.02*(T_hold-max(T_moon, 100))
    else:              # radiator stays coupled: solve radiator node balance
        lo, hi = 3.0, T_hold
        for _ in range(60):
            m = (lo+hi)/2
            if G_BR*(T_hold-m) > A_rad*EPS_R*SIG*(m**4 - vf*EPS_MOON*T_moon**4/1.0): lo = m
            else: hi = m
        leak += G_BR*(T_hold-lo)
    return leak

def transient(Q_orin, Q_box, A_rad, case, t_end, T0=20.0, alpha=0.3, dt=1.0):
    To = Tb = Tr = T0+273.15
    Cr = max(A_rad, 1e-3)*RAD_KGM2*900
    peak = To
    for _ in range(int(t_end/dt)):
        f1 = G_OB*(To-Tb); f2 = G_BR*(Tb-Tr) if A_rad > 0 else 0.0
        mli = MLI_E*MLI_A*SIG*(Tb**4-250**4)
        rej = A_rad*q_net(case, alpha, Tr)
        To += dt*(Q_orin-f1)/C_O
        Tb += dt*(Q_box+f1-f2-mli)/C_B
        Tr += dt*(f2-rej)/Cr
        peak = max(peak, To)
    return peak-273.15, Tb-273.15

def camera(T_surface, sun, P=1.5, heater=0.0, A=0.03, A_ap=0.0012, G=0.05, T_struct=250, vf=0.5, alpha=0.3, rad_A=0.0):
    """equilibrium camera head temperature [C]; MLI body, lens aperture eps 0.8, mount conductance G"""
    lo, hi = 20.0, 600.0
    for _ in range(60):
        T = (lo+hi)/2
        sink4 = vf*EPS_MOON*T_surface**4
        out = (MLI_E*A+0.8*A_ap+EPS_R*rad_A)*SIG*(T**4-sink4) + G*(T-T_struct)
        inp = P+heater+sun*S*(alpha*MLI_E*A + 0.5*A_ap)
        lo, hi = (T, hi) if inp > out else (lo, T)
    return lo-273.15

MODES = {"15W": (15, 26), "30W": (30, 29), "60W": (60, 34)}  # (Orin W, other box W incl. converter loss; from reqs.py)

print("== 1. Radiator area [m2] per subsystem, alpha=0.3 (dusty/EOL), Orin TTP <= 70 C")
print(f"{'case':42s}" + "".join(f"{m:>16s}" for m in MODES))
for c in CASES:
    row = ""
    for qo, qb in MODES.values():
        a, tr = radiator_area(c, qo, qb)
        row += f"{'FAILS' if a is None else f'{a:.3f}':>8s}@{tr:4.0f}C  "
    print(f"{c:42s}{row}")

print("\n== 2. Sweep alpha and TTP limit, 30 W mode [m2]")
for c in ("noon equator, zenith rad", "polar, vertical sunlit 200K", "polar, vertical anti-sun 200K"):
    for al in (0.1, 0.2, 0.3, 0.5, 0.8):
        r = [radiator_area(c, 30, 29, al, t)[0] for t in (60, 70, 80)]
        print(f"{c:32s} alpha={al:.1f}  TTP60/70/80: " + " / ".join("FAILS" if x is None else f"{x:.3f}" for x in r))
print("\n== 2b. Polar vertical radiator vs local surface temperature, 30 W, alpha 0.3")
for tm in (100, 150, 200, 250, 300, 350):
    CASES["x"] = (0.0, 0.5, tm, 0.1); a, _ = radiator_area("x", 30, 29); del CASES["x"]
    print(f"  surface {tm} K: {'FAILS' if a is None else f'{a:.3f} m2'}")

print("\n== 3. Descent transient (15 min, start 20 C): peak Orin TTP C / final box C")
for m, (qo, qb) in MODES.items():
    for A in (0.0, 0.05, 0.10, 0.15):
        p, b = transient(qo, qb, A, "polar, vertical anti-sun 200K", 900)
        print(f"  {m} A={A:.2f}: {p:5.1f} / {b:5.1f}")
print("  continuous (10 h) 30 W mode:")
for A in (0.05, 0.10, 0.15, 0.20):
    p, b = transient(30, 29, A, "polar, vertical anti-sun 200K", 36000)
    print(f"  A={A:.2f}: {p:5.1f} / {b:5.1f}")

print("\n== 4. Heater power per box to hold -35 C in darkness (A_rad=0.12 m2), and night energy")
for tm, lbl in ((95, "equatorial night 95 K"), (50, "polar shadow 50 K")):
    for hs in (False, True):
        P = heater_power(238.15, tm, 0.12, hs)
        for hrs, n in ((150, "150 h"), (354, "354 h")):
            wh = P*hrs; kg = wh/(150*0.8)
            print(f"  {lbl:22s} heat_switch={hs!s:5s} P={P:5.1f} W  {n}: {wh:6.0f} Wh -> {kg:5.1f} kg battery/box")
print("  sweep hold temp, 95 K, heat switch:", ", ".join(f"{t} C: {heater_power(273.15+t,95,0.12,True):.1f} W" for t in (-40, -35, -25, 0)))

print("\n== 5. Camera head equilibrium [C]  (1.5 W electronics, MLI + aperture + mount 0.05 W/K)")
for lbl, tm, sun, P, ts in (("hot: noon, sun on lens", 394, 1.0, 1.5, 330), ("polar day, shaded", 200, 0.0, 1.5, 250),
                            ("polar, grazing sun", 200, 1.0, 1.5, 250), ("shadow, powered", 95, 0.0, 1.5, 150), ("night, off", 95, 0.0, 0.0, 120)):
    print(f"  {lbl:24s} G=0.05: {camera(tm,sun,P,T_struct=ts):6.1f}   G=0.2: {camera(tm,sun,P,G=0.2,T_struct=ts):6.1f}   +0.005 m2 radiator: {camera(tm,sun,P,T_struct=ts,rad_A=0.005):6.1f}")
print("  heater per camera to hold -35 C:")
for G in (0.02, 0.05, 0.2):
    lo, hi = 0.0, 100.0
    for _ in range(50):
        m = (lo+hi)/2
        lo, hi = (m, hi) if camera(95, 0, 0, m, G=G, T_struct=120) < -35 else (lo, m)
    print(f"    G_mount={G}: {lo:.1f} W/camera, {6*lo:.0f} W per 6")

print("\n== 6. Sweep box->radiator conductance, polar anti-sun 200 K, TTP<=70 C, radiator m2")
for G in (1.0, 2.0, 4.0, 8.0):
    G_BR = G
    print(f"  G={G:.0f} W/K: " + "  ".join(f"{m} " + (lambda a: 'FAILS' if a is None else f'{a:.3f}')(radiator_area('polar, vertical anti-sun 200K', *q)[0]) for m, q in MODES.items()))
G_BR = 2.0
