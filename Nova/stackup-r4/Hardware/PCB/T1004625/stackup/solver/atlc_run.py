#!/usr/bin/env python3
"""Third method: atlc 4.6.1 (apt) on the chosen stackup, via the repo's bitmap driver (si/atlc_lib.py, Sonnet lane). One process per case."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
import stack as S, stack_params as P, atlc_lib_ref as A
S.MS_H, S.T_OUT, S.ER_CORE, S.ER_MASK, S.T_MASK = P.H_O, P.T_O, P.ER_O, P.ERM, P.TM
S.SL_BELOW, S.SL_ABOVE, S.T_IN, S.ER_PLY = P.NEAR, P.FAR, P.T_I, P.ER_FAR; A.ER_CORE_SL = P.ER_NEAR
def one(a):
    t = time.time(); r = A.run(*a); r['kind'] = a[0]; r['seconds'] = round(time.time()-t); return r
if __name__ == '__main__':
    cases = [('ms', P.W_O, P.S_O, 0.002), ('sl', P.W_I, P.S_I, 0.002), ('sl', P.W_I, P.S_I, 0.001), ('ms', P.W_O, P.S_O, 0.001)]
    out = []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, cases):
            out.append(r); print(json.dumps(r), flush=True); json.dump(out, open('results_atlc.json', 'w'), indent=1)
