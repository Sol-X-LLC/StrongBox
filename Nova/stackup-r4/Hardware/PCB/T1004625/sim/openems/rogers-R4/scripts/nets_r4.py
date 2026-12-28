#!/usr/bin/env python3
"""Every high-speed net of the board on construction R4: census, 2D lossy cascade, skew/delay/loss, via stubs,
reference planes, pair-to-pair crosstalk.  CALCULATED (2D quasi-TEM ../../scripts/mtl2d.py, behavioural part models,
lumped vias).  Nothing here is measured.

Copy of ../../rogers-R1/scripts/nets.py with one change of method: a coupled stretch is no longer "the one design
geometry or else two isolated 0.10 mm legs".  Every 0.05 mm sample of the P leg takes its own class = (track width,
edge gap to the partner leg, both rounded to 0.005 mm), each class is solved on the board's stackup rows with the same
2D solver, and the cascade uses that class's line.  So a 0.15 mm stretch is never given the 0.30 mm impedance.
Samples with no parallel partner within CPLMAX (0.30 mm edge to edge) are uncoupled and are modelled, as before, as two
isolated 0.10 mm traces.  Crosstalk still uses the target geometry for both pairs at the routed pair-to-pair gap.

usage: nets.py <sim board.kicad_pcb> <board.json from extract.py> <out_dir>
"""
import sys, json, re, math, heapq, pathlib, hashlib, collections, copy
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from mtl2d import mixed_mode, db, C0, tdt_delay, w_to_s
from stackio import load_stackup, section, pair_x

board_path, js, out = sys.argv[1], json.load(open(sys.argv[2])), pathlib.Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
st = load_stackup(board_path); raw = pathlib.Path(board_path).read_bytes(); BSHA = hashlib.sha256(raw).hexdigest()
assert BSHA == js["board_sha256"], "board.json is for another board"
F = np.arange(10e6, 10e9 + 1, 10e6); NF = len(F); Z0 = 45.0; RQ = float(__import__("os").environ.get("RQ", 1.0)); W = 2 * np.pi * F
DES = {"F.Cu": (0.30, 0.17), "B.Cu": (0.30, 0.17), "In2.Cu": (0.16, 0.125), "In5.Cu": (0.16, 0.125)}   # target geometry, construction R4
CPLMAX = float(__import__("os").environ.get("CPLMAX", 0.30))
# another construction: GEOM="outer_w,outer_gap,inner_w,inner_gap" (mm) and STACKUP_JSON=<published stackup file, path from the
# design directory>; defaults are construction R1. Example R4: GEOM=0.30,0.17,0.16,0.125 STACKUP_JSON=stackup/rogers-R4/STACKUP-ROGERS-R4.json
if __import__("os").environ.get("GEOM"):
    _g = [float(v) for v in __import__("os").environ["GEOM"].split(",")]
    DES = {"F.Cu": (_g[0], _g[1]), "B.Cu": (_g[0], _g[1]), "In2.Cu": (_g[2], _g[3]), "In5.Cu": (_g[2], _g[3])}
# corner runs: PLY="outer_mm,inner_mm" replaces the four bondply rows (Rogers publishes 0.102 +/-0.018 mm per ply)
if __import__("os").environ.get("PLY"):
    po, pi = map(float, __import__("os").environ["PLY"].split(","))
    for l in st["layers"]:
        if l["name"] in ("dielectric 1", "dielectric 7"): l["t"] = po
        if l["name"] in ("dielectric 3", "dielectric 5"): l["t"] = pi
LAY = st["layers"]; NAMES = [l["name"] for l in LAY]
ERV = float(np.mean([l["er"] for l in LAY if l["type"] in ("core", "prepreg")]))
ZVIA = float(__import__("os").environ.get("ZVIA", 40.0))     # assumed coax estimate for the barrel; sweep with ZVIA=


def depth(a, b):
    i, j = sorted((NAMES.index(a), NAMES.index(b)))
    return sum(l["t"] for l in LAY[i + 1:j])


# ---------------------------------------------------------------- netlist / geometry
tracks = collections.defaultdict(list); vias = collections.defaultdict(list); pads = collections.defaultdict(list)
for t in js["tracks"]: tracks[t["net"]].append(t)
for v in js["vias"]: vias[v["net"]].append(v)
for p in js["pads"]: pads[p["net"]].append(p)
seglen = lambda t: math.hypot(t["x2"] - t["x1"], t["y2"] - t["y1"])


def mate(n):
    for a, b in (("_P_M", "_N_M"), ("_DP", "_DM"), ("_P", "_N")):
        if n.endswith(a): return n[:-len(a)] + b, n[:-len(a)] + ("_M" if a == "_P_M" else "")
    return None, None


PAIRS = {}
for n in sorted(tracks):
    m, base = mate(n)
    if m and m in tracks: PAIRS[base] = (n, m)
is_usb2 = lambda base: PAIRS[base][0].endswith("_DP")


