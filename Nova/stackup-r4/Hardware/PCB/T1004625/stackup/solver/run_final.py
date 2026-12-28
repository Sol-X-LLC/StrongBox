#!/usr/bin/env python3
"""Impedance / sensitivity / loss run for the chosen 8L high-Tg FR-4 stackup. CALCULATED (2D quasi-static), not measured.
Primary: xs2d.py (bt100fs-si-solver lane, Fable; finite volume, full cross-section, Gauss charge).
Second : fd2d_ref.py (= repo si/fd2d.py, Sonnet lane; finite difference, half domain + symmetry wall, energy).
Third  : atlc 4.6.1 (if installed), bitmap finite difference. Closed form (Cohn) only for validation."""
import json, sys, time, math, shutil
import numpy as np
from scipy.special import ellipk
from scipy.optimize import brentq
import xs2d as X, stack_params as P
import fd2d_ref as F
R = {}; t0 = time.time()
def put(k, v):
    R[k] = v; print(k, json.dumps(v), f"[{time.time()-t0:.0f}s]", flush=True)
    json.dump(R, open('results_final.json', 'w'), indent=1)
r2 = lambda v: round(float(v), 2)
r3 = lambda d: {k: round(float(v), 3) for k, v in d.items()}

def ms(w=P.W_O, s=P.S_O, hmin=0.001, **k):
    a = dict(h=P.H_O, t=P.T_O, er=P.ER_O, tm=P.TM, erm=P.ERM); a.update(k)
    return X.microstrip(w, s, hmin=hmin, **a)
def sl(w=P.W_I, s=P.S_I, hmin=0.001, **k):
    a = dict(below=P.NEAR, above=P.FAR, t=P.T_I, er_below=P.ER_NEAR, er_above=P.ER_FAR); a.update(k)
    return X.stripline(w, s, hmin=hmin, **a)
zm = lambda **k: r2(ms(**k)['zdiff']); zs = lambda **k: r2(sl(**k)['zdiff'])

# 1 validation against the exact zero-thickness centred coupled stripline (Cohn)
def cohn(w, s, b, er):
    ko = np.tanh(np.pi*w/(2*b))/np.tanh(np.pi*(w+s)/(2*b)); ke = np.tanh(np.pi*w/(2*b))*np.tanh(np.pi*(w+s)/(2*b))
    return (30*np.pi/np.sqrt(er)*ellipk(1-ko*ko)/ellipk(ko*ko), 30*np.pi/np.sqrt(er)*ellipk(1-ke*ke)/ellipk(ke*ke))
val = []
for w, s in ((0.11, 0.13), (0.15, 0.10)):
    zo, ze = cohn(w, s, 0.4, 4.04)
    m = X.stripline(w, s, below=0.2, above=0.2-1e-4, t=1e-4, er_below=4.04, er_above=4.04, hmin=0.0005)
    val.append(dict(w=w, s=s, exact_zdiff=r2(2*zo), xs2d_zdiff=r2(m['zdiff']), err_pct=r2(100*(m['zdiff']/(2*zo)-1)), exact_zeven=r2(ze), xs2d_zeven=r2(m['zeven'])))
put('validation_cohn_exact', val)

# 2 nominal, existing routed geometry on the new stackup: three methods
put('outer_nominal_xs2d', {**X.rich(lambda h: ms(hmin=h)), **r3(ms())})
put('inner_nominal_xs2d', {**X.rich(lambda h: sl(hmin=h)), **r3(sl())})
fo = [F.microstrip(P.W_O, P.S_O, h, h=P.H_O, t=P.T_O, er=P.ER_O, mask=True, tm=P.TM, erm=P.ERM) for h in (0.002, 0.001, 0.0005)]
fi = [F.stripline(P.W_I, P.S_I, h, below=P.NEAR, above=P.FAR, t=P.T_I, er1=P.ER_NEAR, er2=P.ER_FAR) for h in (0.002, 0.001, 0.0005)]
put('outer_nominal_fd2d', dict(zdiff_levels=[r2(a) for a, _ in fo], eeff=[r2(b) for _, b in fo]))
put('inner_nominal_fd2d', dict(zdiff_levels=[r2(a) for a, _ in fi], eeff=[r2(b) for _, b in fi]))
import os
if shutil.which('atlc') and os.environ.get('ATLC'):
    import stack as S, atlc_lib_ref as A
    S.MS_H, S.T_OUT, S.ER_CORE, S.ER_MASK, S.T_MASK = P.H_O, P.T_O, P.ER_O, P.ERM, P.TM
    S.SL_BELOW, S.SL_ABOVE, S.T_IN, S.ER_PLY = P.NEAR, P.FAR, P.T_I, P.ER_FAR; A.ER_CORE_SL = P.ER_NEAR
    put('atlc', dict(outer=[A.run('ms', P.W_O, P.S_O, px) for px in (0.002, 0.001)], inner=[A.run('sl', P.W_I, P.S_I, px) for px in (0.002, 0.001)]))
