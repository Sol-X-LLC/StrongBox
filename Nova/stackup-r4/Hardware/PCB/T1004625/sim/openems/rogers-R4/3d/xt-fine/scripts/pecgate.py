#!/usr/bin/env python3
"""Connectivity gate on the metal openEMS really meshes (same union-find method as the model audit's pec_connectivity.py,
ports read from this model's meta file). usage: pecgate.py <leg.xml> <meta_<mesh>_XT.json> [out.json]
Runs openEMS --no-simulation --debug-PEC on a copy, then requires: each leg joins near and far port; the four legs are
separate from each other and from ground; every port's reference terminal is on the one ground component. exit 0 = pass."""
import json, os, shutil, subprocess, sys, tempfile, xml.etree.ElementTree as ET
import numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy
xml, meta = map(os.path.abspath, sys.argv[1:3]); m = json.load(open(meta))
d = tempfile.mkdtemp(); shutil.copy(xml, d + '/leg.xml')
r = subprocess.run([os.path.expanduser('~/opt/openEMS/bin/openEMS'), 'leg.xml', '--no-simulation', '--debug-PEC', '--numThreads=4'], cwd=d, capture_output=True, text=True)
rd = vtk.vtkXMLPolyDataReader(); rd.SetFileName(d + '/PEC_dump.vtp'); rd.Update(); pd = rd.GetOutput()
P = vtk_to_numpy(pd.GetPoints().GetData()).astype(float)
L = vtk_to_numpy(pd.GetLines().GetConnectivityArray()).reshape(-1, 2)
root = ET.parse(xml).getroot()
# drawing unit of the dump: scale the x extent back to mm from the mesh lines in the XML
xl = [float(v) for v in root.find('.//RectilinearGrid/XLines').text.split(',')]
k = (P[:, 0].max() - P[:, 0].min()) / (max(xl) - min(xl)); k = 10.0 ** round(np.log10(k)); P = P / k
_, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; par = np.arange(n)
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for a, b in inv[L]:
    ra, rb = find(a), find(b)
    if ra != rb: par[ra] = rb
comp = np.array([find(i) for i in range(n)]); U = np.zeros((n, 3)); U[inv] = P
def near(x, y, z):
    sel = (abs(U[:, 0] - x) <= 0.04) & (abs(U[:, 1] - y) <= 0.04) & (abs(U[:, 2] - z) <= 0.002)
    return set(int(c) for c in comp[sel])
ports = {}
for e in root.iter('LumpedElement'):
    name = e.get('Name'); num = int(name.rsplit('_', 1)[1]); box = next(e.iter('Box'))
    a, b = [[float(c.get(a)) for a in 'XYZ'] for c in (box.find('P1'), box.find('P2'))]
    ports[num] = dict(ref=near(a[0], a[1], a[2]), sig=near(b[0], b[1], b[2]))   # AddLumpedPort(start=plane face, stop=trace face)
# ground = component holding the most nodes
v, c = np.unique(comp, return_counts=True); gnd = int(v[c.argmax()])
checks = {}
legs = {}
for i in range(1, len(m['ports']) + 1, 2):
    a, b = ports[i]['sig'], ports[i + 1]['sig']
    checks[f'leg {i}-{i+1} near joins far'] = bool(a & b); legs[i] = a | b
    checks[f'leg {i}-{i+1} not on ground'] = bool(a and b) and gnd not in (a | b)
for i in legs:
    for j in legs:
        if i < j: checks[f'leg {i} separate from leg {j}'] = not (legs[i] & legs[j])
for i, p in ports.items(): checks[f'port {i} reference on ground'] = gnd in p['ref']
ok = all(checks.values()) and len(ports) == len(m['ports'])
out = dict(xml=os.path.basename(os.path.dirname(xml)), pec_edges=int(len(L)), dump_scale=k, checks=checks, passed=ok)
if len(sys.argv) > 3: json.dump(out, open(sys.argv[3], 'w'), indent=1)
print('PECGATE', out['xml'], 'PASS' if ok else 'FAIL', 'edges', len(L), 'failed', [k_ for k_, v_ in checks.items() if not v_])
shutil.rmtree(d); sys.exit(0 if ok else 1)
