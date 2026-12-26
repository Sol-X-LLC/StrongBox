#!/usr/bin/env python3
"""Full-wave openEMS FDTD, odd mode of a uniform differential pair (half domain,
electric wall at x=0; line runs along y into PML). Line impedance at 2.5 GHz
from voltage/current probes and their y-derivatives (same formula openEMS
MSLPort uses for Z_ref, independent of reflections). Zdiff = 2*Zodd.
Usage: openems_allayers.py ms|sl <mesh_um> <w_um> <s_um> (cross-section from layers.py)"""
import sys, os, json, time, shutil
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.ports import UI_data
from fd2d import graded
import stack as S

kind, d = sys.argv[1], float(sys.argv[2])            # d = edge cell size, um
um = 1000.0
ER_CORE_SL = 3.55   # RO4003C core under the inner trace
w, s = float(sys.argv[3]), float(sys.argv[4])
if kind == 'ms':
    h, t = S.MS_H * um, S.T_OUT * um
    H = h + t + 2000; bc_top = 'MUR'
else:
    h, t = S.SL_BELOW * um, S.T_IN * um
    H = h + t + S.SL_ABOVE * um; bc_top = 'PEC'
a, b = s / 2, s / 2 + w
XMAX, YL = b + 2000, 8000.0
mask = kind == 'ms'; tm = S.T_MASK * um

def thirds(lines, edge, inside):                     # inside=+1: metal at x>edge
    lo, hi = sorted((edge - inside * 2 * d / 3, edge + inside * d / 3))
    return np.r_[lines[(lines < lo - 1e-6) | (lines > hi + 1e-6)], lo, hi]
extra_x = [a - tm, b + tm] if mask else []
x = graded([a, b] + extra_x, 0, XMAX, d, 120, [a, b, 0], ratio=1.25)
x = np.unique(thirds(thirds(x, a, 1), b, -1))
zb = [h, h + t] + ([h + tm, h + t + tm] if mask else [])
z = graded(zb, 0, H, d, 120 if kind.startswith('ms') else 40, [h, h + t], ratio=1.25)
y = np.arange(0, YL + 1, 80.0)

f = np.array([2.5e9])
FDTD = openEMS(EndCriteria=1e-5, NrTS=3000000)
FDTD.SetGaussExcite(2.5e9, 2.5e9)
FDTD.SetBoundaryCond(['PEC', 'MUR', 'PML_8', 'PML_8', 'PEC', bc_top])
CSX = ContinuousStructure(); FDTD.SetCSX(CSX)
g = CSX.GetGrid(); g.SetDeltaUnit(1e-6)
g.AddLine('x', x); g.AddLine('y', y); g.AddLine('z', z)

def diel(name, er, x0, x1, z0, z1, pr):
    CSX.AddMaterial(name, epsilon=er).AddBox([x0, 0, z0], [x1, YL, z1], priority=pr)
diel('core', S.ER_CORE if kind == 'ms' else ER_CORE_SL, 0, XMAX, 0, h, 1)
if kind == 'sl':
    diel('ply', S.ER_PLY, 0, XMAX, h, H, 1)
if mask:
    diel('mask', S.ER_MASK, 0, XMAX, h, h + tm, 2)
    diel('mask_cu', S.ER_MASK, a - tm, b + tm, h, h + t + tm, 2)
CSX.AddMetal('strip').AddBox([a, 0, h], [b, YL, h + t], priority=10)

mid = lambda arr, v: float(arr[np.argmin(abs(arr - v))])
xc = mid(x, (a + b) / 2)
exc = CSX.AddExcitation('exc', exc_type=0, exc_val=[0, 0, 1])
exc.AddBox([a, mid(y, 1600), 0], [b, mid(y, 1600), h], priority=5)

iy = int(np.argmin(abs(y - 4800)))
names_u, names_i = [], []
for k, j in enumerate((iy - 1, iy, iy + 1)):
    n = f'ut{k}'; names_u.append(n)
    CSX.AddProbe(n, p_type=0).AddBox([xc, y[j], 0], [xc, y[j], h])
# current loop: snap to the dual mesh (cell centres), enclosing the strip
xmid = (x[1:] + x[:-1]) / 2; zmid = (z[1:] + z[:-1]) / 2
x0 = float(xmid[xmid < a - d][-1]); x1 = float(xmid[xmid > b + d][0])
z0 = float(zmid[zmid < h][-1]); z1 = float(zmid[zmid > h + t][0])
ydual = []
for k, j in enumerate((iy - 1, iy)):
    n = f'it{k}'; names_i.append(n); yp = float((y[j] + y[j + 1]) / 2); ydual.append(yp)
    CSX.AddProbe(n, p_type=1, norm_dir=1).AddBox([x0, yp, z0], [x1, yp, z1])

sim = f'/tmp/oems_{kind}_{w:g}_{s:g}_{d:g}'
shutil.rmtree(sim, ignore_errors=True)
t0 = time.time()
FDTD.Run(sim, verbose=0)
U = UI_data(names_u, sim, f); I = UI_data(names_i, sim, f)
u = [U.ui_f_val[k][0] for k in range(3)]; i = [I.ui_f_val[k][0] for k in range(2)]
du = (u[2] - u[0]) / ((y[iy + 1] - y[iy - 1]) * 1e-6); di = (i[1] - i[0]) / ((ydual[1] - ydual[0]) * 1e-6)
it = 0.5 * (i[0] + i[1])
z_odd = np.sqrt(u[1] * du / (it * di))
beta = np.sqrt(-du * di / (u[1] * it))
rec = {'kind': kind, 'mesh_um': d, 'w_um': w, 's_um': s, 'zdiff_re': round(float(2 * z_odd.real), 3),
       'zdiff_im': round(float(2 * z_odd.imag), 3),
       'eps_eff': round(float((abs(beta.real) * 299792458 / (2 * np.pi * f[0])) ** 2), 3),
       'cells': int(len(x) * len(y) * len(z)), 'seconds': round(time.time() - t0)}
print('RESULT', json.dumps(rec), flush=True)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', f'openems_{kind}_w{w:g}_s{s:g}_{d:g}um.json')
json.dump(rec, open(out, 'w'))
