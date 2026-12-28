#!/usr/bin/env python3
"""End-to-end channel cascade + eye estimate (lane openems-si).

usage: channel.py <stackup src: board.kicad_pcb | STACKUP.json> <slice_results_dir> <out_dir> <tag> [--board-sha SHA]

Each channel = 2D lossy line sections (mtl2d, CALCULATED) + behavioural mux + lumped via models (CALCULATED)
+ 3D FDTD connector-side slices (SIMULATED, loss-free; the copper/laminate loss of the slice length is added
as a matched attenuator from the 2D solver).  4-port single-ended cascade at 45 ohm, then mixed-mode.
Nothing here is measured.
"""
import sys, json, argparse, pathlib, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mtl2d import line_s, cascade, mixed_mode, db, C0, tdt_delay
from stackio import load_stackup, section, pair_x

ap = argparse.ArgumentParser(); ap.add_argument("stack"); ap.add_argument("slices"); ap.add_argument("out"); ap.add_argument("tag")
ap.add_argument("--board-sha", default="?"); ap.add_argument("--rq", type=float, default=1.0)
a = ap.parse_args(); st = load_stackup(a.stack); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
F = np.arange(10e6, 10e9 + 1, 10e6); Z0 = 45.0; NF = len(F)
_cache = {}


def rl(layer, w, s):
    k = (layer, w, s)
    if k not in _cache:
        X, _ = section(st, layer, pair_x(w, s), hmin=0.002); _cache[k] = (X.rlgc(a.rq), X.modes2())
    return _cache[k]


def pair(layer, w, s, mm_len):
    return line_s(rl(layer, w, s)[0], mm_len * 1e-3, F, Z0)


def legs(layer, w, lp, ln):
    """two uncoupled single traces of different length (P, N)."""
    at = rl(layer, w, 1.5)[0]; sp_ = line_s(at, lp * 1e-3, F, Z0); sn_ = line_s(at, ln * 1e-3, F, Z0)
    S = np.zeros((NF, 4, 4), complex)
    for (i, j), (p, q) in {(0, 0): (0, 0), (0, 2): (0, 2), (2, 0): (2, 0), (2, 2): (2, 2)}.items():
        S[:, i, j] = sp_[:, p, q]
    for (i, j), (p, q) in {(1, 1): (0, 0), (1, 3): (0, 2), (3, 1): (2, 0), (3, 3): (2, 2)}.items():
        S[:, i, j] = sn_[:, p, q]
    return S


def twoport_to_4(s2p, s2n=None):
    s2n = s2p if s2n is None else s2n; S = np.zeros((NF, 4, 4), complex)
    S[:, 0, 0], S[:, 0, 2], S[:, 2, 0], S[:, 2, 2] = s2p[:, 0, 0], s2p[:, 0, 1], s2p[:, 1, 0], s2p[:, 1, 1]
    S[:, 1, 1], S[:, 1, 3], S[:, 3, 1], S[:, 3, 3] = s2n[:, 0, 0], s2n[:, 0, 1], s2n[:, 1, 0], s2n[:, 1, 1]
    return S


def abcd2s(A, B, C, D):
    den = A + B / Z0 + C * Z0 + D; s = np.zeros((NF, 2, 2), complex)
    s[:, 0, 0] = (A + B / Z0 - C * Z0 - D) / den; s[:, 0, 1] = 2 * (A * D - B * C) / den
    s[:, 1, 0] = 2 / den; s[:, 1, 1] = (-A + B / Z0 - C * Z0 + D) / den
    return s


def chain(*ms):
    A, B, C, D = ms[0]
    for (a2, b2, c2, d2) in ms[1:]:
        A, B, C, D = A * a2 + B * c2, A * b2 + B * d2, C * a2 + D * c2, C * b2 + D * d2
    return A, B, C, D


W = 2 * np.pi * F; ONE = np.ones(NF, complex); ZERO = np.zeros(NF, complex)


