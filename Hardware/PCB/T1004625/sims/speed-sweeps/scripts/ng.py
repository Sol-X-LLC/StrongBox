#!/usr/bin/env python3
"""ngspice power + SI sweeps for T1004625. Every reported number comes from an ngspice run
(columns ending _analytic are analytic cross-checks only).

  ng.py list                       print case ids
  ng.py run SHARD NSHARDS OUTDIR   run cases index % NSHARDS == SHARD
  ng.py run-ids ID1,ID2 OUTDIR
  ng.py agg INDIR OUTDIR
Best-new SI geometry from env BEST_ZDIFF / BEST_EEFF / BEST_W (openEMS masked values).
"""
import csv, glob, itertools, json, math, os, subprocess, sys, time
import numpy as np

TOL = ".options reltol=1e-4 abstol=1e-10 vntol=1e-6"
C0 = 299792458.0
UI = 200e-12

# ---------------------------------------------------------------- assumptions
A = {
    "source_V": 5.0, "source_L_H": 500e-9, "Rsrc_nominal_ohm": 0.05,
    "Rsrc_note": "source + input cable resistance (swept 0.02-0.2)",
    "input_bulk_F": 100e-6, "input_bulk_ESR": 0.010,
    "base_current_A_at_5V": 1.46, "base_load_model": "constant power (I=P/V, V floor 3 V) = 1.2/3.3 V bucks at 85% lumped",
    "buck_ripple": "0.2 A peak sine at 1 MHz on the 5 V rail (assumed)",
    "trace_ohm": {"plane": 0.0027, "track": 0.022}, "trace_note": "applied on input run and on every port branch",
    "efuse": "one per hub (2), 4 ports each, Ron nominal 50 mOhm, behavioural current limit 4.0 A",
    "efuse_limit_A": 4.0, "port_bulk_ESR": 0.025, "cable_R_roundtrip_ohm": 0.25,
    "device_C_F": 10e-6, "port_load": "0 -> 0.9 A current step, 1 us edge", "dropout_V": 4.5,
    "criterion": "every port board-side VBUS within 4.75..5.25 V for all t; device end reported separately",
    "si_half_circuit": "odd-mode half circuit: Z0=Zdiff/2, Rs=45, Rt=Rterm/2, Thevenin 0..0.8 V (matched differential swing 0.8 Vpp)",
    "si_loss": "R'=rho/(skin_depth*w) at 2.5 GHz, frequency independent. Eye (PRBS7): lumped RLGC ladder, 2.5 ps per section, with G=2*pi*2.5e9*C*0.0027. Step metrics (overshoot, settling, reflection): ngspice LTRA RLC without G (lossless cases: ideal T line)",
    "si_cable": "1 m, Zdiff 90, 4.5 ns/m, R' = 30 ohm/m per conductor (assumed, frequency independent, so it also attenuates DC)",
    "si_edges": "linear 0-100% edges of the stated rise time",
}

# ---------------------------------------------------------------- cases
def pcase(cid, **kw):
    c = dict(id=cid, kind="power", pattern="six", bulk=150e-6, rsrc=0.05, ron=0.05, trace="plane",
             base=1.46, tmax=20e-9)
    c.update(kw)
    return c


def geoms():
    return {"as_routed": (103.8, 2.59, 0.28), "lane_c": (94.6, 2.57, 0.28),
            "best_new": (float(os.environ.get("BEST_ZDIFF", "89.7")), float(os.environ.get("BEST_EEFF", "2.6")),
                         float(os.environ.get("BEST_W", "0.32")))}


def scase(cid, geom, length=50, rterm=90, rise=100, lossless=False, cable=False, tmax=UI / 100):
    return dict(id=cid, kind="si", geom=geom, length_mm=length, rterm=rterm, rise_ps=rise,
                lossless=lossless, cable=cable, tmax=tmax)


