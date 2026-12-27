#!/usr/bin/env python3
"""Acceptance measures per channel from the board file: delay skew (ps), impedance-weighted test, SDD11, neighbours.

Geometry and calculation / simulation only; nothing here is measured on hardware.
  delay   = sum(copper length x layer velocity) + via barrel length x inner velocity, pad to pad, P minus N.
            The barrel figure is crude (no via capacitance or stub): treat a delay as good to about 30 %.
  zw      = impedance-weighted test (proposed by the defect-hunt review): every off-geometry stretch of a leg
            |S11| = 2|G| sin(min(pi/2, 2 pi f tau)) <= 0.10, root-sum-square per leg <= 0.20, path mean Zdiff
            in 81..99 ohm (SuperSpeed) or 76.5..103.5 ohm (USB2). Vias and parts are NOT in this test.
  sdd11   = sparam.py cascade (ASSUMED via / ESD / capacitor lumps), walked along each leg; limit -14 dB is
            ASSUMED (same level as the root-sum-square limit; no published host-board limit was found).
usage: si_gates.py board.kicad_pcb [tag]   (needs pcbnew, numpy, scipy; writes results/gates_<tag>.{json,csv})"""
import csv, json, math, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, ".."))
import pcbnew
import skew_report as S
import sparam as P

T = pcbnew.ToMM
C_MM_PS = 0.299792
TPD = {"F.Cu": math.sqrt(2.75) / C_MM_PS, "B.Cu": math.sqrt(2.75) / C_MM_PS,
       "In2.Cu": math.sqrt(3.53) / C_MM_PS, "In5.Cu": math.sqrt(3.53) / C_MM_PS}
TPD_VIA = math.sqrt(3.53) / C_MM_PS
Z = {"F.Cu": 0.0175, "In2.Cu": 0.469, "In5.Cu": 1.131, "B.Cu": 1.5825}   # layer centre depth, mm
SS_MM_PS, USB2_AN_PS, TIGHT_PS = 0.12, 6.9, 0.66   # 0.66 ps = 0.12 mm of outer copper; 6.9 ps = 1.25 mm (AN91378)
STRETCH_MAX, RSS_MAX, SDD_MAX, SDD_REF = 0.10, 0.20, -14.0, -18.0


def delay(net, a, b):
    """(delay ps, barrel mm, via transitions, mm per layer) of the shortest copper path"""
    edges = []
    if S.length(net, a, b, edges) is None:
        return None
    ps, barrel, n, layer, per = 0.0, 0.0, 0, None, {}
    for u, v in edges:
        cut = u if u[0] == "cut" else v if v[0] == "cut" else None
        if cut is None:
            continue
        l = P.LNAME[cut[1]]
        if layer and l != layer:
            barrel += abs(Z[l] - Z[layer])
            ps += abs(Z[l] - Z[layer]) * TPD_VIA
            n += 1
        layer = l
        if u[0] == "cut" and v[0] == "cut":
            d = T(math.dist(u[2:], v[2:]))
        else:
            o = v if u is cut else u
            if o[0] == "pad":
                c = S.pads[o[1]].GetPosition()
                q = (c.x, c.y)
            else:
                q = o[1:]
            d = T(math.dist(cut[2:], q))
        ps += d * TPD[l]
        per[l] = per.get(l, 0) + d
    return ps, barrel, n, per


def skew_ps(name, kind, parts):
    tot, bar, via, layers = [0.0, 0.0], [0.0, 0.0], [0, 0], [{}, {}]
    for i, pair in enumerate(parts):
        for k, net in enumerate(pair):
            if kind == "USB2":
                row = name[-2]
                a = sorted(x for x in S.NETS[net] if x[0].startswith("J") and x[1].startswith(row))[0]
                b = next(x for x in S.NETS[net] if x[0] in ("U1", "U2"))
            else:
                a, b = S.legs(net)
            r = delay(net, a, b)
            if r is None:
                return None
            tot[k] += r[0]
            bar[k] += r[1]
            via[k] += r[2]
            for l, d in r[3].items():
                layers[k][l] = layers[k].get(l, 0) + d
    other = sum(min(layers[0].get(l, 0), layers[1].get(l, 0)) for l in Z)
    split = 1 - other / max(1e-9, min(sum(layers[0].values()), sum(layers[1].values())))
    return dict(skew_ps=round(tot[0] - tot[1], 2), barrel_p=round(bar[0], 2), barrel_n=round(bar[1], 2),
                vias_p=via[0], vias_n=via[1], layer_split_pct=round(100 * split, 1))


def zweighted(sections, kind):
    f = 2.5e9 if kind == "SuperSpeed" else 0.24e9
    stretches, cur, zsum, lsum = [], [], 0.0, 0.0
    for s in sections + [("end",)]:
        off = False
        if s[0] == "line":
            _, layer, w, gap, L = s[:5]
            z, e = P.xsection(layer, w, gap)
            zsum += z * L
            lsum += L
            off = not (gap is not None and abs(w - P.NOMINAL[layer][0]) < 1e-3 and abs(gap - P.NOMINAL[layer][1]) <= 0.011)
        if off:
            cur.append((z, L, L * math.sqrt(e) / C_MM_PS))
        elif cur:
            L = sum(c[1] for c in cur)
            zm = sum(c[0] * c[1] for c in cur) / L
            tau = sum(c[2] for c in cur) * 1e-12
            s11 = 2 * abs((zm - 90) / (zm + 90)) * math.sin(min(math.pi / 2, 2 * math.pi * f * tau))
            stretches.append((s11, L))
            cur = []
    worst = max((x[0] for x in stretches), default=0.0)
    rss = math.sqrt(sum(x[0] ** 2 for x in stretches))
    mean = zsum / lsum
    lo, hi = (81, 99) if kind == "SuperSpeed" else (76.5, 103.5)
    return dict(worst=worst, rss=rss, zmean=mean, ok=worst <= STRETCH_MAX + 1e-9 and rss <= RSS_MAX + 1e-9 and lo <= mean <= hi)


