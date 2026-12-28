#!/usr/bin/env python3
"""Half-sine pulse screen at 44.7 m/s on the FEA first mode (SDOF, Q=10, linear scaling of the 40 g result).
Adds "shock" to refit40g.json. No 100 mph survival claim follows from any of it."""
import json, math
d = json.load(open("refit40g.json")); V, g0 = 44.704, 9.80665
def srs(f, A, T, Q=10):
    wn, z = 2 * math.pi * f, 1 / (2 * Q); dt = min(1 / f, T) / 400; y = v = pk = 0.0
    for i in range(int((T + 4 / f) / dt)):
        a = A * math.sin(math.pi * i * dt / T) if i * dt < T else 0
        v += dt * (a - 2 * z * wn * v - wn * wn * y); y += dt * v; pk = max(pk, abs(y) * wn * wn)
    return pk
d["shock"] = []
for r in [r for r in d["runs"] if r["tag"] == "nominal"]:
    for s in (0.1, 0.3, 2.547):
        eq = srs(r["freq_Hz"][0], math.pi * V * V / (4 * s) / g0, 2 * s / V)
        d["shock"].append(dict(support=r["bc"], total_stroke_mm=s * 1000, equiv_g=round(eq), defl_mm=round(r["g40_z"]["max_defl_mm"] * eq / 40, 3),
                               hub_ue=round(max(r["hub_ue"].values()) * eq / 40), peak_part_ue=round(r["peak_part_ue"] * eq / 40)))
json.dump(d, open("refit40g.json", "w"), indent=1)
for x in d["shock"]: print(x)
