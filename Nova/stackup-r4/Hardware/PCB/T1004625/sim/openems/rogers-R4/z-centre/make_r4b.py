#!/usr/bin/env python3
"""Writes STACKUP-ROGERS-R4B.json from STACKUP-ROGERS-R4.json: construction R4 built with top-to-In2 blind vias (two press
cycles). CALCULATED rows; plating and pressed figures ASSUMED, no board maker has confirmed them.
usage: make_r4b.py STACKUP-ROGERS-R4.json STACKUP-ROGERS-R4B.json"""
import hashlib, json, sys, copy, math
J = json.load(open(sys.argv[1]))
rows = lambda L: hashlib.sha256(json.dumps([[l['name'], l['type'], l['t_mm'], None if l['type'] == 'copper' else l.get('material'),
                 None if l['type'] == 'copper' else l.get('er'), None if l['type'] == 'copper' else l.get('df')] for l in L], separators=(',', ':')).encode()).hexdigest()
assert rows(J['layers']) == J['rows_sha256'], 'R4 rows hash not reproduced'
B = copy.deepcopy(J); L = {l['name']: l for l in B['layers']}
def cu(name, t, rng, weight):
    L[name].update(t_mm=t, weight=weight, t_range_mm=rng, evidence='ASSUMED finished thickness (plating is the board maker\'s)')
cu('F.Cu', 0.065, [0.055, 0.075], '0.5 oz foil + two platings of about 25 um (sub-assembly via plate, then final through-via plate) = about 65 um')
cu('In2.Cu', 0.040, [0.030, 0.050], '0.5 oz core copper (18 um) + about 22 um plated on the sub-assembly face before imaging = about 40 um')
L['dielectric 1']['note'] = 'first press cycle: top foil to the In1/In2 core; In1 fill unchanged from R4'
d3 = L['dielectric 3']
d3.update(t_mm=0.1815, t_range_mm=[0.1415, 0.2175], note='second press cycle; 0.187 mm of R4 less the extra In2 copper to be filled (22 um x 0.25 copper fraction = 5.5 um): ASSUMED')
B.update(id='R4B', status='working', name='8L Rogers RO4003C core + RO4450F bondply, construction R4B: R4 materials with top-to-In2 blind vias, two press cycles',
         replaces='R4 (rows %s) as working construction: blind vias accepted for the via-stub rule' % J['rows_sha256'][:8])
B['press_sequence'] = [
    'Press 1: top foil + 2 x RO4450F + core In1/In2 (RO4003C 0.203 mm). In1 is imaged before this press.',
    'Drill 0.20 mm through the sub-assembly (about 0.48 mm), plate, fill and cap the vias, then image In2. F.Cu and In2 gain plating.',
    'Press 2: sub-assembly + 2 x RO4450F + core In3/In4 + 2 x RO4450F + core In5/In6 + 2 x RO4450F + bottom foil.',
    'Drill the through vias, plate (F.Cu and B.Cu gain plating), image F.Cu and B.Cu.']
B['blind_vias'] = dict(span=['F.Cu', 'In2.Cu'], drill_mm=0.20, depth_mm=None, aspect_ratio=None, count_prepared=20)
depth = sum(L[n]['t_mm'] for n in ('F.Cu', 'dielectric 1', 'In1.Cu', 'dielectric 2', 'In2.Cu'))
B['blind_vias'].update(depth_mm=round(depth, 3), aspect_ratio=round(depth / 0.20, 2))
def rng(l):
    if l['type'] == 'core': return l['t_mm'] - l['t_tol_mm'], l['t_mm'] + l['t_tol_mm']
    if 't_range_mm' in l: return tuple(l['t_range_mm'])
    if l['name'] == 'B.Cu': return 0.033, 0.050
    if l['type'] == 'copper': return 0.015, 0.020
    return 0.0, 0.025
nom = sum(l['t_mm'] for l in B['layers'])
lo = [rng(l)[0] for l in B['layers']]; hi = [rng(l)[1] for l in B['layers']]
B['thickness'] = dict(nominal_mm=round(nom, 3), all_worst_mm=[round(sum(lo), 3), round(sum(hi), 3)],
    rss_mm=[round(nom - math.sqrt(sum((l['t_mm'] - a) ** 2 for l, a in zip(B['layers'], lo))), 3), round(nom + math.sqrt(sum((b - l['t_mm']) ** 2 for l, b in zip(B['layers'], hi))), 3)], window_mm=[1.44, 1.76])
B['rows_sha256'] = rows(B['layers'])
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list): return [clean(v) for v in o if not (isinstance(v, str) and 'classification' in v)]
    if isinstance(o, str) and 'classification' in o: return o.split('All only after')[0].strip(' ;.') or None
    return o
B = clean(B)
for k in ('sim_copy', 'board_sha256_solved_against', 'alternative', 'fabricator_confirmation_owed', 'copper_pin'):
    B.pop(k, None)
B['status_scope'] = 'Working construction. No board maker has confirmed it. All-worst impedance and thickness corners FAIL. Nothing built or measured.'
B['evidence_class'] = 'CALCULATED (2D quasi-static); VENDOR core and bondply figures carried from R4; ASSUMED plating, pressed thickness and press sequence'
B['kicad_board_thickness_mm'] = B['thickness']['nominal_mm']
B['kicad_stackup_property'] = '8L Rogers RO4003C core + RO4450F bondply, construction R4B, %.3f mm, two press cycles, top-to-In2 blind vias; WORKING, plating and pressed thickness ASSUMED' % nom
B['thickness_mm'] = dict(sum_copper_dielectric=round(nom - 0.04, 3), sum_with_mask=round(nom, 3), target=1.6, tolerance_pct=10, window_mm=[1.44, 1.76], rss_mm=B['thickness']['rss_mm'], all_worst_mm=B['thickness']['all_worst_mm'], all_worst_verdict='FAIL')
B['geometry_90ohm'] = dict(solver='xs2d 2D quasi-static finite volume (stackup/solver/xs2d.py)', note='2D calculated on R4B, published tolerances; widths applied by tools/r4b_widths.py. B.Cu keeps 0.30 / 0.17 (copper unchanged).', target_ohm=90, tolerance_pct=10, window_ohm=[81, 99],
    outer=dict(layers=['F.Cu'], type='edge-coupled masked microstrip', width_mm=0.28, gap_mm=0.19, zdiff_ohm=90.14, rss=[84.42, 97.73], all_worst=[77.36, 109.44]),
    inner=dict(layers=['In2.Cu'], type='edge-coupled offset stripline', width_mm=0.135, gap_mm=0.15, zdiff_ohm=89.57, rss=[83.52, 96.26], all_worst=[76.87, 106.3]))
json.dump(B, open(sys.argv[2], 'w'), indent=1)
print(B['rows_sha256'], json.dumps(B['thickness']), json.dumps(B['blind_vias']))
