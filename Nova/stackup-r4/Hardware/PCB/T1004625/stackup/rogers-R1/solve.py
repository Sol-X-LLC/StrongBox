#!/usr/bin/env python3
"""Rogers R1 cross-section solve. CALCULATED (2D quasi-static); nothing built or measured.
usage (in a sandbox, with xs2d.py and fd2d_ref.py + stack.py beside it; needs numpy, scipy, atlc):
       python3 solve.py STACKUP-ROGERS.json > solve.log     -> solve_results.json
Solvers: A = xs2d.py (finite volume, both traces, Gauss charge); B = fd2d_ref.py (finite difference, half domain with
symmetry wall, field energy; same author family as A, so weakly independent); C = atlc (third-party bitmap solver)."""
import json, math, re, struct, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import brentq
import xs2d as X, fd2d_ref as F

J = json.load(open(sys.argv[1]))
L = {l["name"]: l for l in J["layers"]}
MU0, RHO, C0 = 4e-7 * math.pi, 1.72e-8, X.C0
# nominal from the rows themselves
MS = dict(w=0.14, s=0.11, h=L["dielectric 1"]["t_mm"], t=L["F.Cu"]["t_mm"], er=L["dielectric 1"]["er"], tm=L["F.Mask"]["t_mm"], erm=L["F.Mask"]["er"], etch=0.0)
SL = dict(w=0.11, s=0.13, below=L["dielectric 2"]["t_mm"], above=L["dielectric 3"]["t_mm"], t=L["In2.Cu"]["t_mm"], er_below=L["dielectric 2"]["er"], er_above=L["dielectric 3"]["er"], etch=0.0)
# (low, high) of each tolerance parameter. pitch is fixed: width error moves the gap the other way.
TOL = {"ms": {"pressed bondply h (ply 0.102+/-0.018, CU4000 foil)": {"h": (0.081, 0.117)}, "bondply Dk (3.52+/-0.05 at 10 GHz; 2.5 GHz unpublished)": {"er": (3.42, 3.62)},
              "finished copper": {"t": (0.033, 0.050)}, "mask thickness": {"tm": (0.0, 0.025)}, "etch trapezoid per side": {"etch": (0.0, 0.010)}},
       "sl": {"pressed bondply (ply 0.102+/-0.018 and fill)": {"above": (0.064, 0.104)}, "core thickness": {"below": (0.280, 0.330)}, "core Dk 3.38+/-0.05 process to 3.55 design": {"er_below": (3.33, 3.55)},
              "bondply Dk (2.5 GHz unpublished)": {"er_above": (3.42, 3.62)}, "inner copper": {"t": (0.015, 0.020)}, "etch trapezoid per side": {"etch": (0.0, 0.005)}}}
WIDTH = {"ms": {"etched width +-10 % (WORKING)": {"w": (0.126, 0.154)}}, "sl": {"etched width +-10 % (WORKING)": {"w": (0.099, 0.121)}}}

def geom(kind, **k):
    a = dict(MS if kind == "ms" else SL); a.update(k)
    if "w" in k and "s" not in k:
        base = MS if kind == "ms" else SL
        a["s"] = base["w"] + base["s"] - a["w"]
    return a

def A(kind, hmin=0.001, **k):
    return (X.microstrip if kind == "ms" else X.stripline)(hmin=hmin, **geom(kind, **k))

def zA(args):
    kind, hmin, k = args
    return float(A(kind, hmin, **k)["zdiff"])

def B(args):
    kind, h = args
    g = dict(MS if kind == "ms" else SL); g.pop("etch")
    if kind == "ms":
        z, e = F.microstrip(g["w"], g["s"], h, h=g["h"], t=g["t"], er=g["er"], mask=True, tm=g["tm"], erm=g["erm"])
    else:
        z, e = F.stripline(g["w"], g["s"], h, below=g["below"], above=g["above"], t=g["t"], er1=g["er_below"], er2=g["er_above"])
    return dict(hmin_um=h * 1000, zdiff=z, eeff_odd=e)

