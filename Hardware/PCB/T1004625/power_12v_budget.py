#!/usr/bin/env python3
"""Budgets for the 12 V input / 900 mA-class port design (power-12v.md). CALCULATED only, nothing measured.

Inputs are datasheet values or stated assumptions (marked ASSUMED). Port copper resistances are read from
the board geometry at commit 7662d91 (shortest track path, switch OUT to receptacle VBUS, 20 C).
"""
RHO_HOT = 1 + 0.0039 * 65                      # copper at 85 C vs 20 C
VBUS_MOHM_20C = {3: 140.8, 4: 116.4, 5: 98.7, 6: 132.7, 7: 113.7, 8: 123.6}


def ios(r_k):                                  # TPS2553 current limit, mA -> A (min, nom, max), 1 % resistor
    return (25230 / (r_k * 1.01) ** 1.016 / 1000, 23950 / r_k ** 0.977 / 1000, 22980 / (r_k * 0.99) ** 0.94 / 1000)


def ef(r_k):                                   # TPS25940 limit 89/R, +-8 % plus 1 % resistor
    return (89 / (r_k * 1.01) * 0.92, 89 / r_k, 89 / (r_k * 0.99) * 1.08)


def width_mm(amps, rise_c, um, inner):         # IPC-2221 (still air chart, not a vacuum model)
    k = 0.024 if inner else 0.048
    area = (amps / (k * rise_c ** 0.44)) ** (1 / 0.725)        # mil^2
    return area / (um / 25.4) * 0.0254


port = ios(26.1)
print(f"port limit 26.1k: min {port[0]:.3f} nom {port[1]:.3f} max {port[2]:.3f} A")
print("5 V eFuse 21.0k: min %.2f nom %.2f max %.2f A" % ef(21.0))
print("12 V eFuse 16.9k (datasheet row): min 4.78 typ 5.20 max 5.62 A")

HUB, VCONN, MISC = 0.37, 0.06, 0.035           # per hub, 5 V side, maximum (design-decisions.md e)
cases = {"camera load (6 x 0.196 A)": 0.196, "compliance (6 x 0.90 A)": 0.90, "all ports at limit max": port[2]}
ETA = 0.92                                     # ASSUMED buck efficiency (datasheet typical is higher)
VSET = 5.310
for name, ip in cases.items():
    hub5 = 3 * ip + HUB + VCONN + MISC
    i5 = 2 * hub5
    p5 = VSET * i5
    pin_buck = p5 / ETA
    for vin in (10.8, 12.0, 13.2):
        iin = pin_buck / vin
        iin += iin ** 2 * (0.042 + 0.0044 + 0.007) / vin          # eFuse, P-FET, fuse (fuse R ASSUMED)
        print(f"{name:28s} Vin {vin:4.1f}: per hub 5 V {hub5:.2f} A, buck out {i5:.2f} A, input {iin:.2f} A, {iin * vin:.1f} W")
    iin = pin_buck / 12
    loss = {"12 V fuse+FET+eFuse": iin ** 2 * 0.0534, "buck (incl. inductor)": pin_buck - p5,
            "5 V eFuses": 2 * hub5 ** 2 * 0.042, "port switches": 6 * ip ** 2 * 0.085,
            "port copper": 6 * ip ** 2 * sum(VBUS_MOHM_20C.values()) / 6 / 1000 * RHO_HOT}
    print("   board loss at 12 V, W:", {k: round(v, 2) for k, v in loss.items()}, "total", round(sum(loss.values()), 2))

# port voltage, worst case, 0.9 A on all ports, 85 C copper
vmin = (1 + 100e3 * 0.999 / (23.2e3 * 1.001)) * 0.99
vmax = (1 + 100e3 * 1.001 / (23.2e3 * 0.999)) * 1.01
hub5 = 3 * 0.9 + HUB + VCONN + MISC
drop = {"5 V eFuse (49 mohm)": 0.049 * hub5, "5 V planes (ASSUMED 8 mohm)": 0.008 * hub5 * 2,
        "port switch (135 mohm)": 0.135 * 0.9}
base = vmin - sum(drop.values())
print(f"regulator set {VSET} V, range {vmin:.3f} .. {vmax:.3f} V; drops at 0.9 A: " + str({k: round(v, 3) for k, v in drop.items()}))
for j, r in VBUS_MOHM_20C.items():
    v = base - 0.9 * r / 1000 * RHO_HOT
    print(f"  J{j}: copper {r:.0f} mohm(20 C) -> {v:.3f} V at receptacle pad ({'meets' if v >= 4.75 else 'BELOW'} 4.75 V)")
print(f"  at 5.167 V setpoint the limit would be {(base - 4.75 - 0.144) / 0.9 * 1000 / RHO_HOT:.0f} mohm; max setpoint at pad {vmax:.3f} V vs 5.50 V USB-C vSafe5V")
print(f"  copper needed per port for 4.75 V: <= {(base - 4.75) / 0.9 * 1000 / RHO_HOT:.0f} mohm at 20 C")

print("IPC-2221 minimum width, mm (10 C rise / 20 C rise); outer 35 um, inner 18 um")
for name, a in (("port VBUS 1.07 A", port[2]), ("per-hub 5 V 4.6 A", 4.6), ("buck output 7.5 A", 7.5), ("12 V input 4.0 A", 4.0)):
    print(f"  {name:20s} outer {width_mm(a,10,35,False):.2f}/{width_mm(a,20,35,False):.2f}  inner {width_mm(a,10,18,True):.2f}/{width_mm(a,20,18,True):.2f}")

# area: courtyard estimates, mm (ASSUMED from package sizes)
parts = [(1, 4.6, 2.3), (1, 6.7, 5.6), (1, 4.8, 2.2), (1, 7.3, 4.6), (1, 5.0, 4.0), (1, 5.3, 4.5), (1, 14.5, 13.9),
         (4, 4.6, 3.2), (3, 3.0, 1.5), (8, 3.4, 2.0), (1, 9.8, 6.0), (16, 1.9, 1.0)]
a = sum(n * w * h for n, w, h in parts)
print(f"front-end parts {sum(p[0] for p in parts)}; courtyard {a:.0f} mm2; with power pours and routing (x2, ASSUMED) {2*a:.0f} mm2")
