#!/usr/bin/env python3
"""Differential S-parameters of every routed channel, from the board file.

Method (simulation, not measurement): the pad-to-pad copper path of each channel is cut into 0.1 mm
samples; each sample gets the differential impedance and effective permittivity of its own cross-section
(layer, width, gap to the partner trace) from the 2D solver fd2d.py; the samples are cascaded as lossy
transmission lines (skin-effect and dielectric loss) with lumped models for vias, ESD arrays and AC
capacitors. Connectors, crosstalk, mode conversion (P/N asymmetry) and plane splits are NOT modelled.
usage: sparam.py board.kicad_pcb tag     (needs pcbnew, numpy, scipy; writes results/channels_<tag>.*)"""
import csv, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, ".."))
import pcbnew
import skew_report as S
import fd2d

T = pcbnew.ToMM
ZREF = 90.0
C0 = 299792458.0
# lumped models, differential mode. ASSUMED values, stated in results; not extracted or measured
VIA_L, VIA_C = 1.42e-9, 0.62e-12      # one 1.6 mm through via, 0.4 pad / 0.6 antipad (textbook estimate)
ESD_C = 0.5e-12                       # TPD4E05U06 line capacitance (datasheet typical)
CAP_L, CAP_C = 0.5e-9, 100e-9         # AC coupling capacitor ESL and value
TAND = {"F.Cu": 0.004, "B.Cu": 0.004, "In2.Cu": 0.0034, "In5.Cu": 0.0034}
LNAME = {pcbnew.F_Cu: "F.Cu", pcbnew.In2_Cu: "In2.Cu", pcbnew.In5_Cu: "In5.Cu", pcbnew.B_Cu: "B.Cu"}
NOMINAL = {"F.Cu": (0.14, 0.11), "B.Cu": (0.14, 0.11), "In2.Cu": (0.11, 0.13), "In5.Cu": (0.11, 0.13)}
CACHE = os.path.join(HERE, "results", "xsection_cache.json")
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}


def xsection(layer, w, gap):
    """(Zdiff ohm, eps_eff) of a cross-section; gap None = uncoupled (partner 1 mm away)"""
    fam = "ms" if layer in ("F.Cu", "B.Cu") else "sl"
    s = 1.0 if gap is None else gap
    key = f"{fam} {w:.3f} {s:.2f}"
    if key not in cache:
        if fam == "ms":
            z, e = fd2d.microstrip(w, s, 0.001)
        else:
            z, e = fd2d.stripline(w, s, 0.001, er1=3.55)
        cache[key] = [round(z, 2), round(e, 3)]
    return cache[key]


def samples(net, mate, a, b):
    """[(kind, ...)] along the pad-to-pad path of `net`"""
    edges = []
    if S.length(net, a, b, edges) is None:
        return None
    mine, other = S.segs.get(net, []), S.segs.get(mate, [])
    out = []
    for u, v in edges:
        if u[0] == "via" or v[0] == "via":             # barrel position <-> copper: a few um, skipped
            continue
        pu, pv = [(x[2], x[3]) if x[0] == "cut" else None for x in (u, v)]
        if pu is None or pv is None:                  # pad centre <-> copper: the land itself
            if pu is None and pv is None:
                continue
            cut, pad = (u, v) if pu is not None else (v, u)
            c = S.pads[pad[1]].GetPosition()
            out.append(("line", LNAME[cut[1]], 0.14, None, T(math.dist((cut[2], cut[3]), (c.x, c.y))), (c.x, c.y)))
            continue
        if u[1] != v[1]:
            continue
        layer = u[1]
        L = math.dist(pu, pv)
        if L < 100:
            continue
        mid = ((pu[0] + pv[0]) / 2, (pu[1] + pv[1]) / 2)

        def dist(p, q, r):
            dx, dy = q[0] - p[0], q[1] - p[1]
            L2 = dx * dx + dy * dy
            t = max(0, min(1, ((r[0] - p[0]) * dx + (r[1] - p[1]) * dy) / L2)) if L2 else 0
            return math.dist(r, (p[0] + t * dx, p[1] + t * dy))
        own = [s for s in mine if s[0] == layer and dist(s[1], s[2], mid) < 2000]
        w = T(max(own, key=lambda s: s[3])[3]) if own else 0.1
        d = ((pv[0] - pu[0]) / L, (pv[1] - pu[1]) / L)
        n = max(1, int(T(L) / 0.1))
        for i in range(n):
            x = (pu[0] + d[0] * L * (i + 0.5) / n, pu[1] + d[1] * L * (i + 0.5) / n)
            gap = None
            for l2, c, e, w2 in other:
                if l2 != layer:
                    continue
                dx, dy = e[0] - c[0], e[1] - c[1]
                M = math.hypot(dx, dy)
                if not M or abs(dx / M * d[1] - dy / M * d[0]) > 0.05:
                    continue
                t = ((x[0] - c[0]) * dx + (x[1] - c[1]) * dy) / M ** 2
                if not 0 <= t <= 1:
                    continue
                g = T(math.dist(x, (c[0] + t * dx, c[1] + t * dy)) - (T(w2) + w) / 2 * 1e6)
                if g < 0.3 and (gap is None or g < gap):
                    gap = max(0.09, round(g, 2))
            out.append(("line", LNAME[layer], round(w, 3), gap, T(L) / n, (x[0], x[1])))
    # vias: layer changes along the path
    res, last = [], None
    for s in out:
        if last and s[1] != last:
            res.append(("via",))
        last = s[1]
        res.append(s)
    return res