def cases():
    out = []
    for p, c, r in itertools.product(("single", "hub4", "six", "all8"), (47, 150, 470), (0.02, 0.05, 0.1, 0.2)):
        out.append(pcase(f"p_{p}_c{c}_r{int(r*1000)}", pattern=p, bulk=c * 1e-6, rsrc=r))
    for ron, tr in itertools.product((0.025, 0.05, 0.1), ("plane", "track")):
        out.append(pcase(f"p_six_ron{int(ron*1000)}_{tr}", ron=ron, trace=tr))
    out.append(pcase("p_all8_ron100_track_r200", pattern="all8", ron=0.1, trace="track", rsrc=0.2))
    for i, tr in itertools.product((1.46, 1.69, 2.37, 7.0), ("plane", "track")):
        out.append(pcase(f"p_static_{i}A_{tr}", pattern="none", base=i, trace=tr))
    for g, L, rt, tr in itertools.product(geoms(), (10, 25, 50, 100), (85, 90, 100), (50, 100, 200)):
        out.append(scase(f"s_{g}_L{L}_T{rt}_r{tr}", g, L, rt, tr))
    for g, rt, tr in itertools.product(geoms(), (85, 90, 100), (50, 100, 200)):
        out.append(scase(f"s_{g}_L50_T{rt}_r{tr}_lossless", g, 50, rt, tr, lossless=True))
    for g, rt in itertools.product(geoms(), (85, 90, 100)):
        out.append(scase(f"s_{g}_L50_T{rt}_r100_cable", g, 50, rt, 100, cable=True))
    for tm in (100e-9, 40e-9, 20e-9, 10e-9):
        out.append(pcase(f"conv_power_{int(round(tm*1e9))}ns", tmax=tm))
    for n in (20, 50, 100, 200):
        out.append(scase(f"conv_si_UI{n}", "lane_c", 50, 90, 100, tmax=UI / n))
    # ladder refinement, and ideal-delay-line cross-check (both lossless for the cross-check pair)
    for ps in (10, 5, 2.5, 1.25):
        out.append(dict(scase(f"conv_sec_{ps}ps", "lane_c"), sec=ps * 1e-12))
    out.append(dict(scase("xchk_tline_lane_c_L50", "lane_c", lossless=True), tline=True))
    out.append(scase("xchk_ladder_lane_c_L50", "lane_c", lossless=True))
    return out


# ---------------------------------------------------------------- ngspice
def ngspice(cid, netlist, outdir, vectors):
    cir, dat, log = (os.path.join(outdir, cid + e) for e in (".cir", ".dat", ".log"))
    text = netlist.replace("@CONTROL@", f".control\nset wr_singlescale\nrun\nwrdata {dat} {' '.join(vectors)}\nquit\n.endc")
    open(cir, "w").write(text)
    p = subprocess.run(["ngspice", "-b", cir], capture_output=True, text=True, timeout=3000)
    msg = p.stdout + p.stderr
    open(log, "w").write(msg[-6000:])
    if not os.path.exists(dat) or "Timestep too small" in msg or "doAnalyses:" in msg:
        raise RuntimeError("ngspice failed: " + msg[-800:])
    d = np.loadtxt(dat, ndmin=2)
    os.remove(dat)
    if d.shape[1] != len(vectors) + 1:
        raise RuntimeError(f"unexpected wrdata columns {d.shape}")
    return d[:, 0], d[:, 1:].T, text


