#!/usr/bin/env python3
"""ESTIMATE of the S-parameter difference caused by a partial CPU run: CPU probe samples up to where CPU stopped, GPU
samples after. Writes spliced case folders that cmp.py can compare with the GPU ones. usage: splice.py gpu_dir partial_dir out_dir case..."""
import os, sys
g, c, o = sys.argv[1:4]
for case in sys.argv[4:]:
    os.makedirs(f'{o}/{case}', exist_ok=True)
    for kind in ('ut', 'it'):
        for n in range(1, 9):
            f = f'port_{kind}_{n}'
            gl = [l for l in open(f'{g}/{case}/{f}') if not l.startswith('%')]
            cl = [l for l in open(f'{c}/{case}/{f}') if not l.startswith('%') and l.endswith('\n') and len(l.split()) == 2][:-2]
            assert all(a.split()[0] == b.split()[0] for a, b in zip(gl[:len(cl)], cl)), 'sample times differ'
            open(f'{o}/{case}/{f}', 'w').writelines(cl + gl[len(cl):])
