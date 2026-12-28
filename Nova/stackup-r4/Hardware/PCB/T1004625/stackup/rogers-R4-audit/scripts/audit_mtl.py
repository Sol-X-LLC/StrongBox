#!/usr/bin/env python3
"""Audit lane: N-conductor quasi-static cross-section + lossless multi-conductor line. Own geometry builder and own line
solve; the Laplace kernel (grade, cmatrix, trap_mask) is the repo's stackup/solver/xs2d.py. CALCULATED only.
usage: audit_mtl.py <repo design dir> out.json"""
import sys, json, math, numpy as np
from scipy.linalg import expm
sys.path.insert(0, sys.argv[1] + '/stackup/solver')
import xs2d
C0 = xs2d.C0; MU0 = 4e-7 * math.pi; E0 = xs2d.E0
st = json.load(open(sys.argv[1] + '/stackup/rogers-R4/STACKUP-ROGERS-R4.json'))
rows = {r['name']: r for r in st['layers']}
OUT = dict(h=rows['dielectric 1']['t_mm'], t=rows['F.Cu']['t_mm'], er=rows['dielectric 1']['er'], tm=rows['F.Mask']['t_mm'], erm=rows['F.Mask']['er'])
INN = dict(below=rows['dielectric 2']['t_mm'], above=rows['dielectric 3']['t_mm'], t=rows['In2.Cu']['t_mm'], er_below=rows['dielectric 2']['er'], er_above=rows['dielectric 3']['er'])


def solve(layer, traces, grounded=(), hmin=0.002, box=3.0):
    """traces: [(x0, x1)] signal conductors; grounded: [(x0, x1)] same-layer copper held at 0 V. returns C, Ca (F/m)"""
    allx = [v for tr in list(traces) + list(grounded) for v in tr]
    lo, hi = min(allx) - box, max(allx) + box
    if layer == 'outer':
        h, t, tm = OUT['h'], OUT['t'], OUT['tm']
        x = xs2d.grade(allx + [v + d for v in allx for d in (-tm, tm)], lo, hi, hmin, 0.15, allx)
        y = xs2d.grade([h, h + t, h + tm, h + t + tm], 0, h + t + box, hmin, 0.15, [h, h + t])
        xc, yc = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2; XC, YC = np.meshgrid(xc, yc); eps = np.ones_like(XC)
        eps[YC < h] = OUT['er']; eps[(YC > h) & (YC < h + tm)] = OUT['erm']
        for a, b in list(traces) + list(grounded):
            eps[(XC > a - tm) & (XC < b + tm) & (YC > h) & (YC < h + t + tm)] = OUT['erm']
        y0, y1 = h, h + t
    else:
        b_, a_, t = INN['below'], INN['above'], INN['t']; H = b_ + t + a_
        x = xs2d.grade(allx, lo, hi, hmin, 0.05, allx)
        y = xs2d.grade([b_, b_ + t], 0, H, hmin, 0.03, [b_, b_ + t])
        xc, yc = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2; XC, YC = np.meshgrid(xc, yc); eps = np.full_like(XC, INN['er_above'])
        eps[YC < b_] = INN['er_below']
        y0, y1 = b_, b_ + t
    X, Y = np.meshgrid(x, y)
    gnd = np.zeros_like(X, bool); gnd[0] = True; gnd[-1] = True; gnd[:, 0] = True; gnd[:, -1] = True
    for a, b in grounded: gnd |= xs2d.trap_mask(X, Y, a, b, y0, y1, 0.0)
    conds = [xs2d.trap_mask(X, Y, a, b, y0, y1, 0.0) for a, b in traces]
    return xs2d.cmatrix(x, y, eps, conds, gnd), xs2d.cmatrix(x, y, np.ones_like(eps), conds, gnd)