def Cz(args):
    """atlc: draw the full differential cross-section at px mm per pixel."""
    kind, px = args
    g = MS if kind == "ms" else SL
    w, s, t = g["w"], g["s"], g["t"]
    h = g["h"] if kind == "ms" else g["below"]
    H = h + t + (1.0 if kind == "ms" else g["above"])
    W = s + 2 * w + 2.0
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
        args_ = ["atlc", "-S", "-s"]
        for k, v in er.items():
            args_ += ["-d", "%02x%02x%02x=%s" % (*col[k], v)]
        r = subprocess.run(args_ + [p], capture_output=True, text=True, cwd=d)
    m = re.search(r"Zdiff=\s*([\d.]+)", r.stdout + r.stderr)
    return dict(px_um=px * 1000, zdiff=float(m.group(1)) if m else None, raw=(r.stdout + r.stderr).strip()[-200:])

def tolerance(ex, kind):
    out = {}
    nom = zA((kind, 0.002, {}))
    for label, extra in (("material_and_process", {}), ("plus_etched_width", WIDTH[kind])):
        params = {**TOL[kind], **extra}
        rows = {}
        jobs = [(kind, 0.002, {k: v[i]}) for d in params.values() for k, v in d.items() for i in (0, 1)]
        vals = list(ex.map(zA, jobs))
        i = 0; low = {}; high = {}; dl = dh = 0.0
        for name, d in params.items():
            (k, v), = d.items()
            a, b = vals[i], vals[i + 1]; i += 2
            rows[name] = dict(param=k, range=v, zdiff_at_low=round(a, 2), zdiff_at_high=round(b, 2))
            low[k] = v[0] if a < b else v[1]; high[k] = v[1] if a < b else v[0]
            dl += max(0.0, nom - min(a, b)) ** 2; dh += max(0.0, max(a, b) - nom) ** 2
        worst = list(ex.map(zA, [(kind, 0.002, low), (kind, 0.002, high)]))
        out[label] = dict(nominal_2um=round(nom, 2), single=rows, rss=[round(nom - math.sqrt(dl), 2), round(nom + math.sqrt(dh), 2)],
                          all_worst=[round(worst[0], 2), round(worst[1], 2)], all_worst_low_inputs=low, all_worst_high_inputs=high)
    return out

def wheeler(kind, d=0.002, hmin=0.001):
    g = MS if kind == "ms" else SL
    def f(dd):
        if kind == "ms":
            return X.microstrip(g["w"] - 2 * dd, g["s"] + 2 * dd, h=g["h"] + 2 * dd, t=g["t"] - 2 * dd, er=1.0, tm=0.0, hmin=hmin, box=3.0)
        return X.stripline(g["w"] - 2 * dd, g["s"] + 2 * dd, below=g["below"] + 2 * dd, above=g["above"] + 2 * dd, t=g["t"] - 2 * dd, er_below=1.0, er_above=1.0, hmin=hmin)
    return (f(d)["zodd"] / C0 - f(0)["zodd"] / C0) / d * 1e3 / MU0

def loss_delay(kind):
    g = MS if kind == "ms" else SL
    n = A(kind); ee = float(n["eeff_odd"]); zo = float(n["zodd"])
    regions = {"er": ("bondply", 0.004, 0.004), "erm": ("mask", 0.025, 0.025)} if kind == "ms" else {"er_below": ("core", 0.0021, 0.0023), "er_above": ("bondply", 0.004, 0.004)}
    fill = {}
    for k, (name, _, _) in regions.items():
        up = float(A(kind, **{k: g[k] * 1.01})["eeff_odd"])
        fill[name] = (up - ee) / ee / 0.01
    G = wheeler(kind)
    out = dict(eeff_odd=round(ee, 4), zodd=round(zo, 3), tpd_ps_per_mm=round(math.sqrt(ee) / C0 * 1e9, 4),
               filling_factor={k: round(float(v), 3) for k, v in fill.items()})
    for i, fg in enumerate((2.5, 5.0)):
        rs = math.sqrt(math.pi * fg * 1e9 * MU0 * RHO); delta = math.sqrt(RHO / (math.pi * fg * 1e9 * MU0)) * 1e6
        ac = rs * G / (2 * zo) * 8.686 / 1000.0                 # dB per mm, smooth
        tand = sum(fill[name] * (df[i]) for name, *df in ((v[0], v[1], v[2]) for v in regions.values()))
        ad = 8.686 * math.pi * fg * 1e9 * math.sqrt(ee) / C0 * tand / 1000.0
        rough = {str(rq): 1 + 2 / math.pi * math.atan(1.4 * (rq / delta) ** 2) for rq in (0.0, 1.0, 2.0, 2.8)}
        out["%.1f GHz" % fg] = dict(dielectric_dB_per_mm=round(float(ad), 5), conductor_smooth_dB_per_mm=round(float(ac), 5),
                                    total_dB_per_mm_by_Rq_um={k: round(float(ac * K + ad), 5) for k, K in rough.items()})
    return out

