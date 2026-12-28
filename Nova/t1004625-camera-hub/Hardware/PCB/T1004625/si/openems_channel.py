#!/usr/bin/env python3
"""Full-wave openEMS FDTD of one routed F.Cu pair leg, taken from the board file, as a check on sparam.py.
Model: the pair's F.Cu copper over the solid In1 plane (0.102 mm RO4450F, Dk 3.52, 20 um mask), one 45 ohm
lumped port from each trace end to the plane, ports of one end driven +1/-1. Result is SDD11/SDD21 in
90 ohm. The same copper is then put through the sparam.py cascade. No pads, ESD part, vias or connector.
usage: openems_channel.py board.kicad_pcb P_net N_net [mesh_um]"""
import json, math, os, sys, shutil, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew
import sparam as SP
import stack as ST
from CSXCAD import ContinuousStructure
from openEMS import openEMS

board, pnet, nnet = sys.argv[1:4]
d = float(sys.argv[4]) if len(sys.argv) > 4 else 35.0
SP.S.load(pcbnew.LoadBoard(board))
um = lambda v: v / 1000.0                       # board nm -> um
segs = {n: [s for s in SP.S.segs[n] if s[0] == pcbnew.F_Cu and math.dist(s[1], s[2]) > 100] for n in (pnet, nnet)}
assert all(len(SP.S.segs[n]) and not SP.S.vias.get(n) for n in (pnet, nnet)), "channel must be F.Cu only"


def ends(net):
    """the two free ends of the net's polyline"""
    pts = [p for s in segs[net] for p in s[1:3]]
    free = [p for p in pts if sum(math.dist(p, q) < 2000 for q in pts) == 1]
    assert len(free) == 2, (net, free)
    return sorted(free)


ep, en = ends(pnet), ends(nnet)
if math.dist(ep[0], en[0]) > math.dist(ep[0], en[1]):
    en = en[::-1]
xs = [um(p[0]) for n in segs for s in segs[n] for p in s[1:3]]
ys = [um(-p[1]) for n in segs for s in segs[n] for p in s[1:3]]
M = 1000.0
x0, x1, y0, y1 = (float(round(v)) for v in (min(xs) - M, max(xs) + M, min(ys) - M, max(ys) + M))
h, t, tm = ST.MS_H * 1000, ST.T_OUT * 1000, ST.T_MASK * 1000

FDTD = openEMS(EndCriteria=1e-4, NrTS=600000)
FDTD.SetGaussExcite(2.5e9, 2.5e9)
FDTD.SetBoundaryCond(['PML_8', 'PML_8', 'PML_8', 'PML_8', 'PEC', 'PML_8'])
CSX = ContinuousStructure()
FDTD.SetCSX(CSX)
g = CSX.GetGrid()
g.SetDeltaUnit(1e-6)
gx, gy = np.arange(x0, x1 + d, d).round(3), np.arange(y0, y1 + d, d).round(3)
g.AddLine('x', gx)
g.AddLine('y', gy)
g.AddLine('z', [0, h / 4, h / 2, 3 * h / 4, h, h + t / 2, h + t, h + t + tm, h + t + 70, h + t + 130, h + t + 220, h + t + 340] + [h + t + 340 + 160 * k for k in range(1, 9)])
CSX.AddMaterial('ply', epsilon=ST.ER_PLY).AddBox([x0, y0, 0], [x1, y1, h], priority=1)
CSX.AddMaterial('mask', epsilon=ST.ER_MASK).AddBox([x0, y0, h], [x1, y1, h + tm], priority=1)
cu = CSX.AddMetal('cu')
for n in segs:
    for _, a, b, w in segs[n]:
        ax, ay, bx, by, r = um(a[0]), um(-a[1]), um(b[0]), um(-b[1]), um(w) / 2
        L = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / L * r, (bx - ax) / L * r
        cu.AddLinPoly([[ax + nx, bx + nx, bx - nx, ax - nx], [ay + ny, by + ny, by - ny, ay - ny]], 'z', h, t, priority=10)
        for cx, cy in ((ax, ay), (bx, by)):                    # round the joints
            ang = [k * math.pi / 6 for k in range(12)]
            cu.AddLinPoly([[cx + r * math.cos(k) for k in ang], [cy + r * math.sin(k) for k in ang]], 'z', h, t, priority=10)
ports = []
for k, (p, exc) in enumerate(((ep[0], 1), (en[0], -1), (ep[1], 0), (en[1], 0))):
    cx, cy = float(gx[np.argmin(abs(gx - um(p[0])))]), float(gy[np.argmin(abs(gy - um(-p[1])))])      # on a grid node
    ports.append(FDTD.AddLumpedPort(k + 1, 45.0, [cx, cy, 0], [cx, cy, h], 'z', exc, priority=20))
sim = '/tmp/oems_channel'
shutil.rmtree(sim, ignore_errors=True)
t0 = time.time()
cells = len(g.GetLines('x')) * len(g.GetLines('y')) * len(g.GetLines('z'))
print("cells", cells, "min step um", [round(float(np.diff(np.sort(g.GetLines(a))).min()), 3) for a in "xyz"], flush=True)
CSX.Write2XML('/tmp/oems_channel.xml')
FDTD.Run(sim, verbose=0, numThreads=4)
f = np.linspace(50e6, 5e9, 100)
for p in ports:
    p.CalcPort(sim, f, ref_impedance=45.0)
a1 = (ports[0].uf_inc - ports[1].uf_inc) / 2
s11 = (ports[0].uf_ref - ports[1].uf_ref) / 2 / a1
s21 = (ports[2].uf_ref - ports[3].uf_ref) / 2 / a1

# the same copper through the cascade model
sec = SP.samples(pnet, nnet, *SP.S.legs(pnet))
c11, c21, _, _ = SP.sdd(SP.chain([s for s in sec if s[0] == "line"], f))
db = lambda v: 20 * np.log10(np.abs(v))
band = f <= 2.5e9
k = int(np.argmin(abs(f - 2.5e9)))
rec = dict(p=pnet, n=nnet, mesh_um=d, cells=cells, seconds=round(time.time() - t0),
           openems_worst_sdd11_db=round(float(db(s11[band]).max()), 1), cascade_worst_sdd11_db=round(float(db(c11[band]).max()), 1),
           openems_sdd21_db_2p5GHz=round(float(db(s21[k])), 2), cascade_sdd21_db_2p5GHz=round(float(db(c21[k])), 2),
           curve=[[float(f[i]), float(db(s11)[i]), float(db(s21)[i]), float(db(c11)[i]), float(db(c21)[i])] for i in range(0, 100, 5)])
print("RESULT", json.dumps({k: v for k, v in rec.items() if k != "curve"}))
json.dump(rec, open(os.path.join(HERE, "results", f"openems_channel_{pnet}_{int(d)}um.json"), "w"), indent=1)
