#!/usr/bin/env python3
"""Fill Notes.tmpl.md placeholders from measured build outputs (T1004625).

  python3 fill_notes.py <Notes.tmpl.md> <drc-routed.json> <si-route-report.json> <erc.json> <out Notes.md>
Every number written comes from the JSON files (kicad-cli DRC/ERC, si_report.py); nothing is typed by hand.
"""
import collections
import json
import sys

tmpl, drcf, sif, ercf, out = sys.argv[1:6]
drc = json.load(open(drcf))
si = json.load(open(sif))
erc = json.load(open(ercf))

viol = drc.get("violations", [])
unconn = drc.get("unconnected_items", [])
parity = drc.get("schematic_parity", [])
cnt = collections.Counter(v["type"] for v in viol)
breakdown = ", ".join(f"{n} {t}" for t, n in cnt.most_common()) or "none"
erc_n = sum(len(s.get("violations", [])) for s in erc.get("sheets", []))

ss = si["ss_summary"]
ss_pairs = [p for k, p in si["pairs"].items() if "_TX" in k or "_RX" in k]
routed = [p for p in ss_pairs if min(p["len_mm"]) > 0]
ss_txt = (f"{len(routed)} of {ss['pairs']} SuperSpeed pairs carry copper on both legs; max intra-pair length difference "
          f"{ss['max_skew_mm']} mm, {ss['pairs_skew_gt_0p127mm']} pairs over 0.127 mm, {ss['pairs_off_outer_layers']} pairs off "
          f"F.Cu/B.Cu, median fraction routed at the designed {ss['designed_pitch_mm']:.2f} mm pitch = {ss['median_coupled_frac']}")

reasons = []
if erc_n:
    reasons.append(f"ERC {erc_n} violations")
if viol:
    reasons.append(f"DRC {len(viol)} violations")
if unconn:
    reasons.append(f"{len(unconn)} unconnected items (autorouter incomplete)")
if parity:
    reasons.append(f"{len(parity)} schematic-parity issues")
if ss["pairs_skew_gt_0p127mm"]:
    reasons.append(f"{ss['pairs_skew_gt_0p127mm']} SS pairs exceed the 5 mil skew budget and pairs are not routed coupled")
reasons.append("USB-C screw-lock receptacle PN unverified")
reasons.append("no fab field-solver/coupon confirmation of 90 Ω")

vals = {"{DRC_TOTAL}": str(len(viol)), "{DRC_BREAKDOWN}": breakdown, "{UNCONN}": str(len(unconn)),
        "{VIAS}": str(si["vias"]), "{SS_SUMMARY}": ss_txt, "{NOT_FAB_REASONS}": "; ".join(reasons)}
txt = open(tmpl).read()
if parity:
    txt = txt.replace("**0** parity issues", f"**{len(parity)}** parity issues")
for k, v in vals.items():
    txt = txt.replace(k, v)
assert "{" not in txt.replace("{}", "") or all(k not in txt for k in vals), "unfilled placeholder"
open(out, "w").write(txt)
print(json.dumps({"erc": erc_n, "drc": len(viol), "breakdown": breakdown, "unconnected": len(unconn),
                  "parity": len(parity), "vias": si["vias"], "tracks": si["tracks"], "ss": ss_txt}, indent=1))