def chain(sections, f):
    """ABCD (N,2,2) of the cascade at frequencies f"""
    w = 2 * np.pi * f
    M = np.tile(np.eye(2, dtype=complex), (len(f), 1, 1))

    def mul(A, B, C, D):
        nonlocal M
        N = np.empty_like(M)
        N[:, 0, 0], N[:, 0, 1], N[:, 1, 0], N[:, 1, 1] = A, B, C, D
        M = M @ N
    one, zero = np.ones(len(f), complex), np.zeros(len(f), complex)
    series = lambda Z: mul(one, Z, zero, one)
    shunt = lambda Y: mul(one, zero, Y, one)
    for s in sections:
        if s[0] == "line":
            _, layer, wd, gap, L = s[:5]
            z, e = xsection(layer, wd, gap)
            L *= 1e-3
            rs = np.sqrt(np.pi * f * 4e-7 * np.pi * 1.72e-8)
            alpha = rs / (wd * 1e-3 * z / 2) + np.pi * f * math.sqrt(e) * TAND[layer] / C0
            g = alpha + 1j * w * math.sqrt(e) / C0
            mul(np.cosh(g * L), z * np.sinh(g * L), np.sinh(g * L) / z, np.cosh(g * L))
        elif s[0] == "via":
            shunt(1j * w * VIA_C / 4), series(1j * w * 2 * VIA_L), shunt(1j * w * VIA_C / 4)
        elif s[0] == "esd":
            shunt(1j * w * ESD_C / 2)
        elif s[0] == "cap":
            series(1j * w * 2 * CAP_L + 2 / (1j * w * CAP_C))
    return M


def sdd(M):
    A, B, C, D = M[:, 0, 0], M[:, 0, 1], M[:, 1, 0], M[:, 1, 1]
    den = A + B / ZREF + C * ZREF + D
    return (A + B / ZREF - C * ZREF - D) / den, 2 / den, (-A + B / ZREF - C * ZREF + D) / den, 2 * (A * D - B * C) / den


def channel_sections(name, kind, parts):
    out, ok = [], True
    if kind == "USB2":
        net, neg = parts[0]
        row = name[-2]
        j = sorted(k for k in S.NETS[net] if k[0].startswith("J") and k[1].startswith(row))[0]
        hub = next(k for k in S.NETS[net] if k[0] in ("U1", "U2"))
        todo = [(net, neg, j, hub)]
    else:
        parts = sorted(parts, key=lambda p: not any(k[0].startswith("J") for k in S.NETS[p[0]]))
        todo = [(p, n, *S.legs(p)) for p, n in parts]
    for i, (p, n, a, b) in enumerate(todo):
        s = samples(p, n, a, b)
        if s is None:
            return None
        if i:
            out.append(("cap",))
        if any(k[0].startswith("D") for k in S.NETS[p]):
            esd = [S.pads[k].GetPosition() for k in S.NETS[p] if k[0].startswith("D")]
            jp = S.pads[a].GetPosition()
            at = sum(T(math.dist((e.x, e.y), (jp.x, jp.y))) for e in esd) / len(esd)
            acc, k = 0.0, 0
            for k, x in enumerate(s):
                acc += x[4] if x[0] == "line" else 0
                if acc >= at:
                    break
            s = s[:k] + [("esd",)] + s[k:]
        out += s
    return out


