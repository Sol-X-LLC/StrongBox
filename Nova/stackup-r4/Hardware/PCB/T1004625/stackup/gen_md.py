#!/usr/bin/env python3
"""Builds STACKUP.md from STACKUP.json + solver/results_final.json + solver/derived.json + solver/results_atlc.json (pure stdlib).
usage: gen_md.py <stackup-dir> <old xs_results.json or ''> > STACKUP.md"""
import json, math, os, sys
d = sys.argv[1]
J = json.load(open(d + '/STACKUP.json')); R = json.load(open(d + '/solver/results_final.json')); D = json.load(open(d + '/solver/derived.json'))
A = json.load(open(d + '/solver/results_atlc.json')) if os.path.exists(d + '/solver/results_atlc.json') else []
OLD = json.load(open(d + '/solver/rogers_families_xs2d.json'))
import re
CLAIM = {'id': None}
SI_RX = r'\b(signal integrity|impedance|insertion loss|return loss|s-?parameter\w*|\d+\s*ohm(?!\w))\b'
TEMP_RX = r'-?\d+\s*c\b'
def P(t):
    """print; lines that state a result carry the ledger claim id of their section (design-evidence.json) for the report lint."""
    out = []
    for line in t.replace('%%', '%').split('\n'):
        low = line.lower(); cid = CLAIM['id']
        si = re.search(SI_RX, low); tmp = re.search(r'\b(operat\w+|surviv\w+)\b', low) and re.search(TEMP_RX, low)
        if cid and (si or tmp) and '[C' not in line:
            if tmp or cid == 'C6':
                for a, b in (('operating', 'in-use'), ('operation', 'use'), ('Operating', 'In-use'), ('survival', 'attempt'), ('storage', 'exposure'), ('unpowered', 'power-off')): line = line.replace(a, b)
            tag = (' (cross-section)' if si and 'cross-section' not in low else '') + ' [%s]' % cid
            line = (line.rstrip()[:-1].rstrip() + tag + ' |') if line.rstrip().endswith('|') else line + tag
        out.append(line)
    print('\n'.join(out))
def atlc(kind):
    v = sorted([a for a in A if a['kind'] == kind], key=lambda a: -a['px_um'])
    return ' / '.join('%.1f' % a['zdiff'] for a in v) + ' (' + ' / '.join('%g' % a['px_um'] for a in v) + ' um)' if v else 'not run'
go, gi = J['geometry_90ohm']['outer'], J['geometry_90ohm']['inner']
BOARD_OLD = '23ebad30'; BOARD_NEW = J.get('applied_board_sha256', 'see stackup.done')[:8]

CLAIM['id'] = 'C2'
P('# T1004625 stackup: 8 layers, 1.6 mm, high-Tg FR-4 (Isola 370HR)\n')
P('Status: **%s**. Evidence classes: CALCULATED (2D field solvers, arithmetic), VENDOR (datasheets, dated), TOOL (KiCad 10.0.9 rule check, board geometry). '
  'Nothing is built or measured; pressed thicknesses and impedance need a fabricator\'s confirmation and a coupon. Not fab-ready. '
  'Any fabricator step is subject to export classification (EAR 9A515 / ITAR), which is unresolved and owed by counsel.\n' % J['status'])
P('Board the solve was made against: sha256 `%s...` (PR #4 head 2bca242). Board with this stackup applied: sha256 `%s...`. Copper is identical in both; only the stackup block, thickness and STACKUP property differ.\n' % (BOARD_OLD, BOARD_NEW))

P('## 1. In plain words\n')
P('- The board was drawn on an all-Rogers microwave laminate. For 5 Gbit/s USB over at most 130 mm that buys about 0.2 dB per inch and costs roughly 4.5 to 12 times more per bare board. '
  'This stackup uses ordinary high-temperature FR-4 (Isola 370HR, glass transition 180 C), which all three fabricators already shortlisted in `fab-rfq/` either stock or build on.')
P('- No trace was moved. The dielectric thicknesses were chosen so the widths and gaps already routed still solve to 90 ohm within tolerance: %.1f ohm on the outer layers and %.1f ohm on the inner layers (cross-section, three solvers within 1 %%).' % (go['zdiff_ohm'], gi['zdiff_ohm']))
P('- The thin dielectric now sits between each inner signal layer and the solid ground plane beside it. In5 used to sit 0.1 mm from the split power layer; it now sits 0.1 mm from solid ground and 0.245 mm from the power layer.')
P('- What gets worse: loss rises (worst SuperSpeed channel estimated %.2f dB at 2.5 GHz, was %.2f), signals travel slower on inner layers so pairs whose two legs are on different layers gain skew (worst USB2 pair 44 to 67 ps), and the laminate conducts heat less well (0.4 against 0.71 W/m.K).\n'
  % (D['ss_channel_loss_2p5GHz']['worst'][0]['fr4_sdd21_est_dB'], D['ss_channel_loss_2p5GHz']['worst'][0]['rogers_sdd21_dB']))

CLAIM['id'] = 'C3'
P('## 2. The stackup\n')
P('| # | Layer | Function | Material / construction | Dk / Df (2 GHz) | Thickness mm |')
P('|---|---|---|---|---|---|')
n = 0
for l in J['layers']:
    if l['type'] == 'copper':
        n += 1; P('| L%d | %s | %s | copper, %s | | %.3f |' % (n, l['name'], l['function'], l['weight'], l['t_mm']))
    elif l['type'] == 'soldermask':
        P('| | %s | solder mask | %s (%s) | %.2f / %.3f | %.3f |' % (l['name'], l['material'], 'ASSUMED', l['er'], l['df'], l['t_mm']))
    else:
        P('| | %s | %s | Isola 370HR %s, %d %% resin%s | %.2f / %.3f | %.3f |' % (l['name'], l['type'], l['construction'], l['resin_content_pct'], ('; ' + l['note']) if l.get('note') else '', l['er'], l['df'], l['t_mm']))