def pair_z(C, Ca, i=0, j=1):
    c = C[np.ix_([i, j], [i, j])]; ca = Ca[np.ix_([i, j], [i, j])]
    m = xs2d.modes(c, ca)
    L = MU0 * E0 * np.linalg.inv(ca)
    # mode conversion measure: differential drive -> common-mode voltage share from unequal self terms
    zi = 1 / (C0 * math.sqrt(c[0, 0] * ca[0, 0])); zj = 1 / (C0 * math.sqrt(c[1, 1] * ca[1, 1]))
    return dict(zdiff=round(float(m['zdiff']), 2), zcomm=round(float(m['zcomm']), 2), z_leg_a=round(zi, 2), z_leg_b=round(zj, 2), leg_imbalance_pct=round(100 * (zi - zj) / ((zi + zj) / 2), 2))


def phi(C, Ca, f, mm):
    L = MU0 * E0 * np.linalg.inv(Ca); n = len(C); w = 2 * math.pi * f
    M = np.zeros((2 * n, 2 * n), complex); M[:n, n:] = -1j * w * L; M[n:, :n] = -1j * w * C
    return expm(M * mm * 1e-3)


def xtalk(sections, F, agg=(0, 1), vic=(2, 3), R=50.0):
    """sections: [(C, Ca, mm)] in order. Aggressor driven differentially at the near end, every end 50 ohm to ground.
    returns NEXT, FEXT differential-to-differential (ratio to the incident differential wave), arrays over F."""
    n = len(sections[0][0]); nx, fx = [], []
    for f in F:
        P = np.eye(2 * n, dtype=complex)
        for C, Ca, mm in sections: P = phi(C, Ca, f, mm) @ P
        P11, P12, P21, P22 = P[:n, :n], P[:n, n:], P[n:, :n], P[n:, n:]
        Vs = np.zeros(n); Vs[agg[0]], Vs[agg[1]] = 1.0, -1.0
        A = np.block([[np.eye(n), R * np.eye(n)], [P11 - R * P21, P12 - R * P22]]); b = np.r_[Vs, np.zeros(n)]
        s = np.linalg.solve(A, b); V0, I0 = s[:n], s[n:]; Vl = P11 @ V0 + P12 @ I0
        nx.append(abs(V0[vic[0]] - V0[vic[1]])); fx.append(abs(Vl[vic[0]] - Vl[vic[1]]))
    return np.array(nx), np.array(fx)


db = lambda v: 20 * np.log10(np.maximum(v, 1e-12))
res = dict(stackup_rows_sha256=st.get('rows_sha256'), outer=OUT, inner=INN, kernel='stackup/solver/xs2d.py cmatrix (repo); geometry and line solve by the audit lane', evidence_class='CALCULATED (2D quasi-static, lossless line); nothing built or measured')
# 1. check: the published geometries
chk = {}
for name, layer, w, s in (('outer target 0.30/0.17', 'outer', 0.30, 0.17), ('inner target 0.16/0.125', 'inner', 0.16, 0.125), ('outer 0.21/0.11', 'outer', 0.21, 0.11), ('outer 0.15/0.10', 'outer', 0.15, 0.10),
                          ('outer 0.145/0.10', 'outer', 0.145, 0.10), ('outer neck 0.14/0.11', 'outer', 0.14, 0.11), ('outer loose 0.14/0.26', 'outer', 0.14, 0.26), ('inner 0.14/0.10', 'inner', 0.14, 0.10),
                          ('inner 0.125/0.10', 'inner', 0.125, 0.10), ('inner neck 0.11/0.13', 'inner', 0.11, 0.13), ('inner loose 0.11/0.25', 'inner', 0.11, 0.25)):
    C, Ca = solve(layer, [(0, w), (w + s, 2 * w + s)]); chk[name] = pair_z(C, Ca)
res['geometry_check'] = chk
# 2. same-layer grounded neighbour beside one leg
nb = []
for name, layer, w, s, wn in (('outer target', 'outer', 0.30, 0.17, 0.25), ('outer compact 0.15/0.10', 'outer', 0.15, 0.10, 0.25), ('inner target', 'inner', 0.16, 0.125, 0.25)):
    for g in (0.09, 0.125, 0.18, 0.25, 0.40, 0.60):
        C, Ca = solve(layer, [(0, w), (w + s, 2 * w + s)], grounded=[(2 * w + s + g, 2 * w + s + g + wn)])
        r = pair_z(C, Ca); r.update(case=name, neighbour_gap_mm=g, neighbour_w_mm=wn); nb.append(r)
    for g in (0.125, 0.25):
        C, Ca = solve(layer, [(0, w), (w + s, 2 * w + s)], grounded=[(2 * w + s + g, 2 * w + s + g + wn), (-g - wn, -g)])
        r = pair_z(C, Ca); r.update(case=name + ', neighbour on both sides', neighbour_gap_mm=g, neighbour_w_mm=wn); nb.append(r)
