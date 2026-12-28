#!/usr/bin/env python3
"""Small scripted routing fixes on top of the pinned routing (text transform; idempotent; no KiCad needed).

usage: routefix_si.py <board.kicad_pcb> [--only skew_usb2,skew_ss,xtalk,couple]   (default: all; rewrites the board in place)

  skew_usb2  SI-07  USB2 D+ had one more via jumper than D-: the In2-outer-In2 jumper on D+ becomes plain In2 track.
  skew_ss    SI-06  TX2_USA_HTX_to_J1: a 0.2 mm trapezoid on USA_HTX_P adds about 0.17 mm to the short leg.
  xtalk      SI-09b DS4 beside DS5: move the two pairs apart over x = 84 to 112 mm on In2.Cu.
  couple     SI-01d/SI-02 where a pair runs parallel but spread out, close it to the 0.11 mm solved gap.
Zones must be refilled afterwards (tools/refill_zones.py).  Exit 1 if an expected object is missing.
"""
import re, sys, uuid

NS = uuid.UUID("6f1f7a52-9a1e-4f6f-9a53-2b1f0c1d7a10")
# (D+ net, jumper layer, end a, end b)
DIVES = {
    "F": [("DS3_DP", (83.7038, 17.0568), (83.1381, 17.6225)), ("DS4_DP", (119.9352, 38.96), (119.1352, 38.96)),
          ("DS5_DP", (113.9556, 39.94), (113.1556, 39.94)), ("DS7_DP", (136.2955, 98.0561), (135.7298, 97.4904)),
          ("DS8_DP", (132.8136, 115.853), (132.248, 115.2874)), ("USB_DP", (24.7203, 87.36), (25.5203, 87.36))],
    "B": [("DS3_DP", (98.4353, 16.76), (97.6353, 16.76)), ("DS4_DP", (121.2252, 38.96), (120.4252, 38.96)),
          ("DS5_DP", (115.2456, 39.94), (114.4456, 39.94)), ("DS7_DP", (137.2077, 98.9683), (136.642, 98.4026)),
          ("DS8_DP", (114.4797, 102.14), (113.6797, 102.14)), ("USB_DP", (20.9584, 90.7021), (21.5241, 90.1365))],
}
# chosen jumper per pair (measured, see the lane report)
CHOICE = {"DS3_DP": "F", "DS4_DP": "F", "DS5_DP": "F", "DS7_DP": "F", "DS8_DP": "F", "USB_DP": "F"}
# pair legs that run parallel but far apart: (P net, layer, P y, P x-ends, N y, N x-ends)
SPREAD = [
    ("DS5_HTX_P", "F.Cu", 39.6, (75.225, 76.625), 40.0, (75.225, 76.625)),
    ("DS5_HRX_P", "F.Cu", 58.8, (128.275, 130.449999), 59.2, (128.275, 130.449999)),
    ("USB_HTX_P", "In2.Cu", 92.8, (20.7, 25.12), 92.3, (20.7, 25.02)),
    ("USB_HRX_P", "F.Cu", 91.6, (19.55, 23.925), 91.2, (19.55, 23.924999)),
    ("USB_HRX_P", "F.Cu", 94.0, (63.374999, 64.775), 93.6, (63.375, 64.775)),
    ("DS6_HTX_P", "F.Cu", 82.7, (129.3, 130.75), 83.1, (129.3, 130.75)),
    ("DS6_HTX_P", "In2.Cu", 82.6, (124.58, 128.9), 83.2, (124.58, 128.9)),
    ("DS6_HRX_P", "F.Cu", 83.9, (127.275, 130.449999), 84.3, (127.274999, 130.449999)),
    ("DS8_HTX_P", "F.Cu", 95.6, (75.225, 77.324999), 96.0, (75.225, 77.325)),
    ("DS8_HRX_P", "F.Cu", 125.1, (128.275, 130.449999), 125.5, (128.275, 130.449999)),
    ("USA_HTX_P", "F.Cu", 36.8, (19.25, 20.799999), 36.4, (19.25, 20.7)),
    ("USA_HTX_P", "In2.Cu", 36.8, (21.1, 24.219999), 36.3, (21.1, 24.12)),
    ("USA_HTX_P", "In2.Cu", 36.85, (64.03, 65.425), 36.35, (64.03, 65.425)),
    ("USA_HRX_P", "F.Cu", 35.6, (19.55, 23.924999), 35.2, (19.55, 23.925)),
    ("DS4_HTX_P", "F.Cu", 38.4, (75.225, 76.625), 38.8, (75.225, 76.625)),
    ("DS4_HTX_P", "F.Cu", 37.0, (127.275, 130.449999), 37.4, (127.275, 130.449999)),
    ("DS4_HRX_P", "F.Cu", 38.2, (129.2, 130.75), 38.6, (129.3, 130.75)),
    ("DS4_HRX_P", "In2.Cu", 38.2, (126.78, 128.9), 38.7, (126.88, 128.9)),
    ("DS3_HTX_P", "F.Cu", 36.0, (75.225, 76.625), 36.4, (75.225, 76.625)),
    ("DS3_HTX_P", "F.Cu", 16.399999, (126.075, 130.449999), 16.8, (126.075, 130.449999)),
    ("DS3_HRX_P", "In2.Cu", 17.55, (125.43, 129.799999), 18.05, (125.43, 129.799999)),
    ("DS3_HRX_P", "In2.Cu", 34.75, (75.875, 78.97), 35.25, (75.875, 78.97)),
    ("DS7_HTX_P", "In2.Cu", 103.2, (127.98, 129.299999), 103.8, (127.98, 129.299999)),
    ("DS7_HRX_P", "F.Cu", 104.5, (128.275, 130.449999), 104.9, (128.275, 130.449999)),
    ("DS7_HRX_P", "F.Cu", 93.2, (75.225, 78.325), 93.6, (75.225, 78.325)),
]
# left as routed: closing these pushed return loss of their channel past -10 dB, nominal or at a tolerance / via-model
# corner, or made a failing corner worse (measured with the 2D cascade)
SKIP = ("DS3_HRX_P", "DS4_HRX_P", "DS6_HTX_P", "DS7_HTX_P", "USA_HTX_P", "USA_HRX_P", "USB_HTX_P", "USB_HRX_P")
MOVED = []