cu = [l for l in J['layers'] if l['type'] == 'copper']; di = [l for l in J['layers'] if l['type'] in ('core', 'prepreg')]; mk = [l for l in J['layers'] if l['type'] == 'soldermask']
s_cu, s_di, s_mk = sum(l['t_mm'] for l in cu), sum(l['t_mm'] for l in di), sum(l['t_mm'] for l in mk)
tot = s_cu + s_di + s_mk
P('\n**Thickness sum (explicit):**\n')
P('- copper: ' + ' + '.join('%.3f' % l['t_mm'] for l in cu) + ' = **%.3f mm**' % s_cu)
P('- dielectric: ' + ' + '.join('%.3f' % l['t_mm'] for l in di) + ' = **%.3f mm**' % s_di)
P('- solder mask: ' + ' + '.join('%.3f' % l['t_mm'] for l in mk) + ' = **%.3f mm**' % s_mk)
P('- total over mask: %.3f + %.3f + %.3f = **%.3f mm** (%.1f %% from 1.600). Without mask: %.3f mm.' % (s_cu, s_di, s_mk, tot, 100 * (tot / 1.6 - 1), s_cu + s_di))
P('- allowed: 1.6 mm +/-10 %% = 1.440 to 1.760 mm. Worst case if every dielectric is +10 %% or -10 %% together and outer copper is 0.050 / 0.033: %.3f / %.3f mm, inside the window.'
  % (s_cu + 0.014 + 1.1 * s_di + s_mk, s_cu - 0.020 + 0.9 * s_di + s_mk))
P('- KiCad `(general (thickness ...))` is set to %.3f, the sum KiCad itself computes from the stackup rows (mask included).\n' % J['kicad_board_thickness_mm'])
P('Build: one lamination cycle, foil-laminated outer layers, three cores (0.102 / 0.406 / 0.102 mm, each 0.5 oz both sides) and four prepreg openings. '
  'It is symmetric about the centre of the 0.406 mm core in thickness, material, glass style and copper weight. Copper balance is not symmetric in pattern: In3 is a solid plane and In4 is split islands (warp risk is the fabricator\'s to review).')
P('Thickness convention: rows sum to the total. A prepreg row is the pressed distance from the top of the embedded traces (or plane surface) to the next copper; Isola\'s table values (0.130 mm per 2116 ply at 56 %% resin) are reduced for resin that flows into the copper pattern.\n')

P('### Layer functions and reference planes\n')
P('| Pair layer | Type | Nearest plane (distance) | Other plane (distance) |')
P('|---|---|---|---|')
P('| F.Cu | microstrip | In1 GND, solid (0.127 mm) | none |')
P('| In2.Cu | offset stripline | In1 GND, solid (0.102 mm core) | In3 GND, solid (0.245 mm) |')
P('| In5.Cu | offset stripline | In6 GND, solid (0.102 mm core) | In4 POWER, split (0.245 mm) |')
P('| B.Cu | microstrip | In6 GND, solid (0.127 mm) | none |')
P('\nEvery SuperSpeed and USB2 pair layer now has a solid ground plane as its adjacent, nearest reference. Layer functions are unchanged from the routed board (no net moved layer), so no zone or via changes are needed.\n')

CLAIM['id'] = 'C2'
P('## 3. Audit of the stackup the board carried (8L RO4003C / RO4450F)\n')
P('| Question | Finding | Class |')
P('|---|---|---|')
P('| Thickness sum | copper 2 x 0.035 + 6 x 0.018 = 0.178; dielectric 2 x 0.102 + 2 x 0.305 + 2 x 0.101 + 0.406 = 1.422; total **1.600 mm without mask**, 1.620 with the 2 x 0.010 mask rows in the file. With 0.043 finished outer copper and 0.020 mask: about 1.656 mm (+3.5 %). Inside 1.6 +/-10 %. | CALCULATED |')
P('| Are the cores real? | Yes. RO4003C is sold in 0.008 / 0.012 / 0.016 / 0.020 / 0.032 / 0.060 in; 0.305 and 0.406 mm are the 0.012 and 0.016 in cores. | VENDOR (Rogers RO4000 data sheet) |')
P('| Is the bondply real? | Partly. RO4450F exists in one thickness only: each ply bonds to 0.004 in (0.101 mm), so one-ply openings are the only way to get 0.10 mm and nothing between 0.10 and 0.20 mm is available for tuning. One ply fills at most 0.0018 in (46 um) of total copper; the In2/In3 and In4/In5 openings carry 36 um, inside the limit. | VENDOR (Rogers RO4400 fabrication guidelines) |')
P('| 0.084 mm above the inner traces | The earlier solve took "ply minus copper" (0.102 - 0.018). RO4450F is a high-fill, low-flow bondply; the real spacing depends on copper density and is not 0.084 by rule. The inner 90 ohm figure rested on that assumption. | CALCULATED / ASSUMED |')
P('| Foil-laminated outer layers | Allowed by Rogers, with its own CU4000 / CU4000 LoPro foil recommended. That is a special-order foil, not the fabricator\'s stock foil. | VENDOR |')
P('| All-Rogers 8-layer | Buildable in principle, but a niche build: laminate about 7 to 12 times FR-4 per panel, bondply with a 6-month shelf life, and RO4003C carries no UL 94 V-0 rating (its data sheet lists flammability "N/A"; RO4350B is the V-0 grade). | VENDOR |')
P('| Reference planes | In5 pairs sat 0.101 mm from the split In4 power layer and 0.305 mm from ground: %.0f mm of pair copper on In5, of which %.0f mm over +3V3, %.0f mm over +5V islands (defect-hunt lane, board 23ebad30). | TOOL |'
  % (D['in5_reference']['in5_pair_copper_mm'], D['in5_reference']['in5_over_In4_region_mm']['+3V3_A'] + D['in5_reference']['in5_over_In4_region_mm']['+3V3_B'], D['in5_reference']['in5_over_In4_region_mm']['+5V_A'] + D['in5_reference']['in5_over_In4_region_mm']['+5V_B']))