else:
    put('atlc', 'run separately: atlc_run.py -> results_atlc.json')

# 3 sensitivities (1 um mesh; compare with the 1 um nominal)
put('outer_sens', {
 'nominal': zm(), 'Dk -0.2 (3.84)': zm(er=3.84), 'Dk +0.2 (4.24)': zm(er=4.24), 'Dk 4.4 (S1000-2M / IT-180A class at 1 GHz)': zm(er=4.4),
 'h -10% (0.114)': zm(h=0.114), 'h +10% (0.140)': zm(h=0.140), 'h 0.119 (2116 52% RC alt)': zm(h=0.119, er=4.12),
 'w -10% (0.126/0.124)': zm(w=0.126, s=0.124), 'w +10% (0.154/0.096)': zm(w=0.154, s=0.096), 'w -0.02 (0.12/0.13)': zm(w=0.12, s=0.13), 'w +0.02 (0.16/0.09)': zm(w=0.16, s=0.09),
 't 0.033': zm(t=0.033), 't 0.035 (prior model)': zm(t=0.035), 't 0.050': zm(t=0.050),
 'trapezoid 5 um/side': zm(etch=0.005), 'trapezoid 10 um/side': zm(etch=0.010),
 'mask 10 um': zm(tm=0.010), 'mask 30 um': zm(tm=0.030), 'mask 20 um, gap filled': zm(mask_between=True), 'no mask': zm(tm=0.0), 'mask Dk 3.3': zm(erm=3.3), 'mask Dk 4.0': zm(erm=4.0),
 'corner low: Dk+0.2, h-10%, w+10%, t50, mask30 gapfill': zm(er=4.24, h=0.114, w=0.154, s=0.096, t=0.050, tm=0.030, mask_between=True),
 'corner high: Dk-0.2, h+10%, w-10%, t33, mask10, trap10': zm(er=3.84, h=0.140, w=0.126, s=0.124, t=0.033, tm=0.010, etch=0.010),
 'RSS inputs': 'see STACKUP.md'})
put('inner_sens', {
 'nominal': zs(), 'Dk -0.2 both': zs(er_below=P.ER_NEAR-0.2, er_above=P.ER_FAR-0.2), 'Dk +0.2 both': zs(er_below=P.ER_NEAR+0.2, er_above=P.ER_FAR+0.2),
 'Dk 4.4 both (S1000-2M / IT-180A class)': zs(er_below=4.4, er_above=4.4), 'core Dk 4.23 (1x2116 47% RC core)': zs(er_below=4.23),
 'near core -10% (0.092)': zs(below=0.092), 'near core +10% (0.112)': zs(below=0.112), 'near 0.114 (0.0045 in core, Dk 4.14)': zs(below=0.114, er_below=4.14), 'near 0.127 (0.005 in core, Dk 4.08)': zs(below=0.127, er_below=4.08),
 'far -10% (0.220)': zs(above=0.220), 'far +10% (0.270)': zs(above=0.270),
 'w -10% (0.099/0.141)': zs(w=0.099, s=0.141), 'w +10% (0.121/0.119)': zs(w=0.121, s=0.119), 'w -0.02 (0.09/0.15)': zs(w=0.09, s=0.15), 'w +0.02 (0.13/0.11)': zs(w=0.13, s=0.11),
 't 0.015': zs(t=0.015), 't 0.030 (1 oz)': zs(t=0.030), 'trapezoid 5 um/side': zs(etch=0.005),
 'corner low: Dk+0.2, near-10%, far-10%, w+10%': zs(er_below=P.ER_NEAR+0.2, er_above=P.ER_FAR+0.2, below=0.092, above=0.220, w=0.121, s=0.119),
 'corner high: Dk-0.2, near+10%, far+10%, w-10%, trap5': zs(er_below=P.ER_NEAR-0.2, er_above=P.ER_FAR-0.2, below=0.112, above=0.270, w=0.099, s=0.141, etch=0.005)})

# 4 design table: width at the routed pitch that gives exactly 90 ohm; single-ended lines
wo = brentq(lambda w: ms(w=w, s=P.W_O+P.S_O-w)['zdiff']-90, 0.09, 0.20, xtol=2e-4)
wi = brentq(lambda w: sl(w=w, s=P.W_I+P.S_I-w)['zdiff']-90, 0.07, 0.16, xtol=2e-4)
se = {}
for name, f in (('outer', lambda w: ms(w=w, single=True)), ('inner', lambda w: sl(w=w, single=True))):
    se[name] = {'z_se at w=%.2f' % w: r2(f(w)['z_se']) for w in (0.10, 0.11, 0.14, 0.25)}
    se[name]['w for 50 ohm'] = round(brentq(lambda w: f(w)['z_se']-50, 0.05, 0.6, xtol=2e-4), 3)
    se[name]['eeff at 50 ohm'] = r2(f(se[name]['w for 50 ohm'])['eeff_se'])