def dijkstra(net, src_ref, dst_ref):
    """shortest copper path from a pad of part src_ref to the farthest pad of part dst_ref -> list of steps."""
    adj = collections.defaultdict(list); key = lambda x, y, l: (round(x, 3), round(y, 3), l)
    for t in tracks[net]:
        a, b = key(t["x1"], t["y1"], t["layer"]), key(t["x2"], t["y2"], t["layer"]); L = seglen(t)
        adj[a].append((b, L, ("seg", t, False))); adj[b].append((a, L, ("seg", t, True)))
    nodes = list(adj)
    for v in vias[net]:
        here = [n for n in nodes if math.hypot(n[0] - v["x"], n[1] - v["y"]) < 0.06]
        for a in here:
            for b in here:
                if a != b and a[2] != b[2]: adj[a].append((b, 0.001, ("via", v["x"], v["y"], a[2], b[2], v.get("top", "F.Cu"), v.get("bot", "B.Cu"))))
    terms = collections.defaultdict(list)
    for p in pads[net]:
        pn = ("pad", p["ref"], p["num"], round(p["x"], 3), round(p["y"], 3))
        # attach each pad only to the copper node nearest its centre (per layer): attaching every node inside the pad let the
        # path leave the track at the pad edge and cut a different length off each leg of a pair
        for layer in p["layers"]:
            inside = [n for n in nodes if n[2] == layer and abs(n[0] - p["x"]) <= p["w"] / 2 + 0.01 and abs(n[1] - p["y"]) <= p["h"] / 2 + 0.01]
            if inside:
                n = min(inside, key=lambda n: math.hypot(n[0] - p["x"], n[1] - p["y"])); d = math.hypot(n[0] - p["x"], n[1] - p["y"])
                adj[pn].append((n, d, ("pad",))); adj[n].append((pn, d, ("pad",)))
        if adj.get(pn): terms[p["ref"]].append(pn); terms[p["ref"] + ":" + p["num"]].append(pn)
    refs = lambda r: [n for x in ((r,) if isinstance(r, str) else r) for n in terms.get(x, [])]
    if not refs(src_ref) or not refs(dst_ref): return None
    dist = {s: 0.0 for s in refs(src_ref)}; prev = {}; q = [(0.0, i, s) for i, s in enumerate(dist)]; c = len(q); heapq.heapify(q)
    while q:
        d, _, u = heapq.heappop(q)
        if d > dist[u]: continue
        for v, w_, e in adj[u]:
            if d + w_ < dist.get(v, 1e18):
                dist[v] = d + w_; prev[v] = (u, e); c += 1; heapq.heappush(q, (d + w_, c, v))
    ends = [t for t in refs(dst_ref) if t in dist]
    if not ends: return None
    u = max(ends, key=lambda t: dist[t]); steps = []
    while u in prev:
        u, e = prev[u]; steps.append(e)
    return steps[::-1]


def near_gap(x, y, ux, uy, layer, others):
    """smallest centre distance minus half widths to a parallel track of `others` on the same layer -> (edge gap, width) or None."""
    best = None
    for t in others.get(layer, []):
        dx, dy = t["x2"] - t["x1"], t["y2"] - t["y1"]; L = math.hypot(dx, dy)
        if L < 1e-6 or abs(dx * ux + dy * uy) / L < 0.97: continue
        s = ((x - t["x1"]) * dx + (y - t["y1"]) * dy) / (L * L)
        if s < -1e-3 or s > 1 + 1e-3: continue
        d = abs((x - t["x1"]) * dy - (y - t["y1"]) * dx) / L
        if best is None or d - t["w"] / 2 < best[0]: best = (d - t["w"] / 2, t["w"])
    return best


def bylayer(net):
    d = collections.defaultdict(list)
    for t in tracks[net]: d[t["layer"]].append(t)
    return d


def walk(net, other, src, dst, step=0.05):
    """path of `net` from part src to part dst as runs [kind, layer, coupled, mm] and vias ['via', from, to]."""
    steps = dijkstra(net, src, dst)
    if steps is None: return None
    oth = bylayer(other); runs = []
    for e in steps:
        if e[0] == "via":
            runs.append(["via", e[3], e[4], e[5], e[6]]); continue
        if e[0] != "seg": continue
        t, rev = e[1], e[2]; L = seglen(t)
        if L < 1e-9: continue
        ax, ay, bx, by = (t["x2"], t["y2"], t["x1"], t["y1"]) if rev else (t["x1"], t["y1"], t["x2"], t["y2"])
        ux, uy = (bx - ax) / L, (by - ay) / L; k = max(1, int(round(L / step)))
        for i in range(k):
            x, y = ax + (bx - ax) * (i + 0.5) / k, ay + (by - ay) * (i + 0.5) / k
            g = near_gap(x, y, ux, uy, t["layer"], oth)
            cpl = None
            if g:
                gap = g[0] - t["w"] / 2                  # edge to edge
                if -0.005 <= gap <= CPLMAX:
                    cpl = (round(round(t["w"] / 0.005) * 0.005, 3), round(max(0.05, round(gap / 0.005) * 0.005), 3))
                    if __import__("os").environ.get("ALLTARGET") and t["layer"] in DES:   # claim C5: what the off-target coupled stretches cost
                        cpl = DES[t["layer"]]
            last = runs[-1] if runs else None
            if last and last[0] == "line" and last[1] == t["layer"] and last[2] == cpl: last[3] += L / k
            else: runs.append(["line", t["layer"], cpl, L / k])
    # absorb slivers into a same-layer neighbour (keeps the total length)
    merged = []
    for r in runs:
        if r[0] == "line" and merged and merged[-1][0] == "line" and merged[-1][1] == r[1] and (r[3] < 0.15 or merged[-1][3] < 0.15):
            keep = r[2] if r[3] > merged[-1][3] else merged[-1][2]
            merged[-1][2] = keep; merged[-1][3] += r[3]
        elif r[0] == "line" and merged and merged[-1][0] == "line" and merged[-1][1:3] == r[1:3]:
            merged[-1][3] += r[3]
        else: merged.append(r)
    return merged


# ---------------------------------------------------------------- line and lumped models as chain (ABCD) matrices
_rl, _eig = {}, {}


