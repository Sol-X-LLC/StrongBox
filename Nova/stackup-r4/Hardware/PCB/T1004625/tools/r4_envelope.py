#!/usr/bin/env python3
"""R4 envelope items that need no re-route, applied as one idempotent text change. Standard library only.

usage: r4_envelope.py [--holes]  (run from anywhere; edits the design directory in place)
 1. Hub footprint U1/U2: exposed-pad ground holes 4 x 4 at 1.2 mm -> 6 x 6 at 0.8 mm (0.3 mm drill, 0.6 mm pad).
 2. Hub part: CYUSB3314-88LTXI -> CYUSB3314-88LTXS (-40..+105 C), after the pin-by-pin and pin-strap diff
    (002-11899 Rev *E Table 4 / 6 against 001-73643 Rev *W: no difference in 89 pins and 16 strap positions).
The B.Cu rule areas are added by tools/r4_keepouts.py (needs KiCad).
"""
import pathlib, re, sys, uuid

HERE = pathlib.Path(__file__).resolve().parent.parent
NAME = "T1004625-Orin-Camera-Connection"
OLD, NEW = "CYUSB3314-88LTXI", "CYUSB3314-88LTXS"
POS = [-2.0, -1.2, -0.4, 0.4, 1.2, 2.0]


def blocks(text, head):
    """(start, end) of every s-expression that starts with head, by paren matching outside strings"""
    for m in re.finditer(re.escape(head), text):
        depth, i, quoted = 0, m.start(), False
        while True:
            c = text[i]
            if quoted:
                if c == "\\":
                    i += 1
                elif c == '"':
                    quoted = False
            elif c == '"':
                quoted = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if not depth:
                    break
            i += 1
        yield m.start(), i + 1


def thermal(text):
    """replace the thru-hole pads 89 of one footprint text by the 6 x 6 field"""
    spans = list(blocks(text, '(pad "89" thru_hole'))
    if len(spans) == 36:
        return text
    assert len(spans) == 16, len(spans)
    proto = text[spans[0][0]:spans[0][1]]
    indent = text[text.rfind("\n", 0, spans[0][0]) + 1:spans[0][0]]
    new = []
    for x in POS:
        for y in POS:
            p = re.sub(r"\(at [-\d.]+ [-\d.]+", f"(at {x:g} {y:g}", proto, count=1)
            p = re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, proto + str((x, y)))}")', p)
            new.append(p)
    # keep every other pad where it is: cut the old ones, put the new field where the first was
    out, last = [], 0
    for k, (a, b) in enumerate(spans):
        a0 = text.rfind("\n", 0, a)
        out.append(text[last:a0])
        if k == 0:
            out.append("".join(f"\n{indent}{p}" for p in new))
        last = b
    out.append(text[last:])
    return "".join(out)


def holes():
    mod = HERE / "T1004625.pretty" / "QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm.kicad_mod"
    mod.write_text(thermal(mod.read_text()))
    pcb = HERE / f"{NAME}.kicad_pcb"
    text = pcb.read_text()
    spans = [s for s in blocks(text, '(footprint "T1004625:QFN-88-1EP')]
    assert len(spans) == 2, len(spans)
    for a, b in reversed(spans):
        text = text[:a] + thermal(text[a:b]) + text[b:]
    pcb.write_text(text)


def main():
    # --holes only together with a re-route: on the R1 copper the 36-hole field collides with tracks under both hubs
    if "--holes" in sys.argv:
        holes()
    for f in ("design.py", "generate_kicad.py", "generate_bom.py", "T1004625.kicad_sym", f"{NAME}.kicad_sch",
              f"{NAME}.kicad_pcb", "tools/verify_netlist.py"):
        p = HERE / f
        t = p.read_text()
        if f == "generate_bom.py":
            t = t.replace(f'"{OLD}": ("Infineon", "-40..+85", "none", "Fails +125C operating")',
                          f'"{NEW}": ("Infineon", "-40..+105", "AEC-Q100 grade S", "Fails +125C operating; replaces -88LTXI (pin and strap diff clean)")')
        p.write_text(t.replace(OLD, NEW))
    print("r4_envelope: applied")


if __name__ == "__main__":
    main()
