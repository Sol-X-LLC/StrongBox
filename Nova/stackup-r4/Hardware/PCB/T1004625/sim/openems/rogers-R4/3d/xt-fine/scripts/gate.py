"""Boundary and port gate over solved cases. usage: gate.py <results dir with s_*.npz and meta/>"""
import numpy as np, glob, json, os, sys
d = sys.argv[1]; F = np.arange(1e7, 10.0e9 + 1, 1e7); db = lambda x: float(20 * np.log10(abs(x) + 1e-15))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'post.py')).read(); exec(src[src.index('def tdr'):src.index('def slope_delay')])
out = {}
for p in sorted(glob.glob(f'{d}/s_*.npz')):
    k = os.path.basename(p)[2:-4]; S = np.load(p)['S']; m = json.load(open(f'{d}/meta/meta_{k}.json'))
    r = dict(boundaries=m['boundaries'], through_P_dB=round(db(S[9, 1, 0]), 2), through_N_dB=round(db(S[9, 3, 1]), 2), near_P_to_N_dB=round(db(S[9, 2, 0]), 1), freq='0.1 GHz')
    sides = [m['boundaries'][f] for f in ('xmin', 'xmax', 'ymin', 'ymax')]   # a closed metal box is refused
    r['pass'] = bool(min(r['through_P_dB'], r['through_N_dB']) > -0.5 and r['near_P_to_N_dB'] < -20 and 'PEC' not in sides)
    if 'VIA' in k:
        t, z = tdr(0.5 * (S[:, 0, 0] - S[:, 0, 1] - S[:, 2, 0] + S[:, 2, 1]), 90.0); r['tdr_ohm_at_235ps'] = round(float(np.interp(235e-12, t, z)), 1)
    out[k] = r
    print(k, r['pass'], r['through_P_dB'], r['through_N_dB'], r['near_P_to_N_dB'], r.get('tdr_ohm_at_235ps', ''))
json.dump(out, open(f'{d}/port_gate.json', 'w'), indent=1)