def rl(layer, kind, w, s):
    k = (layer, kind, round(w, 3), round(s, 3))
    if k not in _rl:
        X, _ = section(st, layer, pair_x(w, s if kind == "pair" else 1.5), hmin=0.002); at = X.rlgc(RQ); _rl[k] = (at, X.modes2())
    return _rl[k]


def T_line(layer, kind, w, s, mm):
    """4x4 chain matrix [V1p V1n I1p I1n] = T [..2] of a length of the 2-conductor section."""
    k = (layer, kind, round(w, 3), round(s, 3))
    if k not in _eig:
        at = rl(layer, kind, w, s)[0]; M = np.zeros((NF, 4, 4), complex)
        for i, f in enumerate(F):
            R, L, G, C = at(f)
            M[i, :2, 2:] = -(R + 2j * np.pi * f * L); M[i, 2:, :2] = -(G + 2j * np.pi * f * C)
        lam, V = np.linalg.eig(M); _eig[k] = (lam, V, np.linalg.inv(V))
    lam, V, Vi = _eig[k]
    return (V * np.exp(-lam * mm * 1e-3)[:, None, :]) @ Vi


def legs_T(layer, w, lp, ln):
    """two isolated traces of different length."""
    Tp = T_line(layer, "single", w, 1.5, lp); Tn = T_line(layer, "single", w, 1.5, ln); T = np.zeros((NF, 4, 4), complex)
    for i, j in ((0, 0), (0, 2), (2, 0), (2, 2)): T[:, i, j] = Tp[:, i, j]
    for i, j in ((1, 1), (1, 3), (3, 1), (3, 3)): T[:, i, j] = Tn[:, i, j]
    return T


def two_leg(p, n):
    """per-leg 2x2 chain tuples (A,B,C,D) -> 4x4."""
    T = np.zeros((NF, 4, 4), complex)
    for leg, (A, B, C, D) in enumerate((p, n)):
        T[:, leg, leg], T[:, leg, leg + 2], T[:, leg + 2, leg], T[:, leg + 2, leg + 2] = A, B, C, D
    return T


ONE, ZERO = np.ones(NF, complex), np.zeros(NF, complex)
IDENT = (ONE, ZERO, ZERO, ONE)


def chain2(*ms):
    A, B, C, D = ms[0]
    for a2, b2, c2, d2 in ms[1:]:
        A, B, C, D = A * a2 + B * c2, A * b2 + B * d2, C * a2 + D * c2, C * b2 + D * d2
    return A, B, C, D


def via_stubs(a, b, vt="F.Cu", vb="B.Cu"):
    """through length and the two stubs (mm) of a barrel spanning vt..vb (the via's own top and bottom layer; a
    through via spans F.Cu..B.Cu, a blind via ends earlier) used between layers a and b."""
    hi, lo = sorted((a, b), key=NAMES.index)
    vt, vb = sorted((vt or "F.Cu", vb or "B.Cu"), key=NAMES.index)
    top = depth(vt, hi) if NAMES.index(hi) > NAMES.index(vt) else 0.0
    bot = depth(lo, vb) if NAMES.index(lo) < NAMES.index(vb) else 0.0
    return depth(a, b), top, bot


def via_abcd(a, b, vt="F.Cu", vb="B.Cu"):
    thru, top, bot = via_stubs(a, b, vt, vb); beta = W * math.sqrt(ERV) / C0
    th = beta * thru * 1e-3
    ser = (np.cos(th) + 0j, 1j * ZVIA * np.sin(th), 1j * np.sin(th) / ZVIA, np.cos(th) + 0j)
    shunt = lambda s: (ONE, ZERO, 1j * np.tan(beta * s * 1e-3) / ZVIA, ONE)
    return chain2(shunt(top), ser, shunt(bot))


def mux_abcd():
    """HD3SS3220 per leg, SLLSES1E typ: IL -0.43 dB low frequency, -1.07 dB at 2.5 GHz: C/2 - R - C/2 (same fit as channel.py)."""
    R = 2 * Z0 * (10 ** (0.43 / 20) - 1); w0 = 2 * np.pi * 2.5e9

    def il(c):
        y = 1j * w0 * c / 2; A = 1 + R * y
        return 20 * np.log10(abs((A + R / Z0 + (2 * y + R * y * y) * Z0 + A) / 2))
    lo, hi = 0.0, 5e-12
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if il(mid) < 1.07 else (lo, mid)
    y = 1j * W * (lo + hi) / 4
    leg = chain2((ONE, ZERO, y, ONE), (ONE, R * ONE, ZERO, ONE), (ONE, ZERO, y, ONE))
    return two_leg(leg, leg), dict(R_ohm=round(R, 2), C_total_pF=round((lo + hi) / 2 * 1e12, 3))


MUX, MUXINFO = mux_abcd()
ESD = two_leg((ONE, ZERO, 1j * W * 0.25e-12, ONE), (ONE, ZERO, 1j * W * 0.25e-12, ONE))


