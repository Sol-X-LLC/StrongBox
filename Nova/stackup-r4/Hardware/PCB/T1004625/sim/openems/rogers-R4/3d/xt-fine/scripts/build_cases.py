#!/usr/bin/env python3
"""Cropped-window openEMS models of the R4 board copper (SIMULATED). Run in the openEMS venv (pcbnew visible).
usage: build_cases.py <board.kicad_pcb> <stackup.json> <outdir> <res: coarse|fine> [case ...]
Each case/excitation becomes <outdir>/<mesh>_<case>_e<port>/leg.xml plus a shared meta_<mesh>_<case>.json.
Model: closed PEC box (window edge and 1 mm of air above an outer layer); stackup rows from the stackup file; zone fills, tracks, pads of the listed nets and GND, via barrels over the
whole F.Cu..B.Cu span (so unused stubs are present); PEC copper; dielectric loss only; lumped 45 ohm ports.
Other signal nets inside the window are omitted."""
import sys, json, math, os, numpy as np
import pcbnew
from CSXCAD import ContinuousStructure
from openEMS import openEMS

board_path, stack_path, out, mesh = sys.argv[1:5]; only = sys.argv[5:]
ST = json.load(open(stack_path))
RES = {'coarse': 1.45, 'fine': 1.0}[mesh]
mm = pcbnew.ToMM; FMU = pcbnew.FromMM
ORDER = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu']

# z positions (mm), z=0 at the bottom face of B.Cu, additive stack
rows = [l for l in ST['layers'] if l['type'] != 'soldermask']
z = 0.0; Z = {}; DIEL = []
for l in reversed(rows):
    t = l['t_mm']
    if l['type'] == 'copper': Z[l['name']] = (round(z, 4), round(z + t, 4))
    else: DIEL.append((round(z, 4), round(z + t, 4), l['er'], l['df'], l['name']))
    z += t
MASK = next(l for l in ST['layers'] if l['name'] == 'F.Mask')

def kappa(er, df): return 2 * math.pi * 2.5e9 * 8.854e-12 * er * df

# ---- cases ----  ports: (layer, ref_layer, x, y). Order per pair: nearP, farP, nearN, farN.
def pair_ports(layer, ref, p_near, p_far, n_near, n_far):
    return [(layer, ref) + tuple(q) for q in (p_near, p_far, n_near, n_far)]
CASES = {
  # outer-layer SuperSpeed pair J1_RX2 with J1_TX2 beside it (connector breakout, F.Cu over In1)
  'J1': dict(win=(5.4, 17.4, 35.2, 42.0), nets=['J1_RX2_P','J1_RX2_N','J1_TX2_P','J1_TX2_N'], zlo='In2.Cu',
             ports=pair_ports('F.Cu','In1.Cu',(7.55,39.55),(16.75,36.4),(7.55,39.05),(16.75,36.0))
                 + pair_ports('F.Cu','In1.Cu',(6.25,39.3),(13.68,37.45),(6.25,38.8),(13.68,36.75)), excite=[1,3], dx=0.05, dy=0.035),
  # inner In2 SuperSpeed pair USA_HTX including the F.Cu->In2 via and its unused barrel to B.Cu
  'VIA': dict(win=(18.6, 30.4, 34.9, 38.3), nets=['USA_HTX_P','USA_HTX_N'], zlo=None,
             ports=pair_ports('F.Cu','In1.Cu',(19.25,36.8),(30.2,36.64),(19.25,36.4),(30.2,36.36)), excite=[1,3],
             far_layer=('In2.Cu','In1.Cu'), dx=0.045, dy=0.035, cut_x=(None,30.2)),
  # USB 2.0 pairs DS4 (driven) and DS5 on In2: tightest pair-to-pair spacing on the board
  'XT': dict(win=(84.3, 126.7, 37.9, 43.6), nets=['DS4_DP','DS4_DM','DS5_DP','DS5_DM'], zlo=None,
             ports=pair_ports('In2.Cu','In1.Cu',(84.5,38.61),(126.5,39.06),(84.5,38.89),(126.5,39.34))
                 + pair_ports('In2.Cu','In1.Cu',(84.5,39.94),(126.5,None),(84.5,39.66),(126.5,None)), excite=[1,3],
             dx=0.045, dy=0.03, cut_x=(84.5,126.5), far_from_trace=['DS5_DP','DS5_DM']),
  # uniform reference lines (same stackup and method): In2 0.16/0.125, F.Cu 0.30/0.17 without and with mask
  'U_IN2':  dict(uniform=('In2.Cu', 0.16, 0.125, 12.0, ('In1.Cu','In3.Cu')), mask=False, excite=[1,3], dx=0.1, dy=0.025),
  'U_OUT':  dict(uniform=('F.Cu', 0.30, 0.17, 12.0, ('In1.Cu',)), mask=False, excite=[1,3], dx=0.1, dy=0.035),
  'U_OUTM': dict(uniform=('F.Cu', 0.30, 0.17, 12.0, ('In1.Cu',)), mask=True, excite=[1,3], dx=0.1, dy=0.035),
}
CASES['J1M'] = dict(CASES['J1'], mask=True)
# same window with the unused barrel (In2 to B.Cu) and the signal pads below In2 removed: what a stub-free re-plan would give
CASES['VIAN'] = dict(CASES['VIA'], nostub=True)

