#!/usr/bin/env python3
"""Derived numbers for the stackup change (pure stdlib; CALCULATED). Inputs are other lanes' TOOL results on board 23ebad30:
  bt100fs-defect-hunt/out/hunt_layer_skew.csv, hunt_refplane.csv (Fable defect-hunt lane) and si/results/channels_after.csv (Sonnet coupled-routing lane).
usage: derived.py <hunt_layer_skew.csv> <hunt_refplane.csv> <channels_after.csv> <results_final.json> > derived.json"""
import csv, json, math, sys
skew_csv, ref_csv, chan_csv, res_json = sys.argv[1:5]
R = json.load(open(res_json)); C0 = 299.792458  # mm/ns
def rows(p): return list(csv.DictReader(l for l in open(p) if not l.startswith('#')))
out = {}
# --- propagation delay per layer, old (Rogers, as used by the defect-hunt lane) and new
ee_o = R['outer_nominal_xs2d']['eeff_odd']; ee_i = R['inner_nominal_xs2d']['eeff_odd']
tpd = dict(old_outer=5.53, old_inner=6.27, new_outer=round(math.sqrt(ee_o)/C0*1e3, 3), new_inner=round(math.sqrt(ee_i)/C0*1e3, 3))
out['tpd_ps_per_mm'] = tpd
# --- layer-velocity skew per channel: (outer_P-outer_N)*tpd_o + (inner_P-inner_N)*tpd_i
sk = []
for r in rows(skew_csv):
    do = float(r['outer_P'])-float(r['outer_N']); di = float(r['inner_P'])-float(r['inner_N'])
    old = do*tpd['old_outer']+di*tpd['old_inner']; new = do*tpd['new_outer']+di*tpd['new_inner']
    sk.append(dict(chan=r['chan'], old_ps=round(old, 1), new_ps=round(new, 1), delta_ps=round(new-old, 1), outer_P=r['outer_P'], inner_P=r['inner_P'], outer_N=r['outer_N'], inner_N=r['inner_N']))
sk.sort(key=lambda d: -abs(d['new_ps']))
usb2 = [s for s in sk if not any(t in s['chan'] for t in ('RX', 'TX'))]
ss = [s for s in sk if any(t in s['chan'] for t in ('RX', 'TX'))]
out['skew'] = dict(note='total copper skew between the two legs of a pair from per-layer lengths; vias excluded; USB2 = channels without RX/TX in the name',
                   usb2_worst=usb2[:6], usb2_over_6p9ps_old=sum(abs(s['old_ps']) > 6.9 for s in usb2), usb2_over_6p9ps_new=sum(abs(s['new_ps']) > 6.9 for s in usb2), usb2_n=len(usb2),
                   ss_worst=ss[:4], ss_n=len(ss), ss_max_abs_old=max(abs(s['old_ps']) for s in ss), ss_max_abs_new=max(abs(s['new_ps']) for s in ss))
# --- In5 reference: before, nearest plane (0.101 mm) was split In4 POWER; now nearest (0.102 mm) is In6 GND
rr = rows(ref_csv); f = lambda r, k: float(r.get(k) or 0)
in5 = sum(f(r, 'mm_In5.Cu') for r in rr); nognd = sum(f(r, 'mm_In5_no_GND_In6') for r in rr)
overp = {k[len('mm_In5_over_'):]: round(sum(f(r, k) for r in rr), 1) for k in rr[0] if k.startswith('mm_In5_over_')}
out['in5_reference'] = dict(in5_pair_copper_mm=round(in5, 1), in5_without_GND_copper_on_In6_mm=round(nognd, 1), in5_over_In4_region_mm=overp,
                            share_with_solid_In6_GND_pct=round(100*(1-nognd/in5), 1) if in5 else None)
