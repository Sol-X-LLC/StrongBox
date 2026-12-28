#!/usr/bin/env python3
"""90 ohm differential on every routed signal layer of the 8-layer stackup, three solvers.
F.Cu and B.Cu share one cross-section (masked microstrip, one RO4450F ply over a plane);
In2.Cu and In5.Cu share one (offset stripline, 0.305 mm RO4003C core one side, RO4450F the other).
In5's thin-side reference is In4 (split power planes): the solve assumes it is unbroken under the pair.
Usage: allayers.py fd2d w_out s_out w_in s_in | atlc w_out s_out w_in s_in   (mm)
openEMS: openems_allayers.py ms|sl <mesh_um> <w_um> <s_um>. Simulated, not measured."""
import json, os, re, subprocess, sys, tempfile
import numpy as np
import stack as S, fd2d

ER_CORE_SL = 3.55
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
mode, wo, so, wi, si_ = sys.argv[1], *map(float, sys.argv[2:6])
out = {}
if mode == 'fd2d':
    out['outer'] = fd2d.richardson(lambda h: fd2d.microstrip(wo, so, h))
    out['inner'] = fd2d.richardson(lambda h: fd2d.stripline(wi, si_, h, er1=ER_CORE_SL))
else:
    import atlc_lib as A
    for name, kind, w, s in (('outer', 'ms', wo, so), ('inner', 'sl', wi, si_)):
        out[name] = [A.run(kind, w, s, px) for px in (0.002, 0.001)]
out.update(geometry_mm=dict(outer=[wo, so], inner=[wi, si_]))
os.makedirs(RES, exist_ok=True)
json.dump(out, open(f'{RES}/allayers_{mode}_w{wo*1000:g}_{wi*1000:g}.json', 'w'), indent=1)
print(json.dumps(out))
