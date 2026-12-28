#!/usr/bin/env python3
"""Writes cases.json (the case matrix). usage: make_cases.py out.json [rogers_stack.json]
Board of record: r3 routing + Isola 370HR stackup. 'E_*' = coupled DC + thermal anchors; the other cases reuse an
anchor's Joule field (rescaled for copper temperature). k x0.5 = conservative conductivity scale used for verdicts,
k x1.0 = nominal. Vacuum cases have h_gas = 0 by construction; only 'd_EARTHLAB_*' cases have a gas film."""
import json, sys
RG = sys.argv[2] if len(sys.argv) > 2 else "/work/stack_rogers.json"
C = {}
def add(n, **k): C[n] = k
K5 = dict(kscale=0.5); RAD = dict(eps_eff=0.099)          # board 0.9 (solder mask, ASSUMED) facing bare machined aluminium 0.1 (ASSUMED)
J = lambda ld: dict(load=ld, joule_from=f"E_{ld}_70")
BUCK = [50, 3, 62, 15]; FE = [50, 16, 58, 22]             # ASSUMED location beside J9 (the 12 V front end is NOT on the board)
x12 = lambda b, f: [dict(name="12V->5V buck LM61495 + inductor (power-12v.md s5; location ASSUMED)", rect=BUCK, W=b),
                    dict(name="12 V fuse + P-FET + eFuse (power-12v.md s5; location ASSUMED)", rect=FE, W=f)]
for ld in ("design", "usb900"):
    add(f"E_{ld}_70", load=ld, T_plate_C=70, save_qj=True, **K5)
    add(f"E_{ld}_70_coarse", load=ld, T_plate_C=70, mesh="coarse", **K5)
# (a) conditioned enclosure, vacuum (conduction + radiation); 0 C = confirmed operating floor; -40 C informational only
for tp in (0, 25, 70): add(f"a_design_{tp}", T_plate_C=tp, **J("design"), **RAD, **K5)
add("a_design_70_k1", T_plate_C=70, **J("design"), **RAD, kscale=1.0)
add("a_typical_70", T_plate_C=70, load="typical", joule_from="E_design_70", **RAD, **K5)
add("a_INFO_design_m40", T_plate_C=-40, **J("design"), **RAD, **K5)
# (b) literal attempt, powered, plate at the stated temperature
for tp in (85, 105, 125): add(f"b_design_{tp}", T_plate_C=tp, **J("design"), **RAD, **K5)
add("b_design_125_k1", T_plate_C=125, **J("design"), **RAD, kscale=1.0)
# (c) vacuum / lunar variants: NO convection
add("c_design_70_condonly", T_plate_C=70, **J("design"), **K5)
add("c_design_70_condonly_k1", T_plate_C=70, **J("design"), kscale=1.0)
add("c_design_70_rad_black", T_plate_C=70, **J("design"), eps_eff=0.73, **K5)
add("c_design_70_noped", T_plate_C=70, **J("design"), pedestals=False, **RAD, **K5)
add("c_design_70_grips", T_plate_C=70, **J("design"), h_grip=1000.0, **RAD, **K5)
add("c_usb900_5V_70", T_plate_C=70, **J("usb900"), **RAD, **K5)
add("c_usb900_5V_70_k1", T_plate_C=70, **J("usb900"), **RAD, kscale=1.0)
add("c_usb900_12V_70", T_plate_C=70, **J("usb900"), **RAD, **K5, heat_override={"J9": 0.135}, extra_sources=x12(2.92, 0.49))
add("c_usb900_12V_70_ped", T_plate_C=70, **J("usb900"), **RAD, **K5, heat_override={"J9": 0.135}, extra_sources=x12(2.92, 0.49), extra_pedestals=[BUCK])
add("c_design_12V_70", T_plate_C=70, **J("design"), **RAD, **K5, heat_override={"J9": 0.015}, extra_sources=x12(0.97, 0.05))
add("c_design_12V_70_ped", T_plate_C=70, **J("design"), **RAD, **K5, heat_override={"J9": 0.015}, extra_sources=x12(0.97, 0.05), extra_pedestals=[BUCK])
# (d) Earth-lab only: still-air film h = 5 W/m2/K (ASSUMED natural-convection order of magnitude) + radiation. NOT lunar-valid.
add("d_EARTHLAB_design_25_air", T_plate_C=25, T_gas_C=25, **J("design"), h_gas=5.0, **RAD, **K5)
add("d_EARTHLAB_design_25_air_k1", T_plate_C=25, T_gas_C=25, **J("design"), h_gas=5.0, **RAD, kscale=1.0)
add("d_EARTHLAB_design_70_air", T_plate_C=70, T_gas_C=70, **J("design"), h_gas=5.0, **RAD, **K5)
# mesh independence (thermal only: identical 3.17 W part heat, no Joule)
for m in ("coarse", "base", "fine", "base_nz2", "xfine"): add(f"m_design_70_{m}", load="design", T_plate_C=70, electric=False, mesh=m, **K5)
# previous stackup (Rogers RO4003C/RO4450F) on the same copper: thermal only, Joule reused
add("r_rogers_design_70", T_plate_C=70, stack=RG, **J("design"), **RAD, **K5)
add("r_rogers_design_70_k1", T_plate_C=70, stack=RG, **J("design"), **RAD, kscale=1.0)
add("r_rogers_usb900_12V_70", T_plate_C=70, stack=RG, **J("usb900"), **RAD, **K5, heat_override={"J9": 0.135}, extra_sources=x12(2.92, 0.49))
cfg = dict(default_mesh="base", net_min_A=0.1,
           meshes=dict(coarse=dict(dx=1.0, dxf=0.5), base=dict(dx=0.5, dxf=0.25), fine=dict(dx=0.5, dxf=0.125), xfine=dict(dx=0.5, dxf=0.0625, half=4.0),
                       base_nz2=dict(dx=0.5, dxf=0.25, nz_diel=2)),
           k_dielectric={"RO4003C": [0.71, 0.71], "RO4450F": [0.65, 0.65], "370HR": [0.40, 0.40], "default": [0.40, 0.40]},
           k_dielectric_sources={"RO4003C": "Rogers RO4000 data sheet 0.71 W/m/K (value carried from repo thermal_fv.py)",
                                 "RO4450F": "Rogers RO4400 bondply data sheet 0.65 W/m/K (value carried from repo thermal_fv.py)",
                                 "370HR": "Isola 370HR data sheet 0.4 W/m/K (shared/STACKUP.json 'thermal', ASTM E1952); taken isotropic (in-plane glass ignored: conservative)"},
           cases=C)
json.dump(cfg, open(sys.argv[1], "w"), indent=1); print(len(C), "cases")