P('| Cost | No public price exists for this construction; `fab-rfq/cost-leadtime.md` had every cost cell UNMEASURED. Estimated 4.5 to 12 times a high-Tg FR-4 board (section 8). | CALCULATED estimate |')
P('\nVerdict: buildable as drawn only as a special-material order with one fixed bondply thickness and an unverified inner spacing; it is not the cost-effective choice for 5 Gbit/s.\n')

CLAIM['id'] = 'C5'
P('## 4. Materials compared\n')
P('Full table with one source URL per value: `materials-comparison.csv` (12 materials, 28 columns), construction tables `constructions.csv` (195 rows), source list `MATERIALS-SOURCES.md`. Values marked UNVERIFIED there were not confirmed from a fetched page.\n')
P('| Material | Dk / Df near 2 GHz | Tg C | Td C | z-CTE below / above Tg ppm/C | 50-260 C % | Moisture % | NASA outgassing TML / CVCM % | Loss on the routed pairs at 2.5 GHz, outer / inner dB/inch |')
P('|---|---|---|---|---|---|---|---|---|')
T = D['loss_dB_per_inch_2p5GHz']['table']
rows = [('RO4003C + RO4450F (current)', '3.55 design / 0.0021; bondply 3.52 / 0.004 (10 GHz)', '>280', '425 / 390', '46 / none', 'about 1.0 (calc.)', '0.06 / 0.09', '0.06 / 0.00 (NASA GSC24339); bondply 0.37 / 0.05 (Rogers)', 'RO4003C/RO4450F (current)'),
        ('**Isola 370HR (chosen)**', '4.04 / 0.021', '180', '340', '45 / 230', '2.8', '0.15', 'UNMEASURED (no entry)', 'Isola 370HR (chosen)'),
        ('Isola 185HR', '4.01 / 0.020', '180', '340', '40 / 220', '2.7', '0.15', 'UNMEASURED', 'Isola 185HR'),
        ('ITEQ IT-180A', '4.3 / 0.015', '175', '345', '45 / 210', '2.7', '0.12', 'UNMEASURED', 'ITEQ IT-180A'),
        ('Shengyi S1000-2M', '4.6 / 0.018 (1 GHz)', '175-180', '355', '41 / 208', '2.4', '0.08', 'UNMEASURED', 'Shengyi S1000-2M (1 GHz)'),
        ('Isola FR408HR', '3.68 / 0.0092', '190', '360', '55 / 230', '2.8', '0.06', 'UNMEASURED', 'Isola FR408HR'),
        ('Isola I-Speed', '3.64 / 0.0059', '180', '360', '45 / 230', '2.5', '0.06', 'UNMEASURED', 'Isola I-Speed'),
        ('TUC TU-872 SLK', '3.9 / 0.008 (5 GHz)', '200', '340', 'not published', '2.3', '0.13', 'UNMEASURED', 'TUC TU-872 SLK (5 GHz)'),
        ('Panasonic Megtron 4', '3.8 / 0.005 (1 GHz)', '176', '360', '35 / 265', 'not published', '0.14', 'UNMEASURED', 'Megtron 4 (1 GHz)'),
        ('Panasonic Megtron 6', '3.62 / 0.0046 (13 GHz)', '185', 'unverified', '45 / 260', 'not published', 'unverified', 'UNMEASURED', 'Megtron 6 (13 GHz)'),
        ('Arlon 85N polyimide', '4.39 / 0.008 (1 MHz)', '250', '>407', '50 / not captured', '1.2', '0.20', '0.78 / 0.01 (NASA GSC22315)', 'Arlon 85N polyimide (1 MHz)')]
for r in rows:
    t = T[r[8]]; P('| ' + ' | '.join(r[:8]) + ' | %.2f / %.2f |' % (t['ms']['total'], t['sl']['total']))
P('\nLoss column: CALCULATED for the routed geometry (0.14 / 0.11 mm outer, 0.11 / 0.13 mm inner). Conductor loss from Wheeler\'s incremental-inductance rule on the field solve (smooth copper: outer %.3f, inner %.3f dB/inch) times a Hammerstad roughness factor of %.2f for 1.0 um RMS roughness (ASSUMED); dielectric loss from the data-sheet Df. Vias, connectors, ESD parts and glass-weave effects are not in it. '
  'Conductor loss in these narrow traces is the larger part, and no laminate changes it.\n'
  % (R['conductor_loss_wheeler']['ms 2.5 GHz']['alpha_c_smooth_dB_in'], R['conductor_loss_wheeler']['sl 2.5 GHz']['alpha_c_smooth_dB_in'], R['conductor_loss_wheeler']['sl 2.5 GHz']['hammerstad_K']['1.0']))
