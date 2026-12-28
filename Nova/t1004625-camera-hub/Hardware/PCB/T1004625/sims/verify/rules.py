"""Compare DRC/ERC settings between two design dirs: rules.py base_dir head_dir"""
import json, sys, glob, re, collections
N = 'T1004625-Orin-Camera-Connection'
def load(d):
    j = json.load(open(f'{d}/{N}.kicad_pro')); ds = j['board']['design_settings']
    pcb = open(f'{d}/{N}.kicad_pcb').read(); sch = open(f'{d}/{N}.kicad_sch').read()
    return {'rules': ds.get('rules'), 'drc_severities': ds.get('rule_severities'), 'drc_exclusions': ds.get('drc_exclusions'),
            'erc_severities': j.get('erc', {}).get('rule_severities'), 'erc_exclusions': j.get('erc', {}).get('erc_exclusions'),
            'erc_pin_map': j.get('erc', {}).get('pin_map'),
            'netclasses': {c['name']: c for c in j['net_settings']['classes']},
            'dru': {p.split('/')[-1]: open(p).read() for p in glob.glob(f'{d}/*.kicad_dru')},
            'pcb_local_overrides': dict(collections.Counter(re.findall(r'\((clearance|solder_mask_margin|thermal_bridge_width|zone_connect|keepout|net_tie_pad_groups|allow_missing_courtyard|allow_soldermask_bridges)[ )]', pcb))),
            'sch_erc_excl': len(re.findall(r'erc_exclusion', sch))}
a, b = load(sys.argv[1]), load(sys.argv[2])
for k in a:
    print(k, 'SAME' if a[k] == b[k] else 'CHANGED', '' if a[k] == b[k] else json.dumps({'base': a[k], 'head': b[k]})[:3000])
    if a[k] == b[k] and k in ('drc_exclusions', 'drc_severities', 'erc_severities', 'erc_exclusions'): print('   value', a[k])