def mux():
    """HD3SS3220 behavioural model per leg from SLLSES1E typ. figures: IL -0.43 dB (0.3 MHz), -1.07 dB (2.5 GHz).
    pi network: shunt C/2 - series R - shunt C/2; R from the low-frequency IL, C solved for the 2.5 GHz IL."""
    R = 2 * Z0 * (10 ** (0.43 / 20) - 1); w0 = 2 * np.pi * 2.5e9

    def il(c):
        y = 1j * w0 * c / 2; A = 1 + R * y; B = R; Cc = 2 * y + R * y * y; D = 1 + R * y
        return 20 * np.log10(abs((A + B / Z0 + Cc * Z0 + D) / 2))
    lo, hi = 0.0, 5e-12
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if il(mid) < 1.07 else (lo, mid)
    c = (lo + hi) / 2; y = 1j * W * c / 2
    return twoport_to_4(abcd2s(*chain((ONE, ZERO, y, ONE), (ONE, R * ONE, ZERO, ONE), (ONE, ZERO, y, ONE)))), dict(R_ohm=round(R, 2), C_total_pF=round(c * 1e12, 3))


def via(through_mm, stub_mm, zv=40.0, er=3.55):
    """lumped/TL via per leg (CALCULATED coax estimate: 0.2 mm drill in ~0.7 mm antipad, Dk 3.55 -> ~40 ohm):
    series line `through`, shunt open stub `stub`."""
    beta = W * np.sqrt(er) / C0; th = beta * through_mm * 1e-3
    ser = (np.cos(th), 1j * zv * np.sin(th), 1j * np.sin(th) / zv, np.cos(th))
    ystub = 1j * np.tan(beta * stub_mm * 1e-3) / zv
    return twoport_to_4(abcd2s(*chain(ser, (ONE, ZERO, ystub, ONE))))


def atten(db_at):
    """matched attenuator, per-frequency loss in dB (array), zero delay: adds line loss to a loss-free 3D slice."""
    t = 10 ** (-np.asarray(db_at) / 20.0); S = np.zeros((NF, 4, 4), complex); S[:, 0, 2] = S[:, 2, 0] = S[:, 1, 3] = S[:, 3, 1] = t
    return S


def line_loss_db(layer, w, s, mm_len):
    S = pair(layer, w, s, mm_len) if s < 1 else legs(layer, w, mm_len, mm_len)
    m = rl(layer, w, s)[1]; zref = m["zodd"] if s < 1 else m["z_se"]
    S = line_s(rl(layer, w, s)[0], mm_len * 1e-3, F, zref)            # matched to its own impedance: pure loss
    return -db(S[:, 2, 0] if s >= 1 else mixed_mode(S)["dd"][:, 1, 0])


def slice_s(name, reverse=False):
    import skrf
    p = pathlib.Path(a.slices) / f"{name}.s4p"
    if not p.exists(): return None
    nw = skrf.Network(str(p)); f, s = nw.f, nw.s; thru = np.zeros((4, 4), complex); thru[0, 2] = thru[2, 0] = thru[1, 3] = thru[3, 1] = 1
    ff = np.r_[0, f]; ss = np.concatenate([thru[None], s]); S = np.zeros((NF, 4, 4), complex)
    for i in range(4):
        for j in range(4):
            S[:, i, j] = np.interp(F, ff, ss[:, i, j].real) + 1j * np.interp(F, ff, ss[:, i, j].imag)
    if reverse: S = S[:, [2, 3, 0, 1]][:, :, [2, 3, 0, 1]]
    return S


MUX, MUXINFO = mux()
# TPD4E02B04 ESD array on every connector-side pair: 0.25 pF typ per line (TI SLVSD85B; 0.33 pF max). The 3D slice has its
# pads but not its capacitance; lumped here at the connector end of the slice (it sits ~3 mm from the connector).
ESD = twoport_to_4(abcd2s(ONE, ZERO, 1j * W * 0.25e-12, ONE)); ESDN = "ESD TPD4E02B04 0.25 pF/line (lumped)"
OUT_W, OUT_S, IN_W, IN_S, BRK = 0.14, 0.11, 0.11, 0.13, 0.10
THRU_F_IN2 = 0.425; STUB_F_IN2 = 1.11

# ---- channel definitions (lengths: TOOL, own parse of the board; coupled fractions: bt100fs-defect-hunt
#      out/uncoupled_channels.csv 'nominal_pct'; skew/geometry leads: bt100fs-recompute, bt100fs-defect-hunt) ----
def hubline(layer, L, coupled_pct, w=OUT_W, s=OUT_S):
    lc = L * coupled_pct / 100.0; lu = L - lc
    return [("pair %s %.1f mm" % (layer, lc), pair(layer, w, s, lc)), ("uncoupled %s %.1f mm" % (layer, lu), legs(layer, BRK, lu, lu))]


