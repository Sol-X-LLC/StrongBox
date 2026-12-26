#!/usr/bin/env python3
"""T1004625 Rev B analytic estimates + solver cross-check (labels: ANALYTIC / SIMULATED).

ANALYTIC  = closed-form (Hammerstad-Jensen microstrip + IPC-2141 coupling); ignores
            copper thickness, soldermask, roughness, discontinuities.
SIMULATED = 2D field-solver results recorded in si-solver-results.json (lane C;
            the solver, its version and the mesh are named in that file). Nothing here is MEASURED.
Geometry in use comes from si-geometry.json (the file the KiCad generator reads).
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
geo = json.loads((HERE / "si-geometry.json").read_text())
solver = HERE / "si-solver-results.json"

ER, H = 3.55, 0.203  # RO4003C design Dk, F.Cu -> In1 GND dielectric (board_template.py)


def zdiff_analytic(w, s, h=H, er=ER):
    u = w / h
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 12 / u) ** -0.5
    if u <= 1:
        z0 = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    else:
        z0 = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z0, 2 * z0 * (1 - 0.48 * math.exp(-0.96 * s / h))


print("== SuperSpeed differential impedance (target 90 ohm +-10% = 81..99) ==")
for label, w, s in [("Rev A as-routed", 0.28, 0.27),
                    ("Rev B in use (si-geometry.json)", geo["F.Cu_microstrip"]["width"], geo["F.Cu_microstrip"]["gap"])]:
    z0, zd = zdiff_analytic(w, s)
    print(f"ANALYTIC  {label}: w={w} s={s} h={H} Dk={ER}: Z0={z0:.1f} Zdiff~{zd:.1f} ohm")
if solver.exists():
    for row in json.loads(solver.read_text()).get("rows", []):
        print(f"SIMULATED {row.get('label')}: w={row.get('w')} s={row.get('s')} mask={row.get('mask')} "
              f"Zdiff={row.get('zdiff')} ohm ({row.get('solver')})")
else:
    print("SIMULATED: UNMEASURED - si-solver-results.json absent")

print("\n== Hub thermal, CYUSB3314-88LTXI (88-QFN) ==")
# Datasheet 001-73643 Rev *W thermal table: 88-QFN thetaJA 23.95 C/W, thetaJC 1.62 C/W
# (Rev *T 2019 listed 15.7 / 18.9; the current revision governs). P = 0.72 W lane-b estimate.
P, TJA, TJC = 0.72, 23.95, 1.62
for tamb in (-40, 25, 60, 85, 105, 125):
    print(f"ANALYTIC Tamb={tamb:4d}C TJ(still air)={tamb + P * TJA:6.1f}C "
          f"TJ(EP at Tamb, ideal plate)={tamb + P * TJC:6.1f}C hub_ambient_rating_ok={tamb <= 85}")
print("NOTE thetaJA is a JEDEC still-air figure; it does not apply in lunar vacuum (conduction to cold plate governs).")

print("\n== Power at 5 V ==")
cam, hub = 0.96, 0.72
load = 6 * cam + 2 * hub
print(f"ANALYTIC load 6cam+2hub={load:.2f}W; at 85% eff={load / 0.85 / 5:.2f}A; 1.4x derate={load / 0.85 / 5 * 1.4:.2f}A vs 7A spec")
print("ANALYTIC eFuse TPS25940-Q1 RILIM 59.0k -> 1.39-1.63A/hub; TPS2553-Q1 RILIM 64.9k -> 360-459mA/port (lane D, TI datasheet equations)")

print("\n== Sync skew ==")
print("ANALYTIC SN74LVC244A-Q1 tpd max 7.2ns (-40..125C, SCAS790D p8); board TRIG/STROBE skew bound <=8.7ns (lane D) vs camera input delay up to 300ns")

print("\n== Bandwidth ==")
bits = 2472 * 2064
for b in (8, 10, 12):
    f = 5e9 / (3 * bits * b)
    print(f"ANALYTIC {b}-bit: {bits * b / 1e6:.2f}Mbit/frame; 3 cams on 5Gbps -> {f:.1f} fps/cam @100%, {0.8 * f:.1f} @80%")

v, a = 100 * 0.44704, 40 * 9.81
print(f"\nANALYTIC 100mph={v:.1f}m/s; constant 40g stop distance={v * v / (2 * a):.2f}m")
