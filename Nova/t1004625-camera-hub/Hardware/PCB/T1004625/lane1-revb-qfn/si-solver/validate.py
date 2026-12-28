#!/usr/bin/env python3
"""Instrument validation for fd2d against exact / high-accuracy references. Writes validation.json."""
import json, sys, time
sys.path.insert(0, '/root/lanec')
from fd2d import *

out = {}
# 1) Single microstrip, zero thickness, vs Hammerstad-Jensen (h=0.203, er=3.55, W=0.45 ~ 50 ohm)
W, h, er = 0.45, 0.203, 3.55
zhj, eehj = hammerstad_jensen(W, h, er)
conv = []
for hmin in (0.005, 0.0025, 0.00125):
    t0 = time.time()
    r = microstrip(W, 0, h, 0.0, er, single=True, hmin=hmin, span=4.0, top=4.0).single()
    conv.append({'hmin_mm': hmin, 'Z0': r['Z0'], 'eeff': r['eeff'], 'nodes': r['nodes'], 's': round(time.time() - t0, 1)})
    print('MS', conv[-1], flush=True)
# domain-size check
r = microstrip(W, 0, h, 0.0, er, single=True, hmin=0.0025, span=8.0, top=8.0).single()
out['microstrip_single_vs_HJ'] = {'W': W, 'h': h, 't': 0, 'er': er, 'HJ_Z0': zhj, 'HJ_eeff': eehj, 'fd_convergence': conv,
    'fd_domain_8mm': r, 'err_pct_finest': 100 * (conv[-1]['Z0'] - zhj) / zhj, 'eeff_err_pct': 100 * (conv[-1]['eeff'] - eehj) / eehj}
print('HJ', zhj, eehj, 'err%', out['microstrip_single_vs_HJ']['err_pct_finest'], 'dom8', r, flush=True)

# 2) Centred zero-thickness stripline single + coupled vs Cohn exact
b, er = 0.425, 3.55
W = 0.20
zc = cohn_stripline_single(W, b, er)
r = stripline(W, 0, b / 2, b / 2, 0.0, er, er, single=True, hmin=0.00125).single()
out['stripline_single_vs_Cohn'] = {'W': W, 'b': b, 'er': er, 'exact_Z0': zc, 'fd_Z0': r['Z0'], 'err_pct': 100 * (r['Z0'] - zc) / zc}
print('SL single', out['stripline_single_vs_Cohn'], flush=True)
W, S = 0.15, 0.15
Ze, Zo = cohn_stripline_coupled(W, S, b, er)
r = stripline(W, S, b / 2, b / 2, 0.0, er, er, hmin=0.00125).modes()
out['stripline_coupled_vs_Cohn'] = {'W': W, 'S': S, 'b': b, 'er': er, 'exact_Zodd': Zo, 'exact_Zeven': Ze, 'exact_Zdiff': 2 * Zo,
    'fd_Zodd': r['Zodd'], 'fd_Zeven': r['Zeven'], 'fd_Zdiff': r['Zdiff'], 'err_pct_Zodd': 100 * (r['Zodd'] - Zo) / Zo,
    'err_pct_Zeven': 100 * (r['Zeven'] - Ze) / Ze, 'fd_eeff_odd': r['odd']['eeff']}
print('SL coupled', out['stripline_coupled_vs_Cohn'], flush=True)
json.dump(out, open('/root/lanec/validation.json', 'w'), indent=1)
print('DONE')
