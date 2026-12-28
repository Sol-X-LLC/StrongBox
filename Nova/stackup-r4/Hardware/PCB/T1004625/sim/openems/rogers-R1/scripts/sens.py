#!/usr/bin/env python3
"""Impedance / delay / loss of the routed pair geometries on the R1 rows, plus one-at-a-time and worst-corner
sensitivity to the assumed or toleranced inputs.  CALCULATED (2D).  usage: sens.py ../../../stackup/rogers-R1/STACKUP-ROGERS.json out.json"""
import sys, json, copy, pathlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts"))
from stackio import load_stackup, section, pair_x
from mtl2d import line_s, mixed_mode, db, C0
st = load_stackup(sys.argv[1]); J = json.load(open(sys.argv[1]))
F = np.array([0.24e9, 1.25e9, 2.5e9, 5e9])
CASES = {"F.Cu": (0.14, 0.11), "In2.Cu": (0.11, 0.13)}
# (label, {row name: (field, value)}, mask or "default")
NB = {"F.Cu": "dielectric 1", "In2.Cu": "dielectric 3"}


def run(layer, edit=None, mask=(0.020, 3.5, 0.025), full=False, hmin=0.001, wg=None):
    s = copy.deepcopy(st)
    for l in s["layers"]:
        for k, v in (edit or {}).get(l["name"], {}).items(): l[k] = v
    X, _ = section(s, layer, pair_x(*(wg or CASES[layer])), hmin=hmin, mask=mask); at = X.rlgc(1.0); m = X.modes2()
    r = dict(zdiff_ohm=round(float(m["zdiff"]), 2), delay_ps_per_mm=round(float(np.sqrt(m["eeff_odd"]) / C0 * 1e9), 4))
    if full:
        S = line_s(at, 0.1, F, z0=m["zodd"]); il = -db(mixed_mode(S)["dd"][:, 1, 0])
        r["loss_dB_per_100mm"] = {"%gGHz" % (f / 1e9): round(float(v), 3) for f, v in zip(F, il)}
    return r


out = dict(rows_sha256=J["rows_sha256"], stackup_status=J["status"], evidence="CALCULATED (mtl2d.py 2D quasi-TEM, Rq 1 um); nothing measured",
           window_ohm=[81, 99], nominal={}, sweeps={})
CORE_ROWS = ("dielectric 2",)
for layer in CASES:
    n = run(layer, full=True); n["half_mesh_zdiff_ohm"] = run(layer, hmin=0.0005)["zdiff_ohm"]; out["nominal"][layer] = n
    outer = layer == "F.Cu"; ply = NB[layer]; w0, g0 = CASES[layer]; t_ply = next(l["t"] for l in st["layers"] if l["name"] == ply)
    # Rogers published ply tolerance 0.102 +/-0.018 mm applied to the pressed rows (stackup file t_range_mm)
    var = [("ply thickness (Rogers +/-0.018)", [{ply: {"t": v}} for v in ((0.081, 0.117) if outer else (0.064, 0.104))]),
           ("RO4450F Dk 3.42..3.62", [{ply: {"er": v}} for v in (3.42, 3.62)]),
           ("finished copper", [{layer: {"t": v}} for v in ((0.033, 0.050) if outer else (0.015, 0.020))])]
    if not outer:
        var.append(("core thickness +/-0.025", [{"dielectric 2": {"t": v}} for v in (0.280, 0.330)]))
        var.append(("core Dk process 3.33 / design 3.55", [{"dielectric 2": {"er": v}} for v in (3.33, 3.55)]))
    sw = {}
    for lab, edits in var:
        sw[lab] = [run(layer, e)["zdiff_ohm"] for e in edits]
    # etch: width +/-10 % at fixed pitch (gap moves the other way)
    sw["width +/-10 %"] = [run(layer, wg=(w0 * f, g0 + w0 * (1 - f)))["zdiff_ohm"] for f in (0.9, 1.1)]
    if outer:
        sw["mask 0..0.025"] = [run(layer, mask=None)["zdiff_ohm"], run(layer, mask=(0.025, 3.5, 0.025))["zdiff_ohm"]]
        sw["LoPro foil +0.009 (ply 0.108)"] = [run(layer, {ply: {"t": 0.108}})["zdiff_ohm"]]
    z0 = n["zdiff_ohm"]; dn = []; up = []
    for k, v in sw.items():
        if k.startswith("LoPro"): continue
        dn.append(min(0.0, min(v) - z0)); up.append(max(0.0, max(v) - z0))
    rss = [round(z0 - float(np.sqrt(np.sum(np.square(dn)))), 2), round(z0 + float(np.sqrt(np.sum(np.square(up)))), 2)]
    stacked = [round(z0 + sum(dn), 2), round(z0 + sum(up), 2)]
    out["sweeps"][layer] = dict(single_zdiff_ohm=sw, rss_ohm=rss, linear_stack_of_all_ohm=stacked)
    print(layer, z0, json.dumps(sw), "rss", rss, "stack", stacked)
json.dump(out, open(sys.argv[2], "w"), indent=1)
