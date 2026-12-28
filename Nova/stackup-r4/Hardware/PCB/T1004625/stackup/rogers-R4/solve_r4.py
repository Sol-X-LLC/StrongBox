#!/usr/bin/env python3
"""R4 (and R6) cross-section solve. CALCULATED / SIMULATED 2D quasi-static; nothing built or measured.
usage (sandbox; needs numpy, scipy, atlc; xs2d.py, fd2d_ref.py, stack.py from ../solver beside it):
       python3 solve_r4.py STACKUP-ROGERS-R4.json STACKUP-ROGERS-R6.json > solve.log   -> solve_results.json
Solvers: A = xs2d (finite volume, both traces); B = fd2d_ref (finite difference, half domain, energy; same author family as A,
so weakly independent); C = atlc (third-party bitmap solver)."""
import json, math, re, struct, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import xs2d as X, fd2d_ref as F

MU0, RHO, C0 = 4e-7 * math.pi, 1.72e-8, X.C0
J4, J6 = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
L4 = {l["name"]: l for l in J4["layers"]}; L6 = {l["name"]: l for l in J6["layers"]}

def ms(h, er, L):
    return dict(w=0.30, s=0.17, h=h, t=L["F.Cu"]["t_mm"], er=er, tm=L["F.Mask"]["t_mm"], erm=L["F.Mask"]["er"], etch=0.0)

def sl(L, core, ply):
    return dict(w=0.16, s=0.125, below=L[core]["t_mm"], above=L[ply]["t_mm"], t=L["In2.Cu"]["t_mm"], er_below=L[core]["er"], er_above=L[ply]["er"], etch=0.0)

CU_O, CU_I, MASK, ERM = (0.033, 0.050), (0.015, 0.020), (0.0, 0.025), (3.3, 3.9)
ER_PLY, ER_CORE, RSS2 = (3.42, 3.62), (3.33, 3.55), 0.0255   # RSS2 = sqrt(2) x 0.018 mm, two independent plies

def box_ms(g, h_all, h_rss, er, dw, t=CU_O, mask=MASK):
    return {"dielectric thickness": ("h", h_all, h_rss), "dielectric Dk": ("er", er, er), "finished copper": ("t", t, t), "mask thickness": ("tm", mask, mask),
            "mask Dk": ("erm", ERM, ERM), "etch trapezoid per side": ("etch", (0.0, 0.010), (0.0, 0.010)), "etched width": ("w", (g["w"] - dw, g["w"] + dw), (g["w"] - dw, g["w"] + dw))}

def box_sl(g, above_all, above_rss, dw):
    b = (round(g["below"] - 0.025, 4), round(g["below"] + 0.025, 4)); w = (g["w"] - dw, g["w"] + dw)
    return {"pressed bondply": ("above", above_all, above_rss), "core thickness": ("below", b, b), "core Dk": ("er_below", ER_CORE, ER_CORE), "bondply Dk": ("er_above", ER_PLY, ER_PLY),
            "inner copper": ("t", CU_I, CU_I), "etch trapezoid per side": ("etch", (0.0, 0.005), (0.0, 0.005)), "etched width": ("w", w, w)}

pm = lambda c, d: (round(c - d, 4), round(c + d, 4))
r4o, r4i = ms(L4["dielectric 1"]["t_mm"], L4["dielectric 1"]["er"], L4), sl(L4, "dielectric 2", "dielectric 3")
r6o, r6i = ms(L6["dielectric 1"]["t_mm"], L6["dielectric 1"]["er"], L6), sl(L6, "dielectric 3", "dielectric 2")
lop = dict(r4o, h=round(r4o["h"] + 0.009, 4))
CASES = {   # name: (kind, nominal geometry, {box name: box})
    "R4_outer": ("ms", r4o, {"published": box_ms(r4o, tuple(L4["dielectric 1"]["t_range_mm"]), pm(r4o["h"], RSS2), ER_PLY, 0.014),
                             "fab_note": box_ms(r4o, pm(0.200, 0.015), pm(0.200, 0.015), ER_PLY, 0.010, (0.038, 0.048), (0.010, 0.025))}),
    "R4_outer_LoPro": ("ms", lop, {"published": box_ms(lop, pm(lop["h"], 0.036), pm(lop["h"], RSS2), ER_PLY, 0.014),
                                   "fab_note": box_ms(lop, pm(lop["h"], 0.015), pm(lop["h"], 0.015), ER_PLY, 0.010, (0.038, 0.048), (0.010, 0.025))}),
    "R4_inner": ("sl", r4i, {"published": box_sl(r4i, tuple(L4["dielectric 3"]["t_range_mm"]), pm(r4i["above"], RSS2), 0.011),
                             "fab_note": box_sl(r4i, pm(0.187, 0.015), pm(0.187, 0.015), 0.008)}),
    "R6_outer": ("ms", r6o, {"published": box_ms(r6o, pm(0.203, 0.025), pm(0.203, 0.025), ER_CORE, 0.014),
                             "fab_note": box_ms(r6o, pm(0.203, 0.025), pm(0.203, 0.025), ER_CORE, 0.010, (0.038, 0.048), (0.010, 0.025))}),
    "R6_inner": ("sl", r6i, {"published": box_sl(r6i, tuple(L6["dielectric 2"]["t_range_mm"]), pm(r6i["above"], RSS2), 0.011),
                             "fab_note": box_sl(r6i, pm(r6i["above"], 0.015), pm(r6i["above"], 0.015), 0.008)}),
}