def build():
    ch = {}
    s = slice_s("J4_TX2")
    if s is not None:
        ch["LONGEST_SS__hubB_DS4_HTX_to_J4_TX2"] = dict(desc="hub DS4 TX -> 57.46 mm F.Cu (89.2 % coupled) -> AC cap (ideal) + 2.5 mm -> J4_TX2 3D slice (38.4 mm, F/B/In2, 4 vias/leg) -> USB-C J4",
            total_mm=98.4, el=hubline("F.Cu", 57.46, 89.2) + [("pair F.Cu 2.5 mm", pair("F.Cu", OUT_W, OUT_S, 2.5)), ("slice J4_TX2 (3D)", s), (ESDN, ESD),
                 ("loss of slice copper 38.4 mm", atten(line_loss_db("B.Cu", OUT_W, OUT_S, 38.4)))])
    s = slice_s("J8_RX2")
    if s is not None:
        ch["MOST_UNCOUPLED_SS__J8_RX2_to_hub_DS8_HRX"] = dict(desc="USB-C J8 -> J8_RX2 3D slice (9.9 mm, 0 % coupled, P leg 2 vias F-B-F, N leg none) -> HD3SS3220 mux model -> 69.13 mm F.Cu (93.5 % coupled) -> hub DS8 RX",
            total_mm=79.0, el=[(ESDN, ESD), ("slice J8_RX2 (3D)", s), ("loss of slice copper 9.9 mm", atten(line_loss_db("F.Cu", BRK, 1.5, 9.9))), ("mux HD3SS3220 model", MUX)] + hubline("F.Cu", 69.13, 93.5))
    s = slice_s("J1_TX2")
    if s is not None:
        ch["TX2_SKEW__hubA_USA_HTX_to_J1_TX2"] = dict(desc="hub upstream TX -> 46.88 mm F.Cu (78.7 % coupled) -> 2.6/2.83 mm legs (0.235 mm skew) -> cap -> J1_TX2 3D slice (18.6/18.3 mm legs, 0.265 mm skew, 4 vias/leg) -> USB-C J1 (Orin side)",
            total_mm=70.3, el=hubline("F.Cu", 46.88, 78.7) + [("legs F.Cu 2.596/2.831", legs("F.Cu", BRK, 2.596, 2.831)), ("slice J1_TX2 (3D)", s), (ESDN, ESD),
                 ("loss of slice copper 18.5 mm", atten(line_loss_db("B.Cu", OUT_W, OUT_S, 18.5)))])
    s = slice_s("J1_RX2")
    if s is not None:
        ch["IN5_OVER_SPLIT_IN4__J1_RX2_to_hubA_USA_HRX"] = dict(desc="USB-C J1 -> J1_RX2 3D slice (9.9 mm; 5.4 mm on In5 next to split In4 POWER, 2 vias/leg) -> mux model -> via (stub 1.11 mm) -> 44.7 mm In2 (74.1 % coupled) -> via -> hub upstream RX",
            total_mm=56.9, el=[(ESDN, ESD), ("slice J1_RX2 (3D)", s), ("loss of slice copper 9.9 mm", atten(line_loss_db("In5.Cu", BRK, 1.5, 9.9))), ("mux HD3SS3220 model", MUX),
                 ("via F-In2 + 1.11 mm stub (lumped)", via(THRU_F_IN2, STUB_F_IN2))] + hubline("In2.Cu", 44.7, 74.1, IN_W, IN_S) + [("via In2-F + stub (lumped)", via(THRU_F_IN2, STUB_F_IN2)), ("pair F.Cu 2.3 mm", pair("F.Cu", OUT_W, OUT_S, 2.3))])
    s = slice_s("J3_RX1")
    if s is not None:
        ch["VIA_STUB__J3_RX1_to_hub_DS3_HRX"] = dict(desc="USB-C J3 -> J3_RX1 3D slice (13.4 mm, F.Cu + In2, 2 vias/leg with 1.11 mm stubs) -> mux model -> via -> 63.6 mm In2 (82.3 % coupled) -> via -> hub DS3 RX",
            total_mm=78.4, el=[(ESDN, ESD), ("slice J3_RX1 (3D)", s), ("loss of slice copper 13.4 mm", atten(line_loss_db("F.Cu", OUT_W, OUT_S, 13.4))), ("mux HD3SS3220 model", MUX),
                 ("via + stub (lumped)", via(THRU_F_IN2, STUB_F_IN2))] + hubline("In2.Cu", 63.6, 82.3, IN_W, IN_S) + [("via + stub (lumped)", via(THRU_F_IN2, STUB_F_IN2)), ("pair F.Cu 1.3 mm", pair("F.Cu", OUT_W, OUT_S, 1.3))])
    # USB2 pair with the largest layer-velocity skew (DS4): legs on different layers, modelled as uncoupled singles + vias
    P = [("F.Cu", 9.6), ("In2.Cu", 11.3), ("In5.Cu", 57.0)]; N = [("F.Cu", 6.6), ("B.Cu", 63.6), ("In2.Cu", 7.8)]
    el = []
    for (lp, xp), (ln, xn) in zip(P, N):
        sp_ = legs(lp, BRK, xp, xp); sn_ = legs(ln, BRK, xn, xn); S = sp_.copy()
        for (i, j) in ((1, 1), (1, 3), (3, 1), (3, 3)): S[:, i, j] = sn_[:, i, j]
        el.append((f"P {lp} {xp} mm / N {ln} {xn} mm (uncoupled legs)", S))
    vp = twoport_to_4(via(1.5, 0.0)[:, [0, 2]][:, :, [0, 2]])
    el.append(("via barrels: P 3 vias, N 5 vias, 1.565 mm each (lumped)", cascade(vp, vp, vp)))
    v2 = np.zeros((NF, 4, 4), complex); thr = cascade(vp, vp); v2[:] = 0
    v2[:, 0, 2] = v2[:, 2, 0] = 1; v2[:, 1, 1], v2[:, 1, 3], v2[:, 3, 1], v2[:, 3, 3] = thr[:, 1, 1], thr[:, 1, 3], thr[:, 3, 1], thr[:, 3, 3]
    el.append(("2 extra via barrels on N", v2))
    tp = lambda lay: np.sqrt(rl(lay, BRK, 1.5)[1]["eeff_se"]) / C0 * 1e9      # ps/mm
    tv = 1.565 * np.sqrt(3.55) / C0 * 1e9
    dP = sum(x * tp(l) for l, x in P) + 3 * tv; dN = sum(x * tp(l) for l, x in N) + 5 * tv
    ch["USB2_LAYER_SKEW__DS4_DP_DM"] = dict(sum_skew=dict(P_ps=round(dP, 1), N_ps=round(dN, 1), skew_ps=round(dP - dN, 1), skew_ps_without_via_barrels=round(dP - dN + 2 * tv, 1),
            tpd_ps_per_mm={l: round(tp(l), 3) for l in ("F.Cu", "B.Cu", "In2.Cu", "In5.Cu")}),desc="USB2 DS4: DP 9.6 F + 11.3 In2 + 57.0 In5, 3 vias; DM 6.6 F + 63.6 B + 7.8 In2, 5 vias (legs on different layers, 0 % coupled)", total_mm=78.0, el=el, usb2=True)
    return ch


