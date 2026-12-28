#!/usr/bin/env python3
"""Connector-side SuperSpeed routing of all 8 USB-C ports from one hand-designed template.

Every port is the same circuit: receptacle -> flow-through ESD array -> (TX only: series AC capacitor) -> mux.
In port-local coordinates (u = from the receptacle centre towards the board interior, v = across; right-edge
ports map (u, v) -> (jx - u, jy + v), left-edge ports -> (jx + u, jy - v)) the eight ports are copies, so the
pairs are drawn once, coupled, on F.Cu with no vias, and copied to each port. Every section (mux-cap, cap-ESD,
ESD-receptacle) is length-matched on its own with one 45 degree bump on the shorter leg.

usage: port_template.py placement          edit placement.json (ESD arrays and TX capacitors in line)
       port_template.py route BOARD        replace the connector-side SuperSpeed copper in routes.json
                                           (BOARD = a board generated with the new placement)
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pcbnew
import design as D

T = pcbnew.ToMM
W, HALF = 0.14, 0.125                      # F.Cu solved geometry: width 0.14, gap 0.11 (pitch 0.25)
# Receptacles moved outward so the screw-lock overmold clears the board edge (grips-design PCB request 1).
# The port frame stays at the earlier receptacle centre; every receptacle-side constant is reduced by SHIFT.
SHIFT = 0.6
CENTRE_X = {j: (4.935 if j <= 2 else 145.065) for j in range(1, 9)}
PLACE = os.path.join(HERE, "placement.json")
ROUTES = os.path.join(HERE, "routes.json")


class Port:
    def __init__(self, j, jx, jy):
        self.j, self.jx, self.jy, self.s = j, jx, jy, -1 if jx > 75 else 1

    def g(self, p):                        # local -> board
        return (self.jx + self.s * p[0], self.jy - self.s * p[1])

    def l(self, p):                        # board -> local
        return (self.s * (p[0] - self.jx), -self.s * (p[1] - self.jy))


def unit(a, b):
    n = math.dist(a, b)
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def length(p):
    return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def offset(path, d):
    """mitred offset of a polyline, d > 0 to the left of travel"""
    lines = []
    for a, b in zip(path, path[1:]):
        u = unit(a, b)
        n = (-u[1] * d, u[0] * d)
        lines.append(((a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])))
    out = [lines[0][0]]
    for (a, b), (c, e) in zip(lines, lines[1:]):
        r, s = (b[0] - a[0], b[1] - a[1]), (e[0] - c[0], e[1] - c[1])
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-12:
            out.append(b)
            continue
        t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
        out.append((a[0] + t * r[0], a[1] + t * r[1]))
    out.append(lines[-1][1])
    return out


def fan(pad, line, lead):
    """from a pad onto the offset line: straight `lead`, one 45 degree merge, then the line"""
    u = unit(line[0], line[1])
    n = (-u[1], u[0])
    rel = (pad[0] - line[0][0], pad[1] - line[0][1])
    along, across = rel[0] * u[0] + rel[1] * u[1], rel[0] * n[0] + rel[1] * n[1]
    a = (pad[0] + u[0] * lead, pad[1] + u[1] * lead)
    b = (a[0] + (u[0] - n[0] * (1 if across > 0 else -1)) * abs(across),
         a[1] + (u[1] - n[1] * (1 if across > 0 else -1)) * abs(across))
    assert (along + lead + abs(across)) < math.dist(line[0], line[1]) + 1e-6, ("fan longer than first segment", pad, line[:2])
    return [pad, a, b] + line[1:]


def side_of(center, p):
    u = unit(center[0], center[1])
    return 1 if (p[0] - center[0][0]) * -u[1] + (p[1] - center[0][1]) * u[0] > 0 else -1


def pair(center, starts, ends, lead=(0.05, 0.05)):
    """center: centreline from the start pads to the end pads; starts/ends = (P pad, N pad)"""
    sp = side_of(center, starts[0])
    legs = []
    rev = center[::-1]
    for k, sgn in ((0, sp), (1, -sp)):
        line = offset(center, sgn * HALF)
        path = fan(starts[k], line, lead[0])
        back = fan(ends[k], path[::-1], lead[1]) if ends[k] is not None else path[::-1]
        assert ends[k] is None or side_of(rev, ends[k]) == -sgn, ("pair would twist", center, starts, ends)
        legs.append(clean(back[::-1]))
    return legs


def clean(path):
    out = [path[0]]
    for p in path[1:]:
        if math.dist(out[-1], p) > 1e-4:
            out.append(p)
    i = 1
    while i < len(out) - 1:                # merge collinear pieces
        u, v = unit(out[i - 1], out[i]), unit(out[i], out[i + 1])
        if abs(u[0] * v[1] - u[1] * v[0]) < 1e-6 and u[0] * v[0] + u[1] * v[1] > 0:
            del out[i]
        else:
            i += 1
    return out


def bump(path, other, extra, avoid=()):
    """lengthen path by `extra` mm with one trapezoid bump on its longest straight piece, away from `other`"""
    h = extra / (2 * (math.sqrt(2) - 1))
    flat = 0.15
    cands = sorted(range(1, len(path)), key=lambda i: -math.dist(path[i - 1], path[i]))
    for i in cands:
        if i in avoid:
            continue
        a, b = path[i - 1], path[i]
        L = math.dist(a, b)
        need = 2 * h + flat
        if L < need + 0.1:
            break
        u = unit(a, b)
        n = (-u[1], u[0])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        near = min(((q0[0] + (q1[0] - q0[0]) * t / 20, q0[1] + (q1[1] - q0[1]) * t / 20)
                    for q0, q1 in zip(other, other[1:]) for t in range(21)), key=lambda q: math.dist(q, mid))
        sgn = -1 if (near[0] - mid[0]) * n[0] + (near[1] - mid[1]) * n[1] > 0 else 1
        at = lambda s, off: (a[0] + u[0] * s + n[0] * off * sgn, a[1] + u[1] * s + n[1] * off * sgn)
        s0 = (L - need) / 2
        return path[:i] + [at(s0, 0), at(s0 + h, h), at(s0 + h + flat, h), at(s0 + need, 0)] + path[i:]
    raise RuntimeError(f"no room for a {extra:.3f} mm bump")


def match(legs, label, log):
    d = length(legs[0]) - length(legs[1])
    if abs(d) > 0.1:
        k = 1 if d > 0 else 0
        legs[k] = bump(legs[k], legs[1 - k], abs(d) - 0.01)
    log.append((label, length(legs[0]), length(legs[1])))
    return legs


def pads_of(board):
    out, parts = {}, {}
    for f in board.GetFootprints():
        parts[f.GetReference()] = f
        for p in f.Pads():
            c = p.GetPosition()
            out.setdefault((f.GetReference(), p.GetNumber()), (T(c.x), T(c.y)))
    return out, parts


def template(port, pads, netpads):
    """-> {net: [polyline in board mm, ...]} and the skew log"""
    j = port.j
    out, log = {}, []

    def pad(net, kind):
        ref, num = netpads[net][kind]
        return port.l(pads[(ref, num)])

    def emit(name, legs):
        for net, path in zip(name, legs):
            out.setdefault(net, []).append([port.g(p) for p in path])

    def nets(lane, m=""):
        return (f"J{j}_{lane}_P{m}", f"J{j}_{lane}_N{m}")

    def both(lane, kind, m=""):
        return (pad(nets(lane, m)[0], kind), pad(nets(lane, m)[1], kind))

    def mid(a):
        return ((a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2)

    for lane in ("TX1", "TX2", "RX1", "RX2"):
        # through the ESD package
        for net in nets(lane):
            a, b = netpads[net]["ein"], netpads[net]["eout"]
            out.setdefault(net, []).append([pads[a], pads[b]])

    # ---- ESD array -> receptacle
    for lane, v in (("RX2", -2.25), ("TX1", 2.25)):
        st, en = both(lane, "eout"), both(lane, "conn")
        c = [mid(st), mid(en)]
        emit(nets(lane), match(pair(c, st, en, (0.1, 0.1)), f"J{j}_{lane} esd-conn", log))
    for lane, sg in (("TX2", -1), ("RX1", 1)):          # B-row pads, past the A row; the two are mirror images
        st = both(lane, "eout")
        P, N = both(lane, "conn")
        # down the corridor between the two pad rows as a coupled pair (u 2.265..2.865 holds 0.39 mm of pair),
        # then each leg turns into its own pad; the near pad's leg is the one on the pad side, so nothing crosses
        c = [mid(st), (4.5, 3.75 * sg), (4.21, 3.46 * sg), (2.685 - SHIFT, 3.46 * sg), (2.565 - SHIFT, 3.34 * sg), (2.565 - SHIFT, 2.6 * sg)]
        legs = pair(c, st, (None, None), (0.05, 0.0))
        for k, q in enumerate((P, N)):
            u_leg = legs[k][-1][0]
            # the far pad's leg cuts its corner at 45 degrees (0.5 mm), which evens the two legs without a bump
            d = 0.52 if abs(q[1]) < 2.0 else 0.1
            legs[k] = clean(legs[k] + [(u_leg, q[1] + d * sg), (u_leg - d, q[1]), q])
        emit(nets(lane), match(legs, f"J{j}_{lane} esd-conn", log))

    # ---- capacitor / mux -> ESD array
    cap2, cap1 = both("TX2", "cconn"), both("TX1", "cconn")
    v2, v1 = mid(cap2)[1], mid(cap1)[1]
    vr = (v2 + v1) / 2
    st, en = cap2, both("TX2", "ein")
    c = [mid(st), (8.3, v2), (7.85, v2 - 0.45), (7.85, -3.3), (7.4, -3.75), mid(en)]
    emit(nets("TX2"), match(pair(c, st, en), f"J{j}_TX2 cap-esd", log))
    st, en = cap1, both("TX1", "ein")
    c = [mid(st), (7.6, v1), (7.6 - abs(2.25 - v1), 2.25), mid(en)]
    emit(nets("TX1"), match(pair(c, st, en), f"J{j}_TX1 cap-esd", log))
    st, en = both("RX2", "mux"), both("RX2", "ein")
    v0 = mid(st)[1]
    c = [mid(st), (10.8, v0), (10.8 - abs(vr - v0), vr), (7.5, vr), (7.0, vr - 0.5), (7.0, -1.75), (6.5, -2.25), mid(en)]
    emit(nets("RX2"), match(pair(c, st, en, (0.05, 0.05)), f"J{j}_RX2 mux-esd", log))
    st, en = both("RX1", "mux"), both("RX1", "ein")
    u0, vp = mid(st)
    c = [mid(st), (u0, 3.4), (u0 - 0.35, 3.75), mid(en)]
    emit(nets("RX1"), match(pair(c, st, en, (0.3, 0.05)), f"J{j}_RX1 mux-esd", log))

    # ---- mux -> capacitor
    for lane in ("TX1", "TX2"):
        st, en = both(lane, "mux", "_M"), both(lane, "cmux", "_M")
        a, b = mid(st), mid(en)
        d = abs(b[1] - a[1])
        c = [a, (10.75, a[1]), (10.75 - d, b[1]), b] if d > 1e-3 else [a, b]
        emit(nets(lane, "_M"), match(pair(c, st, en, (0.02, 0.02)), f"J{j}_{lane}_M mux-cap", log))
    return out, log


def usb2_template(port, pads):
    """Receptacle end of D+/D-: flow-through of the D303 array and the A/B row links. D+ stays on F.Cu; D- crosses
    under it on B.Cu to a fork via between the rows. The B-row branch of D+ and of D- is longer than the A-row
    branch by the same amount, so one tuned trunk matches both plug orientations."""
    j = port.j
    nets = D.nets()
    name = "US" + "AB"[j - 1] if j <= 2 else f"DS{j}"
    dp, dm = name + "_DP", name + "_DM"

    def esd_pads(net):
        a, b = sorted((pads[k] for k in nets[net] if k[0] == f"D{j}03"), key=lambda q: port.l(q)[0])
        return port.l(a), port.l(b)          # (receptacle side, hub side)
    (pc, ph), (mc, mh) = esd_pads(dp), esd_pads(dm)
    S = SHIFT
    A6, B6, A7, B7 = (3.215 - S, 0.5), (1.915 - S, -0.25), (3.215 - S, -0.5), (1.915 - S, 0.25)
    V1, V2, u3 = (2.565 - S, -0.55), (2.435 - S, 0.27), 4.25 - S
    feed_p = [pc, (4.1 - S, pc[1]), (4.1 - S - abs(pc[1] - 0.5), 0.5), A6]
    link_p = [A6, (2.78 - S, 0.5), (2.78 - S, 0.05), (2.53 - S, -0.2), (2.1 - S, -0.2), (2.05 - S, -0.25), B6]
    feed_m = [mc, (u3, mc[1])]
    under = [(u3, mc[1]), (3.3 - S, mc[1]), (2.9 - S, mc[1] - 0.4), (2.9 - S, -0.315), V1]
    tail_a = [V1, (2.9 - S, -0.5), A7]
    link_m_b = [V1, V2]
    link_m_f = [V2, (2.25 - S, 0.25), B7]
    extra_p = length(link_p) - math.dist(A6, (2.865, 0.5)) * 0
    want = length(link_p)                                     # B6 minus A6 (branch at the A6 pad)
    have = length(link_m_b) + length(link_m_f) - length(tail_a)
    if want - have > 0.05:                                    # detour on the empty B.Cu under the connector
        h = (want - have) / 2
        link_m_b = [V1, (V1[0] - h * 0.0, V1[1]), (V1[0] - 0.0, V1[1]), V2]
        mid = ((V1[0] + V2[0]) / 2, (V1[1] + V2[1]) / 2)
        base = math.dist(V1, V2)
        off = math.sqrt(((base + want - have) / 2) ** 2 - (base / 2) ** 2)
        ux, uy = unit(V1, V2)
        link_m_b = [V1, (mid[0] - uy * off, mid[1] + ux * off), V2]
        if link_m_b[1][0] > V1[0]:
            link_m_b = [V1, (mid[0] + uy * off, mid[1] - ux * off), V2]
    g = lambda path: [port.g(q) for q in clean(path)]
    esd = lambda net: [pads[k] for k in nets[net] if k[0] == f"D{j}03"]
    tracks = [("F.Cu", dp, g(feed_p)), ("F.Cu", dp, g(link_p)), ("F.Cu", dm, g(feed_m)), ("B.Cu", dm, g(under)),
              ("F.Cu", dm, g(tail_a)), ("B.Cu", dm, g(link_m_b)), ("F.Cu", dm, g(link_m_f)),
              ("F.Cu", dp, esd(dp)), ("F.Cu", dm, esd(dm))]
    vias = [(dm, port.g((u3, mc[1]))), (dm, port.g(V1)), (dm, port.g(V2))]
    a_len = (length(feed_p), length(feed_m) + length(under) + length(tail_a))
    b_len = (a_len[0] + length(link_p), length(feed_m) + length(under) + length(link_m_b) + length(link_m_f))
    return tracks, vias, (a_len, b_len)


def extras(port, pads):
    """CC2 (ESD array -> B5, under the D- links on B.Cu) and the B1/B12 ground pads (stub and via on the edge side),
    which the pair copper leaves no other way out."""
    j, S = port.j, SHIFT
    cc2 = f"J{j}_CC2"
    ref, num = next(k for k in D.nets()[cc2] if k[0] == f"D{j}03" and port.l(pads[k])[0] < 5.4)
    a = port.l(pads[(ref, num)])
    b5 = (1.915 - S, -0.75)
    v1, v2 = (4.25 - S, a[1]), (2.565 - S, -1.05)
    g = lambda path: [port.g(q) for q in clean(path)]
    tracks = [("F.Cu", cc2, g([a, v1])), ("B.Cu", cc2, g([v1, (v1[0] - 0.4, v2[1]), v2])),
              ("F.Cu", cc2, g([v2, (v2[0] - 0.4, b5[1]), b5]))]
    vias = [(cc2, port.g(v1)), (cc2, port.g(v2))]
    for sg in (-1, 1):             # out past the end of the F.Cu keep-out under the receptacle (|v| <= 3.5)
        path = [(1.315, 3.0 * sg), (1.315, 3.3 * sg), (1.165, 3.45 * sg), (0.965, 3.45 * sg), (0.665, 3.75 * sg)]
        tracks.append(("F.Cu", "GND", g(path)))
        vias.append(("GND", port.g(path[-1])))
    for ref in (f"D{j}01", f"D{j}02"):     # array ground pads, in line with the receptacle's corner ground pads
        a, b = sorted((port.l(pads[ref, "3"]), port.l(pads[ref, "8"])))
        sg = 1 if a[1] > 0 else -1
        tracks.append(("F.Cu", "GND", g([(3.215 - S, 3.0 * sg), a, b]), 0.2))
    vbus = D.PARTS[f"J{j}"]["pins"]["A4"]
    for sg in (-1, 1):             # B-row VBUS pad to the A-row VBUS pad beside it (B4-A9, B9-A4)
        path = [(1.915 - S, 1.25 * sg), (2.085 - S, 1.42 * sg), (3.05 - S, 1.42 * sg), (3.215 - S, 1.5 * sg)]
        tracks.append(("F.Cu", vbus, g(path), 0.15))
    return tracks, vias


def as_records(tracks, vias):
    t = [[layer, net] + [int(round(v * 1e6)) for v in (*a, *b, width[0] if width else 0.1)]
         for layer, net, path, *width in tracks for a, b in zip(path, path[1:]) if math.dist(a, b) > 1e-4]
    return t, [[net, int(round(q[0] * 1e6)), int(round(q[1] * 1e6)), 400000, 200000] for net, q in vias]


def netpad_table(j, parts, pads):
    """per net of port j: which pad plays which role"""
    nets = D.nets()
    t = {}
    for lane in ("TX1", "TX2", "RX1", "RX2"):
        for pol in "PN":
            for m in ("", "_M") if lane.startswith("TX") else ("",):
                net = f"J{j}_{lane}_{pol}{m}"
                e = t.setdefault(net, {})
                for ref, num in nets[net]:
                    if ref[0] == "J":
                        e["conn"] = (ref, num)
                    elif ref.startswith("UM"):
                        e["mux"] = (ref, num)
                    elif ref[0] == "C":
                        e["cmux" if m else "cconn"] = (ref, num)
                    else:
                        d = e.setdefault("_esd", [])
                        d.append((ref, num))
                if "_esd" in e:            # eout = the pad nearer the receptacle
                    jx = pads[e["conn"]][0]
                    a, b = sorted(e.pop("_esd"), key=lambda k: abs(pads[k][0] - jx))
                    e["eout"], e["ein"] = a, b
    return t


def placement():
    """D*01/D*02 on the line of the receptacle pins; TX capacitors on the line of the mux pins"""
    P = json.load(open(PLACE))
    for j in range(1, 9):
        jx, jy = CENTRE_X[j], P[f"J{j}"][1]
        port = Port(j, jx, jy)
        P[f"J{j}"][0] = round(jx - port.s * SHIFT, 4)          # outward
        esd_u = port.l(P[f"D{j}02"][:2])[0]
        for ref, v in ((f"D{j}02", -3.0), (f"D{j}01", 3.0)):
            x, y = port.g((esd_u, v))
            P[ref][:2] = [round(x, 4), round(y, 4)]
        # mux pin centres of the TX pairs, port local (pins 21/20 = TX2, 17/16 = TX1)
        muy = port.l(P[f"UM{j}"][:2])[1]
        c2, c1 = muy + 0.0 - 0.1, muy + 1.6 + 0.15
        caps = {}
        for ref, p in D.PARTS.items():
            a = p["pins"].get("1") or ""
            if ref[0] == "C" and a.startswith(f"J{j}_TX") and a.endswith("_M"):
                caps[(a[3:6], a.split("_")[2])] = ref
        u = port.l(P[caps[("TX1", "P")]][:2])[0]
        for (lane, pol), v in ((("TX2", "P"), c2 - 0.35), (("TX2", "N"), c2 + 0.35),
                               (("TX1", "N"), c1 - 0.35), (("TX1", "P"), c1 + 0.35)):
            x, y = port.g((u, v))
            P[caps[(lane, pol)]][:2] = [round(x, 4), round(y, 4)]
    json.dump(P, open(PLACE, "w"), indent=0, sort_keys=True)


def seg_dist_rect(a, b, r):
    import route as R
    return R.Item("?", (0,), rect=r).dist_seg(a, b)


def rect_of(p):
    bb = p.GetBoundingBox()
    return (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))


def template_fixed(ref):
    if ref[0] in "JU" or (ref[0] == "D" and ref[-2:] in ("01", "02", "03")):
        return True
    a = D.PARTS[ref]["pins"].get("1") or ""
    return ref[0] == "C" and "_TX" in a and a.endswith("_M")


def relocate(parts, new, nets):
    """move every passive whose pads or courtyard are in the way of the template (nearest legal spot)"""
    import generate_kicad as G
    P = json.load(open(PLACE))
    segs = [((t[2] / 1e6, t[3] / 1e6), (t[4] / 1e6, t[5] / 1e6), t[1]) for t in new if t[0] == "F.Cu"]
    info = {}
    for ref, f in parts.items():
        if ref not in D.PARTS:
            continue
        info[ref] = (G.bbox(f, 0.0), [(rect_of(p), p.GetNetname()) for p in f.Pads()], f.IsFlipped())

    def pads_clear(pads):
        for r, net in pads:
            for a, b, n in segs:
                if n != net and seg_dist_rect(a, b, r) < W / 2 + 0.12:
                    return False
        return True
    moved = []
    for ref in sorted(info):
        box, pads, back = info[ref]
        if back or template_fixed(ref):
            continue
        clash = any(G.overlap(box, info[o][0]) for o in info if o != ref and template_fixed(o))
        if not clash and pads_clear(pads):
            continue
        cx, cy = P[ref][0], P[ref][1]
        best = None
        for k in range(1, 200):
            r = k * 0.1
            for i in range(max(8, int(2 * math.pi * r / 0.1))):
                a = 2 * math.pi * i / max(8, int(2 * math.pi * r / 0.1))
                dx, dy = round(r * math.cos(a), 2), round(r * math.sin(a), 2)
                nbox = (box[0] + dx - 0.1, box[1] + dy - 0.1, box[2] + dx + 0.1, box[3] + dy + 0.1)
                if nbox[0] < 0.5 or nbox[1] < 0.5 or nbox[2] > G.BW - 0.5 or nbox[3] > G.BH - 0.5:
                    continue
                if any(G.overlap(nbox, info[o][0]) for o in info if o != ref and not info[o][2]):
                    continue
                hk = 1.7 + G.HOLE_CLEAR + 0.01
                if any(G.overlap(nbox, (hx - hk, hy - hk, hx + hk, hy + hk)) for hx, hy in G.HOLES):
                    continue
                npads = [((p[0] + dx, p[1] + dy, p[2] + dx, p[3] + dy), n) for p, n in pads]
                if not pads_clear(npads):
                    continue
                best = (dx, dy, nbox, npads)
                break
            if best:
                break
        assert best, ("no free spot for", ref)
        dx, dy, nbox, npads = best
        info[ref] = ((box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy), npads, back)
        P[ref][0], P[ref][1] = round(cx + dx, 4), round(cy + dy, 4)
        moved.append((ref, round(math.hypot(dx, dy), 2)))
    json.dump(P, open(PLACE, "w"), indent=0, sort_keys=True)
    return moved


def purge(board, new, tracks, vias, nets, newvias):
    """drop copper of other nets that now collides with the template or with a moved pad"""
    import route as R
    segs = [((t[2] / 1e6, t[3] / 1e6), (t[4] / 1e6, t[5] / 1e6), t[1], t[0], t[6] / 2e6) for t in new]
    nv = [((v[1] / 1e6, v[2] / 1e6), v[0]) for v in newvias]
    pads = []
    for f in board.GetFootprints():
        for p in f.Pads():
            ls = {n for n, i in (("F.Cu", pcbnew.F_Cu), ("In2.Cu", pcbnew.In2_Cu), ("In5.Cu", pcbnew.In5_Cu), ("B.Cu", pcbnew.B_Cu))
                  if p.IsOnLayer(i) or p.HasHole()}
            pads.append((rect_of(p), p.GetNetname(), ls))

    def bad_track(t):
        a, b, h = (t[2] / 1e6, t[3] / 1e6), (t[4] / 1e6, t[5] / 1e6), t[6] / 2e6
        if any(l == t[0] and R.seg_seg(a, b, c, d) < h + w + 0.09 - 1e-4 for c, d, n, l, w in segs if n != t[1]):
            return True
        if any(R.seg_pt(a, b, q) < h + 0.2 + 0.09 - 1e-4 for q, n in nv if n != t[1]):
            return True
        lo, hi = (min(a[0], b[0]) - h - 0.1, min(a[1], b[1]) - h - 0.1), (max(a[0], b[0]) + h + 0.1, max(a[1], b[1]) + h + 0.1)
        return any(n != t[1] and t[0] in ls and r[0] < hi[0] and r[2] > lo[0] and r[1] < hi[1] and r[3] > lo[1]
                   and seg_dist_rect(a, b, r) < h + 0.09 - 1e-4 for r, n, ls in pads)

    def bad_via(v):
        q, h = (v[1] / 1e6, v[2] / 1e6), v[3] / 2e6
        if any(R.seg_pt(c, d, q) < h + w + 0.09 - 1e-4 for c, d, n, l, w in segs if n != v[0]):
            return True
        if any(math.dist(q, p2) < h + 0.2 + 0.09 for p2, n in nv if n != v[0]):
            return True
        return any(n != v[0] and seg_dist_rect(q, q, r) < h + 0.09 - 1e-4 for r, n, ls in pads
                   if abs(r[0] - q[0]) < 6 and abs(r[1] - q[1]) < 6)
    kt = [t for t in tracks if not bad_track(t)]
    kv = [v for v in vias if not bad_via(v)]
    hit = sorted({t[1] for t in tracks if bad_track(t)} | {v[0] for v in vias if bad_via(v)})
    print("purged tracks", len(tracks) - len(kt), "vias", len(vias) - len(kv), "nets", len(hit), hit)
    return kt, kv


def route(board_path):
    board = pcbnew.LoadBoard(board_path)
    pads, parts = pads_of(board)
    r = json.load(open(ROUTES))
    new, nets, logs, uvias, offsets = [], set(), [], [], []
    for j in range(1, 9):
        port = Port(j, CENTRE_X[j], T(parts[f"J{j}"].GetPosition().y))
        out, log = template(port, pads, netpad_table(j, parts, pads))
        logs += log
        for net, paths in out.items():
            nets.add(net)
            for path in paths:
                for a, b in zip(path, path[1:]):
                    if math.dist(a, b) > 1e-4:
                        new.append(["F.Cu", net] + [int(round(v * 1e6)) for v in (*a, *b, W)])
        tracks, vias, (al, bl) = usb2_template(port, pads)
        offsets.append((j, al[0] - al[1], bl[0] - bl[1]))
        for layer, net, path in tracks:
            nets.add(net)
            for a, b in zip(path, path[1:]):
                if math.dist(a, b) > 1e-4:
                    new.append([layer, net] + [int(round(v * 1e6)) for v in (*a, *b, 0.1)])
        uvias += [[net, int(round(q[0] * 1e6)), int(round(q[1] * 1e6)), 400000, 200000] for net, q in vias]
        t, v = as_records(*extras(port, pads))
        new += t
        uvias += v
    print("usb2 P-M offset at D303, A row / B row (mm):", [(j, round(a, 3), round(b, 3)) for j, a, b in offsets])
    moved = relocate(parts, new, nets)
    if moved:
        print("moved passives", moved, "- regenerate the board and run route again")
        return
    kt, kv = purge(board, new, [t for t in r["tracks"] if t[1] not in nets], [v for v in r["vias"] if v[0] not in nets], nets, uvias)
    r["tracks"] = kt + new
    r["vias"] = kv + uvias
    json.dump(r, open(ROUTES, "w"), separators=(",", ":"))
    worst = max(logs, key=lambda t: abs(t[1] - t[2]))
    print("sections", len(logs), "worst section skew %.3f mm %s" % (abs(worst[1] - worst[2]), worst[0]))
    print("nets replaced", len(nets), "segments", len(new))
    for label, a, b in logs:
        if label.startswith(("J3_", "J1_")):
            print("  %-18s P %.3f N %.3f skew %.3f" % (label, a, b, abs(a - b)))


def add_extras(board_path):
    """add only the CC2 / ground stubs to an existing routes.json, dropping what they collide with"""
    board = pcbnew.LoadBoard(board_path)
    pads, parts = pads_of(board)
    r = json.load(open(ROUTES))
    new, nv = [], []
    for j in range(1, 9):
        t, v = as_records(*extras(Port(j, CENTRE_X[j], T(parts[f"J{j}"].GetPosition().y)), pads))
        new += t
        nv += v
    kt, kv = purge(board, new, r["tracks"], r["vias"], set(), nv)
    kv = [v for v in kv if not any(v[0] == n[0] and math.hypot(v[1] - n[1], v[2] - n[2]) < 400000 for n in nv)]
    r["tracks"], r["vias"] = kt + new, kv + nv
    json.dump(r, open(ROUTES, "w"), separators=(",", ":"))


if __name__ == "__main__":
    if sys.argv[1] == "placement":
        placement()
    elif sys.argv[1] == "extras":
        add_extras(sys.argv[2])
    else:
        route(sys.argv[2])