def path_T(pname, nname, src, dst):
    """chain matrix + facts for one pair-net section, both legs from part src to part dst."""
    P = walk(pname, nname, src, dst); N = walk(nname, pname, src, dst)
    if P is None or N is None: return None
    tot = lambda R, sel: collections.Counter({l: sum(r[3] for r in R if r[0] == "line" and r[1] == l and sel(r)) for l in DES})
    Pc, Pu, Nt = tot(P, lambda r: r[2]), tot(P, lambda r: not r[2]), tot(N, lambda r: True)
    Pcc = collections.Counter()
    for r in P:
        if r[0] == "line" and r[2]: Pcc[(r[1],) + tuple(r[2])] += r[3]
    Nu = {l: max(0.0, Nt[l] - Pc[l]) for l in DES}
    T = np.broadcast_to(np.eye(4, dtype=complex), (NF, 4, 4)).copy()
    pv = [tuple(r[1:]) for r in P if r[0] == "via"]; nv = [tuple(r[1:]) for r in N if r[0] == "via"]; iv = 0
    for r in P:
        if r[0] == "via":
            n_ = via_abcd(*nv[iv]) if iv < len(nv) else IDENT
            T = T @ two_leg(via_abcd(*r[1:]), n_); iv += 1; continue
        _, l, cpl, mm = r
        if cpl: T = T @ T_line(l, "pair", cpl[0], cpl[1], mm)
        else:
            ln = mm * Nu[l] / Pu[l] if Pu[l] > 1e-9 else mm
            T = T @ legs_T(l, 0.10, mm, ln)
    for l in DES:
        if Pu[l] <= 1e-9 and Nu[l] > 1e-6: T = T @ legs_T(l, 0.10, 0.0, Nu[l])
    for extra in nv[iv:]: T = T @ two_leg(IDENT, via_abcd(*extra))

    def delay(R, cpl_l):
        d = 0.0
        for (l, w, s), c in Pcc.items():
            d += c * math.sqrt(rl(l, "pair", w, s)[1]["eeff_odd"]) / C0 * 1e9
        for l in DES:
            c = cpl_l[l]; u = Nt[l] - c if R is N else Pu[l]
            if u > 0: d += u * math.sqrt(rl(l, "single", 0.10, 1.5)[1]["eeff_se"]) / C0 * 1e9
        for r in R:
            if r[0] == "via": d += via_stubs(r[1], r[2])[0] * math.sqrt(ERV) / C0 * 1e9
        return d
    pl = sum(tot(P, lambda r: True).values()); nl = sum(Nt.values())
    return dict(T=T, p_mm=pl, n_mm=nl, coupled_mm=sum(Pc.values()), p_delay_ps=delay(P, Pc), n_delay_ps=delay(N, Pc),
                p_vias=pv, n_vias=nv, class_mm={"%s %.3f/%.3f" % k: round(v, 3) for k, v in sorted(Pcc.items())}, by_layer_p={l: round(v, 3) for l, v in tot(P, lambda r: True).items() if v},
                by_layer_n={l: round(v, 3) for l, v in Nt.items() if v})


def T_to_S(T):
    n = 2; I = np.eye(n); r = math.sqrt(Z0)
    P = r * np.block([[I, I], [I / Z0, -I / Z0]]); Q = r * np.block([[I, I], [-I / Z0, I / Z0]])
    Wm = np.linalg.solve(np.broadcast_to(P, T.shape), T @ Q)
    return np.array([w_to_s(x) for x in Wm])


def eye(H, deemph_db=3.5, vdiff=1.0, tr2080=50e-12, bitrate=5e9, ctle=True, nbits=2047):
    """ISI-only eye ESTIMATE (same model as ../scripts/channel.py): PRBS-11, -3.5 dB de-emphasis, USB3 Gen1 reference CTLE."""
    ui = 1 / bitrate; os_ = 32; dt = ui / os_; n = nbits * os_; fr = np.fft.rfftfreq(n, dt)
    Hi = np.interp(fr, np.r_[0, F], np.r_[abs(H[0]), np.abs(H)], right=0.0) * np.exp(1j * np.interp(fr, np.r_[0, F], np.r_[0, np.unwrap(np.angle(H))], right=0.0))
    Hi[fr > F[-1]] = 0
    if ctle:
        s_ = 2j * np.pi * fr; wz, wp1, wp2 = 2 * np.pi * 650e6, 2 * np.pi * 1.95e9, 2 * np.pi * 5e9
        Hi = Hi * 0.667 * (wp1 * wp2 / wz) * (s_ + wz) / ((s_ + wp1) * (s_ + wp2))
    Hi = Hi * np.exp(-0.5 * (2 * np.pi * fr * tr2080 / 1.683) ** 2)
    reg = [1] * 11; bits = []
    for _ in range(nbits):
        b = reg[10] ^ reg[8]; bits.append(reg[10]); reg = [b] + reg[:-1]
    b = np.array(bits) * 2 - 1; lev = np.where(b != np.roll(b, 1), b, b * 10 ** (-deemph_db / 20)) * vdiff / 2
    x = np.repeat(lev, os_); y = np.fft.irfft(np.fft.rfft(x) * Hi, n=n)
    lag = int(np.argmax(np.fft.irfft(np.fft.rfft(y) * np.conj(np.fft.rfft(x)), n=n))); ya = np.roll(y, -lag).reshape(nbits, os_)
    hs = np.array([ya[b > 0, p].min() - ya[b < 0, p].max() for p in range(os_)]); op = np.r_[hs, hs] > 0; best = run = 0
    for o in op:
        run = run + 1 if o else 0; best = max(best, run)
    return dict(mV=round(float(hs.max()) * 1e3, 1), UI=round(min(best, os_) / os_, 3))


cable = lambda il: 10 ** (-(il * (0.7 * np.sqrt(F / 2.5e9) + 0.3 * F / 2.5e9)) / 20.0)


USED = collections.Counter()