# ---------------------------------------------------------------- power
def run_power(c, outdir):
    rt = A["trace_ohm"][c["trace"]]
    t0, tstop = 50e-6, 1.05e-3
    nstep = {"none": 0, "single": 1, "hub4": 4, "six": 6, "all8": 8}[c["pattern"]]
    n = ["* T1004625 5V distribution", TOL,
         f"V0 src 0 DC {A['source_V']}", f"Rs src s1 {c['rsrc']}", f"Ls s1 s2 {A['source_L_H']}",
         f"Rtin s2 rail {rt}",
         f"Cin rail cin {A['input_bulk_F']}", f"Resrin cin 0 {A['input_bulk_ESR']}",
         f"Bbase rail 0 I={c['base']*5.0}/max(v(rail),3.0)",
         "Irip rail 0 SIN(0 0.2 1MEG)"]
    for h in (1, 2):
        n += [f"Vef{h} rail efi{h} 0",
              f"Bef{h} efi{h} bus{h} I=min(v(efi{h},bus{h})/{c['ron']},{A['efuse_limit_A']})"]
    for k in range(8):
        h = 1 + k // 4
        n += [f"Rt{k} bus{h} p{k} {rt}", f"Cp{k} p{k} pc{k} {c['bulk']}", f"Resr{k} pc{k} 0 {A['port_bulk_ESR']}",
              f"Rcab{k} p{k} d{k} {A['cable_R_roundtrip_ohm']}", f"Cd{k} d{k} 0 {A['device_C_F']}"]
        if k < nstep:
            n.append(f"Il{k} d{k} 0 PWL(0 0 {t0} 0 {t0+1e-6} 0.9)")
    n += [f".tran {c['tmax']} {tstop} 0 {c['tmax']}", "@CONTROL@", ".end"]
    vec = ["v(rail)", "v(bus1)", "v(bus2)", "i(Vef1)", "i(Vef2)"] + [f"v(p{k})" for k in range(8)] + [f"v(d{k})" for k in range(8)]
    t, d, text = ngspice(c["id"], "\n".join(n) + "\n", outdir, vec)
    rail, bus, ief, P, D = d[0], d[1:3], d[3:5], d[5:13], d[13:21]
    fin = t >= t[-1] - 20e-6
    wm = lambda y: float(np.trapezoid(y[fin], t[fin]) / (t[fin][-1] - t[fin][0])) if hasattr(np, "trapezoid") else float(np.trapz(y[fin], t[fin]) / (t[fin][-1] - t[fin][0]))
    pw = [np.abs((rail - bus[i]) * ief[i]) for i in range(2)]
    worst = int(np.argmin(P.min(axis=1)))
    final = wm(P[worst])
    # recovery: last instant (after the step) outside +-1 % of the final value, ripple included
    bad = np.nonzero((t >= t0) & (np.abs(P[worst] - final) > 0.01 * final))[0]
    rec = 0.0 if bad.size == 0 else float(t[bad[-1]] - t0)
    pre = float(np.interp(t0 - 1e-6, t, P[worst]))
    res = dict(
        vbus_port_min=float(P.min()), vbus_port_max=float(P.max()), vbus_dev_min=float(D.min()), vbus_dev_max=float(D.max()),
        vbus_port_prestep=pre, vbus_port_final=final, droop_V=pre - float(P[worst].min()), recovery_us=rec * 1e6,
        recovered=bool(bad.size == 0 or bad[-1] < len(t) - 1), worst_port=worst,
        ripple_pkpk_V=float(max(np.ptp(P[k][fin]) for k in range(8))),
        efuse_W_mean=max(wm(x) for x in pw), efuse_W_peak=float(max(x.max() for x in pw)),
        efuse_A_peak=float(max(np.abs(ief).max(axis=1))),
        rail_min_V=float(rail.min()), reg_margin_V=float(rail.min()) - A["dropout_V"],
        pass_port=bool(P.min() >= 4.75 and P.max() <= 5.25), pass_dev=bool(D.min() >= 4.75 and D.max() <= 5.25),
        points=len(t))
    return res, text


# ---------------------------------------------------------------- SI
def prbs7():
    s, bits = 0x7F, []
    for _ in range(127):
        b = ((s >> 6) ^ (s >> 5)) & 1
        s = ((s << 1) | b) & 0x7F
        bits.append(b)
    return bits


