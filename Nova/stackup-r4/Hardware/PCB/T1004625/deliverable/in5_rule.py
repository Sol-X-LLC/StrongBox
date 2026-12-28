#!/usr/bin/env python3
"""in5_rule.py - stackup rule R1-IN5: no differential pair copper on In5.Cu. Pure standard library.

  python3 deliverable/in5_rule.py BOARD PRO      exit 0 PASS, 1 FAIL, 3 UNMEASURED
  python3 deliverable/in5_rule.py --selftest BOARD PRO   plants one pair segment on In5, expects FAIL

Pair nets = nets matched by the netclass patterns of the two 90 ohm classes in the project file.
Counted: track segments and track arcs (chord length) on each copper layer. Vias pass through In5 and
are not tracks. In5 sits one bondply ply from the split power layer In4, so it may carry no pair.
"""
import hashlib, json, math, re, sys

CLASSES = ("USB3_SS_90R", "USB2_HS_90R")
ITEM = re.compile(r'\n\t\((segment|arc)\n(.*?)\n\t\)', re.S)


def measure(text, pro):
    pats = [p["pattern"] for p in pro["net_settings"]["netclass_patterns"] if p["netclass"] in CLASSES]
    rx = re.compile("|".join("(?:%s)" % p for p in pats)) if pats else None
    mm, nets = {}, set()
    for kind, body in ITEM.findall(text):
        net = re.search(r'\(net "([^"]*)"\)', body)
        if not (rx and net and rx.fullmatch(net.group(1))):
            continue
        xy = lambda k: [float(v) for v in re.search(r"\(%s ([-0-9.]+) ([-0-9.]+)\)" % k, body).groups()]
        layer = re.search(r'\(layer "([^"]+)"\)', body).group(1)
        pts = [xy("start")] + ([xy("mid")] if kind == "arc" else []) + [xy("end")]
        mm[layer] = mm.get(layer, 0.0) + sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        nets.add(net.group(1))
    return mm, nets


def verdict(mm, nets):
    if not nets:
        return "UNMEASURED", 3
    return ("FAIL", 1) if mm.get("In5.Cu", 0.0) > 0 else ("PASS", 0)


def main():
    a = sys.argv[1:]
    selftest = a[:1] == ["--selftest"]
    a = a[selftest:]
    raw = open(a[0], "rb").read()
    text, pro = raw.decode(), json.load(open(a[1]))
    mm, nets = measure(text, pro)
    if selftest:
        planted = text.rstrip()[:-1] + ('\n\t(segment\n\t\t(start 1 1)\n\t\t(end 2 1)\n\t\t(width 0.14)\n\t\t'
                                        '(layer "In5.Cu")\n\t\t(net "%s")\n\t)\n)\n' % sorted(nets)[0])
        got = verdict(*measure(planted, pro))[0]
        print("IN5-RULE SELFTEST: planted 1.000 mm pair segment on In5.Cu -> %s" % got)
        sys.exit(0 if got == "FAIL" else 1)
    v, rc = verdict(mm, nets)
    print("board sha256 %s" % hashlib.sha256(raw).hexdigest())
    print("pair nets with track copper: %d" % len(nets))
    for layer in sorted(mm):
        print("  %-8s %10.3f mm" % (layer, mm[layer]))
    print("IN5-RULE: %s (pair copper on In5.Cu %.3f mm, limit 0 mm, source: the In5 rule of stackup/STACKUP.json, R1-IN5 / IN5)" % (v, mm.get("In5.Cu", 0.0)))
    sys.exit(rc)


if __name__ == "__main__":
    main()