def analyse(name, sections, usb2=False, desc=""):
    """sections: list of ('path', base, src, dst) | ('mux',) | ('esd',)."""
    T = np.broadcast_to(np.eye(4, dtype=complex), (NF, 4, 4)).copy(); parts = []
    for s in sections:
        if s[0] == "mux": T = T @ MUX
        elif s[0] == "esd": T = T @ ESD
        else:
            _, base, src, dst = s; p = path_T(*PAIRS[base], src, dst)
            if p is None: return dict(channel=name, error="no copper path %s %s->%s" % (base, src, dst))
            T = T @ p.pop("T"); p["net"] = base; p["from_to"] = [src, dst]; parts.append(p)
    S = T_to_S(T); mm = mixed_mode(S); d21, d11, d22, c21 = mm["dd"][:, 1, 0], mm["dd"][:, 0, 0], mm["dd"][:, 1, 1], mm["cd"][:, 1, 0]
    g = lambda x, fq: round(float(np.interp(fq, F, db(x))), 3)

    def worst(x, hi):
        m = (F >= 0.1e9) & (F <= hi); v = db(x)[m]; return [round(float(v.max()), 2), round(float(F[m][np.argmax(v)] / 1e9), 2)]
    tr = 300e-12 if usb2 else 50e-12
    r = dict(channel=name, description=desc, usb2=usb2,
             length_p_mm=round(sum(p["p_mm"] for p in parts), 3), length_n_mm=round(sum(p["n_mm"] for p in parts), 3),
             coupled_pct=round(100 * sum(p["coupled_mm"] for p in parts) / max(1e-9, sum(p["p_mm"] for p in parts)), 1),
             vias_p=sum(len(p["p_vias"]) for p in parts), vias_n=sum(len(p["n_vias"]) for p in parts),
             delay_p_ps=round(sum(p["p_delay_ps"] for p in parts), 2), delay_n_ps=round(sum(p["n_delay_ps"] for p in parts), 2),
             tdt_p_ps=round(tdt_delay(F, S[:, 2, 0], tr) * 1e12, 2), tdt_n_ps=round(tdt_delay(F, S[:, 3, 1], tr) * 1e12, 2),
             sdd21_db={"0.24GHz": g(d21, 0.24e9), "1.25GHz": g(d21, 1.25e9), "2.5GHz": g(d21, 2.5e9), "5GHz": g(d21, 5e9)},
             sdd11_worst_db_to_2p5GHz=worst(d11, 2.5e9 if not usb2 else 0.48e9), sdd11_worst_db_to_5GHz=worst(d11, 5e9 if not usb2 else 0.48e9), sdd22_worst_db_to_2p5GHz=worst(d22, 2.5e9 if not usb2 else 0.48e9),
             scd21_worst_db_to_2p5GHz=worst(c21, 2.5e9 if not usb2 else 0.48e9), sections=parts)
    sh = collections.Counter()
    for p in parts:
        for k, v in p["class_mm"].items():
            l, ws = k.split(" "); w, s = map(float, ws.split("/")); z = float(rl(l, "pair", w, s)[1]["zdiff"]); USED[(l, w, s)] += v
            tgt = abs(w - DES[l][0]) < 0.006 and abs(s - DES[l][1]) < 0.011
            sh["target" if tgt else "other_in_band" if 81 <= z <= 99 else "coupled_out_of_band"] += v
    tl = max(1e-9, r["length_p_mm"]); sh["uncoupled"] = max(0.0, tl - sum(sh.values()))
    r["share_pct"] = {k: round(100 * sh[k] / tl, 1) for k in ("target", "other_in_band", "coupled_out_of_band", "uncoupled")}
    r["skew_ps_sum_of_delays_p_minus_n"] = round(r["delay_p_ps"] - r["delay_n_ps"], 2)
    r["skew_ps_tdt_p_minus_n"] = round(r["tdt_p_ps"] - r["tdt_n_ps"], 2)
    if usb2:
        r["eye_board_only"] = eye(d21, 0, 0.8, 300e-12, 480e6, False)
    else:
        r["eye_board_only"] = eye(d21); r["eye_full_link_7dB_cable_6p5dB_far"] = eye(d21 * cable(7.0) * cable(6.5))
    return r, S