def blocks(s):
    for m in re.finditer(r"\n\t\((segment|via)\n.*?\n\t\)", s, re.S):
        yield m


def field(b, key):
    m = re.search(r"\(%s ([^()]*)\)" % key, b)
    return m.group(1).strip() if m else None


def pt(b, key):
    return tuple(float(v) for v in field(b, key).split())


def near(a, b):
    return abs(a[0] - b[0]) < 1e-4 and abs(a[1] - b[1]) < 1e-4


def net_of(b):
    return field(b, "net").strip('"').lstrip("/")


def find(s, kind, net, layer=None, a=None, b=None):
    for m in blocks(s):
        k, t = m.group(1), m.group(0)
        if k != kind or net_of(t) != net:
            continue
        if kind == "via":
            if near(pt(t, "at"), a):
                return m
        elif field(t, "layer").strip('"') == layer:
            p, q = pt(t, "start"), pt(t, "end")
            if (near(p, a) and near(q, b)) or (near(p, b) and near(q, a)):
                return m
    return None


def num(v):
    return ("%.6f" % v).rstrip("0").rstrip(".")


def segment(netfield, layer, width, a, b):
    uid = uuid.uuid5(NS, "%s|%s|%s,%s|%s,%s" % (netfield, layer, num(a[0]), num(a[1]), num(b[0]), num(b[1])))
    return ('\n\t(segment\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(width %s)\n\t\t(layer "%s")\n\t\t(net %s)\n\t\t(uuid "%s")\n\t)'
            % (num(a[0]), num(a[1]), num(b[0]), num(b[1]), width, layer, netfield, uid))


def replace(s, m, text):
    return s[:m.start()] + text + s[m.end():]


def polyline(s, net, layer, a, b, pts):
    """replace the straight segment a-b by the polyline a, *pts, b."""
    m = find(s, "segment", net, layer, a, b)
    chain = [a] + pts + [b]
    if m is None:
        if all(find(s, "segment", net, layer, p, q) for p, q in zip(chain, chain[1:])):
            return s                      # already applied
        sys.exit("routefix: missing segment %s %s %s-%s" % (net, layer, a, b))
    nf, w = field(m.group(0), "net"), field(m.group(0), "width")
    MOVED.append(net)
    return replace(s, m, "".join(segment(nf, layer, w, p, q) for p, q in zip(chain, chain[1:])))


