#!/usr/bin/env python3
"""Adjust an si-wrapper simulation.json for this board.

usage: tune_sim.py <slice_dir> [--fstop 10e9] [--z0 45] [--excite all|start] [--optimal 50] [--max-steps N]
- frequency sweep 0.2 .. fstop GHz (wrapper default stops at 4 GHz)
- the four designated-pair ports get z0 (45 ohm single-ended = 90 ohm differential;
  wrapper default 50 = 100 ohm differential)
- excite all four designated ports so the full 4x4 S-matrix exists (needed for
  mixed-mode conversion and cascading); 'start' keeps the wrapper default (2 runs)
"""
import json, argparse, pathlib
ap = argparse.ArgumentParser(); ap.add_argument("d"); ap.add_argument("--fstop", type=float, default=10e9)
ap.add_argument("--z0", type=float, default=45.0); ap.add_argument("--excite", default="all")
ap.add_argument("--optimal", type=float); ap.add_argument("--max-steps", type=int); ap.add_argument("--inter-layers", type=int)
a = ap.parse_args(); p = pathlib.Path(a.d) / "simulation.json"; c = json.load(open(p))
c["frequency"] = {"start": 2e8, "stop": a.fstop}
dp = c["differential_pairs"][0]; des = [dp["start_p"], dp["stop_p"], dp["start_n"], dp["stop_n"]]
for i, port in enumerate(c["ports"]):
    if i in des:
        port["impedance"] = a.z0
        if a.excite == "all": port["excite"] = True
    else:
        port["impedance"] = a.z0; port["excite"] = False
g = c.setdefault("grid", {})
if a.optimal: g["optimal"] = a.optimal; g["diagonal"] = a.optimal
if a.inter_layers: g["inter_layers"] = a.inter_layers
if a.max_steps: c["max_steps"] = a.max_steps
json.dump(c, open(p, "w"), indent=2); print("tuned", p, "designated ports", [d + 1 for d in des])