def main():
    res = dict(method_note="per-sample geometry classes (width, edge gap to partner), each solved on the board rows; uncoupled = two isolated 0.10 mm traces",
               evidence="CALCULATED (2D lossy quasi-TEM lines + behavioural HD3SS3220 + 0.25 pF ESD + lumped coax vias); nothing measured",
               board_sha256=BSHA, rows_sha256=None, stackup=st["name"], mux_model=MUXINFO, via_model=dict(z_ohm=ZVIA, er=round(ERV, 3)), roughness_rq_um=RQ,
               freq="10 MHz..10 GHz step 10 MHz", channels=[])
    hubname = lambda m: {1: "USA", 2: "USB"}.get(m, "DS%d" % m)
    chans = []
    for m in range(1, 9):
        h, um, j = hubname(m), "UM%d" % m, "J%d" % m
        up = "U1" if m in (1, 3, 4, 5) else "U2"
        for o in (1, 2):
            chans.append(("RX%d_%s_to_%s_HRX" % (o, j, h), [("esd",), ("path", "J%d_RX%d" % (m, o), j, um), ("mux",), ("path", h + "_HRX", um, up)], False,
                          "%s RX%d -> ESD -> %s -> %s -> hub %s" % (j, o, um, h, up)))
            cap = tuple("C%d00%d" % (m, k) for k in ((3, 4) if o == 1 else (5, 6)))     # one AC capacitor per leg
            chans.append(("TX%d_%s_HTX_to_%s" % (o, h, j), [("path", h + "_HTX", up, um), ("mux",), ("path", "J%d_TX%d_M" % (m, o), um, cap),
                          ("path", "J%d_TX%d" % (m, o), cap, j), ("esd",)], False, "hub %s -> %s HTX -> %s -> AC cap (ideal) -> ESD -> %s TX%d" % (up, h, um, j, o)))
    for base in sorted(PAIRS):
        if not is_usb2(base): continue
        dp = PAIRS[base][0]; refs = {p["ref"] for p in pads[dp]}
        hub = next((r for r in ("U1", "U2") if r in refs), None); conn = sorted(r for r in refs if re.fullmatch(r"J\d+", r))
        if not hub or not conn:
            res.setdefault("usb2_unmodelled", []).append(dict(net=base, parts=sorted(refs))); continue
        for row in "AB":   # a USB-C plug contacts one row at a time: D+ = A6/B6, D- = A7/B7
            chans.append(("USB2_%s_%s_to_%s_row%s" % (base, hub, conn[0], row), [("path", base, hub, ("%s:%s6" % (conn[0], row), "%s:%s7" % (conn[0], row)))], True,
                          "hub %s -> %s row %s D+/D-; the other row's branch is not modelled" % (hub, conn[0], row)))
    chans.append(("CHECK_MUX_ALONE", [("mux",)], False, "HD3SS3220 behavioural model alone (no copper)"))
    chans.append(("CHECK_MUX_PLUS_ESD_ALONE", [("mux",), ("esd",)], False, "mux + ESD models alone (no copper)"))
    tsdir = out / "touchstone"; tsdir.mkdir(exist_ok=True); S_all = {}
    for name, sec, usb2, desc in chans:
        got = analyse(name, sec, usb2, desc)
        if isinstance(got, dict): res["channels"].append(got); print(got); continue
        r, S = got; res["channels"].append(r); S_all[name] = S
        print(name, r["length_p_mm"], r["sdd21_db"]["2.5GHz"], r["sdd11_worst_db_to_2p5GHz"][0], r["skew_ps_sum_of_delays_p_minus_n"], flush=True)
    # touchstone for the extreme channels only
    ok = [r for r in res["channels"] if "error" not in r and not r["channel"].startswith("CHECK")]
    pick = {min((r for r in ok if not r["usb2"]), key=lambda r: r["sdd21_db"]["2.5GHz"])["channel"],
            max((r for r in ok if not r["usb2"]), key=lambda r: r["sdd11_worst_db_to_2p5GHz"][0])["channel"],
            max((r for r in ok if r["usb2"]), key=lambda r: abs(r["skew_ps_sum_of_delays_p_minus_n"]))["channel"]}
    import skrf
    for n in pick:
        nw = skrf.Network(frequency=skrf.Frequency.from_f(F, unit="Hz"), s=S_all[n], z0=Z0, name=n)
        nw.comments = "T1004625 %s; CALCULATED; board %s; ports P_near N_near P_far N_far 45 ohm" % (n, BSHA)
        nw.write_touchstone(str(tsdir / n))
    res["touchstone"] = sorted(pick)
    res["target_geometry"] = {l: list(v) for l, v in DES.items() if l != "In5.Cu"}
    res["classes"] = [dict(layer=l, w_mm=w, gap_mm=s, zdiff_ohm=round(float(rl(l, "pair", w, s)[1]["zdiff"]), 2),
                           delay_ps_per_mm=round(math.sqrt(float(rl(l, "pair", w, s)[1]["eeff_odd"])) / C0 * 1e9, 4), mm_p_leg_all_channels=round(v, 1),
                           target=bool(abs(w - DES[l][0]) < 0.006 and abs(s - DES[l][1]) < 0.011)) for (l, w, s), v in sorted(USED.items())]
    res["target_lines"] = {l: dict(zdiff_ohm=round(float(rl(l, "pair", *DES[l])[1]["zdiff"]), 2), delay_ps_per_mm=round(math.sqrt(float(rl(l, "pair", *DES[l])[1]["eeff_odd"])) / C0 * 1e9, 4),
                               isolated_0p10_z_ohm=round(float(rl(l, "single", 0.10, 1.5)[1]["z_se"]), 2)) for l in ("F.Cu", "In2.Cu", "B.Cu")}
    if not __import__("os").environ.get("NO_CENSUS"):
        res["census"] = census()
        res["crosstalk"] = crosstalk()
    return res