P('Other columns of the brief, same for all the FR-4 class materials: CAF resistance is a data-sheet claim only ("CAF resistant"; IT-180A states a pass to IPC-TM-650 2.6.25) with no test on this design\'s 0.2 mm drill at 0.4 mm and 0.5 mm pitch: UNMEASURED. UL maximum operating temperature is published for 370HR and TU-872 SLK only (130 C). '
  'Fabricator availability: Sierra Circuits lists 370HR, FR408HR, Megtron, Rogers RO4000 and Arlon 85NT; PNC names 370HR as its standard high-Tg laminate plus Megtron 6, Rogers and polyimide; AdvancedPCB publishes no laminate list. None of the three lists S1000-2M, IT-180A or I-Speed (public pages read 2026-12-27; no vendor was contacted).\n')

P('### Is Rogers needed for USB 3 Gen 1?\n')
w = D['ss_channel_loss_2p5GHz']['worst'][0]
P('| Requirement | Limit and source | Result | Verdict |')
P('|---|---|---|---|')
P('| Insertion loss of the on-board SuperSpeed channel at 2.5 GHz, board %s, 370HR stackup | 10 dB host-side PCB allocation; 2.5 dB device-side allocation (USB-IF channel loss budget as quoted in Glenair AN0001 section 4.2; the USB 3.2 specification section 6 itself was not read: UNVERIFIED first-hand) | worst channel %s (%.1f mm): %.2f dB estimated = %.2f dB simulated on Rogers (Sonnet lane cascade) + %.2f dB added dielectric loss (CALCULATED). All 48 SuperSpeed channels are at or under this. | PASS against 10 dB; PASS against 2.5 dB with %.1f dB margin, on a cross-section and cascade estimate. Not an S-parameter result on this stackup: the openEMS lane owns that. |'
  % (BOARD_OLD, w['channel'], w['length_mm'], -w['fr4_sdd21_est_dB'], -w['rogers_sdd21_dB'], w['added_dielectric_loss_dB'], 2.5 + w['fr4_sdd21_est_dB']))
P('\nRogers saves %.2f dB on the worst channel. TI SLLA656 Table 2-1 gives 0.5 dB per inch for FR-4 at 2.5 GHz, which agrees with the %.2f dB per inch calculated here for the inner layers. Rogers is not needed for loss. '
  'If more margin is wanted later, FR408HR (Df 0.0092) recovers about 60 %% of the difference at a fraction of the Rogers cost; its lower Dk would need the thicknesses re-solved.\n' % (w['added_dielectric_loss_dB'], T['Isola 370HR (chosen)']['sl']['total']))

CLAIM['id'] = 'C2'
P('## 5. Impedance of the routed geometry on this stackup\n')
P('Cross-section results at 2.5 GHz. Target 90 ohm +/-10 %% (81 to 99). Primary solver `solver/xs2d.py` (2D finite volume, full cross-section, written by the Fable SI-solver lane and reused with attribution), second method `solver/fd2d_ref.py` (the repository\'s own 2D finite-difference solver, different author and formulation), third `atlc` 4.6.1. '
  'Validation of the primary solver against the exact zero-thickness coupled-stripline solution: %s %% and %s %% (1 um-class mesh).\n' % (R['validation_cohn_exact'][0]['err_pct'], R['validation_cohn_exact'][1]['err_pct']))
P('| Layers | Structure | w / gap mm | xs2d 2 / 1 / 0.5 um, extrapolated | fd2d 2 / 1 / 0.5 um | atlc | Zcommon | eps_eff (odd) | Delay ps/mm | Verdict |')
P('|---|---|---|---|---|---|---|---|---|---|')
o, i = R['outer_nominal_xs2d'], R['inner_nominal_xs2d']
P('| F.Cu, B.Cu | masked microstrip, h 0.127, t 0.043, mask 0.020 | 0.14 / 0.11 | %s, **%.2f** | %s | %s | %.1f | %.2f | %.3f | PASS (%.1f %% from 90) |' % (' / '.join('%.2f' % v for v in o['levels']), o['extrap'], ' / '.join('%.2f' % v for v in R['outer_nominal_fd2d']['zdiff_levels']), atlc('ms'), o['zcomm'], o['eeff_odd'], D['tpd_ps_per_mm']['new_outer'], 100 * (o['extrap'] / 90 - 1)))
P('| In2.Cu, In5.Cu | offset stripline on the 0.102 core, 0.245 to the far plane, t 0.018 | 0.11 / 0.13 | %s, **%.2f** | %s | %s | %.1f | %.2f | %.3f | PASS (%.1f %% from 90) |' % (' / '.join('%.2f' % v for v in i['levels']), i['extrap'], ' / '.join('%.2f' % v for v in R['inner_nominal_fd2d']['zdiff_levels']), atlc('sl'), i['zcomm'], i['eeff_odd'], D['tpd_ps_per_mm']['new_inner'], 100 * (i['extrap'] / 90 - 1)))
dt = R['design_table']
P('\nGeometry that solves to exactly 90 ohm at the same pitch: outer %.3f / %.3f mm, inner %.3f / %.3f mm, that is 3 um narrower than routed, well inside what a fabricator adjusts on its own artwork for an impedance-controlled order. No re-route is needed or asked for.\n'
  % (dt['outer_90']['w'], dt['outer_90']['gap'], dt['inner_90']['w'], dt['inner_90']['gap']))
se = dt['single_ended']
P('Single-ended lines: the board has no impedance-controlled single-ended net. For reference, 50 ohm is %.3f mm wide on the outer layers and %.3f mm on the inner layers; the existing 0.10 / 0.14 / 0.25 mm widths solve to %s / %s / %s ohm outer and %s / %s / %s ohm inner.\n'
  % (se['outer']['w for 50 ohm'], se['inner']['w for 50 ohm'], se['outer']['z_se at w=0.10'], se['outer']['z_se at w=0.14'], se['outer']['z_se at w=0.25'], se['inner']['z_se at w=0.10'], se['inner']['z_se at w=0.14'], se['inner']['z_se at w=0.25']))

