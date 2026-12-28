#!/usr/bin/env python3
"""Temperature ratings by the part value written in the .kicad_pcb. op/storage in C. None = UNVERIFIED.
Figures are datasheet values as recorded in the repo / parts-decisions.md, or recalled (tagged)."""
TABLE = (  # substring of value (or footprint), family, operating, storage, source
    ("CYUSB33", "HX3 hub", (-40, 85), (-65, 150), "repo power-thermal-environment.md"),
    ("HD3SS3220", "USB mux", (-40, 85), (-65, 150), "op repo; storage TI SLLSES1E abs max, checked 2026-12-26"),
    ("HD3SS3212", "USB mux", (-40, 85), (-65, 150), "TI SLASE74F p5 (operating free-air, HD3SS3212I), storage p5 abs max; as cited in bom-datasheets.csv"),
    ("TUSB321", "Type-C controller", (-40, 85), (-65, 150), "TI SLLSER2A p4 (operating free-air, TUSB321AI), storage p4 abs max; as cited in bom-datasheets.csv"),
    ("AP63201", "buck", (-40, 85), (-65, 150), "op repo; storage recalled"),
    ("TPS62813", "buck Q1", (-40, 125), (-65, 150), "parts-decisions; storage recalled"),
    ("TPS25940", "eFuse Q1", (-40, 125), (-65, 150), "parts-decisions; storage recalled"),
    ("TPS2592", "eFuse", (-40, 85), (-65, 150), "op repo; storage recalled"),
    ("TPS255", "port switch", (-40, 125), (-65, 150), "repo design-decisions; storage recalled"),
    ("LVC", "logic", (-40, 125), (-65, 150), "repo design-decisions; storage recalled"),
    ("TPD", "ESD array", (-40, 125), (-65, 155), "parts order; storage recalled"),
    ("MUSBR", "screw-lock USB-C", (-40, 105), None, "drawing P-MUSBR-M1CB-X0 note 5"),
    ("105450", "USB-C receptacle (Molex 105450-0101)", (-30, 85), None, "Molex family sheet 987651-4081 and distributor listings, checked 2026-12-26"),
    ("Micro-Fit", "Micro-Fit header", (-40, 105), None, "repo design-decisions (tin)"),
    ("SMBJ", "TVS", (-55, 150), (-55, 150), "recalled"),
    ("T598", "polymer cap Q200", (-55, 125), None, "parts-decisions"),
    ("T520", "polymer cap", (-55, 105), None, "recalled KEMET T520"),
    ("150uF 10V", "polymer cap (KEMET T598D157M010ATE045 per bom.csv)", (-55, 125), None, "bom.csv / parts-decisions"),
    ("XRCGE", "crystal Q200", (-40, 125), None, "parts-decisions"),
    ("Crystal_SMD_2016", "crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv)", (-40, 125), None, "bom.csv / parts-decisions"),
    ("26MHz CL8pF", "crystal", (-40, 85), None, "parts-decisions (NX3225GA)"),
    ("XAL4", "inductor", (-40, 125), None, "repo design-decisions"),
    ("XEL4", "inductor", (-40, 125), None, "recalled Coilcraft"),
    ("220R@100MHz", "ferrite", (-55, 125), None, "recalled Murata BLM21"),
)


def rating(f):
    hay = f["value"] + " " + f["lib"]
    for key, fam, op, st, src in TABLE:
        if key in hay: return dict(family=fam, op=op, storage=st, source=src)
    ref, lib = f["ref"] or "", f["lib"]
    if lib.startswith("Resistor") or ":R_" in lib: return dict(family="chip resistor", op=(-55, 155), storage=None, source="typical chip resistor, no MPN on board")
    if "L_Coilcraft" in lib: return dict(family="inductor", op=(-40, 125), storage=None, source="recalled Coilcraft")
    if ref.startswith("C"): return dict(family="MLCC (dielectric not on board; see bom.csv)", op=None, storage=None, source="UNVERIFIED")
    return dict(family="unknown", op=None, storage=None, source="UNVERIFIED")