def census():
    hs = [b for b in PAIRS]; c = dict(pair_net_sections=len(hs), ss=sum(not is_usb2(b) for b in hs), usb2=sum(is_usb2(b) for b in hs))
    c["in5_pair_copper_mm"] = round(sum(seglen(t) for b in hs for n in PAIRS[b] for t in tracks[n] if t["layer"] == "In5.Cu"), 3)
    bl = collections.Counter(); wd = collections.Counter(); mis = {}
    for b in hs:
        for n in PAIRS[b]:
            for t in tracks[n]:
                bl[t["layer"]] += seglen(t); wd["%s w%.3f" % (t["layer"], t["w"])] += seglen(t)
        mis[b] = round(sum(map(seglen, tracks[PAIRS[b][0]])) - sum(map(seglen, tracks[PAIRS[b][1]])), 3)
    c["copper_mm_by_layer"] = {k: round(v, 1) for k, v in sorted(bl.items())}; c["copper_mm_by_layer_width"] = {k: round(v, 1) for k, v in sorted(wd.items())}
    c["p_minus_n_copper_mm"] = mis
    c["ss_over_0p12mm"] = {k: v for k, v in mis.items() if not is_usb2(k) and abs(v) > 0.12}
    c["usb2_over_1p25mm"] = {k: v for k, v in mis.items() if is_usb2(k) and abs(v) > 1.25}
    stubs = collections.defaultdict(list)
    for b in hs:
        for n in PAIRS[b]:
            for v in vias[n]:
                ls = sorted({t["layer"] for t in tracks[n] for x, y in ((t["x1"], t["y1"]), (t["x2"], t["y2"])) if math.hypot(x - v["x"], y - v["y"]) < 0.06}, key=NAMES.index)
                if len(ls) < 2:
                    stubs["USB2" if is_usb2(b) else "SS"].append(dict(net=n, layers=ls, stub_mm=None, x=v["x"], y=v["y"])); continue
                thru, top, bot = via_stubs(ls[0], ls[-1], v.get("top"), v.get("bot"))
                stubs["USB2" if is_usb2(b) else "SS"].append(dict(net=n, layers=[ls[0], ls[-1]], through_mm=round(thru, 3), stub_mm=round(max(top, bot), 3), span=[v.get("top", "F.Cu"), v.get("bot", "B.Cu")], x=v["x"], y=v["y"]))
    c["vias"] = {}
    for k, v in stubs.items():
        c["vias"][k] = dict(count=len(v), over_0p38mm=sum(1 for e in v if (e["stub_mm"] or 0) > 0.38),
                            nets_over=sorted({e["net"] for e in v if (e["stub_mm"] or 0) > 0.38}), max_stub_mm=max((e["stub_mm"] or 0) for e in v),
                            single_layer_vias=sum(1 for e in v if e["stub_mm"] is None),
                            by_transition=dict(collections.Counter("-".join(e["layers"]) + " stub %s" % e["stub_mm"] for e in v)))
    # reference planes: samples with no GND fill under/over the track; "near via" = within 0.6 mm of any via (anti-pad)
    allv = [(v["x"], v["y"]) for v in js["vias"]]; grid = collections.defaultdict(list)
    for x, y in allv: grid[(int(x), int(y))].append((x, y))
    near = lambda x, y: any(math.hypot(x - a, y - b) < 0.6 for i in (-1, 0, 1) for k in (-1, 0, 1) for a, b in grid.get((int(x) + i, int(y) + k), []))
    padpts = [(p["x"], p["y"], max(p["w"], p["h"])) for p in js["pads"]]
    nearpad = lambda x, y: any(abs(x - a) < s / 2 + 0.6 and abs(y - b) < s / 2 + 0.6 for a, b, s in padpts)
    hsn = {n for b in PAIRS for n in PAIRS[b]}
    js["uncovered"] = [e for e in js["uncovered"] if e["net"] in hsn]        # single-ended *_N control nets are not pairs
    un = collections.defaultdict(float)
    for e in js["uncovered"]:
        cls = "near_via" if near(e["x"], e["y"]) else "near_pad" if nearpad(e["x"], e["y"]) else "open"
        un[(e["layer"], e["ref"], cls)] += e["mm"]
    c["reference_uncovered_mm"] = [dict(layer=k[0], ref=k[1], where=k[2], mm=round(v, 2)) for k, v in sorted(un.items())]
    op = collections.defaultdict(float)
    for e in js["uncovered"]:
        if e["ref"] in ("In1.Cu", "In3.Cu", "In6.Cu") and not near(e["x"], e["y"]) and not nearpad(e["x"], e["y"]): op[(e["net"], e["ref"])] += e["mm"]
    c["reference_open_mm_by_net"] = sorted([[n, r, round(v, 2)] for (n, r), v in op.items() if v >= 0.3], key=lambda x: -x[2])[:40]
    return c


def xt_modes(layer, gap):
    w, s = DES[layer]; tr = [(0, w), (w + s, 2 * w + s)]; x1 = 2 * w + s + gap; tr += [(x1, x1 + w), (x1 + w + s, x1 + 2 * w + s)]
    k = ("xt", layer, round(gap, 3))
    if k not in _rl:
        X, _ = section(st, layer, tr, hmin=0.002); at = X.rlgc(RQ); M = np.zeros((NF, 8, 8), complex)
        for i, f in enumerate(F):
            R, Lm, G, C = at(f)
            M[i, :4, 4:] = -(R + 2j * np.pi * f * Lm); M[i, 4:, :4] = -(G + 2j * np.pi * f * C)
        lam, V = np.linalg.eig(M); _rl[k] = (lam, V, np.linalg.inv(V))
    return _rl[k]


def xt_solve(layer, secs):
    """secs: [(edge gap mm, length mm)] in route order; the two pairs cascaded section by section."""
    T = np.broadcast_to(np.eye(8, dtype=complex), (NF, 8, 8)).copy()
    for gap, L in secs:
        lam, V, Vi = xt_modes(layer, gap); T = T @ ((V * np.exp(-lam * L * 1e-3)[:, None, :]) @ Vi)
    I = np.eye(4); r = math.sqrt(Z0); P = r * np.block([[I, I], [I / Z0, -I / Z0]]); Q = r * np.block([[I, I], [-I / Z0, I / Z0]])
    Wm = np.linalg.solve(np.broadcast_to(P, T.shape), T @ Q); S = np.array([w_to_s(x) for x in Wm])
    a = 1 / math.sqrt(2); M4 = np.zeros((4, 8)); M4[0, 0], M4[0, 1] = a, -a; M4[1, 2], M4[1, 3] = a, -a; M4[2, 4], M4[2, 5] = a, -a; M4[3, 6], M4[3, 7] = a, -a
    D = M4 @ S @ M4.T; return D[:, 1, 0], D[:, 3, 0]


def profile(leg, step=0.025):
    """leg: [(gap, mm, x, y)] -> [(gap bin, mm)] ordered along the longer axis of the run (stands in for route order)."""
    k = 2 if np.ptp([v[2] for v in leg]) >= np.ptp([v[3] for v in leg]) else 3
    out = []
    for v in sorted(leg, key=lambda v: v[k]):
        g = max(0.05, round(round(v[0] / step) * step, 3))
        if out and out[-1][0] == g: out[-1][1] += v[1]
        else: out.append([g, v[1]])
    return out