def sdd11(sections, kind):
    f = np.linspace(10e6, 5e9, 500)
    s11 = P.sdd(P.chain(sections, f))[0]
    band = f <= (2.5e9 if kind == "SuperSpeed" else 720e6) + 1
    return float(20 * np.log10(np.abs(s11[band]).max()))


def neighbours():
    """pair copper (0.1 mm samples) close to foreign tracks on the same layer, mm per leg summed"""
    pairnet = {}
    for name, p, n in S.D.SS_PAIRS:
        d = "TX" if re.search(r"_(TX\d|HTX)", name) else "RX"
        pairnet[p] = pairnet[n] = (name.replace("_M", ""), d)
    for net in S.NETS:
        if re.match(r"(US[AB]|DS\d)_D[PM]$", net):
            pairnet[net] = (net[:-3], "USB2")
    grid = {}
    for net, lst in S.segs.items():
        for l, p, q, w in lst:
            x0, x1 = sorted((T(p[0]), T(q[0])))
            y0, y1 = sorted((T(p[1]), T(q[1])))
            for gx in range(int(x0 - 1), int(x1 + 1) + 1):
                for gy in range(int(y0 - 1), int(y1 + 1) + 1):
                    grid.setdefault((l, gx, gy), []).append((net, T(p[0]), T(p[1]), T(q[0]), T(q[1]), T(w)))
    out = {}

    def add(key, mm):
        out[key] = out.get(key, 0.0) + mm
    for net, (ch, d) in pairnet.items():
        for l, p, q, w in S.segs.get(net, ()):
            L = T(math.dist(p, q))
            m = max(1, int(L / 0.1))
            for i in range(m):
                x, y = (T(p[0] + (q[0] - p[0]) * (i + .5) / m), T(p[1] + (q[1] - p[1]) * (i + .5) / m))
                if P.LNAME.get(l) == "In5.Cu":
                    add("in5_usb2" if d == "USB2" else "in5_ss", L / m)
                flags = {}
                for o, ax, ay, bx, by, w2 in grid.get((l, int(x), int(y)), ()):
                    if o == net:
                        continue
                    other = pairnet.get(o)
                    if other and other[0] == ch and other[1] == d:
                        continue
                    dx, dy = bx - ax, by - ay
                    M = dx * dx + dy * dy
                    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / M)) if M else 0
                    g = math.dist((x, y), (ax + t * dx, ay + t * dy)) - (T(w) + w2) / 2
                    if other and {d, other[1]} == {"TX", "RX"} and g < 0.42:
                        flags["tx_rx_0.42"] = 1
                    if re.match(r"(\+|VBUS|VCONN)", o):
                        if g < 0.28:
                            flags["power_0.28"] = 1
                        if g < 0.42:
                            flags["power_0.42"] = 1
                for k in flags:
                    add(k, L / m)
    return {k: round(v, 1) for k, v in sorted(out.items())}


def main():
    board, tag = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "now"
    S.load(pcbnew.LoadBoard(board))
    rows = []
    for name, kind, parts in S.channels():
        r = dict(channel=name, kind=kind)
        k = skew_ps(name, kind, parts)
        tot = S.totals(name, kind, parts)
        r.update(skew_mm=round(tot[0] - tot[1], 3), **k)
        legs = [parts, [(n, p) for p, n in parts]]
        secs = [P.channel_sections(name, kind, x) for x in legs]
        z = [zweighted(s, kind) for s in secs]
        r.update(zw_worst_stretch_db=round(20 * math.log10(max(max(a["worst"] for a in z), 1e-4)), 1),
                 zw_rss_db=round(20 * math.log10(max(max(a["rss"] for a in z), 1e-4)), 1),
                 zmean_p=round(z[0]["zmean"], 1), zmean_n=round(z[1]["zmean"], 1), zw_ok=all(a["ok"] for a in z),
                 sdd11_db=round(max(sdd11(s, kind) for s in secs), 1))
        rows.append(r)
    res = os.path.join(HERE, "results")
    nb = neighbours()
    summ = {}
    for kind in ("SuperSpeed", "USB2"):
        r = [x for x in rows if x["kind"] == kind]
        summ[kind] = dict(
            channels=len(r),
            skew_mm_over_0_12=sum(abs(x["skew_mm"]) > 0.12 + 1e-6 for x in r),
            skew_mm_worst=max(abs(x["skew_mm"]) for x in r),
            skew_ps_over_0_66=sum(abs(x["skew_ps"]) > TIGHT_PS for x in r),
            skew_ps_over_6_9=sum(abs(x["skew_ps"]) > USB2_AN_PS for x in r),
            skew_ps_worst=max(abs(x["skew_ps"]) for x in r),
            zw_fail=[x["channel"] for x in r if not x["zw_ok"]],
            sdd11_worst_db=max(x["sdd11_db"] for x in r),
            sdd11_over_assumed_limit=sum(x["sdd11_db"] > SDD_MAX for x in r),
            sdd11_above_minus18_reference=sum(x["sdd11_db"] > SDD_REF for x in r))
    json.dump(dict(summary=summ, neighbours_mm=nb, channels=rows), open(os.path.join(res, f"gates_{tag}.json"), "w"), indent=1)
    with open(os.path.join(res, f"gates_{tag}.csv"), "w") as out:
        w = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for k, v in summ.items():
        print(k, json.dumps(v))
    print("neighbours_mm", json.dumps(nb))


if __name__ == "__main__":
    main()
