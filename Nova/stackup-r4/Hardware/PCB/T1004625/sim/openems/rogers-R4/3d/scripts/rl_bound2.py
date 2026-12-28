#!/usr/bin/env python3
"""Return-loss split by copper type and via model, same 2D cascade (CALCULATED). usage: rl_bound2.py <sim/openems> <board> <board.json> <outdir>"""
import sys, json, os, pathlib, numpy as np
sim = pathlib.Path(sys.argv[1]); sys.path[:0] = [str(sim / 'rogers-R4/scripts'), str(sim / 'scripts')]
board, bj, out = sys.argv[2:5]; sys.argv = ['nets_r4.py', board, bj, out]; os.environ['NO_CENSUS'] = '1'
pathlib.Path(out).mkdir(parents=True, exist_ok=True)
import nets_r4 as m
walk0, z0 = m.walk, m.ZVIA
def walker(coupled, uncoupled):
    def f(*a, **k):
        P = walk0(*a, **k)
        if P is None: return None
        R = []
        for r in P:
            if r[0] == 'line' and ((r[2] and coupled) or (not r[2] and uncoupled)):
                r = list(r); r[2] = m.DES[r[1]]; r = tuple(r)
            R.append(r)
        return R
    return f
res = {}
for name, c, u, zv in (('as_routed', 0, 0, z0), ('coupled_to_target', 1, 0, z0), ('uncoupled_to_target', 0, 1, z0), ('both_to_target', 1, 1, z0), ('as_routed_via45', 0, 0, 45.0)):
    m.walk = walker(c, u); m.ZVIA = zv
    r = m.main()
    res[name] = {x['channel']: x['sdd11_worst_db_to_2p5GHz'][0] for x in r['channels'] if 'error' not in x and not x['channel'].startswith(('CHECK', 'USB2'))}
s = {k: dict(over_minus10=sum(v > -10 for v in d.values()), of=len(d), worst_db=max(d.values())) for k, d in res.items()}
# the 2D model of the piece solved in 3D: F.Cu 1.55 mm + one F.Cu->In2 via (stub to B.Cu) + In2 9.4 mm
m.ZVIA = z0; piece = {}
for zv in (z0, 45.0, 30.0, 60.0):
    m.ZVIA = zv; v = m.via_abcd('F.Cu', 'In2.Cu')
    T = m.T_line('F.Cu', 'pair', *m.DES['F.Cu'], 1.55) @ m.two_leg(v, v) @ m.T_line('In2.Cu', 'pair', *m.DES['In2.Cu'], 9.4)
    d = m.mixed_mode(m.T_to_S(T))['dd']
    piece['zvia_%d' % zv] = {f: dict(sdd11=round(float(20 * np.log10(abs(np.interp(g, m.F, d[:, 0, 0])))), 2), sdd21=round(float(20 * np.log10(abs(np.interp(g, m.F, d[:, 1, 0])))), 3)) for f, g in (('1.25', 1.25e9), ('2.5', 2.5e9), ('5', 5e9))}
json.dump(dict(evidence='CALCULATED', board_sha256=m.BSHA, summary=s, via_piece_2d=piece, channels=res), open(f'{out}/rl_bound2.json', 'w'), indent=1)
print(json.dumps(dict(summary=s, via_piece_2d=piece), indent=1))
