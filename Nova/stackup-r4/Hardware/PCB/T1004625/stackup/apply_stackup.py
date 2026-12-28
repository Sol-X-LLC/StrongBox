#!/usr/bin/env python3
"""apply_stackup.py - write the stackup of STACKUP.json into a KiCad 10 board and project. Idempotent.

Rewrites, as a text transform (the board is NOT re-saved by KiCad, no copper is touched):
  .kicad_pcb : the (stackup ...) block inside (setup ...), (general (thickness ...)), (property "STACKUP" ...)
  .kicad_pro : text_variables.STACKUP
  si-geometry.json (optional, --geometry): regenerated from STACKUP.json
Net classes and board-setup rule numbers are NOT changed: the chosen stackup keeps the routed widths/gaps.

Re-apply on any newer head of the board:
  python3 stackup/apply_stackup.py                      # defaults: files beside ../ of this script
  python3 stackup/apply_stackup.py --check              # exit 0 = already applied, 1 = would change
Pure standard library; safe on the coordinator host. Evidence class of what it writes: design data (ASSUMED/CALCULATED
values from STACKUP.json); nothing built or measured.
"""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.dirname(HERE)
STEM = "T1004625-Orin-Camera-Connection"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def num(x):
    s = ("%.4f" % x).rstrip("0").rstrip(".")
    return s if s else "0"


def block_span(s, start):
    """span of the s-expression starting at s[start]=='(' (string-aware)."""
    d = 0; i = start; instr = False
    while i < len(s):
        c = s[i]
        if instr:
            if c == "\\": i += 1
            elif c == '"': instr = False
        elif c == '"': instr = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return start, i + 1
        i += 1
    raise SystemExit("unbalanced s-expression")


def children(block):
    """top-level child s-expressions of a block '(name child child ...)'."""
    out = []; i = 1
    while i < len(block) - 1:
        if block[i] == "(":
            a, b = block_span(block, i); out.append(block[a:b]); i = b
        else: i += 1
    return out


KTYPE = {"F.Mask": "Top Solder Mask", "B.Mask": "Bottom Solder Mask", "F.SilkS": "Top Silk Screen", "B.SilkS": "Bottom Silk Screen"}


def stackup_block(J, keep_tail, ind="\t\t"):
    t1, t2 = ind + "\t", ind + "\t\t"
    L = ["(stackup"]
    def layer(name, rows):
        L.append('%s(layer "%s"' % (t1, name)); L.extend(t2 + r for r in rows); L.append(t1 + ")")
    layer("F.SilkS", ['(type "Top Silk Screen")'])
    for l in J["layers"]:
        if l["type"] == "soldermask":
            layer(l["name"], ['(type "%s")' % KTYPE[l["name"]], "(thickness %s)" % num(l["t_mm"]), '(material "%s")' % l.get("material", "LPI solder mask"),
                              "(epsilon_r %s)" % num(l["er"]), "(loss_tangent %s)" % num(l["df"])])
        elif l["type"] == "copper":
            layer(l["name"], ['(type "copper")', "(thickness %s)" % num(l["t_mm"])])
        else:
            layer(l["name"], ['(type "%s")' % l["type"], "(thickness %s)" % num(l["t_mm"]),
                              '(material "%s")' % l["kicad_material"], "(epsilon_r %s)" % num(l["er"]), "(loss_tangent %s)" % num(l["df"])])
    layer("B.SilkS", ['(type "Bottom Silk Screen")'])
    L.extend(t1 + k for k in keep_tail)
    L.append(ind + ")")
    return "\n".join(L)


def apply_pcb(text, J):
    m = re.search(r"\n(\t*)\(setup\b", text)
    if not m: raise SystemExit("no (setup block in board")
    sa, sb = block_span(text, m.start() + 1 + len(m.group(1)))
    setup = text[sa:sb]
    names = [l["name"] for l in J["layers"] if l["type"] == "copper"]
    board_cu = re.findall(r'\(\d+ "([^"]+\.Cu)" ', text[:sa])
    if board_cu != names:
        raise SystemExit("copper layer set differs: board %s vs STACKUP.json %s" % (board_cu, names))
    ms = re.search(r"\n(\t*)\(stackup\b", setup)
    if ms:
        a, b = block_span(setup, ms.start() + 1 + len(ms.group(1)))
        tail = [c for c in children(setup[a:b]) if not c.startswith("(layer")]
        ind = ms.group(1)
    else:
        a = b = setup.index("\n") + 1 + len(m.group(1)) + 1; tail = []; ind = m.group(1) + "\t"
    if not tail: tail = ['(copper_finish "ENIG")', "(dielectric_constraints yes)"]
    tail = [re.sub(r"\s+", " ", c) for c in tail]
    new = stackup_block(J, tail, ind)
    setup2 = setup[:a] + new + ("" if ms else "\n" + ind) + setup[b:]
    text = text[:sa] + setup2 + text[sb:]
    thick = num(J["kicad_board_thickness_mm"])
    text, n = re.subn(r"(\(general\s*\(thickness )[0-9.]+(\))", lambda k: k.group(1) + thick + k.group(2), text, count=1)
    if n != 1: raise SystemExit("no (general (thickness ...)) in board")
    prop = '(property "STACKUP" "%s")' % J["kicad_stackup_property"]
    text, n = re.subn(r'\n\t\(property "STACKUP" "[^"]*"\)', "\n\t" + prop, text, count=1)
    if n != 1:  # add after the setup block
        sa, sb = block_span(text, text.index("(setup", 0)); text = text[:sb] + "\n\t" + prop + text[sb:]
    return text


