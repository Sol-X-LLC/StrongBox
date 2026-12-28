#!/usr/bin/env python3
"""Case matrix on the Rogers R1 stackup. usage: make_cases_rogers.py out.json STACKUP-ROGERS.json
SIMULATION ONLY. 'E_*' = coupled DC + thermal anchors; other cases reuse an anchor's Joule field, rescaled for copper
temperature. k x0.5 = conservative conductivity scale used for verdicts, k x1.0 = nominal.
Environments, never mixed: a_ conditioned enclosure (vacuum: conduction + grey-body radiation to an enclosure at plate
temperature); c_vac_ vacuum conduction only (no radiation credit); d_EARTHLAB_ still air (not lunar-valid);
p12_ 12 V input, 900 mA/port, ASSUMED front end that is NOT on the board."""
import json, sys
STACK = sys.argv[2]
C = {}
def add(n, **k): C[n] = dict(k, stack=STACK)
K5 = dict(kscale=0.5); RAD = dict(eps_eff=0.099)
J = lambda ld: dict(load=ld, joule_from=f"E_{ld}_70")
BUCK = [50, 3, 62, 15]; FE = [50, 16, 58, 22]
x12 = lambda b, f: [dict(name="12V->5V buck LM61495 + inductor (power-12v.md s5; location ASSUMED)", rect=BUCK, W=b),
                    dict(name="12 V fuse + P-FET + eFuse (power-12v.md s5; location ASSUMED)", rect=FE, W=f)]
for ld in ("design", "usb900"):
    add(f"E_{ld}_70", load=ld, T_plate_C=70, save_qj=True, **K5)
for tp in (0, 25, 70, 85, 105, 125):
    add(f"a_design_{tp}", T_plate_C=tp, **J("design"), **RAD, **K5)
for tp in (0, 85, 105, 125):
    add(f"c_vac_design_{tp}", T_plate_C=tp, **J("design"), **K5)
    add(f"a_usb900_5V_{tp}", T_plate_C=tp, **J("usb900"), **RAD, **K5)
add("a_typical_70", T_plate_C=70, load="typical", joule_from="E_design_70", **RAD, **K5)
add("a_design_70_k1", T_plate_C=70, **J("design"), **RAD, kscale=1.0)
add("c_design_70_noped", T_plate_C=70, **J("design"), pedestals=False, **RAD, **K5)
for tp in (0, 70, 85):
    add(f"p12_usb900_{tp}", T_plate_C=tp, **J("usb900"), **RAD, **K5, heat_override={"J9": 0.135}, extra_sources=x12(2.92, 0.49))
add("p12_usb900_70_ped", T_plate_C=70, **J("usb900"), **RAD, **K5, heat_override={"J9": 0.135}, extra_sources=x12(2.92, 0.49), extra_pedestals=[BUCK])
for tp in (25, 70):
    add(f"d_EARTHLAB_design_{tp}_air", T_plate_C=tp, T_gas_C=tp, **J("design"), h_gas=5.0, **RAD, **K5)
# dielectric-conductivity sensitivity (ACCEPTANCE THM-06): nominal copper scale, dielectric x0.5 / x1.5
for n, f in (("05", 0.5), ("15", 1.5)): add(f"a_design_70_k1_kd{n}", T_plate_C=70, **J("design"), **RAD, kscale=1.0, kd_scale=f)
# mesh study: thermal only, corrected barrel spreading, same +-3 mm hub window at every refinement
MESH = {f"h3_{n}": dict(dx=0.5, dxf=d, half=3.0) for n, d in (("250", 0.25), ("125", 0.125), ("0625", 0.0625), ("0313", 0.03125))}
for m in MESH: add(f"m_design_70_{m}", load="design", T_plate_C=70, electric=False, mesh=m, **K5)
cfg = dict(default_mesh="base", net_min_A=0.1,
           meshes=dict(base=dict(dx=0.5, dxf=0.25), **MESH),
           k_dielectric={"RO4003C": [0.71, 0.71], "RO4450F": [0.65, 0.65], "default": [0.65, 0.65]},
           k_dielectric_sources={"RO4003C": "Rogers RO4000 data sheet PUB 92-004: 0.71 W/m/K z, 80 C; in-plane not published, taken = z",
                                 "RO4450F": "Rogers RO4450F bondply data sheet: 0.65 W/m/K z, 80 C; in-plane not published, taken = z"},
           cases=C)
json.dump(cfg, open(sys.argv[1], "w"), indent=1); print(len(C), "cases")
