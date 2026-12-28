#!/usr/bin/env python3
"""Single source of the chosen stackup numbers -> STACKUP.json (candidate/final). Pure stdlib."""
import json, sys
status = sys.argv[1] if len(sys.argv) > 1 else "candidate"
extra = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
MAT = "High-Tg FR-4, Isola 370HR (IPC-4101 /126 class; Tg 180 C DSC, Td 340 C, z-CTE 45/230 ppm/C, 2.8 % 50-260 C)"
SRC = "https://www.isola-group.com/?p=5218 (construction table, accessed 2026-12-27)"
def cu(n, t, fn, wt): return dict(name=n, type="copper", t_mm=t, function=fn, weight=wt)
def di(n, kind, t, er, df, cons, rc, note=""):
    return dict(name=n, type=kind, t_mm=t, material="Isola 370HR", kicad_material="Isola 370HR", er=er, df=df, er_df_freq_GHz=2,
                construction=cons, resin_content_pct=rc, thermal_conductivity_W_mK=0.4, note=note, source=SRC)
MASK = dict(type="soldermask", t_mm=0.020, er=3.5, df=0.025, material="LPI solder mask", note="20 um over copper, Dk 3.5, Df 0.025: ASSUMED (no mask datasheet selected)")
L = [
 dict(name="F.Mask", **MASK),
 cu("F.Cu", 0.043, "signal + components: SuperSpeed/USB2 pairs as masked microstrip over In1", "0.5 oz (17.5 um) foil + ~25 um plating = 43 um finished nominal (33-50)"),
 di("dielectric 1", "prepreg", 0.127, 4.04, 0.021, "1 x 2116", 56, "table 0.130 mm; 0.127 after fill of the In1 plane"),
 cu("In1.Cu", 0.018, "GND plane, solid: reference for F.Cu; NEAR reference (0.102 mm) for In2", "0.5 oz"),
 di("dielectric 2", "core", 0.102, 3.97, 0.022, "0.004 in core, 1 x 106 + 1 x 1080", 60, "In2 traces sit on this core"),
 cu("In2.Cu", 0.018, "signal: SuperSpeed/USB2 pairs as offset stripline (near In1 GND, far In3 GND)", "0.5 oz"),
 di("dielectric 3", "prepreg", 0.245, 4.04, 0.021, "2 x 2116", 56, "table 2 x 0.130 mm; 0.245 = In2 trace top to In3 plane after resin fill"),
 cu("In3.Cu", 0.018, "GND plane, solid: far reference for In2; return plane for the In4 power islands", "0.5 oz"),
 di("dielectric 4", "core", 0.406, 4.25, 0.019, "0.016 in core, 2 x 7628", 46),
 cu("In4.Cu", 0.018, "POWER, split islands (+5V/+3V3/+1V2 A/B): now the FAR plane (0.245 mm) for In5, never its near reference", "0.5 oz"),
 di("dielectric 5", "prepreg", 0.245, 4.04, 0.021, "2 x 2116", 56, "as dielectric 3"),
 cu("In5.Cu", 0.018, "signal: USB2/SuperSpeed pairs as offset stripline (near In6 GND 0.102 mm, far In4 POWER 0.245 mm)", "0.5 oz"),
 di("dielectric 6", "core", 0.102, 3.97, 0.022, "0.004 in core, 1 x 106 + 1 x 1080", 60, "In5 traces sit on this core"),
 cu("In6.Cu", 0.018, "GND plane, solid: reference for B.Cu; NEAR reference (0.102 mm) for In5", "0.5 oz"),
 di("dielectric 7", "prepreg", 0.127, 4.04, 0.021, "1 x 2116", 56, "as dielectric 1"),
 cu("B.Cu", 0.043, "signal + components: SuperSpeed/USB2 pairs as masked microstrip over In6", "0.5 oz foil + plating, 43 um finished nominal"),
 dict(name="B.Mask", **MASK),
]
L = extra.get("layers", L)
tot_nomask = round(sum(l["t_mm"] for l in L if l["type"] != "soldermask"), 4)
tot = round(sum(l["t_mm"] for l in L), 4)
J = dict(
 schema="t1004625-stackup/1", status=status,
 name="8L Isola 370HR high-Tg FR-4, 1.59 mm (1.6 nominal), foil-laminated outer, single lamination",
 kicad_stackup_property="8L Isola 370HR high-Tg FR-4 1.588 mm (1.6 nom +/-10 %), foil-laminated outer, single lamination",
 evidence_class="CALCULATED (2D quasi-static field solvers); VENDOR (Isola construction table); nothing built or measured; pressed thicknesses need fabricator confirmation",
 board_sha256_solved_against="23ebad302b6b4270c5258f06d2fc612ac25a25011f92e080388d23b22330a80c",
 replaces="8L RO4003C/RO4450F 1.600 mm, foil-laminated outer",
 material_family=MAT, f_GHz=2.5,
 kicad_board_thickness_mm=tot,
 thickness_mm=dict(sum_copper_dielectric=tot_nomask, sum_with_mask=tot, target=1.6, tolerance_pct=10),
 layers=L,
 geometry_90ohm=extra.get("geometry_90ohm"),
 changes_vs_rogers=extra.get("changes_vs_rogers"),
)
J.update({k: v for k, v in extra.items() if k not in ("layers",)})
json.dump(J, sys.stdout, indent=1)