def _depth(l1, l2):
    """z distance (mm) between the facing surfaces of two copper layers of the loaded stackup."""
    n = [l["name"] for l in st["layers"]]; i, j = sorted((n.index(l1), n.index(l2)))
    return sum(l["t"] for l in st["layers"][i + 1:j])


def build_r3():
    """Channels of the r3 routing (PR head 6174776, board sha256 ffd338fc...) on the stackup found in the board copy.
    Lengths/widths/vias: TOOL, own parse of the r3 board (work/segs.py method); coupled fractions: TOOL, the r3 lane's
    si/results/channels_r3.csv 'coupled_nominal_pct'; USB2 barrel lengths: CALCULATED lead of bt100fs-improvement REPORT section 4.
    Connector-side nets are per-port templates on r3 (J1..J8 identical within 0.1 mm), so the J1_RX1 / J1_TX2 3D slices
    stand for every port."""
    ch = {}
    thru = _depth("F.Cu", "In2.Cu"); full = _depth("F.Cu", "B.Cu"); stub = full - thru - 0.035
    erv = float(np.mean([l["er"] for l in st["layers"] if l["type"] in ("core", "prepreg")]))
    V = lambda: via(thru, stub, er=erv); VN = "via F-In2 %.3f mm + stub %.3f mm (lumped, er %.2f)" % (thru, stub, erv)
    rx1 = slice_s("J1_RX1"); tx2 = slice_s("J1_TX2"); usa = slice_s("USA_HTX")
    if rx1 is not None:
        con = [(ESDN, ESD), ("slice J1_RX1 (3D, template of J8_RX1/J3_RX1)", rx1), ("loss of slice copper 14.1 mm F.Cu", atten(line_loss_db("F.Cu", OUT_W, OUT_S, 14.1))), ("mux HD3SS3220 model", MUX)]
        ch["R3_LONGEST_SS__J8_RX1_to_hub_DS8_HRX"] = dict(desc="USB-C J8 -> RX1 breakout 14.1 mm F.Cu (3D slice of the J1_RX1 template, 68 % coupled, no vias) -> HD3SS3220 mux model -> 69.13 mm F.Cu (93.4 % coupled, no vias) -> hub DS8 RX",
            total_mm=83.3, el=con + hubline("F.Cu", 69.13, 93.4))
        ch["R3_WORST_OPEN_RUN_AND_VIAS__J3_RX1_to_hub_DS3_HRX"] = dict(desc="USB-C J3 -> RX1 breakout 14.1 mm F.Cu (3D template slice) -> mux model -> via -> 61.76 mm In2 (84.4 % coupled, 5.99 mm open run) -> via -> 1.34 mm F.Cu -> hub DS3 RX; vias lumped",
            total_mm=77.2, el=con + [(VN, V())] + hubline("In2.Cu", 61.76, 84.4, IN_W, IN_S) + [(VN, V()), ("pair F.Cu 1.34 mm", pair("F.Cu", OUT_W, OUT_S, 1.34))])
    tail = None
    if tx2 is not None:
        tail = [("mux HD3SS3220 model", MUX), ("pair F.Cu 2.6 mm (J1_TX2_x_M) + AC cap (ideal)", pair("F.Cu", OUT_W, OUT_S, 2.6)), ("slice J1_TX2 (3D)", tx2), (ESDN, ESD),
                ("loss of slice copper 12.1 mm F.Cu", atten(line_loss_db("F.Cu", OUT_W, OUT_S, 12.1)))]
    lum = [("pair F.Cu 1.1 mm", pair("F.Cu", OUT_W, OUT_S, 1.1)), (VN, V())] + hubline("In2.Cu", 45.51, 82.7, IN_W, IN_S) + [(VN, V()), ("pair F.Cu 1.1 mm", pair("F.Cu", OUT_W, OUT_S, 1.1))]
    d = "hub upstream TX -> USA_HTX 2.2 mm F.Cu + 45.5 mm In2 (82.7 % coupled) + 2 through vias with stubs -> mux model -> 2.6 mm -> AC cap -> J1_TX2 12.1 mm F.Cu breakout (3D slice) -> USB-C J1 (Orin side; every camera's data crosses it)"
    if usa is not None and tail is not None:
        ch["R3_UPSTREAM_TX_VIAS_3D__hubA_USA_HTX_to_J1_TX2"] = dict(desc=d + "; USA_HTX incl. both vias as 3D slice", total_mm=62.4,
            el=[("slice USA_HTX (3D, incl. 2 vias + stubs)", usa), ("loss of slice copper 45.5 mm In2 + 2.2 mm F.Cu", atten(line_loss_db("In2.Cu", IN_W, IN_S, 45.5) + line_loss_db("F.Cu", OUT_W, OUT_S, 2.2)))] + tail)
    if tail is not None:
        ch["R3_UPSTREAM_TX_VIAS_LUMPED__hubA_USA_HTX_to_J1_TX2"] = dict(desc=d + "; USA_HTX as 2D lines + lumped via model", total_mm=62.4, el=lum + tail)
    if usa is not None:   # like-for-like check of the lumped via model against the 3D slice (same net, both without the mux)
        ch["R3_CHECK_USA_HTX_3D_SLICE_ONLY"] = dict(desc="USA_HTX net alone, 3D slice + 2D copper loss (model check)", total_mm=47.7, check=True,
            el=[("slice USA_HTX (3D)", usa), ("loss", atten(line_loss_db("In2.Cu", IN_W, IN_S, 45.5) + line_loss_db("F.Cu", OUT_W, OUT_S, 2.2)))])
        ch["R3_CHECK_USA_HTX_2D_PLUS_LUMPED_VIAS"] = dict(desc="USA_HTX net alone, 2D lines + lumped vias (model check)", total_mm=47.7, check=True, el=lum)
    ch["R3_CHECK_MUX_MODEL_ALONE"] = dict(desc="HD3SS3220 behavioural model alone between 45 ohm ports (what the part model contributes to SDD11; datasheet typ. return loss -9 dB at 2.5 GHz)", total_mm=0.0, check=True, el=[("mux HD3SS3220 model", MUX)])
    ch["R3_CHECK_MUX_PLUS_ESD_ALONE"] = dict(desc="mux model + ESD 0.25 pF alone", total_mm=0.0, check=True, el=[("mux HD3SS3220 model", MUX), (ESDN, ESD)])
    # USB2 worst (longest) pair DS8: both legs on In2 for most of the length; D- makes an extra F-B-F hop at the receptacle
    P = [("F.Cu", 6.35), ("In2.Cu", 95.94)]; N = [("F.Cu", 3.97), ("In2.Cu", 93.53), ("B.Cu", 4.85)]   # pad-to-pad path U2 -> J8 row B (pcb_measure.py path)
    tp = lambda lay: np.sqrt(rl(lay, BRK, 1.5)[1]["eeff_se"]) / C0 * 1e9      # ps/mm, isolated 0.10 mm trace
    tvmm = np.sqrt(erv) / C0 * 1e9; bp, bn = 2 * thru, 2 * thru + 2 * full  # barrel mm: P 2 vias F-In2; N the same + 2 full-height hops
    dP = sum(x * tp(l) for l, x in P) + bp * tvmm; dN = sum(x * tp(l) for l, x in N) + bn * tvmm
    lp_ = legs("In2.Cu", IN_W, 93.53, 93.53); el = [("common 93.53 mm In2 (uncoupled-leg model)", lp_)]
    def one(leg_p, leg_n):
        S = leg_p.copy()
        for (i, j) in ((1, 1), (1, 3), (3, 1), (3, 3)): S[:, i, j] = leg_n[:, i, j]
        return S
    el.append(("P 6.35 mm F.Cu / N 3.97 mm F.Cu", one(legs("F.Cu", BRK, 6.35, 6.35), legs("F.Cu", BRK, 3.97, 3.97))))
    el.append(("P 2.41 mm In2 / N 4.85 mm B.Cu", one(legs("In2.Cu", IN_W, 2.41, 2.41), legs("B.Cu", BRK, 4.85, 4.85))))
    el.append(("via barrels: P %.2f mm / N %.2f mm (lumped line)" % (bp, bn), one(via(bp, 0.0, er=erv), via(bn, 0.0, er=erv))))
    ch["R3_USB2_EXTRA_VIA_LEG__DS8_DP_DM"] = dict(usb2=True, total_mm=102.3, el=el,
        desc="USB2 DS8 on r3, hub U2 to J8 row B (pad-to-pad path, 102.29 / 102.35 mm): DP 6.35 F + 95.94 In2, 2 layer changes; DM 3.97 F + 93.53 In2 + 4.85 B, 4 layer changes (2 extra full-height F-B barrels at the receptacle)",
        sum_skew=dict(P_ps=round(dP, 1), N_ps=round(dN, 1), skew_ps_N_minus_P=round(dN - dP, 1), skew_ps_without_via_barrels=round(dN - dP - (bn - bp) * tvmm, 1),
                      barrel_mm=dict(P=round(bp, 2), N=round(bn, 2)), barrel_ps_per_mm=round(tvmm, 2), tpd_ps_per_mm={l: round(tp(l), 3) for l in ("F.Cu", "B.Cu", "In2.Cu")}))
    return ch


