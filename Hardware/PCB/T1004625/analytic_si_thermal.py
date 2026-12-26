#!/usr/bin/env python3
"""Analytic cross-checks ONLY. The impedance of record is the field solution in si-geometry.json
(2D finite difference, openEMS, atlc). The closed form below ignores copper thickness and solder
mask and reads high by roughly 10 ohm at this geometry. Thermal is a still-air estimate."""
import json, math, os
g = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "si-geometry.json")))
w, s, h, er = g["outer"]["width_mm"], g["outer"]["gap_mm"], g["stackup"][1]["t_mm"], g["stackup"][1]["er"]
def zdiff(w, s):
    u = w / h
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 12 / u) ** -0.5
    z = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444))) if u > 1 else 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    return 2 * z * (1 - 0.48 * math.exp(-0.96 * s / h))
print(f"closed form w={w} s={s} h={h} Dk={er}: Zdiff~{zdiff(w, s):.1f} ohm (bare, zero thickness)")
print(f"field solution (with solder mask): {g['solved']['zdiff_ohm']} target 90 ohm +/-{g['solved']['tolerance_pct']}%")
print(f"stackup total {sum(l['t_mm'] for l in g['stackup']):.3f} mm")
# thermal hub: P=0.72W typ, thetaJA 35, thetaJC 12, TJmax125, Tamb rating85
for tamb in [25,60,85,105,125]:
    print(f"Tamb={tamb}C TJ(no heatsink,0.72W)={tamb+0.72*35:.0f}C TJ(ideal case at Tamb)={tamb+0.72*12:.0f}C rating_ok={tamb<=85}")
# power: see Notes.md (datasheet-based budget)
for name, a in (("typical", 1.55), ("maximum", 2.11), ("900 mA on all six ports", 6.34)):
    print(f"5V input {name}: {a:.2f}A; x1.4 = {a*1.4:.2f}A (7A figure is not derived from any of these)")
# impact: 100mph=44.7m/s, 40G decel distance v^2/(2a)
v=100*0.44704; a=40*9.81
print(f"100mph={v:.1f}m/s stop at 40G distance={v*v/(2*a):.2f}m time={v/a*1000:.0f}ms; KE per kg={0.5*v*v:.0f} J/kg")
# bandwidth: 2472x2064 frame, three cameras behind one 5 Gbps upstream
for bits in (8, 10, 12):
    f = 2472 * 2064 * bits
    print(f"bandwidth {bits}b: {f/1e6:.2f} Mbit/frame; max fps/cam {5e9/3/f:.1f} at line rate, {4e9/3/f:.1f} at 8b/10b payload bound")
print("NOTE thetaJA thermal rows above are still-air convective estimates; thetaJA does not apply in lunar vacuum - see power-thermal-environment.md.")