def geom(kind, base, k):
    a = dict(base); a.update(k)
    if "w" in k:
        a["s"] = base["w"] + base["s"] - k["w"]        # pitch fixed: width error moves the gap the other way
    return a

def A(kind, g, hmin):
    return (X.microstrip if kind == "ms" else X.stripline)(hmin=hmin, **g)

def zA(args):
    kind, g, hmin = args
    return float(A(kind, g, hmin)["zdiff"])

def B(args):
    kind, g, h = args
    if kind == "ms":
        z, e = F.microstrip(g["w"], g["s"], h, h=g["h"], t=g["t"], er=g["er"], mask=True, tm=g["tm"], erm=g["erm"])
    else:
        z, e = F.stripline(g["w"], g["s"], h, below=g["below"], above=g["above"], t=g["t"], er1=g["er_below"], er2=g["er_above"])
    return dict(hmin_um=h * 1000, zdiff=z, eeff_odd=e)

def atlc(kind, g, px):
    w, s, t = g["w"], g["s"], g["t"]
    h = g["h"] if kind == "ms" else g["below"]
    H = h + t + (1.0 if kind == "ms" else g["above"]); W = s + 2 * w + 2.0
    n = lambda v: int(round(v / px))
    col = {"core": (0x11, 0x22, 0x33), "ply": (0x44, 0x55, 0x66), "mask": (0x77, 0x88, 0x99)}
    img = np.zeros((n(H) + 2, n(W) + 2, 3), np.uint8); img[:] = 255
    def rect(x0, x1, y0, y1, c):
        img[n(y0) + 1:n(y1) + 1, n(x0 + W / 2) + 1:n(x1 + W / 2) + 1] = c
    rect(-W / 2, W / 2, 0, h, col["core"])
    if kind == "sl":
        rect(-W / 2, W / 2, h, H, col["ply"]); er = dict(core=g["er_below"], ply=g["er_above"])
    else:
        tm = g["tm"]; er = dict(core=g["er"], mask=g["erm"])
        rect(-W / 2, W / 2, h, h + tm, col["mask"])
        for a, b in ((-s / 2 - w, -s / 2), (s / 2, s / 2 + w)):
            rect(a - tm, b + tm, h, h + t + tm, col["mask"])
    rect(-s / 2 - w, -s / 2, h, h + t, (0, 0, 255)); rect(s / 2, s / 2 + w, h, h + t, (255, 0, 0))
    img[0] = img[-1] = (0, 255, 0); img[:, 0] = img[:, -1] = (0, 255, 0)
    hh, ww, _ = img.shape; pad = (-3 * ww) % 4
    data = b"".join(img[r, :, ::-1].tobytes() + b"\0" * pad for r in range(hh))
    with tempfile.TemporaryDirectory() as d:
        p = d + "/x.bmp"
        open(p, "wb").write(b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54) + struct.pack("<IiiHHIIiiII", 40, ww, hh, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)
        args = ["atlc", "-S", "-s"]
        for k, v in er.items():
            args += ["-d", "%02x%02x%02x=%s" % (*col[k], v)]
        r = subprocess.run(args + [p], capture_output=True, text=True, cwd=d)
    m = re.search(r"Zdiff=\s*([\d.]+)", r.stdout + r.stderr)
    return float(m.group(1)) if m else None

