#!/usr/bin/env python3
"""Sensitivity + rounded-candidate evaluation with fd2d. usage: sens.py MS_W MS_S SL_W SL_S out.json"""
import json, sys, time
from multiprocessing import Pool
sys.path.insert(0, '/root/lanec')
from study import ms, sl

def run(job):
    label, kind, args, kw = job
    r = ms(*args, **kw) if kind == 'ms' else sl(*args, **kw)
    r['label'] = label
    return r

if __name__ == '__main__':
    mW, mS, sW, sS = map(float, sys.argv[1:5])
    M = dict(t=0.035, mask=0.020)
    jobs = [('ms_nom', 'ms', (mW, mS), M),
            ('ms_Dk+10', 'ms', (mW, mS), dict(M, er=3.55 * 1.1)), ('ms_Dk-10', 'ms', (mW, mS), dict(M, er=3.55 * 0.9)),
            ('ms_W+0.025', 'ms', (mW + 0.025, mS), M), ('ms_W-0.025', 'ms', (mW - 0.025, mS), M),
            ('ms_S+0.025', 'ms', (mW, mS + 0.025), M), ('ms_S-0.025', 'ms', (mW, mS - 0.025), M),
            ('ms_h+0.0254', 'ms', (mW, mS), dict(M, h=0.203 + 0.0254)), ('ms_h-0.0254', 'ms', (mW, mS), dict(M, h=0.203 - 0.0254)),
            ('ms_Dk3.38_process', 'ms', (mW, mS), dict(M, er=3.38)), ('ms_nomask', 'ms', (mW, mS), dict(t=0.035)),
            ('ms_t55', 'ms', (mW, mS), dict(t=0.055, mask=0.020)),
            ('sl_nom', 'sl', (sW, sS), {}),
            ('sl_Dk+10', 'sl', (sW, sS), dict(er_b=3.55 * 1.1, er_a=3.52 * 1.1)), ('sl_Dk-10', 'sl', (sW, sS), dict(er_b=3.55 * 0.9, er_a=3.52 * 0.9)),
            ('sl_W+0.025', 'sl', (sW + 0.025, sS), {}), ('sl_W-0.025', 'sl', (sW - 0.025, sS), {}),
            ('sl_S+0.025', 'sl', (sW, sS + 0.025), {}), ('sl_S-0.025', 'sl', (max(sW, 0.1), sS - 0.025), {}) if sS - 0.025 >= 0.1 else ('sl_S-0.025_skip_below_min', 'sl', (sW, sS), {}),
            ('sl_pp+0.018', 'sl', (sW, sS), dict(above=0.102 + 0.018)), ('sl_pp-0.018', 'sl', (sW, sS), dict(above=0.102 - 0.018))]
    # rounded layout candidates (0.01 mm grid) around the solved widths
    for W, S in ((0.30, 0.17), (0.31, 0.17), (0.28, 0.15), (0.29, 0.15), (0.33, 0.20), (0.34, 0.20), (0.28, 0.17)):
        jobs.append((f'cand_ms_mask_W{W}_S{S}', 'ms', (W, S), M))
    t0 = time.time(); out = []
    with Pool(4) as p:
        for r in p.imap_unordered(run, jobs):
            out.append(r); json.dump(out, open(sys.argv[5], 'w'), indent=1)
            print(r['label'], 'W=%.3f S=%.3f Zd=%.2f Zo=%.2f Zc=%.2f t=%.0f' % (r['W'], r['S'], r['Zdiff'], r['Zodd'], r['Zcomm'], time.time() - t0), flush=True)
    print('DONE', flush=True)
