#!/usr/bin/env python3
"""Upper bound on what copper-only changes could do for return loss, on the same 2D cascade (CALCULATED).
usage: rl_bound.py <sim/openems dir> <board> <board.json> <outdir>
Variants: as_routed; ideal_copper (each path one uniform pair at the target geometry, same length, vias kept);
ideal_no_via (same, vias removed). Part models (mux, ESD) unchanged in all."""
import sys, json, collections, pathlib
sim = pathlib.Path(sys.argv[1]); sys.path[:0] = [str(sim / 'rogers-R4/scripts'), str(sim / 'scripts')]
board, bj, out = sys.argv[2:5]; sys.argv = ['nets_r4.py', board, bj, out]
import os; os.environ['NO_CENSUS'] = '1'
pathlib.Path(out).mkdir(parents=True, exist_ok=True)
import nets_r4 as m
orig = m.path_T
def patched(keep_vias):
    def f(*a):
        p = orig(*a)
        if p is None: return None
        lay = collections.Counter()
        for k, v in p['class_mm'].items(): lay[k.split(' ')[0]] += v
        layer = lay.most_common(1)[0][0]
        T = m.T_line(layer, 'pair', *m.DES[layer], p['p_mm'])
        if keep_vias:
            for x, y in p['p_vias']: T = T @ m.two_leg(m.via_abcd(x, y), m.via_abcd(x, y))
        p['T'] = T
        return p
    return f
res = {}
for name, fn in (('as_routed', orig), ('ideal_copper', patched(True)), ('ideal_no_via', patched(False))):
    m.path_T = fn
    r = m.main()
    res[name] = {c['channel']: [c['sdd11_worst_db_to_2p5GHz'][0], c['sdd21_db']['2.5GHz']] for c in r['channels'] if 'error' not in c}
chs = [c for c in res['as_routed'] if not c.startswith(('CHECK', 'USB2'))]
summary = {k: dict(ss_channels=len(chs), over_minus10=sum(res[k][c][0] > -10 for c in chs), worst_db=max(res[k][c][0] for c in chs)) for k in res}
summary['parts_alone'] = {c: res['as_routed'][c][0] for c in res['as_routed'] if c.startswith('CHECK')}
json.dump(dict(evidence='CALCULATED', board_sha256=m.BSHA, summary=summary, channels=res), open(f'{out}/rl_bound.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
for c in chs:
    if res['as_routed'][c][0] > -10: print(c, res['as_routed'][c][0], res['ideal_copper'][c][0], res['ideal_no_via'][c][0])