res['neighbour'] = nb
# 3. pair-to-pair crosstalk
F = np.linspace(0.05e9, 2.5e9, 50)
def four(layer, w, s, g): return solve(layer, [(0, w), (w + s, 2 * w + s), (2 * w + s + g, 3 * w + s + g), (3 * w + 2 * s + g, 4 * w + 2 * s + g)])
xt = []
def case(name, layer, w, s, secs, note=''):
    S = [four(layer, w, s, g) + (mm,) for g, mm in secs]
    n1, f1 = xtalk(S, F); n2, f2 = xtalk(S[::-1], F); lo = F <= 0.48e9
    xt.append(dict(case=name, layer=layer, geometry='%.3f/%.3f' % (w, s), sections_gap_mm_len_mm=secs, next_worst_db_to_2p5GHz=round(float(max(db(n1).max(), db(n2).max())), 1), fext_worst_db_to_2p5GHz=round(float(max(db(f1).max(), db(f2).max())), 1),
                   next_worst_db_to_0p48GHz=round(float(max(db(n1)[lo].max(), db(n2)[lo].max())), 1), fext_worst_db_to_0p48GHz=round(float(max(db(f1)[lo].max(), db(f2)[lo].max())), 1), note=note))
    print(xt[-1])
case('DS8_HRX beside DS8_HTX, branch method (uniform 19.2 mm at 0.33)', 'outer', 0.30, 0.17, [(0.33, 19.2)])
case('DS8_HRX beside DS8_HTX, measured profile', 'outer', 0.30, 0.17, [(0.33, 17.0), (0.45, 0.55), (0.55, 1.6), (0.65, 1.96)])
case('DS5_HRX beside DS5_HTX, branch method (uniform 46.7 mm at 0.43)', 'outer', 0.30, 0.17, [(0.43, 46.7)])
case('DS5_HRX beside DS5_HTX, measured profile', 'outer', 0.30, 0.17, [(0.325, 19.6), (0.375, 0.55), (0.45, 23.5), (0.55, 3.9), (0.65, 2.3)])
case('DS5_HRX beside DS5_HTX, close part alone (19.6 mm at 0.325)', 'outer', 0.30, 0.17, [(0.325, 19.6)])
case('DS4 beside DS5 (USB2), branch method (uniform 49.7 mm at 0.305)', 'inner', 0.16, 0.125, [(0.305, 49.7)])
case('DS4 beside DS5 (USB2), measured profile', 'inner', 0.16, 0.125, [(0.11, 10.6), (0.14, 8.9), (0.175, 0.5), (0.225, 2.6), (0.275, 1.55), (0.325, 28.2), (0.45, 0.9), (0.6, 1.1)])
case('DS4 beside DS5 (USB2), close part alone (19.5 mm at 0.11..0.14)', 'inner', 0.16, 0.125, [(0.11, 10.6), (0.14, 8.9)])
case('DS4 beside DS5 (USB2), close part drawn at the compact 0.14/0.10 pair', 'inner', 0.14, 0.10, [(0.11, 10.6), (0.14, 8.9)])
case('DS3 (USB2) beside DS3_HRX, measured profile', 'inner', 0.16, 0.125, [(0.275, 2.5), (0.325, 2.0), (0.375, 27.0), (0.45, 2.1)])
case('connector row: J*_TX2 beside J*_RX2, measured profile (worst port)', 'outer', 0.30, 0.17, [(0.12, 0.2), (0.175, 0.45), (0.225, 0.4), (0.275, 0.65), (0.35, 0.7), (0.45, 0.95), (0.55, 1.2), (0.65, 2.35)])
res['crosstalk'] = xt
json.dump(res, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(chk, indent=0)); 
for r in nb: print(r)