def polyset_outlines(ps):
    ps.Fracture()
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        yield [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]

def rect(x0, x1, y0, y1):
    r = pcbnew.SHAPE_POLY_SET(); r.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): r.Append(FMU(x), FMU(y))
    return r

board = None
def board_copper(c, layer, mx=0.0, my=0.0):
    """(gnd_polygons, signal_polygons) of one layer clipped to the window"""
    lid = board.GetLayerID(layer); x0, x1, y0, y1 = c['win']; cx0, cx1 = c.get('cut_x', (None, None))
    err = FMU(0.004); res = []
    for sig in (False, True):
        ps = pcbnew.SHAPE_POLY_SET()
        match = (lambda n: n in c['nets']) if sig else (lambda n: n == 'GND')
        for t in board.GetTracks():
            if t.IsOnLayer(lid) and match(t.GetNetname().lstrip('/')):
                t.TransformShapeToPolygon(ps, lid, 0, err, pcbnew.ERROR_INSIDE)
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(lid) and match(p.GetNetname().lstrip('/')):
                    p.TransformShapeToPolygon(ps, lid, 0, err, pcbnew.ERROR_INSIDE)
        if not sig:
            for zn in board.Zones():
                if zn.IsOnLayer(lid) and match(zn.GetNetname().lstrip('/')):
                    fill = zn.GetFilledPolysList(lid)
                    for i in range(fill.OutlineCount()):
                        ps.AddOutline(fill.Outline(i))
                        for h in range(fill.HoleCount(i)): ps.AddHole(fill.Hole(i, h), ps.OutlineCount() - 1)
        ps.Simplify()
        bx0 = max(x0, cx0) if sig and cx0 else x0; bx1 = min(x1, cx1) if sig and cx1 else x1
        ps.BooleanIntersection(rect(bx0, bx1, y0, y1) if sig else rect(x0 - mx, x1 + mx, y0 - my, y1 + my))
        res.append(list(polyset_outlines(ps)))
    return res

def merge(lines, keep, mind):
    """sorted mesh lines; 'keep' lines win, others closer than mind are dropped"""
    out = sorted(set(round(v, 4) for v in keep))
    base = []
    for v in out:
        if not base or v - base[-1] >= mind: base.append(v)
    for v in sorted(lines):
        v = round(v, 4)
        if all(abs(v - b) >= mind for b in base): base.append(v)
    return sorted(base)

def graded(lo, hi, f0, f1, d, dmax):
    """fine d in [f0,f1], grading 1.3x out to lo/hi"""
    pts = list(np.arange(f0, f1 + 1e-9, d)) + [f1]
    for start, end, s in ((f0, lo, -1), (f1, hi, 1)):
        p, h = start, d
        while (end - p) * s > 1e-9:
            h = min(h * 1.3, dmax); p += s * h; pts.append(p if (end - p) * s > 0.3 * h else end)
    pts += [lo, hi]
    return pts

