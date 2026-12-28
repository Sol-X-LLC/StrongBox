#!/usr/bin/env python3
"""Coarse vs fine crosstalk-window comparison (SIMULATED). usage: xt_report.py <results.json from post.py> <npz dir> <out.json>
Table rule SI-10 (make_req_r4.py): through loss at 2.5 GHz changes <= 0.1 dB and impedance <= 2 %. No crosstalk-specific
convergence rule exists in the table scripts; the 0.1 dB figure is applied to the crosstalk peaks as well and reported."""
import json, sys
import numpy as np
res = json.load(open(sys.argv[1])); d = sys.argv[2]; c, f = res['coarse_XT'], res['fine_XT']
def diff(a, b): return round(abs(a - b), 3)
loss = diff(c['sdd21_db']['2.5'], f['sdd21_db']['2.5']); z = round(abs(c['tdr_median_ohm'] - f['tdr_median_ohm']) / f['tdr_median_ohm'] * 100, 2)
xt = {k: dict(coarse_db=c[k][0], fine_db=f[k][0], diff_db=diff(c[k][0], f[k][0]))
      for k in ('next_worst_to_0p48', 'next_worst_to_2p5', 'fext_worst_to_0p48', 'fext_worst_to_2p5')}
out = dict(evidence='SIMULATED', through_loss_diff_db_2p5=loss, impedance_diff_pct=z, limits=dict(loss_db=0.1, impedance_pct=2.0, crosstalk_db_applied=0.1),
           crosstalk=xt, table_rule_pass=bool(loss <= 0.1 and z <= 2.0), crosstalk_within_0p1db=bool(all(v['diff_db'] <= 0.1 for v in xt.values())),
           si09b_limit_db=-34, si09b_limit_source='working limit borrowed from SuperSpeed, unsourced')
json.dump(out, open(sys.argv[3], 'w'), indent=1); print(json.dumps(out, indent=1))