def remove_dive(s, net, a, b, layer):
    outer = "F.Cu" if layer == "F" else "B.Cu"
    m = find(s, "segment", net, outer, a, b)
    if m is None:
        if find(s, "segment", net, "In2.Cu", a, b):
            return s
        sys.exit("routefix: missing jumper %s %s %s-%s" % (net, outer, a, b))
    nf, w = field(m.group(0), "net"), field(m.group(0), "width")
    s = replace(s, m, segment(nf, "In2.Cu", w, a, b))
    for p in (a, b):
        v = find(s, "via", net, a=p)
        if v is None:
            sys.exit("routefix: missing via %s %s" % (net, p))
        s = replace(s, v, "")
    MOVED.append(net)
    return s


def skew_usb2(s, choice):
    for layer in ("F", "B"):
        for net, a, b in DIVES[layer]:
            if choice[net] == layer:
                s = remove_dive(s, net, a, b, layer)
    return s


def skew_ss(s):
    y, h, x = 36.62, 0.2, 40.0
    return polyline(s, "USA_HTX_P", "In2.Cu", (27.050294, y), (63.450294, y),
                    [(x, y), (x + h, y + h), (x + 2 * h, y + h), (x + 3 * h, y)])


def xtalk(s, up=0.15, down=0.10, x0=84.0, x2=112.0):
    c = 0.099411                       # 0.24 mm pair offset * tan(22.5 deg): keeps the leg-to-leg gap through the bend
    def jog(x_a, x_b, y, dy):
        h = abs(dy)
        return [(x_a, y), (x_a + h, y + dy), (x_b, y + dy), (x_b + h, y)]
    s = polyline(s, "DS4_DP", "In2.Cu", (75.049705, 39.08), (119.0152, 39.08), jog(x0 - c, x2, 39.08, -up))
    s = polyline(s, "DS4_DM", "In2.Cu", (74.950294, 39.32), (122.5697, 39.32), jog(x0, x2 - c, 39.32, -up))
    s = polyline(s, "DS5_DM", "In2.Cu", (73.9497, 39.58), (122.0097, 39.58), jog(x0, x2 - c, 39.58, down))
    s = polyline(s, "DS5_DP", "In2.Cu", (71.650294, 39.82), (113.0356, 39.82), jog(x0 - c, x2, 39.82, down))
    return s


def couple(s, margin=0.1, gap_to=0.11):
    """SI-01d/SI-02: bring both legs of a spread pair to the solved gap. Mirrored jogs, so both legs gain the same length."""
    for i, (p, layer, yp, xp, yn, xn) in enumerate(SPREAD):
        if p in SKIP:
            continue
        n = p[:-4] + "_N_M" if p.endswith("_P_M") else p[:-2] + "_N"
        w = 0.14 if layer == "F.Cu" else 0.11
        d = (abs(yn - yp) - w - gap_to) / 2
        sign = 1 if yn > yp else -1
        lo, hi = max(xp[0], xn[0]) + margin, min(xp[1], xn[1]) - margin
        for net, y, ends, dy in ((p, yp, xp, sign * d), (n, yn, xn, -sign * d)):
            s = polyline(s, net, layer, (ends[0], y), (ends[1], y),
                         [(lo, y), (lo + d, y + dy), (hi - d, y + dy), (hi, y)])
    return s


def main():
    args = sys.argv[1:]
    path = args[0]
    only = args[args.index("--only") + 1].split(",") if "--only" in args else ["skew_usb2", "skew_ss", "xtalk", "couple"]
    choice = dict(CHOICE)
    if "--jumper" in args:             # experiment switch: F or B for all pairs
        choice = {k: args[args.index("--jumper") + 1] for k in choice}
    s = open(path, encoding="utf-8").read()
    if "skew_usb2" in only:
        s = skew_usb2(s, choice)
    if "skew_ss" in only:
        s = skew_ss(s)
    if "xtalk" in only:
        s = xtalk(s)
    if "couple" in only:
        s = couple(s)
    open(path, "w", encoding="utf-8").write(s)
    print("routefix: %s applied; nets changed: %s" % (",".join(only), " ".join(sorted(set(MOVED))) or "none (already applied)"))


if __name__ == "__main__":
    main()