def pad_lines(h0):
    """offsets of 10 extra mesh lines outside a face (8 PML cells + 2), grading from h0 to 0.15 mm"""
    out, p, h = [], 0.0, h0
    for _ in range(10):
        h = min(h * 1.3, 0.15); p += h; out.append(p)
    return out

def build(name, c, exc):
    global board
    CSX = ContinuousStructure(); FDTD = openEMS(NrTS=900000, EndCriteria=1e-4)
    FDTD.SetGaussExcite(5.1e9, 4.9e9); FDTD.SetCSX(CSX)   # boundaries are set after the mesh: open (PML_8) faces
    grid = CSX.GetGrid(); grid.SetDeltaUnit(1e-3)
    cu = CSX.AddMetal('cu')
    dmats = {}
    def diel(er, df):
        k = (er, df)
        if k not in dmats: dmats[k] = CSX.AddMaterial('d%d' % len(dmats), epsilon=er, kappa=kappa(er, df))
        return dmats[k]
    def poly(mat, pts, z0, z1, prio):
        mat.AddLinPoly(priority=prio, norm_dir='z', elevation=z0, points=[[p[0] for p in pts], [p[1] for p in pts]], length=z1 - z0)
    xkeep, ykeep = [], []
    mask = c.get('mask', False)
    px_ = pad_lines(c['dx'] * RES); py_ = pad_lines(0.15); mx, my = px_[-1], py_[-1]
    if 'uniform' in c:
        layer, w, g, L, planes = c['uniform']
        x0, x1, y0, y1 = -0.3, L + 0.3, -1.6, 1.6
        layers_present = [layer] + list(planes)
        za = min(Z[l][0] for l in layers_present); zb = max(Z[l][1] for l in layers_present)
        for pl in planes: poly(cu, [(x0 - mx, y0 - my), (x1 + mx, y0 - my), (x1 + mx, y1 + my), (x0 - mx, y1 + my)], *Z[pl], 10)
        yc = [g / 2 + w / 2, -(g / 2 + w / 2)]
        for y in yc:
            poly(cu, [(0, y - w / 2), (L, y - w / 2), (L, y + w / 2), (0, y + w / 2)], *Z[layer], 10)
            ykeep += [y - w / 2, y + w / 2, y]
            if mask:
                poly(diel(MASK['er'], MASK['df']), [(0, y - w / 2 - MASK['t_mm']), (L, y - w / 2 - MASK['t_mm']), (L, y + w / 2 + MASK['t_mm']), (0, y + w / 2 + MASK['t_mm'])], Z[layer][0], Z[layer][1] + MASK['t_mm'], 3)
        ports = [(layer, planes[0], 0.0, yc[0]), (layer, planes[0], L, yc[0]), (layer, planes[0], 0.0, yc[1]), (layer, planes[0], L, yc[1])]
        xkeep += [0.0, L]; fine = (-(g / 2 + w + 0.15), g / 2 + w + 0.15)
        if layer == 'In2.Cu':   # ground stitching at both ends joins the two planes
            for x in (-0.2, L + 0.2):
                for y in (-0.8, 0.8):
                    cu.AddCylinder(start=[x, y, za], stop=[x, y, zb], radius=0.1, priority=10); xkeep.append(x); ykeep.append(y)
    else:
        if board is None: board = pcbnew.LoadBoard(board_path)
        x0, x1, y0, y1 = c['win']
        zlo_name = c['zlo'] or 'B.Cu'
        za = Z[zlo_name][0]; zb = Z['F.Cu'][1]
        sig_pts = []
        for layer in ORDER[:ORDER.index(zlo_name) + 1]:
            gnd, sig = board_copper(c, layer, mx, my)
            for p in gnd: poly(cu, p, *Z[layer], 10)
            if c.get('nostub') and ORDER.index(layer) > ORDER.index('In2.Cu'): sig = []
            for p in sig:
                poly(cu, p, *Z[layer], 11); sig_pts += p
                if mask and layer == 'F.Cu': poly(diel(MASK['er'], MASK['df']), p, Z[layer][1], Z[layer][1] + MASK['t_mm'], 3)
            if mask and layer == 'F.Cu':
                for p in gnd: poly(diel(MASK['er'], MASK['df']), p, Z[layer][1], Z[layer][1] + MASK['t_mm'], 3)
        nv = 0; via_nets = set()
        for t in board.GetTracks():
            if t.GetClass() != 'PCB_VIA': continue
            n = t.GetNetname().lstrip('/'); q = t.GetPosition(); x, y = mm(q.x), mm(q.y)
            if (n == 'GND' or n in c['nets']) and x0 + 0.05 < x < x1 - 0.05 and y0 + 0.05 < y < y1 - 0.05:
                r = mm(t.GetDrillValue()) / 2; nv += 1; via_nets.add(n)
                zfoot = Z['In2.Cu'][0] if c.get('nostub') and n != 'GND' else max(Z['B.Cu'][0], za)
                cu.AddCylinder(start=[x, y, zfoot], stop=[x, y, zb], radius=r, priority=12)
                if n != 'GND': xkeep += [x - r, x + r]; ykeep += [y - r, y + r]
        ports = []
        for i, pt in enumerate(c['ports']):
            layer, ref, x, y = pt
            if 'far_layer' in c and i % 2 == 1: layer, ref = c['far_layer']
            if y is None:   # trace leaves at 45 degrees: take its centre y at the cut plane
                net = c['far_from_trace'][0 if i % 4 == 1 else 1]; ys = []
                for t in board.GetTracks():
                    if t.GetClass() != 'PCB_VIA' and t.GetNetname().lstrip('/') == net and board.GetLayerName(t.GetLayer()) == layer:
                        a, b = t.GetStart(), t.GetEnd(); ax, ay, bx, by = mm(a.x), mm(a.y), mm(b.x), mm(b.y)
                        if min(ax, bx) <= x <= max(ax, bx) and abs(bx - ax) > 1e-6: ys.append(ay + (by - ay) * (x - ax) / (bx - ax))
                if len(ys) != 1: sys.exit(f'{name}: {net} crosses x={x} {len(ys)} times')
                y = ys[0]
                xport = x - 0.05
            else: xport = x
            if x0 != x1 and 'cut_x' in c:
                if c['cut_x'][0] and abs(x - c['cut_x'][0]) < 1e-6: xport = x + 0.05
                if c['cut_x'][1] and abs(x - c['cut_x'][1]) < 1e-6: xport = x - 0.05
            ports.append((layer, ref, round(xport, 4), round(y, 4)))
        xkeep += [p[2] for p in ports]; ykeep += [p[3] for p in ports]
        ys_sig = [p[1] for p in sig_pts]; fine = (min(ys_sig) - 0.2, max(ys_sig) + 0.2)
    # dielectric slabs; copper-layer slabs take the material of the adjoining prepreg
    for (lo, hi, er, df, nm) in DIEL:
        lo2, hi2 = max(lo, za), min(hi, zb if not zb in (Z['F.Cu'][1],) else Z['F.Cu'][0])
        if hi2 - lo2 > 1e-6: diel(er, df).AddBox([x0 - mx, y0 - my, lo2], [x1 + mx, y1 + my, hi2], priority=1)
    for l in ORDER[1:-1]:
        lo, hi = Z[l]
        if lo >= za - 1e-6 and hi <= zb + 1e-6:
            pp = next(d for d in DIEL if d[2] == 3.52 and (abs(d[0] - hi) < 1e-6 or abs(d[1] - lo) < 1e-6))
            diel(pp[2], pp[3]).AddBox([x0 - mx, y0 - my, lo], [x1 + mx, y1 + my, hi], priority=1)
    # ports
    made = []
    for i, (layer, ref, x, y) in enumerate(ports, 1):
        zr = Z[ref][0] if Z[ref][0] > Z[layer][0] else Z[ref][1]       # face of the plane that looks at the trace
        zt = Z[layer][1] if Z[ref][0] > Z[layer][0] else Z[layer][0]   # face of the trace that looks at the plane
        FDTD.AddLumpedPort(i, 45, [x, y, zr], [x, y, zt], 'z', 1.0 if i == exc else 0, priority=20)
        made.append(dict(n=i, layer=layer, ref=ref, x=x, y=y))
        xkeep.append(x); ykeep.append(y)
    # mesh
    dx, dy = c['dx'] * RES, c['dy'] * RES
    ztop = zb + (1.0 if zb >= Z['F.Cu'][0] - 1e-6 else 0.0)
    zlines = []
    faces = sorted({v for l in ORDER for v in Z[l] if za - 1e-6 <= v <= zb + 1e-6})
    for a, b in zip(faces, faces[1:]):
        n = max(1, int(math.ceil((b - a) / (0.035 * RES)))) if b - a > 0.05 else 1
        zlines += list(np.linspace(a, b, n + 1))
    if mask: zlines.append(Z['F.Cu'][1] + MASK['t_mm'])
    if ztop > zb: zlines += graded(zb, ztop, zb, zb + 0.06, 0.02 * RES, 0.25)
    # air under B.Cu: a signal via barrel reaches B.Cu, and the box floor is PEC (it shorted the unused barrel before)
    zbot = za - 0.6 if za <= 1e-6 else za
    if zbot < za: zlines += graded(zbot, za, za - 0.06, za, 0.02 * RES, 0.25)
    xl = list(np.arange(x0, x1, dx)) + [x1]
    yl = graded(y0, y1, max(y0, fine[0]), min(y1, fine[1]), dy, 0.18)
    X = merge(xl, xkeep + [x0, x1], 0.45 * dx); Y = merge(yl, ykeep + [y0, y1], 0.4 * dy); Zm = merge(zlines, faces + ([ztop] if ztop > zb else []) + ([zbot] if zbot < za else []), 0.009)
    if 'uniform' not in c:
        for px, py in sig_pts:
            if not (X[0] + 0.02 < px < X[-1] - 0.02 and Y[0] + 0.02 < py < Y[-1] - 0.02): sys.exit(f'{name}: signal copper touches a box wall at {px:.3f},{py:.3f}')
        if any(n2 in c['nets'] for n2 in via_nets) and Zm[0] >= Z['B.Cu'][0] - 0.02: sys.exit(f'{name}: signal via barrel touches the box floor')
    # open faces; a z face stays PEC only where it sits on a solid plane (uniform cases) or behind the In1 plane (J1 floor)
    bc = ['PML_8'] * 6
    X = [X[0] - o for o in px_[::-1]] + X + [X[-1] + o for o in px_]
    Y = [Y[0] - o for o in py_[::-1]] + Y + [Y[-1] + o for o in py_]
    pz = pad_lines(0.15)
    if zbot < za: Zm = [Zm[0] - o for o in pz[::-1]] + Zm
    else: bc[4] = 'PEC'
    if ztop > zb: Zm = Zm + [Zm[-1] + o for o in pz]
    else: bc[5] = 'PEC'
    FDTD.SetBoundaryCond(bc)
    grid.AddLine('x', X); grid.AddLine('y', Y); grid.AddLine('z', Zm)
    d = os.path.join(out, f'{mesh}_{name}_e{exc}'); os.makedirs(d, exist_ok=True)
    FDTD.Write2XML(os.path.join(d, 'leg.xml'))
    meta = dict(case=name, mesh=mesh, excite=c['excite'], ports=made, z0=45.0, cells=(len(X) - 1) * (len(Y) - 1) * (len(Zm) - 1),
                mask=mask, window=[x0, x1, y0, y1], dx=dx, dy=dy, boundaries=dict(zip(['xmin','xmax','ymin','ymax','zmin','zmax'], bc)))
    json.dump(meta, open(os.path.join(out, f'meta_{mesh}_{name}.json'), 'w'), indent=1)
    print(mesh, name, 'exc', exc, 'cells', meta['cells'], 'min dz', round(float(np.min(np.diff(Zm))), 4))

for name, c in CASES.items():
    if only and name not in only: continue
    for e in c['excite']: build(name, c, e)
