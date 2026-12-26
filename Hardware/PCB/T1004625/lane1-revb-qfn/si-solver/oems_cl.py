#!/usr/bin/python3
"""openEMS (FDTD, Debian python3-openems 0.0.35+git20190103) 3D simulation of a straight edge-coupled
microstrip section. Half structure: symmetry plane x=0 is PEC (odd mode -> per-line Zodd) or PMC
(even mode -> Zeven; also used for a single centred line). Line impedance from the openEMS MSLPort
probe method (Z_ref = sqrt(Et*dEt/(Ht*dHt)), termination-independent).
usage: oems_cl.py MODE W S t h er outjson [res_mm]
"""
import json, os, sys, shutil
import numpy as np
np.int = int; np.float = float; np.complex = complex  # Debian 2019 openEMS/CSXCAD use removed numpy aliases
from CSXCAD import ContinuousStructure
from CSXCAD.SmoothMeshLines import SmoothMeshLines
from openEMS import openEMS

mode, W, S, t, h, er, outj = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
res = float(sys.argv[8]) if len(sys.argv) > 8 else 0.010
X, Ly, Ztop = 2.5, 14.0, 2.5
port_len = 4.0
x0 = 0.0 if mode == 'single' else S / 2
x1 = W / 2 if mode == 'single' else S / 2 + W
sim = f'/root/oems/{os.path.basename(outj)}.sim'
shutil.rmtree(sim, ignore_errors=True)
os.makedirs(sim)

fdtd = openEMS(NrTS=1000000, EndCriteria=1e-3)
fdtd.SetGaussExcite(5e9, 5e9)  # 0..10 GHz
sym = 'PEC' if mode == 'odd' else 'PMC'
fdtd.SetBoundaryCond([sym, 'MUR', 'PML_8', 'PML_8', 'PEC', 'MUR'])
CSX = ContinuousStructure()
fdtd.SetCSX(CSX)
mesh = CSX.GetGrid()
mesh.SetDeltaUnit(1e-3)


def dedupe(lines, keys, mind):
    """keep all key lines; drop any other line closer than mind to an already-kept line"""
    keys = sorted(set(round(k, 6) for k in keys))
    kept = list(keys)
    for v in sorted(set(lines)):
        if all(abs(v - k) >= mind for k in kept):
            kept.append(v)
    return sorted(kept)

fine = res
xl = [0.0, X] + list(np.arange(0.0, x1 + 0.15, 2 * fine)) + list(np.arange(x0 - 3 * fine, x0 + 3.01 * fine, fine)) + list(np.arange(x1 - 3 * fine, x1 + 3.01 * fine, fine))
xl = dedupe([round(v, 6) for v in xl if 0 <= v <= X], [0.0, X, x0, x1], 0.6 * fine)
mesh.AddLine('x', SmoothMeshLines(xl, 0.25, 1.3))
zl = [0.0, Ztop, h] + list(np.arange(0.0, h + t + 0.15, 2 * fine)) + list(np.arange(h - 4 * fine, h + t + 4.01 * fine, fine)) + list(np.linspace(0, h, 8))
zl = dedupe([round(v, 6) for v in zl if 0 <= v <= Ztop], [0.0, Ztop, h] + ([h + t] if t > 0 else []), 0.6 * fine)
mesh.AddLine('z', SmoothMeshLines(zl, 0.25, 1.3))
mesh.AddLine('y', SmoothMeshLines([0.0, Ly], 0.1))  # PML_8 = 0.8 mm at each y end

sub = CSX.AddMaterial('sub', epsilon=er)
sub.AddBox([0, 0, 0], [X, Ly, h], priority=0)
cu = CSX.AddMetal('cu')
cu.AddBox([x0, port_len, h], [x1, Ly - port_len, h + t], priority=10)
p1 = fdtd.AddMSLPort(1, cu, [x0, 0, h], [x1, port_len, 0], 'y', 'z', excite=-1, FeedShift=1.2, MeasPlaneShift=3.0, Feed_R=50, priority=10)
p2 = fdtd.AddMSLPort(2, cu, [x0, Ly, h], [x1, Ly - port_len, 0], 'y', 'z', MeasPlaneShift=3.0, Feed_R=50, priority=10)
# port metal sheets are zero thickness at z=h; add the thickness over the port regions too
cu.AddBox([x0, 0, h], [x1, port_len, h + t], priority=10)
cu.AddBox([x0, Ly - port_len, h], [x1, Ly, h + t], priority=10)
ncells = len(mesh.GetLines('x')) * len(mesh.GetLines('y')) * len(mesh.GetLines('z'))
fdtd.Run(sim, verbose=0, cleanup=False, numThreads=4)
os.chdir("/root/lanec")
f = np.array([0.5e9, 1e9, 2.5e9, 5e9, 7.5e9])
p1.CalcPort(sim, f)
Z = np.real(p1.Z_ref)
out = {'mode': mode, 'W': W, 'S': S, 't': t, 'h': h, 'er': er, 'res_mm': res, 'cells': ncells,
       'f_GHz': (f / 1e9).tolist(), 'Z_ref_real': Z.tolist(), 'Z_ref_imag': np.imag(p1.Z_ref).tolist(),
       'beta': np.real(p1.beta).tolist(), 'eeff': ((np.real(p1.beta) * 299792458 / (2 * np.pi * f)) ** 2).tolist()}
json.dump(out, open(outj, 'w'), indent=1)
print(json.dumps(out))