def line(tag, a, b, z0, td_total, rpm, length, sec, lossless, tline=False, step=False):
    """Line from node a to b as a lumped RLGC ladder, one T-section per `sec` seconds of delay (default 2.5 ps).
    tline=True: ideal delay element (cross-check, step response only, lossless)."""
    if tline or (step and lossless):
        return [f"T{tag} {a} 0 {b} 0 Z0={z0} TD={td_total}"]
    if step:  # step-response metrics: uniform LTRA RLC line (no G); the ladder rings at ramp corners
        v = length / td_total
        return [f".model m{tag} LTRA R={rpm} L={z0/v} C={1/(z0*v)} G=0 LEN={length}", f"O{tag} {a} 0 {b} 0 m{tag}"]
    n = max(4, int(math.ceil(td_total / sec - 1e-9)))
    v = length / td_total
    dl = length / n
    Lp, Cp = z0 / v, 1 / (z0 * v)
    G = 0 if lossless else 2 * math.pi * 2.5e9 * Cp * 0.0027
    r = 0 if lossless else rpm
    out, x = [], a
    out.append(f"C{tag}0 {a} 0 {Cp*dl/2}")
    for i in range(n):
        y = b if i == n - 1 else f"{tag}n{i}"
        if r:
            out += [f"R{tag}{i} {x} {tag}m{i} {r*dl}", f"L{tag}{i} {tag}m{i} {y} {Lp*dl}"]
        else:
            out.append(f"L{tag}{i} {x} {y} {Lp*dl}")
        c = Cp * dl * (0.5 if i == n - 1 else 1.0)
        out.append(f"C{tag}{i+1} {y} 0 {c}")
        if G:
            out.append(f"Rg{tag}{i} {y} 0 {1/(G*dl*(0.5 if i == n - 1 else 1.0))}")
        x = y
    return out


def si_netlist(c, bits):
    zd, eeff, w = geoms()[c["geom"]]
    z0, rt, rs, amp = zd / 2, c["rterm"] / 2, 45.0, 0.8
    tr = c["rise_ps"] * 1e-12
    length = c["length_mm"] * 1e-3
    td = length * math.sqrt(eeff) / C0
    delta = math.sqrt(1.72e-8 / (math.pi * 2.5e9 * 4e-7 * math.pi))
    rpm = 1.72e-8 / (delta * w * 1e-3)
    tdc = 4.5e-9 if c["cable"] else 0.0
    if bits is None:
        t0 = 0.1e-9
        pwl = [(0, 0), (t0, 0), (t0 + tr, amp)]
        tstop = max(20e-9, 24 * (td + tdc))
    else:
        t0 = 0.0
        pwl, prev = [(0, bits[0] * amp)], bits[0]
        for i, b in enumerate(bits[1:], 1):
            if b != prev:
                t = i * UI
                pwl += [(t - tr / 2, prev * amp), (t + tr / 2, b * amp)]
                prev = b
        tstop = len(bits) * UI + td + tdc + 2 * UI
    n = ["* T1004625 SI half circuit", TOL,
         "Vs th 0 PWL(" + " ".join(f"{a:.6g} {b:.6g}" for a, b in pwl) + ")", f"Rs th in {rs}"]
    sec, tl = c.get("sec", 2.5e-12), c.get("tline", False)
    if c["cable"]:
        n += line("b", "in", "j", z0, td, rpm, length, sec, c["lossless"], step=bits is None)
        n += line("c", "j", "out", 45.0, tdc, 30.0, 1.0, sec, c["lossless"], step=bits is None)
    else:
        n += line("b", "in", "out", z0, td, rpm, length, sec, c["lossless"], tl, step=bits is None)
    n += [f"Rl out 0 {rt}", f".tran {c['tmax']} {tstop} 0 {c['tmax']}", "@CONTROL@", ".end"]
    meta = dict(Z0=z0, Rt=rt, Rs=rs, td=td, tdc=tdc, t0=t0, tr=tr, amp=amp, Rprime_ohm_per_m=rpm, Zdiff=zd, eeff=eeff, w=w)
    return "\n".join(n) + "\n", meta