put('design_table', dict(outer_90=dict(pitch=P.W_O+P.S_O, w=round(wo, 3), gap=round(P.W_O+P.S_O-wo, 3)), inner_90=dict(pitch=P.W_I+P.S_I, w=round(wi, 3), gap=round(P.W_I+P.S_I-wi, 3)), single_ended=se))

# 5 every routed geometry family on the new stackup (mode table) - same family list as the Rogers run (xs_results.json)
fam = {}
for name, f in (('outer 0.14/0.11', lambda: ms()), ('outer 0.14/0.26', lambda: ms(s=0.26)), ('outer 0.14/0.50', lambda: ms(s=0.50)), ('outer 0.14/1.0', lambda: ms(s=1.0)),
                ('outer 0.10/0.11', lambda: ms(w=0.10)), ('outer 0.10/1.0', lambda: ms(w=0.10, s=1.0)),
                ('inner 0.11/0.13', lambda: sl()), ('inner 0.11/1.0', lambda: sl(s=1.0)), ('inner 0.10/0.10', lambda: sl(w=0.10, s=0.10)), ('inner 0.10/0.11', lambda: sl(w=0.10, s=0.11)),
                ('inner 0.10/1.0', lambda: sl(w=0.10, s=1.0)), ('inner 0.14/1.0', lambda: sl(w=0.14, s=1.0)), ('inner 0.15/0.14', lambda: sl(w=0.15, s=0.14)), ('inner 0.15/1.0', lambda: sl(w=0.15, s=1.0))):
    fam[name] = r3(f())
put('families_new_stackup', fam)

# 6 In5 pair over a slot in the In4 POWER layer - now the FAR plane (0.245 mm above the trace); beyond it the 0.406 core and solid In3
slot = {'no slot': zs(hmin=0.002)}
for ws in (0.2, 0.5, 1.0, 2.0, 6.0):
    m = X.stripline(P.W_I, P.S_I, below=P.NEAR, above=P.FAR, t=P.T_I, er_below=P.ER_NEAR, er_above=P.ER_FAR, slot=(-ws/2, ws/2), slot_cover=(P.CORE_C, P.ER_C), hmin=0.002)
    slot['slot %.1f mm centred' % ws] = dict(zdiff=r2(m['zdiff']), zcomm=r2(m['zcomm']))
m = X.stripline(P.W_I, P.S_I, below=P.NEAR, above=P.FAR, t=P.T_I, er_below=P.ER_NEAR, er_above=P.ER_FAR, slot=(0, 6.0), slot_cover=(P.CORE_C, P.ER_C), hmin=0.002)
slot['far-plane edge at pair centre'] = dict(zdiff=r2(m['zdiff']), zcomm=r2(m['zcomm']))
put('in5_over_in4_split_far_plane', slot)

# 7 conductor loss by Wheeler's incremental-inductance rule on the air-filled solve, + dielectric loss
MU0 = 4e-7*math.pi; RHO = 1.72e-8; C0 = X.C0
def wheeler(kind, d=0.002, hmin=0.0005):
    if kind == 'ms':
        f = lambda dd: X.microstrip(P.W_O-2*dd, P.S_O+2*dd, h=P.H_O+2*dd, t=P.T_O-2*dd, er=1.0, tm=0.0, hmin=hmin)
    else:
        f = lambda dd: X.stripline(P.W_I-2*dd, P.S_I+2*dd, below=P.NEAR+2*dd, above=P.FAR+2*dd, t=P.T_I-2*dd, er_below=1.0, er_above=1.0, hmin=hmin)
    L0 = f(0)['zodd']/C0; L1 = f(d)['zodd']/C0            # air-filled: L = Z/c  (H/m, odd mode per trace)
    return (L1-L0)/d*1e3/MU0                               # sum dL/dn / mu0  [1/m]
loss = {}
for kind, z, ee in (('ms', ms()['zodd'], ms()['eeff_odd']), ('sl', sl()['zodd'], sl()['eeff_odd'])):
    g = wheeler(kind)
    for fg in (2.5, 5.0):
        rs = math.sqrt(math.pi*fg*1e9*MU0*RHO); delta = math.sqrt(RHO/(math.pi*fg*1e9*MU0))*1e6
        ac = rs*g/(2*z)*8.686*0.0254                       # dB/inch, smooth copper
        kr = {rq: 1+2/math.pi*math.atan(1.4*(rq/delta)**2) for rq in (0.5, 1.0, 2.0)}
        loss['%s %.1f GHz' % (kind, fg)] = dict(zodd=r2(z), eeff_odd=r2(ee), rs_ohm_sq=round(rs, 5), skin_um=r2(delta), alpha_c_smooth_dB_in=round(ac, 3),
                                              hammerstad_K={str(k): round(v, 3) for k, v in kr.items()}, R_ohm_m_smooth=r2(rs*g))
put('conductor_loss_wheeler', loss)
put('done', dict(seconds=round(time.time()-t0)))
