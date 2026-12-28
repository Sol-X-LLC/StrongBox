#!/usr/bin/env python3
"""36 thermal holes under each USB hub (U1, U2) placed where no other copper runs, so nothing is re-routed.
One common pattern for both hubs (0.3 mm drill, 0.6 mm pad, centres >= 0.56 mm), found on the board's copper
(tools/r4_hub_holes.json). A regular 6 x 6 field at 0.8 mm cuts the In2 USB 2.0 pairs and In5 / B.Cu tracks
under both hubs. Text edit of the library footprint and both board footprints; idempotent. Standard library only.
Afterwards re-save the library once: kicad-cli fp upgrade --force T1004625.pretty (pad order only)."""
import json, pathlib, re, sys, uuid
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tools"))
from r4_envelope import blocks
NAME = "T1004625-Orin-Camera-Connection"
PTS = json.loads((HERE / "tools" / "r4_hub_holes.json").read_text())["offsets_mm"]

def thermal(text):
    spans = list(blocks(text, '(pad "89" thru_hole'))
    assert len(spans) in (16, 36), len(spans)
    proto = text[spans[0][0]:spans[0][1]]
    indent = text[text.rfind("\n", 0, spans[0][0]) + 1:spans[0][0]]
    new = []
    for x, y in PTS:
        p = re.sub(r"\(at [-\d.]+ [-\d.]+", f"(at {x:g} {y:g}", proto, count=1)
        p = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, "hubhole" + text[:200] + str((x, y)))}")', p)
        new.append(p)
    out, last = [], 0
    for k, (a, b) in enumerate(spans):
        out.append(text[last:text.rfind("\n", 0, a)])
        if k == 0:
            out.append("".join(f"\n{indent}{p}" for p in new))
        last = b
    out.append(text[last:])
    return "".join(out)

def main():
    mod = HERE / "T1004625.pretty" / "QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm.kicad_mod"
    mod.write_text(thermal(mod.read_text()))
    pcb = HERE / f"{NAME}.kicad_pcb"
    text = pcb.read_text()
    spans = list(blocks(text, '(footprint "T1004625:QFN-88-1EP'))
    assert len(spans) == 2, len(spans)
    for a, b in reversed(spans):
        text = text[:a] + thermal(text[a:b]) + text[b:]
    pcb.write_text(text)
    print(f"r4_hub_holes: {len(PTS)} holes per hub")

if __name__ == "__main__":
    main()