def run_si(c, outdir):
    net, m = si_netlist(c, None)
    t, d, text = ngspice(c["id"], net, outdir, ["v(in)", "v(out)"])
    vin, vout = d
    final = float(vout[-1])
    over = max(0.0, float(vout.max()) / final - 1) * 100
    bad = np.nonzero((t > m["t0"]) & (np.abs(vout - final) > 0.02 * final))[0]
    res = dict(step_final_V=final, overshoot_pct=over,
               settle_2pct_ps=float(t[bad[-1]] - m["t0"]) * 1e12 if bad.size else 0.0,
               settled=bool(not bad.size or bad[-1] < len(t) - 1),
               gamma_load_analytic=(m["Rt"] - m["Z0"]) / (m["Rt"] + m["Z0"]), gamma_load_measured=None,
               td_ps=m["td"] * 1e12, Zdiff=m["Zdiff"], eeff=m["eeff"])
    # first reflection at the source end; only resolvable when the round trip exceeds the edge
    if not c["cable"] and 2 * m["td"] > m["tr"] + 20e-12:
        ta = m["t0"] + 2 * m["td"] - 5e-12
        tb = m["t0"] + 2 * m["td"] + m["tr"] + 10e-12
        dv = float(np.interp(tb, t, vin) - np.interp(ta, t, vin))
        vinc = m["amp"] * m["Z0"] / (m["Rs"] + m["Z0"])
        gs = (m["Rs"] - m["Z0"]) / (m["Rs"] + m["Z0"])
        res["gamma_load_measured"] = dv / (vinc * (1 + gs))
    if c.get("tline"):
        return res, text
    # PRBS7 eye
    seq = prbs7()
    bits = seq[-20:] + seq + seq[:20]
    net, m = si_netlist(c, bits)
    t, d, text2 = ngspice(c["id"] + "_prbs", net, outdir, ["v(out)"])
    v = d[0]
    g = np.arange(t[0], t[-1], 0.5e-12)
    y = np.interp(g, t, v)
    lo = 20 * UI + m["td"] + m["tdc"]
    thr = 0.5 * (y[g >= lo].max() + y[g >= lo].min())
    s = y - thr
    idx = np.nonzero((s[:-1] < 0) != (s[1:] < 0))[0]
    xs = g[idx] + 0.5e-12 * s[idx] / (s[idx] - s[idx + 1])
    xs = xs[xs >= lo]
    ang = 2 * np.pi * (xs % UI) / UI
    phi = (math.atan2(np.sin(ang).mean(), np.cos(ang).mean()) / (2 * np.pi)) * UI % UI
    dev = (xs - phi + UI / 2) % UI - UI / 2
    jit = float(np.ptp(dev))
    ks = np.arange(int(np.ceil((lo - phi) / UI)), int((g[-1] - phi - UI / 2) / UI))
    sm = np.interp(phi + UI / 2 + ks * UI, g, y)
    b = np.array(bits)
    best = None
    for lag in range(0, int((m["td"] + m["tdc"]) / UI) + 4):
        idxb = ks - lag
        ok = (idxb >= 0) & (idxb < len(b))
        score = float(np.dot(sm[ok] - thr, 2 * b[idxb[ok]] - 1)) / ok.sum()
        if best is None or score > best[0]:
            best = (score, lag, ok, idxb)
    _, lag, ok, idxb = best
    s1, s0 = sm[ok][b[idxb[ok]] == 1], sm[ok][b[idxb[ok]] == 0]
    height = 2 * float(s1.min() - s0.max())
    ideal = 2 * m["amp"] * m["Rt"] / (m["Rs"] + m["Rt"])
    res.update(eye_height_diff_V=height, eye_width_ps=(UI - jit) * 1e12, jitter_pp_ps=jit * 1e12,
               ideal_diff_swing_V=ideal, isi_proxy=(ideal - height) / ideal, eye_samples=int(ok.sum()), lag_UI=lag)
    return res, text + "\n* ---- PRBS netlist ----\n" + text2