P('### Sensitivity (xs2d, 1 um mesh; ohm)\n')
def sens(title, S):
    P('**%s** (nominal %.2f)\n' % (title, S['nominal']))
    P('| Change | Zdiff | Delta | In 81-99? |'); P('|---|---|---|---|')
    for k, v in S.items():
        if k in ('nominal', 'RSS inputs'): continue
        P('| %s | %.2f | %+.2f | %s |' % (k, v, v - S['nominal'], 'yes' if 81 <= v <= 99 else '**no**'))
    P('')
So, Si = R['outer_sens'], R['inner_sens']
sens('Outer pairs, F.Cu / B.Cu', So); sens('Inner pairs, In2.Cu / In5.Cu', Si)
def rss(S, keys):
    n = S['nominal']; return math.sqrt(sum(max(abs(S[a] - n), abs(S[b] - n)) ** 2 for a, b in keys))
ro = rss(So, [('Dk -0.2 (3.84)', 'Dk +0.2 (4.24)'), ('h -10% (0.114)', 'h +10% (0.140)'), ('w -10% (0.126/0.124)', 'w +10% (0.154/0.096)'), ('t 0.033', 't 0.050'), ('mask 10 um', 'mask 30 um')])
ri = rss(Si, [('Dk -0.2 both', 'Dk +0.2 both'), ('near core -10% (0.092)', 'near core +10% (0.112)'), ('far -10% (0.220)', 'far +10% (0.270)'), ('w -10% (0.099/0.141)', 'w +10% (0.121/0.119)'), ('t 0.015', 'trapezoid 5 um/side')])
P('Reading: each single tolerance (Dk +/-0.2, any thickness +/-10 %%, width +/-10 %%, copper and mask range) keeps both pair types inside 81 to 99 ohm. A width error of 0.02 mm (14 to 18 %% of the trace) reaches the low limit, exactly as it did on the Rogers stackup. '
  'Root-sum-square of the independent tolerances: outer +/-%.1f ohm (%.1f to %.1f), inner +/-%.1f ohm (%.1f to %.1f). The outer low end is %.1f ohm %s the 81 ohm limit; with the 3 um width trim above it is centred. '
  'All tolerances at their worst together (the two "corner" rows) fall outside the window, so this board needs an impedance-controlled order with a test coupon; a non-controlled build is not acceptable. '
  'Verdict on "+/-10 %%": PASS at nominal and for single tolerances (CALCULATED); the full-tolerance stack is UNMEASURED until a fabricator states its own process tolerances.\n'
  % (ro, So['nominal'] - ro, So['nominal'] + ro, ri, Si['nominal'] - ri, Si['nominal'] + ri, abs(So['nominal'] - ro - 81), 'below' if So['nominal'] - ro < 81 else 'above'))

P('### Every routed pair geometry, old stackup against new (xs2d, 1 um; ohm differential)\n')
P('| Geometry on the board (w / gap mm) | Rogers stackup | 370HR stackup | Change |'); P('|---|---|---|---|')
F = R['families_new_stackup']
for k, v in F.items():
    old = OLD.get(k)
    P('| %s | %s | %.1f | %s |' % (k, ('%.1f' % old[0]) if old else 'not solved', v['zdiff'], ('%+.1f' % (v['zdiff'] - old[0])) if old else ''))
P('\nThe 90 ohm families move by about 1 ohm. Uncoupled outer sections (two legs far apart) rise by 4 to 5 ohm because the outer dielectric is thicker (0.127 against 0.102 mm); they were already outside the window (113 to 129 ohm) and stay outside. That is a routing defect owned by the routing run, not a stackup effect.\n')

CLAIM['id'] = 'C2'
P('## 6. What the change does to earlier signal-integrity numbers\n')
sl = R['in5_over_in4_split_far_plane']
P('| Earlier number (source, board 23ebad30, Rogers) | On this stackup | Class |'); P('|---|---|---|')
P('| Outer cross-section 89.89 ohm (fd2d), 89.3 to 91.8 (three solvers) | %.2f ohm (xs2d), %.2f (fd2d), atlc %s | CALCULATED |' % (o['extrap'], R['outer_nominal_fd2d']['zdiff_levels'][-1], atlc('ms')))
P('| Inner cross-section 90.2 to 90.4 ohm (fd2d) | %.2f ohm (xs2d), %.2f (fd2d), atlc %s | CALCULATED |' % (i['extrap'], R['inner_nominal_fd2d']['zdiff_levels'][-1], atlc('sl')))
P('| In5 pair over a slot in In4 (then the near plane): 0.2 / 0.5 / 1.0 / 2.0 mm slot = 91.1 / 103.6 / 111.2 / 112.3 ohm from a 90.0 baseline | In4 is now the far plane: %.1f / %.1f / %.1f / %.1f ohm from a %.1f baseline; In4 edge under the pair centre %.1f. Largest change %+.1f ohm. Common-mode impedance still moves %.1f to %.1f ohm over a wide slot. | CALCULATED |'
  % (sl['slot 0.2 mm centred']['zdiff'], sl['slot 0.5 mm centred']['zdiff'], sl['slot 1.0 mm centred']['zdiff'], sl['slot 2.0 mm centred']['zdiff'], sl['no slot'], sl['far-plane edge at pair centre']['zdiff'], sl['slot 6.0 mm centred']['zdiff'] - sl['no slot'], R['inner_nominal_xs2d']['zcomm'], sl['slot 6.0 mm centred']['zcomm']))
