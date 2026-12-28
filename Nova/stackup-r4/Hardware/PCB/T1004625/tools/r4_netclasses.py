#!/usr/bin/env python3
"""Write the R4 pair geometry into a project copy: net classes 0.30 / 0.17 mm (F.Cu, B.Cu) and a per-layer custom
rule 0.16 / 0.125 mm for In2.Cu, and 0.6 mm between pair tracks and zone fill on the same layer. For the re-route work copy only; the default board keeps the routed R1 widths.
usage: r4_netclasses.py <project.kicad_pro>   (idempotent; writes the .kicad_dru beside it)"""
import json, pathlib, sys
pro = pathlib.Path(sys.argv[1]); d = json.loads(pro.read_text())
for c in d["net_settings"]["classes"]:
    if c["name"] in ("USB3_SS_90R", "USB2_HS_90R"):
        c.update(track_width=0.3, diff_pair_width=0.3, diff_pair_gap=0.17)
pro.write_text(json.dumps(d, indent=2) + "\n")
dru = pro.with_suffix(".kicad_dru")
text = dru.read_text() if dru.exists() else "(version 1)\n"
if "R4-IN2" not in text:
    text += """
(rule "R4-IN2 pair width and gap on In2.Cu"
\t(layer "In2.Cu")
\t(condition "A.hasNetclass('USB3_SS_90R') || A.hasNetclass('USB2_HS_90R')")
\t(constraint track_width (opt 0.16mm))
\t(constraint diff_pair_gap (opt 0.125mm)))
"""
if "R4-POUR" not in text:
    text += """
(rule "R4-POUR 0.6 mm from pair tracks to zone fill on the same layer"
\t(condition "A.Type == 'Zone' && B.Type == 'Track' && (B.hasNetclass('USB3_SS_90R') || B.hasNetclass('USB2_HS_90R'))")
\t(constraint clearance (min 0.6mm)))
"""
dru.write_text(text)
print("r4_netclasses: applied")