# ---------------------------------------------------------------- driver
def run_case(c, outdir):
    t0 = time.time()
    out = dict(c)
    try:
        res, text = (run_power if c["kind"] == "power" else run_si)(c, outdir)
        out.update(res, status="ok")
        out["netlist"] = text if len(text) < 20000 else text[:3000] + "\n...\n" + text[-3000:]
    except Exception as e:  # recorded, never filled in
        out.update(status="FAILED", error=str(e)[:1500])
    out["wall_s"] = round(time.time() - t0, 3)
    json.dump(out, open(os.path.join(outdir, c["id"] + ".json"), "w"))
    for ext in ("", "_prbs"):
        for f in (".cir", ".log"):
            p = os.path.join(outdir, c["id"] + ext + f)
            if os.path.exists(p) and out["status"] == "ok" and not c["id"].startswith(("conv_", "xchk", "p_six_ron50_plane", "s_lane_c_L50_T90_r100")):
                os.remove(p)
    print(c["id"], out["status"], out["wall_s"], flush=True)


def version():
    p = subprocess.run(["ngspice", "-v"], capture_output=True, text=True)
    return next((l.strip("* ") for l in (p.stdout + p.stderr).splitlines() if "ngspice-" in l), "unknown")


def agg(indir, outdir):
    os.makedirs(outdir, exist_ok=True)
    rows = []
    for f in glob.glob(os.path.join(indir, "**", "*.json"), recursive=True):
        d = json.load(open(f))
        if isinstance(d, dict) and "kind" in d:
            d.pop("netlist", None)
            rows.append(d)
    rows.sort(key=lambda r: r["id"])

    def write(name, rs):
        keys = list(dict.fromkeys(k for r in rs for k in r))
        with open(os.path.join(outdir, name), "w", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(rs)

    write("power.csv", [r for r in rows if r["kind"] == "power" and not r["id"].startswith("conv_")])
    write("si.csv", [r for r in rows if r["kind"] == "si" and not r["id"].startswith("conv_")])
    conv = []
    for kind, ref, keys in (("power", "conv_power_10ns", ("vbus_port_min", "droop_V", "recovery_us", "ripple_pkpk_V", "efuse_W_peak")),
                            ("si", "conv_si_UI200", ("eye_height_diff_V", "eye_width_ps", "overshoot_pct", "settle_2pct_ps", "gamma_load_measured"))):
        byid = {r["id"]: r for r in rows}
        for r in [r for r in rows if r["id"].startswith("conv_" + kind + "_")]:
            for k in keys:
                a, b = r.get(k), byid.get(ref, {}).get(k)
                conv.append(dict(case=r["id"], tmax_s=r["tmax"], metric=k, value=a, finest=b,
                                 delta=None if a is None or b is None else a - b,
                                 delta_pct=None if a is None or not b else 100 * (a / b - 1)))
    ref = {r["id"]: r for r in rows}.get("conv_sec_1.25ps", {})
    for r in [r for r in rows if r["id"].startswith("conv_sec_")]:
        for k in ("eye_height_diff_V", "eye_width_ps", "overshoot_pct", "settle_2pct_ps", "gamma_load_measured"):
            a, b = r.get(k), ref.get(k)
            conv.append(dict(case=r["id"], tmax_s=r["tmax"], metric=k, value=a, finest=b,
                             delta=None if a is None or b is None else a - b,
                             delta_pct=None if a is None or not b else 100 * (a / b - 1)))
    write("convergence.csv", conv)
    write("timing.csv", [dict(id=r["id"], kind=r["kind"], status=r["status"], wall_s=r["wall_s"]) for r in rows])
    print(len(rows), "cases,", sum(r["status"] != "ok" for r in rows), "failed")


def main():
    a = sys.argv[1:]
    if a[0] == "list":
        print(json.dumps([c["id"] for c in cases()]))
        return
    if a[0] == "agg":
        return agg(a[1], a[2])
    outdir = os.path.abspath(a[-1])
    os.makedirs(outdir, exist_ok=True)
    cs = cases()
    if a[0] == "run":
        sel = cs[int(a[1])::int(a[2])]
    else:
        ids = a[1].split(",")
        sel = [c for c in cs if c["id"] in ids]
        assert len(sel) == len(ids), "unknown case id"
    open(os.path.join(outdir, "ngspice_version.txt"), "w").write(version() + "\n")
    json.dump(A, open(os.path.join(outdir, "assumptions.json"), "w"), indent=1)
    for c in sel:
        run_case(c, outdir)


if __name__ == "__main__":
    main()
