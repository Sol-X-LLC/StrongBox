#!/usr/bin/env python3
"""Solver C (atlc) on the R4 / R6 nominal cross-sections, each paired with xs2d on the same pixel-quantised geometry.
usage (beside solve_r4.py): python3 atlc_r4.py STACKUP-ROGERS-R4.json STACKUP-ROGERS-R6.json -> atlc_results.json"""
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
import solve_r4 as S

if __name__ == "__main__":
    jobs = [(n, 0.002) for n in S.CASES] + [(n, 0.001) for n in ("R4_outer", "R4_inner")]
    out = {}
    with ProcessPoolExecutor(4) as ex:
        for f in as_completed([ex.submit(S.atlc_case, j) for j in jobs]):
            n, v = f.result(); out.setdefault(n, []).append(v); print(n, json.dumps(v), flush=True)
            json.dump(out, open("atlc_results.json", "w"), indent=1)
    print("done")