def eye(H, f, bitrate=5e9, deemph_db=3.5, vdiff=1.0, tr2080=50e-12, ctle=True, nbits=2 ** 11 - 1, label=""):
    """ISI-only eye ESTIMATE: NRZ PRBS-11, TX 1.0 Vpp diff, 3.5 dB de-emphasis, 50 ps edges,
    USB 3 Gen 1 reference CTLE (Adc 0.667, fz 650 MHz, fp1 1.95 GHz, fp2 5 GHz), no jitter, no crosstalk, no noise."""
    ui = 1 / bitrate; os_ = 32; dt = ui / os_; n = nbits * os_
    fr = np.fft.rfftfreq(n, dt); Hi = np.interp(fr, np.r_[0, f], np.r_[abs(H[0]), np.abs(H)], right=0.0) * \
        np.exp(1j * np.interp(fr, np.r_[0, f], np.r_[0, np.unwrap(np.angle(H))], right=0.0))
    Hi[fr > f[-1]] = 0
    if ctle:
        s_ = 2j * np.pi * fr; wz, wp1, wp2 = 2 * np.pi * 650e6, 2 * np.pi * 1.95e9, 2 * np.pi * 5e9
        Hi = Hi * 0.667 * (wp1 * wp2 / wz) * (s_ + wz) / ((s_ + wp1) * (s_ + wp2))
    sig = tr2080 / 1.683; Hi = Hi * np.exp(-0.5 * (2 * np.pi * fr * sig) ** 2)
    reg = np.ones(11, int); bits = []
    for _ in range(nbits):
        b = reg[10] ^ reg[8]; bits.append(reg[10]); reg = np.r_[b, reg[:-1]]
    b = np.array(bits) * 2 - 1; k = 10 ** (-deemph_db / 20)
    lev = np.where(b != np.roll(b, 1), b, b * k) * vdiff / 2
    x = np.repeat(lev, os_); y = np.fft.irfft(np.fft.rfft(x) * Hi, n=n)
    # align the received waveform to the transmitted bits (cross-correlation), then judge every sampling phase by the SENT bit
    lag = int(np.argmax(np.fft.irfft(np.fft.rfft(y) * np.conj(np.fft.rfft(x)), n=n))); ya = np.roll(y, -lag).reshape(nbits, os_)
    hs = np.array([ya[b > 0, ph].min() - ya[b < 0, ph].max() for ph in range(os_)])
    ph = int(np.argmax(hs)); h = hs[ph]
    # eye width: longest run of phases (cyclic) with a positive opening
    op = np.r_[hs, hs] > 0; best = run = 0
    for o in op:
        run = run + 1 if o else 0; best = max(best, run)
    best = min(best, os_)
    return dict(eye_height_mV=round(float(h) * 1e3, 1), eye_width_ps=round(best * dt * 1e12, 1), eye_width_UI=round(best / os_, 3)), (np.roll(y, -lag - os_ // 2), os_, dt)


def cable_h(il_db_2p5):
    """matched loss element: IL(f) = a*sqrt(f) + b*f, 70/30 split at 2.5 GHz (skin + dielectric), linear phase ignored."""
    x = F / 2.5e9; return 10 ** (-(il_db_2p5 * (0.7 * np.sqrt(x) + 0.3 * x)) / 20.0)


res = dict(tag=a.tag, stackup=st["name"], stackup_source_sha256=st["sha256"], board_sha256=a.board_sha, mux_model=MUXINFO,
           evidence="CALCULATED cascade (2D lossy lines + behavioural mux + lumped vias) with SIMULATED 3D slices; nothing measured",
           freq="10 MHz..10 GHz step 10 MHz", roughness_rq_um=a.rq, channels={})
chs = build_r3() if a.tag.startswith("r3") else build()
fig, axs = plt.subplots(2, max(1, len(chs)), figsize=(5 * max(1, len(chs)), 8), squeeze=False)
for k, (name, c) in enumerate(chs.items()):
    S = cascade(*[e[1] for e in c["el"]]); mm = mixed_mode(S)
    d21, d11, d22, c21 = mm["dd"][:, 1, 0], mm["dd"][:, 0, 0], mm["dd"][:, 1, 1], mm["cd"][:, 1, 0]
    g = lambda x, fq: round(float(np.interp(fq, F, x)), 2)
    wst = lambda x, lo, hi: [round(float(x[(F >= lo) & (F <= hi)].max()), 2), round(float(F[(F >= lo) & (F <= hi)][np.argmax(x[(F >= lo) & (F <= hi)])] / 1e9), 2)]
    bnd = (F >= 0.1e9) & (F <= (0.48e9 if c.get("usb2") else 2.5e9))
    dp = np.mean(-np.unwrap(np.angle(S[:, 2, 0]))[bnd] / (2 * np.pi * F[bnd])); dn = np.mean(-np.unwrap(np.angle(S[:, 3, 1]))[bnd] / (2 * np.pi * F[bnd]))
    r = dict(description=c["desc"], length_mm=c["total_mm"], elements=[e[0] for e in c["el"]],
             sdd21_db={"0.24GHz": g(db(d21), 0.24e9), "1.25GHz": g(db(d21), 1.25e9), "2.5GHz": g(db(d21), 2.5e9), "5GHz": g(db(d21), 5e9), "10GHz": g(db(d21), 10e9)},
             sdd11_worst_db_0p1_to_2p5GHz=wst(db(d11), 0.1e9, 2.5e9), sdd11_worst_db_0p1_to_5GHz=wst(db(d11), 0.1e9, 5e9),
             sdd22_worst_db_0p1_to_2p5GHz=wst(db(d22), 0.1e9, 2.5e9),
             scd21_db={"0.24GHz": g(db(c21), 0.24e9), "2.5GHz": g(db(c21), 2.5e9), "5GHz": g(db(c21), 5e9)}, scd21_worst_db_to_5GHz=wst(db(c21), 0.1e9, 5e9),
             phase_delay_p_ps=round(dp * 1e12, 2), phase_delay_n_ps=round(dn * 1e12, 2), intra_pair_skew_ps_phase=round((dp - dn) * 1e12, 2),
             tdt_delay_p_ps=round(tdt_delay(F, S[:, 2, 0], 300e-12 if c.get('usb2') else 50e-12) * 1e12, 2), tdt_delay_n_ps=round(tdt_delay(F, S[:, 3, 1], 300e-12 if c.get('usb2') else 50e-12) * 1e12, 2))
    r['intra_pair_skew_ps_tdt'] = round(r['tdt_delay_p_ps'] - r['tdt_delay_n_ps'], 2)
    if c.get('sum_skew'): r['intra_pair_skew_ps_sum_of_delays'] = c['sum_skew']
    if c.get("usb2"):
        e1, wf = eye(d21, F, bitrate=480e6, deemph_db=0, vdiff=0.8, tr2080=300e-12, ctle=False)
        r["eye_estimate_480Mbps_board_only"] = e1
    else:
        e1, wf = eye(d21, F)
        e2, _ = eye(d21 * cable_h(7.0) * cable_h(6.5), F)
        r["eye_estimate_5Gbps_board_only_after_ref_CTLE"] = e1
        r["eye_estimate_5Gbps_board_plus_7dB_cable_plus_6p5dB_far_end_after_ref_CTLE"] = e2
    res["channels"][name] = r
    import skrf
    nw = skrf.Network(frequency=skrf.Frequency.from_f(F, unit="Hz"), s=S, z0=Z0, name=f"{a.tag}__{name}")
    nw.comments = f"T1004625 channel {name}; {res['evidence']}; stackup {st['name']}; board sha256 {a.board_sha}; ports P_near N_near P_far N_far, 45 ohm"
    nw.write_touchstone(str(out / f"{a.tag}__{name}"))
    ax = axs[0][k]; ax.plot(F / 1e9, db(d21), label="SDD21"); ax.plot(F / 1e9, db(d11), label="SDD11"); ax.plot(F / 1e9, db(c21), label="SCD21")
    if not c.get("usb2"): ax.axhline(-6.5, color="r", ls="--", lw=0.6); ax.axvline(2.5, color="r", ls="--", lw=0.6)
    ax.set_ylim(-50, 2); ax.set_title(name.split("__")[0] + f" ({a.tag})", fontsize=9); ax.set_xlabel("GHz"); ax.grid(True); ax.legend(fontsize=7)
    y, os_, dt = wf; ax = axs[1][k]; seg = y[: (len(y) // (2 * os_)) * 2 * os_].reshape(-1, 2 * os_)
    for row in seg[:400]: ax.plot(np.arange(2 * os_) * dt * 1e12, row * 1e3, color="b", lw=0.3, alpha=0.3)
    ax.set_title("eye ESTIMATE, board only (ISI only)", fontsize=9); ax.set_xlabel("ps"); ax.set_ylabel("mV diff"); ax.grid(True)
    print(name, json.dumps(r, indent=1))
fig.tight_layout(); fig.savefig(out / f"channels_{a.tag}.png", dpi=100)
json.dump(res, open(out / f"channels_{a.tag}.json", "w"), indent=1)
