#!/usr/bin/env python3
"""Lane C production study with fd2d: solve W for Zdiff=90 ohm, current routed geometry. Writes study.json incrementally."""
import json, sys, time
from multiprocessing import Pool
sys.path.insert(0, '/root/lanec')
from fd2d import *

H_MS, ER_CORE, ER_PP = 0.203, 3.55, 3.52
SL_BELOW, SL_ABOVE, T_IN = 0.305, 0.102, 0.018
HMIN = 0.0025

def ms(W, S, t=0.035, mask=0.0, er=ER_CORE, h=H_MS, mask_er=3.8):
    r = microstrip(W, S, h, t, er, mask_t=mask, mask_er=mask_er, hmin=HMIN).modes()
    return {'kind': 'ms', 'W': W, 'S': S, 't': t, 'h': h, 'er': er, 'mask_t': mask, 'mask_er': mask_er if mask else None,
            'Zdiff': r['Zdiff'], 'Zodd': r['Zodd'], 'Zeven': r['Zeven'], 'Zcomm': r['Zcomm'],
            'eeff_odd': r['odd']['eeff'], 'eeff_even': r['even']['eeff'], 'nodes': r['nodes'],
            'analytic_IPC2141_Zdiff': ipc2141_diff(W, S, h, t, er)[0]}

def sl(W, S, er_b=ER_CORE, er_a=ER_PP, below=SL_BELOW, above=SL_ABOVE, t=T_IN):
    r = stripline(W, S, below, above, t, er_b, er_a, hmin=HMIN).modes()
    return {'kind': 'sl', 'W': W, 'S': S, 't': t, 'below': below, 'above': above, 'er_core': er_b, 'er_pp': er_a,
            'Zdiff': r['Zdiff'], 'Zodd': r['Zodd'], 'Zeven': r['Zeven'], 'Zcomm': r['Zcomm'],
            'eeff_odd': r['odd']['eeff'], 'eeff_even': r['even']['eeff'], 'nodes': r['nodes']}

def solve_W(job):
    kind, S, kw, label = job
    f = (lambda W: ms(W, S, **kw)) if kind == 'ms' else (lambda W: sl(W, S, **kw))
    w0, w1 = (0.30, 0.36) if kind == 'ms' else (0.10, 0.14)
    a, b = f(w0), f(w1)
    hist = [(a['W'], a['Zdiff']), (b['W'], b['Zdiff'])]
    for _ in range(8):  # secant on Zdiff(W) - 90
        W = b['W'] - (b['Zdiff'] - 90) * (b['W'] - a['W']) / (b['Zdiff'] - a['Zdiff'])
        W = min(max(W, 0.04), 0.8)
        a, b = b, f(W)
        hist.append((b['W'], b['Zdiff']))
        if abs(b['Zdiff'] - 90) < 0.05:
            break
    b['target'] = 90.0; b['label'] = label; b['secant_history'] = hist
    return b

def run_point(job):
    kind, args, kw, label = job
    r = ms(*args, **kw) if kind == 'ms' else sl(*args, **kw)
    r['label'] = label
    return r

if __name__ == '__main__':
    t0 = time.time()
    jobs = []
    for S in (0.15, 0.17, 0.20, 0.27):
        jobs.append(('ms', S, dict(t=0.035), f'ms_bare_t35_S{S}'))
        jobs.append(('ms', S, dict(t=0.035, mask=0.020), f'ms_mask20_t35_S{S}'))
    jobs.append(('ms', 0.20, dict(t=0.055, mask=0.020), 'ms_mask20_t55_S0.2'))
    jobs.append(('ms', 0.20, dict(t=0.055), 'ms_bare_t55_S0.2'))
    for S in (0.10, 0.127, 0.15, 0.20):
        jobs.append(('sl', S, {}, f'sl_In2_S{S}'))
    pts = [('ms', (0.28, 0.27), dict(t=0.035), 'cur_bare_t35'), ('ms', (0.28, 0.27), dict(t=0.035, mask=0.020), 'cur_mask20_t35'),
           ('ms', (0.28, 0.27), dict(t=0.055), 'cur_bare_t55'), ('ms', (0.28, 0.27), dict(t=0.055, mask=0.020), 'cur_mask20_t55')]
    out = {'hmin_mm': HMIN, 'solved_90': [], 'current_routed': []}
    with Pool(4) as p:
        for r in p.imap_unordered(run_point, pts):
            out['current_routed'].append(r); json.dump(out, open('/root/lanec/study.json', 'w'), indent=1)
            print('CUR', r['label'], 'Zd=%.2f Zo=%.2f Ze=%.2f Zc=%.2f IPC=%.1f t=%.0fs' % (r['Zdiff'], r['Zodd'], r['Zeven'], r['Zcomm'], r['analytic_IPC2141_Zdiff'], time.time() - t0), flush=True)
        for r in p.imap_unordered(solve_W, jobs):
            out['solved_90'].append(r); json.dump(out, open('/root/lanec/study.json', 'w'), indent=1)
            print('SOL', r['label'], 'W=%.4f Zd=%.2f Zo=%.2f Ze=%.2f Zc=%.2f t=%.0fs' % (r['W'], r['Zdiff'], r['Zodd'], r['Zeven'], r['Zcomm'], time.time() - t0), flush=True)
    print('DONE elapsed', time.time() - t0, flush=True)