def apply_pro(text, J):
    val = json.dumps(J["kicad_stackup_property"])
    text2, n = re.subn(r'("STACKUP"\s*:\s*)"(?:[^"\\]|\\.)*"', lambda k: k.group(1) + val, text, count=1)
    if n != 1:
        text2, n = re.subn(r'("text_variables"\s*:\s*\{)', lambda k: k.group(1) + '\n    "STACKUP": ' + val + ("," if not re.search(r'"text_variables"\s*:\s*\{\s*\}', text) else ""), text, count=1)
        if n != 1: raise SystemExit("no text_variables in project")
    json.loads(text2)
    return text2


def geometry(J):
    g = J["geometry_90ohm"]
    lad = os.path.join(HERE, "pair-ladder.json")      # tools/r4_ladder.py: every pair geometry the board may carry
    extra = {}
    if os.path.exists(lad):
        K = json.load(open(lad))
        if K.get("rows_sha256") == J.get("rows_sha256"):
            extra = {"ladder": K}
    return dict(_geometry(J, g), **extra)


def _geometry(J, g):
    return {
        "status": "from stackup/STACKUP.json (%s) by stackup/apply_stackup.py; CALCULATED with a 2D field solver, nothing built or measured; pressed thicknesses need fabricator confirmation" % J["status"],
        "stackup_name": J["kicad_stackup_property"],
        "tolerance_pct": 10, "f_GHz": J["f_GHz"],
        "outer": {"width_mm": g["outer"]["width_mm"], "gap_mm": g["outer"]["gap_mm"], "layers": g["outer"]["layers"], "zdiff_ohm": g["outer"]["zdiff_ohm"], "type": g["outer"]["type"]},
        "inner": {"width_mm": g["inner"]["width_mm"], "gap_mm": g["inner"]["gap_mm"], "layers": g["inner"]["layers"], "zdiff_ohm": g["inner"]["zdiff_ohm"], "type": g["inner"]["type"]},
        "solver": g["solver"],
        "stackup": [{k: l[k] for k in ("name", "type", "t_mm", "material", "er", "df", "construction", "function") if k in l} for l in J["layers"]],
        "previous": J.get("replaces", "none recorded") + " - superseded; see stackup/STACKUP.md for what changes",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--board", default=os.path.join(DESIGN, STEM + ".kicad_pcb"))
    ap.add_argument("--pro", default=os.path.join(DESIGN, STEM + ".kicad_pro"))
    ap.add_argument("--stackup", default=os.path.join(HERE, "STACKUP.json"))
    ap.add_argument("--geometry", default=os.path.join(DESIGN, "si-geometry.json"), help="si-geometry.json to regenerate ('' to skip)")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if anything would change")
    a = ap.parse_args()
    J = json.load(open(a.stackup))
    jobs = [(a.board, lambda t: apply_pcb(t, J))]
    if a.pro: jobs.append((a.pro, lambda t: apply_pro(t, J)))
    if a.geometry: jobs.append((a.geometry, lambda t: json.dumps(geometry(J), indent=1) + "\n"))
    changed = 0
    for path, fn in jobs:
        old = open(path, "rb").read() if os.path.exists(path) else b""
        new = fn(old.decode("utf-8")).encode("utf-8")
        if fn(new.decode("utf-8")).encode("utf-8") != new: raise SystemExit("not idempotent on " + path)
        st = "unchanged" if new == old else ("would change" if a.check else "written")
        changed += new != old
        if new != old and not a.check:
            tmp = path + ".tmp"; open(tmp, "wb").write(new); os.replace(tmp, path)
        print("%-12s %s  %s -> %s" % (st, os.path.basename(path), sha(old)[:12], sha(new)[:12]))
    print("stackup: %s [%s]" % (J["kicad_stackup_property"], J["status"]))
    sys.exit(1 if (a.check and changed) else 0)


if __name__ == "__main__":
    main()