def atlc_case(a):
    name, px = a
    kind, g, _ = CASES[name]
    keys = ("w", "s", "t", "h", "tm") if kind == "ms" else ("w", "s", "t", "below", "above")
    q = dict(g); q.update({k: round(round(g[k] / px) * px, 6) for k in keys})
    z = atlc(kind, q, px); ref = zA((kind, q, 0.001))
    return name, dict(px_um=px * 1000, zdiff=z, xs2d_same_geometry=round(ref, 3), pct=round(100 * (z / ref - 1), 2) if z else None)

def extrap(z):
    d1, d2 = z[1] - z[0], z[2] - z[1]; r = d1 / d2 if d2 else 0
    return round(z[2] + d2 / (r - 1) if r > 1.2 else z[2], 2)

def tolerance(ex, kind, g, box, nom):
    out = {}
    vals = list(ex.map(zA, [(kind, geom(kind, g, {k: v}), 0.002) for k, a, r in box.values() for v in (a[0], a[1], r[0], r[1])]))
    rows = {}; low = {}; high = {}; q = [0.0, 0.0]; qc = [0.0, 0.0]; add = [0.0, 0.0]
    for i, (label, (k, a, r)) in enumerate(box.items()):
        al, ah, rl, rh = vals[4 * i:4 * i + 4]
        rows[label] = dict(param=k, range=a, zdiff_at_low=round(al, 2), zdiff_at_high=round(ah, 2), rss_range=r)
        low[k] = a[0] if al < ah else a[1]; high[k] = a[1] if al < ah else a[0]
        down, up = max(0.0, nom - min(al, ah)), max(0.0, max(al, ah) - nom)
        add[0] += down; add[1] += up; qc[0] += down ** 2; qc[1] += up ** 2
        q[0] += max(0.0, nom - min(rl, rh)) ** 2; q[1] += max(0.0, max(rl, rh) - nom) ** 2
    worst = list(ex.map(zA, [(kind, geom(kind, g, low), 0.002), (kind, geom(kind, g, high), 0.002)]))
    out = dict(nominal_2um=round(nom, 2), single=rows, rss=[round(nom - math.sqrt(q[0]), 2), round(nom + math.sqrt(q[1]), 2)],
               rss_plies_added_linearly=[round(nom - math.sqrt(qc[0]), 2), round(nom + math.sqrt(qc[1]), 2)],
               all_worst=[round(worst[0], 2), round(worst[1], 2)], additive=[round(nom - add[0], 2), round(nom + add[1], 2)],
               all_worst_low_inputs=low, all_worst_high_inputs=high)
    for k in ("rss", "rss_plies_added_linearly", "all_worst"):
        out[k + "_verdict"] = "PASS" if out[k][0] >= 81 and out[k][1] <= 99 else "FAIL"
    return out

def wheeler(kind, g, d=0.002):
    def f(dd):
        if kind == "ms":
            return X.microstrip(g["w"] - 2 * dd, g["s"] + 2 * dd, h=g["h"] + 2 * dd, t=g["t"] - 2 * dd, er=1.0, tm=0.0)
        return X.stripline(g["w"] - 2 * dd, g["s"] + 2 * dd, below=g["below"] + 2 * dd, above=g["above"] + 2 * dd, t=g["t"] - 2 * dd, er_below=1.0, er_above=1.0)
    return (f(d)["zodd"] / C0 - f(0)["zodd"] / C0) / d * 1e3 / MU0

def loss_delay(a):
    name, = a
    kind, g, _ = CASES[name]
    n = A(kind, g, 0.001); ee = float(n["eeff_odd"]); zo = float(n["zodd"])
    if kind == "ms":
        sub = ("core", 0.0021, 0.0023) if name.startswith("R6") else ("bondply", 0.004, 0.004)
        regions = {"er": sub, "erm": ("mask", 0.025, 0.025)}
    else:
        regions = {"er_below": ("core", 0.0021, 0.0023), "er_above": ("bondply", 0.004, 0.004)}
    fill = {k: (float(A(kind, geom(kind, g, {k: g[k] * 1.01}), 0.001)["eeff_odd"]) - ee) / ee / 0.01 for k in regions}
    G = wheeler(kind, g)
    out = dict(eeff_odd=round(ee, 4), tpd_ps_per_mm=round(math.sqrt(ee) / C0 * 1e9, 4))
    for i, fg in enumerate((2.5, 5.0)):
        rs = math.sqrt(math.pi * fg * 1e9 * MU0 * RHO); delta = math.sqrt(RHO / (math.pi * fg * 1e9 * MU0)) * 1e6
        ac = rs * G / (2 * zo) * 8.686 / 1000.0
        tand = sum(fill[k] * v[1 + i] for k, v in regions.items())
        ad = 8.686 * math.pi * fg * 1e9 * math.sqrt(ee) / C0 * tand / 1000.0
        out["%.1f GHz" % fg] = {"dB_per_mm_Rq%g" % rq: round(float(ac * (1 + 2 / math.pi * math.atan(1.4 * (rq / delta) ** 2)) + ad), 5) for rq in (1.0, 2.0, 2.8)}
    return name, out