# --- loss per inch at 2.5 GHz for each candidate on the routed geometry (conductor loss from the Wheeler solve of the chosen stackup)
L = R['conductor_loss_wheeler']; RQ = '1.0'
mats = {  # Dk, Df at ~2-2.5 GHz from out/materials/materials-comparison.csv (sources there)
 'RO4003C/RO4450F (current)': (3.52, 0.0037), 'Isola 370HR (chosen)': (4.04, 0.021), 'Isola 185HR': (4.01, 0.020), 'ITEQ IT-180A': (4.3, 0.015), 'Shengyi S1000-2M (1 GHz)': (4.6, 0.018),
 'Isola FR408HR': (3.68, 0.0092), 'Isola I-Speed': (3.64, 0.0059), 'TUC TU-872 SLK (5 GHz)': (3.9, 0.008), 'Megtron 4 (1 GHz)': (3.8, 0.005), 'Megtron 6 (13 GHz)': (3.62, 0.0046), 'Arlon 85N polyimide (1 MHz)': (4.39, 0.008)}
tab = {}
for m, (dk, df) in mats.items():
    row = {}
    for kind in ('ms', 'sl'):
        l = L['%s 2.5 GHz' % kind]; ac = l['alpha_c_smooth_dB_in']*l['hammerstad_K'][RQ]
        # conductor loss scales ~ 1/Z; Z ~ 1/sqrt(eeff): same copper, other Dk -> scale by sqrt(eeff_m/eeff_chosen)
        if kind == 'sl': ee = dk
        else: ee = 1+(l['eeff_odd']-1)*(dk-1)/(4.04-1)           # same filling factor as the chosen stackup
        ac_m = ac*math.sqrt(ee/l['eeff_odd'])
        q = 1.0 if kind == 'sl' else (ee-1)/(dk-1)*dk/ee
        ad = 2.3116*2.5*df*math.sqrt(ee)*q                     # dB/inch = 8.686*pi*f*sqrt(ee)*tand/c * 0.0254
        row[kind] = dict(cond=round(ac_m, 3), diel=round(ad, 3), total=round(ac_m+ad, 3))
    tab[m] = row
out['loss_dB_per_inch_2p5GHz'] = dict(note='existing routed geometry; conductor: Wheeler incremental inductance on xs2d + Hammerstad roughness Rq 1.0 um (ASSUMED); dielectric: datasheet Df; no glass-weave, via or connector loss', table=tab)
# --- per-channel insertion-loss change vs the Rogers S-parameter cascade (si/sparam.py used tan d 0.004 outer / 0.0034 inner)
lay = {r['chan']: r for r in rows(skew_csv)}
dA_o = tab['Isola 370HR (chosen)']['ms']['diel'] - 2.3116*2.5*0.004*math.sqrt(2.75)*((2.75-1)/(3.52-1)*3.52/2.75)
dA_i = tab['Isola 370HR (chosen)']['sl']['diel'] - 2.3116*2.5*0.0034*math.sqrt(3.53)
ch = []
for r in rows(chan_csv):
    if r['kind'] != 'SuperSpeed' or r['channel'] not in lay: continue
    l = lay[r['channel']]; o = (float(l['outer_P'])+float(l['outer_N']))/2/25.4; i = (float(l['inner_P'])+float(l['inner_N']))/2/25.4
    d = o*dA_o+i*dA_i
    ch.append(dict(channel=r['channel'], length_mm=float(r['length_mm']), rogers_sdd21_dB=float(r['sdd21_db']), added_dielectric_loss_dB=round(d, 2), fr4_sdd21_est_dB=round(float(r['sdd21_db'])-d, 2)))
ch.sort(key=lambda c: c['fr4_sdd21_est_dB'])
out['ss_channel_loss_2p5GHz'] = dict(added_dB_per_inch=dict(outer=round(dA_o, 3), inner=round(dA_i, 3)), n=len(ch), worst=ch[:6],
    note='rogers_sdd21 = SIMULATED cascade from si/results/channels_after.csv (board 23ebad30, Rogers stackup); FR-4 estimate adds only the dielectric-loss difference (CALCULATED); impedance and delay changes not re-cascaded')