def trim(kind):
    g = MS if kind == "ms" else SL
    pitch = g["w"] + g["s"]
    w = brentq(lambda w: A(kind, 0.002, w=w)["zdiff"] - 90, 0.07, pitch - 0.05, xtol=2e-4)
    return dict(pitch_mm=round(pitch, 3), width_mm=round(float(w), 4), gap_mm=round(float(pitch - w), 4))

def thickness():
    lo = hi = nom = 0.0; l2 = h2 = 0.0
    for l in J["layers"]:
        t = l["t_mm"]
        if l["type"] == "core": a, b = t - l["t_tol_mm"], t + l["t_tol_mm"]
        elif l["type"] == "prepreg":
            a, b = l["t_range_mm"]
        elif l["name"] in ("F.Cu", "B.Cu"): a, b = 0.033, 0.050
        elif l["type"] == "copper": a, b = 0.015, 0.020
        else: a, b = 0.0, 0.025
        nom += t; lo += a; hi += b; l2 += (t - a) ** 2; h2 += (b - t) ** 2
    return dict(nominal_mm=round(nom, 3), rss_mm=[round(nom - math.sqrt(l2), 3), round(nom + math.sqrt(h2), 3)], all_worst_mm=[round(lo, 3), round(hi, 3)], window_mm=[1.44, 1.76])

if __name__ == "__main__":
    R = dict(inputs=dict(outer=MS, inner=SL, tolerance=TOL, width=WIDTH, rows_sha256=J["rows_sha256"]))
    def put(k, v):
        R[k] = v; print(k, json.dumps(v), flush=True); json.dump(R, open("solve_results.json", "w"), indent=1)
    put("thickness", thickness())
    with ProcessPoolExecutor(4) as ex:
        for kind, name in (("ms", "outer"), ("sl", "inner")):
            hs = (0.002, 0.001, 0.0005)
            z = list(ex.map(zA, [(kind, h, {}) for h in hs]))
            d1, d2 = z[1] - z[0], z[2] - z[1]; r = d1 / d2 if d2 else 0
            put(name + "_A_xs2d", dict(hmin_um=[2, 1, 0.5], zdiff=[round(v, 3) for v in z], extrapolated=round(z[2] + d2 / (r - 1) if r > 1.2 else z[2], 2)))
            b = list(ex.map(B, [(kind, h) for h in hs]))
            zz = [v["zdiff"] for v in b]; d1, d2 = zz[1] - zz[0], zz[2] - zz[1]; r = d1 / d2 if d2 else 0
            put(name + "_B_fd2d", dict(levels=b, extrapolated=round(zz[2] + d2 / (r - 1) if r > 1.2 else zz[2], 2)))
            pass
            put(name + "_tolerance", tolerance(ex, kind))
            put(name + "_loss_delay", loss_delay(kind))
            put(name + "_trim_option_90ohm", trim(kind))
        put("inner_pressed_sweep", {str(a): round(v, 2) for a, v in zip((0.064, 0.068, 0.082, 0.086, 0.101, 0.104), ex.map(zA, [("sl", 0.001, {"above": a}) for a in (0.064, 0.068, 0.082, 0.086, 0.101, 0.104)]))})
        put("outer_pressed_sweep", {str(a): round(v, 2) for a, v in zip((0.081, 0.099, 0.108, 0.117, 0.126), ex.map(zA, [("ms", 0.001, {"h": a}) for a in (0.081, 0.099, 0.108, 0.117, 0.126)]))})
    put("lopro_outer", dict(nominal=round(zA(("ms", 0.001, {"h": 0.108})), 2)))
    put("done", True)