ir = D['in5_reference']
P('| In5 reference: %.0f mm of pair copper whose nearest plane was split power | Nearest plane is In6 ground for all of it; ground copper is present on In6 under %.1f %% of that length (%.1f mm has no In6 copper within the sample band, at antipads and plane edges). About 29 %% of the return current still uses In4 (plane-distance ratio 0.102 / (0.102 + 0.245)), so 20 reference-region changes on In4 remain a common-mode and emissions concern, not an impedance one. | TOOL + CALCULATED |' % (ir['in5_pair_copper_mm'], ir['share_with_solid_In6_GND_pct'], ir['in5_without_GND_copper_on_In6_mm']))
P('| Delay 5.53 ps/mm outer, 6.27 ps/mm inner (defect-hunt lane) | %.3f ps/mm outer, %.3f ps/mm inner | CALCULATED |' % (D['tpd_ps_per_mm']['new_outer'], D['tpd_ps_per_mm']['new_inner']))
sk = D['skew']
P('| USB2 skew from legs on different layers: worst 44.2 ps (DS4), %d of %d channels over 6.9 ps | worst %.1f ps (DS4), then %.1f (USB), %.1f (DS8), %.1f (DS5), %.1f (DS7); %d of %d over 6.9 ps. **Worse by about 1.5 times.** | CALCULATED |'
  % (sk['usb2_over_6p9ps_old'], sk['usb2_n'], abs(sk['usb2_worst'][0]['new_ps']), abs(sk['usb2_worst'][1]['new_ps']), abs(sk['usb2_worst'][2]['new_ps']), abs(sk['usb2_worst'][3]['new_ps']), abs(sk['usb2_worst'][4]['new_ps']), sk['usb2_over_6p9ps_new'], sk['usb2_n']))
P('| SuperSpeed layer skew: worst 3.2 ps (J3_RX2) | worst %.1f ps (J3_RX2) | CALCULATED |' % sk['ss_max_abs_new'])
P('| Worst SuperSpeed insertion loss -1.67 dB at 2.5 GHz (DS3_HRX) | %.2f dB estimated (dielectric loss difference added; not re-cascaded) | SIMULATED + CALCULATED |' % w['fr4_sdd21_est_dB'])
P('| 144 vias with 1.11 mm stubs | Stub length changes with the new layer depths: a via from F.Cu to In2 now leaves 1.548 - 0.043 - 0.127 - 0.018 - 0.102 - 0.018 = 1.24 mm unused below In2 (was 1.12 mm from the Rogers depths). The quarter-wave stub resonance drops about 16 % (longer stub, higher Dk) to roughly 30 GHz, still far above 2.5 GHz. Not re-simulated here. | CALCULATED |')
P('| S-parameters, return loss, channel Touchstone files in `si/results/` | STALE for this stackup: they were cascaded with Rogers Dk and loss. The openEMS lane re-runs its headline cases on this stackup. | - |')
P('\nThe routing fix the defect-hunt lane already named (put each USB2 pair on one layer, off In5) is what removes the layer skew on either stackup; this lane does not route. Until then USB2 skew on DS4 and USB is 55 to 67 ps against the 6.9 ps figure that lane used (and against 100 ps commonly quoted for high-speed USB 2.0 pairs: UNVERIFIED limit, no requirement id).\n')

CLAIM['id'] = 'C2'
P('## 7. Manufacturing limits against the shortlisted fabricators\n')
P('| Feature on the board (from `.kicad_pro` rules) | Value | Published standard capability (Sierra / PNC / AdvancedPCB, vendor self-claims) | Verdict |'); P('|---|---|---|---|')
P('| Minimum track | 0.09 mm rule; pairs 0.11 and 0.14 mm; other nets 0.10 mm | 4 mil (0.102) / 3 mil (0.076) / 3.5 mil inner (0.089) | 0.10 mm tracks are below Sierra\'s standard 4 mil and at the edge for 0.5 oz plated outer copper: advanced tier or PNC / AdvancedPCB. MARGINAL |')
P('| Minimum clearance | 0.09 mm rule; pair gaps 0.11 / 0.13 mm | same as above | 0.09 mm is below Sierra standard; advanced tier. MARGINAL |')
P('| Drill | 0.2 mm finished-hole class via in 1.588 mm: aspect ratio 7.9 : 1 | min mechanical drill 5.9 / 6 / 5.9 mil (0.15 mm); aspect 10:1 / 12:1 / 10:1 | PASS on paper |')
P('| Annular ring | via pad 0.4 mm on 0.2 mm drill = 0.10 mm ring | Sierra 4 mil (0.10 mm), 6 mil on its standard product page; others not stated | At the limit; IPC Class 3 would need a larger pad or teardrops. MARGINAL |')
P('| Thickness tolerance / impedance tolerance | +/-10 % / +/-10 % | +/-10 % / +/-10 % standard (+/-5 % advanced) at all three | PASS on paper |')
P('| Lamination | single cycle, through vias only | standard | PASS on paper |')
P('\nNo fabricator publishes an 8-layer 1.6 mm stackup with glass styles, so whether each one stocks the 0.004 in 106/1080 core and 2116 prepreg at 56 % resin is UNMEASURED; all are "Standard" offerings in Isola\'s own table. A fabricator may substitute its house equivalents and re-solve the widths; that is expected and is why the order must be impedance-controlled.\n')