def main():
    board, tag = sys.argv[1], sys.argv[2]
    S.load(pcbnew.LoadBoard(board))
    os.makedirs(os.path.join(HERE, "results", f"sparams_{tag}"), exist_ok=True)
    rows = []
    for name, kind, parts in S.channels():
        sec = channel_sections(name, kind, parts)
        if sec is None:
            rows.append(dict(channel=name, kind=kind, open=True))
            continue
        lines = [s for s in sec if s[0] == "line"]
        total = sum(s[4] for s in lines)
        nom = sum(s[4] for s in lines if s[3] is not None and abs(s[2] - NOMINAL[s[1]][0]) < 1e-3 and abs(s[3] - NOMINAL[s[1]][1]) <= 0.011)
        cpl = sum(s[4] for s in lines if s[3] is not None)
        z = [xsection(s[1], s[2], s[3])[0] for s in lines]
        fmax, spot = (2.5e9, 2.5e9) if kind == "SuperSpeed" else (720e6, 240e6)
        f = np.linspace(10e6, 5e9, 500)
        s11, s21, s12, s22 = sdd(chain(sec, f))
        band = f <= fmax + 1
        k = int(np.argmin(abs(f - spot)))
        fn = name.replace(" ", "_").replace("/", "").replace("+", "p").replace("(", "").replace(")", "")
        with open(os.path.join(HERE, "results", f"sparams_{tag}", f"{fn}.s2p"), "w") as out:
            out.write(f"! {name} differential SDD, simulated (sparam.py), not measured\n# HZ S RI R 90\n")
            for i in range(0, 500, 5):
                out.write(f"{f[i]:.4g} " + " ".join(f"{x.real:.5f} {x.imag:.5f}" for x in (s11[i], s21[i], s12[i], s22[i])) + "\n")
        rows.append(dict(channel=name, kind=kind, length_mm=round(total, 2), coupled_nominal_pct=round(100 * nom / total, 1),
                         coupled_any_pct=round(100 * cpl / total, 1),
                         zdiff_mean=round(sum(a * s[4] for a, s in zip(z, lines)) / total, 1), zdiff_min=min(z), zdiff_max=max(z),
                         in_window_pct=round(100 * sum(s[4] for a, s in zip(z, lines) if 81 <= a <= 99) / total, 1),
                         vias=sum(s[0] == "via" for s in sec),
                         worst_sdd11_db=round(float(20 * np.log10(np.abs(s11[band]).max())), 1),
                         sdd21_db=round(float(20 * np.log10(abs(s21[k]))), 2), at_ghz=spot / 1e9, band_ghz=fmax / 1e9))
    json.dump(cache, open(CACHE, "w"), indent=0, sort_keys=True)
    json.dump(rows, open(os.path.join(HERE, "results", f"channels_{tag}.json"), "w"), indent=1)
    keys = list(max(rows, key=len))
    with open(os.path.join(HERE, "results", f"channels_{tag}.csv"), "w") as out:
        w = csv.DictWriter(out, keys)
        w.writeheader()
        w.writerows(rows)
    for kind in ("SuperSpeed", "USB2"):
        r = [x for x in rows if x["kind"] == kind and not x.get("open")]
        t = sum(x["length_mm"] for x in r)
        wm = lambda k: sum(x[k] * x["length_mm"] for x in r) / t
        print(f"{kind}: {len(r)} channels, path {t:.0f} mm, coupled at nominal {wm('coupled_nominal_pct'):.1f}%, any coupling {wm('coupled_any_pct'):.1f}%, "
              f"in 81-99 ohm {wm('in_window_pct'):.1f}%, under half coupled {sum(x['coupled_nominal_pct'] < 50 for x in r)}, "
              f"worst SDD11 {max(x['worst_sdd11_db'] for x in r)} dB, worst SDD21 {min(x['sdd21_db'] for x in r)} dB")


if __name__ == "__main__":
    main()
