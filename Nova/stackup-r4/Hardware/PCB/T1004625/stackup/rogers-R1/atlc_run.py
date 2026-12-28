#!/usr/bin/env python3
"""Solver C: atlc on the nominal R1 cross-sections; each case is paired with xs2d on the SAME pixel-quantised geometry.
usage (sandbox, beside solve.py, xs2d.py, fd2d_ref.py, stack.py): python3 atlc_run.py STACKUP.json -> atlc_results.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
import solve as S

def quant(kind, px):
    g = S.MS if kind == "ms" else S.SL
    keys = ("w", "s", "t", "h", "tm") if kind == "ms" else ("w", "s", "t", "below", "above")
    return {k: round(round(g[k] / px) * px, 6) for k in keys}

def one(c):
    kind, px = c
    base = dict(S.MS if kind == "ms" else S.SL)
    r = S.Cz((kind, px))
    q = quant(kind, px)
    (S.MS if kind == "ms" else S.SL).update(q)
    r.update(kind=kind, quantised_geometry=q, xs2d_same_geometry=round(S.zA((kind, 0.001, {})), 3))
    (S.MS if kind == "ms" else S.SL).update(base)
    r["atlc_vs_xs2d_pct"] = round(100 * (r["zdiff"] / r["xs2d_same_geometry"] - 1), 2) if r["zdiff"] else None
    return r

if __name__ == "__main__":
    out = []
    with ProcessPoolExecutor(4) as ex:
        for f in as_completed([ex.submit(one, c) for c in (("ms", 0.002), ("sl", 0.002), ("ms", 0.001), ("sl", 0.001))]):
            out.append(f.result()); print(json.dumps(out[-1]), flush=True); json.dump(out, open("atlc_results.json", "w"), indent=1)
    print("done")
