#!/usr/bin/env python3
"""Write FDTD job lists: validation + convergence, then the w/gap sweep."""
import json
from si_common import CASES, SWEEP_G, SWEEP_W

RES = {"L0": 0.025, "L1": 0.0167, "L2": 0.0125, "L3": 0.0085}


def j(name, w, gap, mode, lv, mask=False):
    return {"id": f"{name}_{mode}_{lv}" + ("_mask" if mask else ""), "name": name, "w": w, "gap": gap,
            "mode": mode, "level": lv, "res": RES[lv], "mask": mask}


conv = [j("val_single_w0.44", 0.44, 0.0, "single", lv) for lv in RES]
for n, (w, g) in CASES.items():
    conv += [j(n, w, g, "odd", lv) for lv in RES if lv != "L3" or n == "as_routed"]
    conv += [j(n, w, g, "even", "L1")]
    conv += [j(n, w, g, "odd", "L1", True)]
sweep = [j(f"w{w:.2f}_g{g:.2f}", w, g, "odd", "L1") for w in SWEEP_W for g in SWEEP_G]
json.dump(conv, open("jobs_conv.json", "w"), indent=1)
json.dump(sweep, open("jobs_sweep.json", "w"), indent=1)
