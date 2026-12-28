#!/usr/bin/env python3
"""Analytic via-stub quarter-wave resonance for the 1.600 mm stack (stub = unused barrel beyond the exit layer)."""
import json, math
c = 299792458.0
stack = [('F.Cu', 0.035, 'cu'), ('RO4003C', 0.203, 3.55), ('In1', 0.018, 'cu'), ('RO4450F', 0.102, 3.52), ('In2', 0.018, 'cu'),
         ('RO4003C', 0.305, 3.55), ('In3', 0.018, 'cu'), ('RO4450Fx2', 0.202, 3.52), ('In4', 0.018, 'cu'), ('RO4003C', 0.305, 3.55),
         ('In5', 0.018, 'cu'), ('RO4450F', 0.102, 3.52), ('In6', 0.018, 'cu'), ('RO4003C', 0.203, 3.55), ('B.Cu', 0.035, 'cu')]
z, pos = 0.0, {}
for n, t, m in stack:
    pos[n] = (z, z + t); z += t
total = z
def stub(entry, exit_):
    # stub runs from the exit layer to the far outer layer (away from the entry side)
    e0, e1 = pos[exit_]
    if pos[entry][0] < e0:   # entering from top, stub goes down to bottom surface
        L = total - e0          # from top of exit copper to bottom of board (conservative: includes exit copper)
    else:
        L = e1                  # entering from bottom, stub goes up to top surface
    dk = 3.54
    f = c / (4 * L * 1e-3 * math.sqrt(dk))
    return {'entry': entry, 'exit': exit_, 'stub_mm': round(L, 3), 'stub_mil': round(L / 0.0254, 1), 'f_res_GHz_Dk3.54': round(f / 1e9, 1),
            'x_Nyquist_2p5GHz': round(f / 2.5e9, 1), 'x_5GHz': round(f / 5e9, 1), 'TI_15mil_rule': 'PASS' if L <= 0.381 else 'FAIL (>15 mil -> TI says back-drill)'}
out = {'total_mm': round(total, 3), 'cases': [stub('F.Cu', 'In2'), stub('F.Cu', 'In5'), stub('B.Cu', 'In5'), stub('B.Cu', 'In2'),
       {'entry': 'F.Cu', 'exit': 'B.Cu', 'stub_mm': 0.0, 'note': 'through transition, no stub'}]}
print(json.dumps(out, indent=1))
json.dump(out, open(__file__.replace('scripts/via_stub.py', 'via_stub.json'), 'w'), indent=1)
