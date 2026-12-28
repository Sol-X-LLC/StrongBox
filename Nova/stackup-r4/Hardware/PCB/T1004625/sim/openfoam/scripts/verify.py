#!/usr/bin/env python3
"""Verification of electroThermalFoam + the case builder against closed-form answers on synthetic boards.
  T1  1-D layered slab, uniform heat on top, gap-pad sink below            -> q''(sum t/k + 1/h)
  T2  same with grey-body radiation from the top face (Newton loop)        -> scalar nonlinear balance
  E1  straight 0.25 mm trace, 12 mm, 1 A                                   -> R = L / (sigma w t)
  E2  the same trace at 45 degrees (sub-cell width: raster 'staircase')    -> quantifies the bias
  E3  2 mm wide trace at 45 degrees (resolved by the mesh)
usage: verify.py workdir outdir     (OpenFOAM v2412 environment)"""
import json, math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WORK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
STACK = [["F.Cu", 0.035, ""], ["dielectric 1", 0.102, "RO4450F"], ["In1.Cu", 0.018, ""], ["dielectric 2", 0.305, "RO4003C"], ["In2.Cu", 0.018, ""],
         ["dielectric 3", 0.101, "RO4450F"], ["In3.Cu", 0.018, ""], ["dielectric 4", 0.406, "RO4003C"], ["In4.Cu", 0.018, ""], ["dielectric 5", 0.101, "RO4450F"],
         ["In5.Cu", 0.018, ""], ["dielectric 6", 0.305, "RO4003C"], ["In6.Cu", 0.018, ""], ["dielectric 7", 0.102, "RO4450F"], ["B.Cu", 0.035, ""]]
KD = {"RO4003C": [0.71, 0.71], "RO4450F": [0.65, 0.65], "default": [0.4, 0.4]}
K_CU, SIG20, SB = 385.0, 1 / 1.72e-8, 5.670374e-8
H_PAD = 1 / (1.6e-3 / 2.8 + 2e-4)
pad = lambda x, y, e, net: dict(num="1", type="smd", x=x, y=y, ex=e, ey=e, net=net, drill=0.0, layers=["F.Cu"])
fp = lambda ref, x, y, e, net: dict(ref=ref, value="TEST", lib="test:X", side="F.Cu", x=x, y=y, rot=0, box=[x - e, y - e, x + e, y + e], pads=[pad(x, y, e, net)])
def board(tag, W, fps, segs):
    return dict(sha256="synthetic-" + tag, W=W, H=W, thickness=1.6, stack=STACK, holes=[], guides=[], footprints=fps, segments=segs, vias=[], zones=[])
def run(tag, B, loads, cases, meshes):
    d = f"{WORK}/{tag}"; os.makedirs(d, exist_ok=True)
    json.dump(B, open(f"{d}/board.json", "w")); json.dump(dict(board_sha256=B["sha256"], cases=loads), open(f"{d}/loads.json", "w"))
    json.dump(dict(default_mesh=list(meshes)[0], net_min_A=0.0, meshes=meshes, k_dielectric=KD, cases=cases), open(f"{d}/cases.json", "w"))
    subprocess.run([sys.executable, f"{HERE}/run_cases.py", f"{d}/board.json", f"{d}/loads.json", f"{d}/cases.json", f"{d}/run", f"{d}/res"], check=True, stdout=subprocess.DEVNULL)
    return {c: json.load(open(f"{d}/res/{c}.json")) for c in cases}
rows = []
# ---- thermal 1-D
W = 8.0; q = 1.0 / (W * W * 1e-6)
ks = [K_CU] + [KD["RO4450F"][0] if i in (1, 2, 5, 6, 9, 10, 13) else KD["RO4003C"][0] for i in range(1, 14)] + [KD["RO4450F"][0]]
# builder rule: an inner copper layer with no copper takes the dielectric of the layer below it; B.Cu (no copper) takes the one above
ks = []
for i, (n, t, m) in enumerate(STACK):
    if n == "F.Cu": ks.append(K_CU)
    elif n.endswith(".Cu"): ks.append(KD[(STACK[i + 1] if i + 1 < len(STACK) else STACK[i - 1])[2]][0])
    else: ks.append(KD[m][0])