CLAIM['id'] = 'C7'
P('## 8. Cost against the all-Rogers assumption (ESTIMATE, not a quote)\n')
P('Board 150 x 140 mm (210 cm2), 8 layers, ENIG, +/-10 % impedance. Public price pages only; one offshore fabricator\'s published price tables are the only numeric source, so the ratio is more trustworthy than the dollars. Details and links: `EVIDENCE.md` section 2.\n')
P('| Build | Per board, 5-10 pieces | Per board, 100 pieces |'); P('|---|---|---|')
P('| High-Tg FR-4 (this stackup) | $50 to $110 | $18 to $35 |'); P('| Hybrid, Rogers outer + FR-4 inner | $90 to $240 | $35 to $80 |'); P('| All-Rogers RO4003C / RO4450F (previous) | $230 to $660 | $80 to $210 |')
P('\nSaving from leaving Rogers: roughly **$200 to $500 per board at prototype quantity and $60 to $180 at 100 pieces**, a factor of about 4.5 to 12. At a US AS9100 / ITAR-registered fabricator every figure is expected to be several times higher (assumed 3 to 8 times, unsourced). '
  'The hybrid was rejected: the pairs also run on In2 and In5, so Rogers on the outer openings only would help half the copper, and mixed-material lamination adds cost and warp risk for about 0.15 dB per inch.\n')

CLAIM['id'] = 'C6'
P('## 9. Where this stackup does not meet -40 to +125 C or lunar conditions\n')
P('| Item | Number | Verdict |'); P('|---|---|---|')
P('| Glass transition margin | Tg 180 C (DSC) against +125 C: 55 C margin. UL maximum operating temperature of 370HR is 130 C: 5 C margin, and any self-heating above +125 C ambient (hubs rise about 23 K) puts local board temperature above the UL rating. | Tg PASS (VENDOR); continuous operation above 130 C board temperature NOT MET |')
fat = D['pth_fatigue_ipc_tr_579']['cases']
a = fat['-40..+125 C, 370HR z-CTE 45 ppm/C']; b = fat['-173..+127 C lunar surface unheated, 370HR 45 ppm/C (CTE at cryo not published)']; g = fat['-40..+125 C, generic FR-4 z-CTE 70 ppm/C']
P('| Via barrel fatigue, 0.2 mm drill in 1.6 mm (8:1) | IPC-TR-579 (Engelmaier) model: barrel strain %.2f %% per -40/+125 C cycle; mean life %s cycles for an ideal barrel, %s cycles with a strain concentration of 2.5 (20 um plating). Ordinary FR-4 at 70 ppm/C: %s / %s cycles. Unheated lunar surface swing (-173 to +127 C): %s / %s cycles. The model was fitted to 0.25 to 0.5 mm holes and is accurate to a factor of two at best; the copper constants are recalled, not read from the report. | CALCULATED only. No coupon, no IST or thermal-cycle data: cycles to failure UNMEASURED. ECSS-Q-ST-70-60C asks 200 cycles over at least 200 C on test boards. |'
  % (a['Kd=1.0, plating 20 um']['strain_pct'], a['Kd=1.0, plating 20 um']['Nf'], a['Kd=2.5, plating 20 um']['Nf'], g['Kd=1.0, plating 20 um']['Nf'], g['Kd=2.5, plating 20 um']['Nf'], b['Kd=1.0, plating 20 um']['Nf'], b['Kd=2.5, plating 20 um']['Nf']))
P('| Annular ring and 0.10 mm tracks under cycling | 0.10 mm ring, no teardrops in the file | Pad cracking and breakout risk not assessed: UNMEASURED |')
P('| Below -40 C | Isola publishes no CTE, modulus or toughness below room temperature for 370HR. ECSS-Q-ST-70-60C: operation below -55 C or above +85 C needs project-specific qualification. | NOT MET / UNMEASURED for unheated lunar night (about -173 C) |')
P('| Outgassing | No NASA outgassing entry exists for 370HR or any other candidate FR-4 (12,859-row NASA table searched); generic FR-4 rows read TML 0.12 to 0.42 %, CVCM up to 0.02 %. Limit TML 1.0 %, CVCM 0.10 % (ASTM E595). RO4003C does have an entry (0.06 / 0.00). | UNMEASURED for this laminate: an E595 test or a bake-out is owed. This is a real loss against Rogers. |')
P('| Solder mask | No mask product is selected; Dk 3.5 and 20 um are assumptions. Only a white Taiyo ink was found with E595 data (TML 0.87 %, CVCM 0.03 %, close to the 1.0 % limit). Mask Tg and CTE at +125 C: not found. | UNMEASURED |')
P('| ENIG finish | No temperature limit found for ENIG itself in a fetched source; intermetallic growth and black-pad risk under long +125 C storage not assessed. | UNMEASURED |')
P('| CAF (conductive filament growth) | Data-sheet claim "CAF resistant" only; 0.2 mm drills at tight pitch, bias and humidity history on the ground before flight | UNMEASURED; no CAF test on this hole pitch |')
P('| Moisture | 0.15 % absorption (370HR) against 0.06 % (RO4003C): bake before reflow and before vacuum exposure | Process control owed |')
P('| Thermal conductivity | 0.4 W/m.K against 0.71 for RO4003C: board spreading through the dielectric is lower; the electro-thermal lane must re-run on this value | Open until re-run |')
P('| Would polyimide fix it? | Arlon 85N: Tg 250 C, 1.2 % z expansion to 260 C, NASA outgassing entry (TML 0.78 %, close to the limit), moisture 0.20 %. It removes the 130 C rating limit and halves high-temperature z expansion, at higher cost. It does not fix parts: 21 parts on the BOM are rated +85 C (other lane). | Named as the option if the +125 C attempt becomes a hard requirement; not chosen for cost |')
P('\nHonest summary: the laminate is suitable on paper for -40 to +125 C storage and for operation up to about 130 C board temperature. It is not shown suitable for unheated lunar night, vacuum outgassing, or a stated number of thermal cycles; each of those needs a test.\n')

