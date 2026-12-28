#!/usr/bin/env python3
"""D4 benchmark workload runner: d4_case.py CASE... ; identical settings in serial and parallel arms.
si:<w>:<g>  one masked odd L1 openEMS solve (1 thread) ; th:<config>:<size>  one FV solve dx .5 (P .72, R 1, reg loss)
ng:<id>     one ng.py case. Appends per-case wall seconds to out/case_times.csv."""
import json, os, subprocess, sys, time
import numpy as np

os.makedirs("out", exist_ok=True)
CFG = {"holesnovia": ("holes", False), "holesvia": ("holes", True), "edgevia": ("edge", True), "backvia": ("backside", True)}


def thermal(cfg, size):
    import thermal_fv as tf
    bc, via = CFG[cfg]
    b = tf.Board(dx=0.5, nz_diel=2, via=via)
    q = b.top_source(tf.HUBS, size, 0.72) + b.top_source(tf.REGS, 3.0, 0.72 * (1 / 0.85 - 1))
    M, idx, sink = b.assemble(b.contact_h(bc, 1.0)[0])
    rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0][b.active]] = q[b.active]
    x, _ = tf.solve(M, rhs)
    Ts = tf.surface_T(b, tf.field(b, idx, x), q)
    json.dump({"config": cfg, "size": size, "hub_rise_K": max(tf.hub_metrics(b, Ts, size, c)[0] for c in tf.HUBS),
               "energy_err": float(abs((sink[0] * x).sum() / q.sum() - 1))}, open(f"out/th_{cfg}_{size:g}.json", "w"))


for case in sys.argv[1:]:
    kind, *a = case.split(":")
    t0 = time.time()
    if kind == "si":
        w, g = float(a[0]), float(a[1])
        cid = f"w{w:.2f}_g{g:.2f}_odd_L1_mask"
        json.dump([dict(id=cid, name=cid, w=w, gap=g, mode="odd", level="L1", res=0.0167, mask=True)], open(f"job_{cid}.json", "w"))
        subprocess.run(["/work/venv/bin/python", "fdtd_msl.py", f"job_{cid}.json", "out", "1"], check=True,
                       env=dict(os.environ, LD_LIBRARY_PATH="/work/opt/openEMS/lib"))
        assert os.path.exists(f"out/{cid}.json")
    elif kind == "th":
        thermal(a[0], float(a[1]))
    else:
        subprocess.run([sys.executable, "ng.py", "run-ids", a[0], "out"], check=True,
                       env=dict(os.environ, BEST_ZDIFF="89.94", BEST_EEFF="2.594", BEST_W="0.34"))
        assert json.load(open(f"out/{a[0]}.json"))["status"] == "ok"
    with open("out/case_times.csv", "a") as f:
        f.write(f"{case},{t0:.3f},{time.time() - t0:.3f}\n")
    print(case, round(time.time() - t0, 1), flush=True)