ts = [s[1] * 1e-3 for s in STACK]
Rpp = 0.5 * ts[0] / ks[0] + sum(t / k for t, k in zip(ts[1:-1], ks[1:-1])) + 0.5 * ts[-1] / ks[-1] + 1 / H_PAD
common = dict(load="v", T_plate_C=25, electric=False, bosses=False, pedestals=False, extra_pedestals=[[0, 0, W, W]])
r = run("T", board("T", W, [fp("P1", W / 2, W / 2, W / 2, "")], []), {"v": dict(heat={"P1": 1.0}, nets={})},
        {"T1": dict(common), "T2": dict(common, eps_eff=0.9)}, {"m": dict(dx=0.5, dxf=0.5)})
ana1 = 25 + q * Rpp
lo, hi = 25.0, ana1
for _ in range(200):
    mid = (lo + hi) / 2; f = q - 0.9 * SB * ((mid + 273.15) ** 4 - 298.15 ** 4) - (mid - 25) / Rpp
    lo, hi = (mid, hi) if f > 0 else (lo, mid)
for name, ana in (("T1", ana1), ("T2", (lo + hi) / 2)):
    sim = r[name]["T_max_C"]
    rows.append(dict(test=name, quantity="top-face temperature, C", analytic=round(ana, 4), openfoam=sim, error_pct=round(100 * (sim - ana) / (ana - 25), 4),
                     energy_closure=r[name]["energy"]["closure"]))
# ---- electric
def trace(tag, x1, y1, w):
    Bd = board(tag, 20.0, [fp("A", 4.0, 4.0, 0.25, "N"), fp("Z", x1, y1, 0.25, "N")], [[4.0, 4.0, x1, y1, w, "F.Cu", "N"]])
    cs = {f"{tag}_{m}_{a}": dict(load="v", T_plate_C=20, bosses=False, pedestals=False, extra_pedestals=[[0, 0, 20, 20]], mesh=m, sigma_arith=(a == "arith"))
          for m in ("m05", "m025", "m0125") for a in ("arith", "series")}
    r = run(tag, Bd, {"v": dict(heat={}, nets={"N": dict(src=["A"], loads={"Z": 1.0})})}, cs,
            {"m05": dict(dx=0.5, dxf=0.5), "m025": dict(dx=0.25, dxf=0.25), "m0125": dict(dx=0.125, dxf=0.125)})
    L = math.dist((4.0, 4.0), (x1, y1)) * 1e-3
    ana = 1e3 * L / (SIG20 * w * 1e-3 * 35e-6)
    for c, v in r.items():
        sim = v["nets"]["N"]["drop_mean_mV"]["Z"]
        rows.append(dict(test=c, quantity=f"resistance of a {w} mm x {L*1e3:.2f} mm F.Cu trace at 20 C, mohm", analytic=round(ana, 3), openfoam=sim,
                         error_pct=round(100 * (sim - ana) / ana, 2), energy_closure=v["energy"]["closure"]))
trace("E1_straight_0.25", 16.0, 4.0, 0.25)
trace("E2_diag45_0.25", 4.0 + 12 / math.sqrt(2), 4.0 + 12 / math.sqrt(2), 0.25)
trace("E3_diag45_2.0", 4.0 + 12 / math.sqrt(2), 4.0 + 12 / math.sqrt(2), 2.0)
json.dump(rows, open(f"{OUT}/verification.json", "w"), indent=1)
with open(f"{OUT}/verification.csv", "w") as f:
    f.write("test,quantity,analytic,openfoam,error_pct,energy_closure\n")
    for r_ in rows: f.write(",".join(str(r_[k]) for k in ("test", "quantity", "analytic", "openfoam", "error_pct", "energy_closure")) + "\n")
for r_ in rows: print(r_)