# --- plated-through-hole barrel strain and fatigue life, IPC-TR-579 (Engelmaier) model
def pth(dT, az, h=1.6, d=0.2, t=0.020, EE=3.5e9, ECu=82.7e9, EpCu=0.69e9, Sy=172e6, Su=276e6, Df=0.30, Kd=1.0, aCu=17e-6):
    AE = math.pi/4*((h+d)**2-d**2); AC = math.pi/4*(d**2-(d-2*t)**2)
    mis = (az-aCu)*dT
    s = mis*AE*EE*ECu/(AE*EE+AC*ECu)
    if s > Sy:
        s = (mis+Sy*(ECu-EpCu)/(ECu*EpCu))*AE*EE*EpCu/(AE*EE+AC*EpCu); de = Sy/ECu+(s-Sy)/EpCu
    else: de = s/ECu
    de *= Kd
    g = lambda N: N**-0.6*Df**0.75+0.9*Su/ECu*(math.exp(Df)/0.36)**(0.1785*math.log10(1e5/N))-de
    lo, hi = 1.0, 1e9
    if g(hi) > 0: return dict(stress_MPa=round(s/1e6), strain_pct=round(de*100, 3), Nf='>1e9')
    for _ in range(200):
        mid = math.sqrt(lo*hi)
        if g(mid) > 0: lo = mid
        else: hi = mid
    return dict(stress_MPa=round(s/1e6), strain_pct=round(de*100, 3), Nf=int(float('%.2g' % lo)))
cases = {}
for name, dT, az in (('0..+125 C operating (owner-confirmed floor), 370HR z-CTE 45 ppm/C', 125, 45e-6), ('-40..+125 C, 370HR z-CTE 45 ppm/C', 165, 45e-6), ('-40..+125 C, generic FR-4 z-CTE 70 ppm/C', 165, 70e-6), ('-40..+125 C, RO4003C 46 ppm/C', 165, 46e-6),
                     ('-55..+125 C, 370HR', 180, 45e-6), ('-173..+127 C lunar surface unheated, 370HR 45 ppm/C (CTE at cryo not published)', 300, 45e-6)):
    cases[name] = {('Kd=%.1f, plating %d um' % (kd, t*1e3)): pth(dT, az, t=t, Kd=kd) for kd in (1.0, 2.5) for t in (0.020, 0.025)}
out['pth_fatigue_ipc_tr_579'] = dict(cases=cases, geometry='0.2 mm drill, 1.6 mm board (8:1)', constants='EE 3.5 GPa, ECu 82.7 GPa, E\'Cu 0.69 GPa, Sy 172 MPa, Su 276 MPa, Df 0.30, aCu 17 ppm/C: UNVERIFIED-FROM-MEMORY (IPC-TR-579 typical values); Kd = strain concentration 1.0 (ideal barrel) / 2.5 (model lower bound for quality factor effects)',
    caveat='model validated for 0.25-0.5 mm holes; published accuracy 50-200 %; fatigue equation constants from Brillhart et al. (IPC 2002) per out/evidence/EVIDENCE.md; no coupon data -> life is CALCULATED, cycles-to-failure UNMEASURED')
# --- ADDENDUM-blaze-decisions-20261226: board growth for screw-lock connectors, 150x140 -> ~150x182 mm (cost sensitivity only; board not changed)
def per_panel(w, h, PW=420.0, PH=570.0, gap=5.0):   # usable area of an 18 x 24 in panel and routing gap: ASSUMED
    f = lambda a, b: int((PW+gap)//(a+gap))*int((PH+gap)//(b+gap))
    return max(f(w, h), f(h, w))
a0, a1 = 150*140/100.0, 150*182/100.0
est = {'high-Tg FR-4 (this stackup)': (50, 110, 18, 35), 'all-Rogers (previous)': (230, 660, 80, 210)}
out['screw_lock_board_growth'] = dict(area_cm2=dict(clamp_150x140=a0, screw_lock_150x182=a1, ratio=round(a1/a0, 2)),
    boards_per_18x24_panel=dict(clamp_150x140=per_panel(150, 140), screw_lock_150x182=per_panel(150, 182), assumption='usable 420 x 570 mm, 5 mm gap'),
    per_board_usd_area_scaled={k: dict(qty_5_10=[round(v[0]*a1/a0), round(v[1]*a1/a0)], qty_100=[round(v[2]*a1/a0), round(v[3]*a1/a0)]) for k, v in est.items()},
    note='ESTIMATE: prototype prices scale with area (+30 %); at panel quantity the count per panel decides')
json.dump(out, sys.stdout, indent=1)