def crosstalk(maxgap=0.70, step=0.2, minlen=3.0):
    """every pair of high-speed pair-net sections with a same-layer parallel run closer than the TI 5W spacing."""
    cell = 1.0; index = collections.defaultdict(list); owner = {n: b for b in PAIRS for n in PAIRS[b]}
    for n, b in owner.items():
        for t in tracks[n]:
            k = max(1, int(seglen(t) / 0.5) + 1)
            for i in range(k + 1):
                x = t["x1"] + (t["x2"] - t["x1"]) * i / k; y = t["y1"] + (t["y2"] - t["y1"]) * i / k
                key = (t["layer"], int(x // cell), int(y // cell))
                if not index[key] or index[key][-1][1] is not t: index[key].append((b, t))
    runs = collections.defaultdict(lambda: collections.defaultdict(list))
    for n, b in owner.items():
        for t in tracks[n]:
            L = seglen(t)
            if L < 1e-6 or t["layer"] not in DES: continue
            ux, uy = (t["x2"] - t["x1"]) / L, (t["y2"] - t["y1"]) / L; k = max(1, int(round(L / step)))
            for i in range(k):
                x, y = t["x1"] + ux * L * (i + 0.5) / k, t["y1"] + uy * L * (i + 0.5) / k
                cand = collections.defaultdict(dict)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for b2, t2 in index.get((t["layer"], int(x // cell) + dx, int(y // cell) + dy), []):
                            if b2 != b: cand[b2][id(t2)] = t2
                for b2, ts in cand.items():
                    g = near_gap(x, y, ux, uy, t["layer"], {t["layer"]: list(ts.values())})
                    if g and g[0] - t["w"] / 2 < maxgap:
                        key = tuple(sorted((b, b2)))
                        runs[(key, t["layer"])][n].append((max(0.0, g[0] - t["w"] / 2), L / k, x, y))
    direction = lambda b: "rx" if re.search(r"(HRX|_RX\d)$", b) else "tx" if re.search(r"(HTX|_TX\d(_M)?)$", b) else "usb2"
    cases = []
    for (key, layer), legs_ in runs.items():
        leg = max(legs_.values(), key=lambda v: sum(x[1] for x in v)); L = sum(x[1] for x in leg)
        if L < minlen: continue
        gaps = sorted(leg); acc = 0
        for gap, d, _x, _y in gaps:
            acc += d
            if acc >= L / 2: break
        cases.append(dict(a=key[0], b=key[1], layer=layer, parallel_mm=round(L, 1), median_edge_gap_mm=round(gap, 3), min_edge_gap_mm=round(gaps[0][0], 3),
                          dirs=[direction(key[0]), direction(key[1])], _prof=profile(leg)))
    cases.sort(key=lambda c: (c["median_edge_gap_mm"], -c["parallel_mm"]))
    for c in cases:
        prof = c.pop("_prof"); band = F <= 2.5e9; low = F <= 0.48e9
        both = [xt_solve(c["layer"], prof), xt_solve(c["layer"], prof[::-1])]          # near end at either end of the run
        worst = lambda i, m: round(float(max(db(r[i])[m].max() for r in both)), 1)
        c["next_worst_db_to_2p5GHz"], c["fext_worst_db_to_2p5GHz"] = worst(0, band), worst(1, band)
        c["next_worst_db_to_0p48GHz"], c["fext_worst_db_to_0p48GHz"] = worst(0, low), worst(1, low)
        c["gap_profile_sections"] = len(prof)
        d = set(c["dirs"]); c["judged"] = "NEXT" if d == {"rx", "tx"} else "both" if "usb2" in d else "FEXT"
        c["judged_db"] = c["next_worst_db_to_2p5GHz"] if c["judged"] == "NEXT" else c["fext_worst_db_to_2p5GHz"] if c["judged"] == "FEXT" else max(c["next_worst_db_to_2p5GHz"], c["fext_worst_db_to_2p5GHz"])
        if d == {"usb2"}: c["judged_db"] = max(c["next_worst_db_to_0p48GHz"], c["fext_worst_db_to_0p48GHz"]); c["judged"] = "USB2 both, to 0.48 GHz"
        c["pass_minus34"] = bool(c["judged_db"] <= -34.0)
    cases.sort(key=lambda c: -c["judged_db"])
    return dict(method="same-layer parallel runs, edge gap < %.2f mm, total >= %.1f mm, cascaded over the gap profile in 0.025 mm bins, both near ends (2D 4-conductor, both pairs at target geometry)" % (maxgap, minlen),
                limit_db=-34.0, n_cases=len(cases), n_fail=sum(not c["pass_minus34"] for c in cases), cases=cases)


if __name__ == "__main__":
    # fail closed: the numbers come from the board's stackup block, so the rows hash is only written if both agree
    sp = HERE.parents[3] / __import__("os").environ.get("STACKUP_JSON", "stackup/rogers-R4/STACKUP-ROGERS-R4.json")
    if not sp.exists():
        sys.exit("no published stackup at %s: cannot bind results to rows_sha256" % sp)
    sj = json.load(open(sp))
    key = lambda s: [(l["t"], l["er"], l["df"]) for l in s["layers"]]
    if key(load_stackup(board_path)) != key(load_stackup(sp)):
        sys.exit("board stackup block differs from %s: refusing to label results" % sp)
    res = main()
    res["rows_sha256"] = sj["rows_sha256"]; res["stackup_status"] = sj["status"]
    json.dump(res, open(out / "nets.json", "w"), indent=1)
    print("DONE channels", len(res["channels"]), "xtalk", res.get("crosstalk", {}).get("n_cases"), "fail", res.get("crosstalk", {}).get("n_fail"))