def thickness(J):
    lo = hi = nom = l2 = h2 = 0.0
    for l in J["layers"]:
        t = l["t_mm"]
        if l["type"] == "core": a, b = t - l["t_tol_mm"], t + l["t_tol_mm"]
        elif l["type"] == "prepreg": a, b = l["t_range_mm"]
        elif l["name"] in ("F.Cu", "B.Cu"): a, b = CU_O
        elif l["type"] == "copper": a, b = CU_I
        else: a, b = MASK
        nom += t; lo += a; hi += b; l2 += (t - a) ** 2; h2 += (b - t) ** 2
    return dict(nominal_mm=round(nom, 3), rss_mm=[round(nom - math.sqrt(l2), 3), round(nom + math.sqrt(h2), 3)], all_worst_mm=[round(lo, 3), round(hi, 3)], window_mm=[1.44, 1.76])

if __name__ == "__main__":
    R = dict(inputs=dict(rows_sha256={"R4": J4["rows_sha256"], "R6": J6["rows_sha256"]}, cases={n: dict(kind=c[0], nominal=c[1]) for n, c in CASES.items()}))
    def put(k, v):
        R[k] = v; print(k, json.dumps(v), flush=True); json.dump(R, open("solve_results.json", "w"), indent=1)
    put("thickness", dict(R4=thickness(J4), R6=thickness(J6)))
    hs = (0.002, 0.001, 0.0005)
    with ProcessPoolExecutor(4) as ex:
        for name, (kind, g, boxes) in CASES.items():
            z = list(ex.map(zA, [(kind, g, h) for h in hs]))
            put(name + "_A", dict(hmin_um=[2, 1, 0.5], zdiff=[round(v, 3) for v in z], extrapolated=extrap(z), mesh_1um_to_0p5um_pct=round(100 * (z[2] / z[1] - 1), 3)))
            b = list(ex.map(B, [(kind, g, h) for h in hs]))
            put(name + "_B", dict(levels=b, extrapolated=extrap([v["zdiff"] for v in b])))
            for bn, box in boxes.items():
                put(name + "_tol_" + bn, tolerance(ex, kind, g, box, z[0]))
        for name, v in ex.map(loss_delay, [(n,) for n in CASES]):
            put(name + "_loss_delay", v)
        for name, k, vals in (("R4_outer", "h", (0.164, 0.1745, 0.185, 0.200, 0.215, 0.2255, 0.236)), ("R4_inner", "above", (0.147, 0.1615, 0.172, 0.187, 0.202, 0.2125, 0.223))):
            kind, g, _ = CASES[name]
            put(name + "_pressed_sweep", {str(a): round(v, 2) for a, v in zip(vals, ex.map(zA, [(kind, dict(g, **{k: a}), 0.001) for a in vals]))})
        # the one-ply geometries named by the outside review, on the R1 outer dielectric
        one = dict(r4o, h=0.099)
        for lab, w, s, h in (("0p30_0p17_on_0p099", 0.30, 0.17, 0.099), ("0p30_0p17_on_0p101", 0.30, 0.17, 0.101), ("0p20_0p20_on_0p099", 0.20, 0.20, 0.099),
                             ("0p16_0p17_on_0p099", 0.16, 0.17, 0.099), ("0p14_0p11_on_0p099_routed", 0.14, 0.11, 0.099)):
            put("oneply_" + lab, round(zA(("ms", dict(one, w=w, s=s, h=h), 0.001)), 2))
        for name, v in ex.map(atlc_case, [(n, p) for n in CASES for p in (0.002, 0.001)]):
            R.setdefault(name + "_C_atlc", []).append(v); put(name + "_C_atlc", R[name + "_C_atlc"])
    put("done", True)