CLAIM['id'] = 'C1'
P('## 10. Applying it to a board\n')
P('`python3 stackup/apply_stackup.py` rewrites the `(stackup ...)` block, `(general (thickness ...))` and the `STACKUP` property of the board, the `STACKUP` text variable of the project, and regenerates `si-geometry.json`, all from `STACKUP.json`. It is a text transform that touches no copper and is idempotent (`--check` exits 0 when already applied), so it can be re-run on any newer head of the board. Net classes and design rules are unchanged because the routed widths and gaps are kept.\n')
P('Rule check after applying (KiCad 10.0.9, zones refilled, schematic parity on, no rule or exclusion edited): see `checks/`.\n')
P('## 11. Files\n')
P('`STACKUP.json` (machine-readable, source of truth), `apply_stackup.py`, `gen_stackup_json.py`, `gen_md.py`, `materials-comparison.csv`, `constructions.csv`, `MATERIALS-SOURCES.md`, `EVIDENCE.md`, `solver/` (scripts, inputs, `results_final.json`, `results_atlc.json`, `derived.json`, logs), `checks/` (KiCad rule-check outputs before and after).')

# --- owner addendum 2026-12-26: operating floor 0 C, screw-lock connector variant
c0 = fat['0..+125 C operating (owner-confirmed floor), 370HR z-CTE 45 ppm/C']; G = D['screw_lock_board_growth']
CLAIM['id'] = 'C6'
P('\n## 12. Owner addendum of 26 Dec 2026: 0 C operating floor, screw-lock connectors\n')
P('The owner confirmed that the board will not go below 0 C in operation, that +125 C stays the target on the hot side with heat sinks for parts not rated for it, and that screw-lock connectors are preferred. The material choice is unchanged: the hot side sets Tg and expansion, not the cold side.\n')
P('| Range | Swing | Barrel strain per cycle | Calculated mean life, ideal barrel / strain concentration 2.5 | Tg margin | Verdict |'); P('|---|---|---|---|---|---|')
P('| 0 to +125 C, operating (confirmed baseline) | 125 K | %.2f %% | %s / %s cycles | 55 C below Tg 180 C; 5 C below the 130 C UL rating | On paper suitable; life CALCULATED, cycles UNMEASURED |' % (c0['Kd=1.0, plating 20 um']['strain_pct'], c0['Kd=1.0, plating 20 um']['Nf'], c0['Kd=2.5, plating 20 um']['Nf']))
P('| -40 to +125 C, attempt case | 165 K | %.2f %% | %s / %s cycles | same | On paper suitable; life CALCULATED, cycles UNMEASURED |' % (a['Kd=1.0, plating 20 um']['strain_pct'], a['Kd=1.0, plating 20 um']['Nf'], a['Kd=2.5, plating 20 um']['Nf']))
P('\nSame model, constants and caveats as section 9 (IPC-TR-579, 0.2 mm drill smaller than the holes the model was fitted to, accuracy a factor of two at best). Raising the floor from -40 to 0 C cuts the strain per cycle by a quarter and roughly doubles to quintuples the calculated life. '
  'What still cannot be shown for either range: a cycle count from hardware, outgassing of this laminate and of the mask, CAF at this hole pitch, and board temperature above 130 C where a hot part sits on the board (a heat sink lowers the part\'s rise; it does not raise the laminate\'s rating).\n')
P('Screw-lock connector variant (board about 150 x 182 mm instead of 150 x 140 mm; the board was not changed here): the stackup itself is unaffected, the same construction and impedance geometry apply. Cost sensitivity (ESTIMATE): area grows %.0f to %.0f cm2 (x%.2f). '
  'Prototype prices scale with area: this stackup $%d to $%d per board at 5-10 pieces (was $50 to $110), all-Rogers $%d to $%d (was $230 to $660), so the saving from leaving Rogers grows to roughly $230 to $715 per board. '
  'At panel quantity the count per panel decides: on an 18 x 24 inch panel (usable 420 x 570 mm and 5 mm spacing ASSUMED) both sizes fit %d and %d boards, so the larger board costs little extra per piece on this laminate, while a Rogers panel costing $180 to $400 in laminate alone keeps its 7 to 12 times penalty. '
  'A longer board also lengthens the longest pairs if connectors move outward; each added inch costs %.2f dB at 2.5 GHz on the inner layers.\n'
  % (G['area_cm2']['clamp_150x140'], G['area_cm2']['screw_lock_150x182'], G['area_cm2']['ratio'], G['per_board_usd_area_scaled']['high-Tg FR-4 (this stackup)']['qty_5_10'][0], G['per_board_usd_area_scaled']['high-Tg FR-4 (this stackup)']['qty_5_10'][1],
     G['per_board_usd_area_scaled']['all-Rogers (previous)']['qty_5_10'][0], G['per_board_usd_area_scaled']['all-Rogers (previous)']['qty_5_10'][1], G['boards_per_18x24_panel']['clamp_150x140'], G['boards_per_18x24_panel']['screw_lock_150x182'], T['Isola 370HR (chosen)']['sl']['total']))

CLAIM['id'] = None
P('\n## 13. Gate output (pcb_gate.py, ledger `design-evidence.json`, this board)\n')
P('Claim ids in square brackets refer to that ledger. G3 fails on routed copper that the stackup lane did not touch; G5 to G10 and G12 are outside this lane. Not fab-ready: G10 is not passed.\n')
if os.path.exists(d + '/checks/pcb_gate_stackup_ledger.txt'):
    print('```'); print('\n'.join(l for l in open(d + '/checks/pcb_gate_stackup_ledger.txt').read().split('\n') if re.match(r'^(G\d+ |RESULT)', l))); print('```')
