#!/usr/bin/env python3
"""Mixed-mode results from openEMS lumped-port probes of the window cases (SIMULATED).
usage: post.py <solve_dir> <meta_dir> <out.json> [mesh ...]
solve_dir/<mesh>_<case>_e<port>/port_ut_N, port_it_N. S_je = ref_j / inc_e with 45 ohm ports (90 ohm differential)."""
import glob, json, os, sys
import numpy as np

solve, metad, out = sys.argv[1:4]
F = np.arange(1e7, 10.0e9 + 1, 1e7)


def probe(p):
    a = np.loadtxt(p, comments='%'); return a[:, 0], a[:, 1]


def dft(t, v):
    dt = t[1] - t[0]; r = np.zeros(len(F), complex)
    for i in range(0, len(F), 100):
        r[i:i + 100] = np.exp(-2j * np.pi * np.outer(F[i:i + 100], t)) @ v * dt
    return r


def waves(d, n, z0):
    u = dft(*probe(f'{d}/port_ut_{n}')); i = dft(*probe(f'{d}/port_it_{n}'))
    inc = 0.5 * (u + z0 * i); return inc, u - inc


def db(x): return 20 * np.log10(np.abs(x) + 1e-15)
def at(x, f): return float(np.interp(f, F, x))


def tdr(s11, zref, rise=50e-12):
    fmax = F[-1]; df = 1e7; fu = np.arange(0, fmax + df, df)
    re_ = np.interp(fu, np.r_[0, F], np.r_[s11[0].real, s11.real]); im_ = np.interp(fu, np.r_[0, F], np.r_[0, s11.imag])
    sig = rise / 1.683; H = (re_ + 1j * im_) * np.exp(-0.5 * (2 * np.pi * fu * sig) ** 2)
    n = 2 * (len(fu) - 1) * 4; h = np.fft.irfft(H, n=n); step = np.cumsum(h); t = np.arange(n) / (n * df)
    return t, zref * (1 + step) / (1 - step)


def slope_delay(s, lo=0.5e9, hi=2.5e9):
    m = (F >= lo) & (F <= hi); ph = np.unwrap(np.angle(s))
    return float(-np.polyfit(F[m], ph[m], 1)[0] / (2 * np.pi))


def worst(x, hi, lo=1e8):
    m = (F >= lo) & (F <= hi); i = np.argmax(x[m]); return [round(float(x[m][i]), 2), round(float(F[m][i]) / 1e9, 2)]


res = {}
for mf in sorted(glob.glob(f'{metad}/meta_*.json')):
    m = json.load(open(mf)); key = f"{m['mesh']}_{m['case']}"
    dirs = {e: f"{solve}/{key}_e{e}" for e in m['excite']}
    if not all(os.path.exists(d + '/port_ut_1') for d in dirs.values()):
        continue
    z0 = m['z0']; n = len(m['ports']); S = np.zeros((len(F), n, len(m['excite'])), complex)
    decay = {}
    for k, e in enumerate(m['excite']):
        inc_e, _ = waves(dirs[e], e, z0)
        for j in range(1, n + 1):
            _, ref = waves(dirs[e], j, z0); S[:, j - 1, k] = ref / inc_e
        t, v = probe(f"{dirs[e]}/port_ut_{e}"); decay[e] = round(float(20 * np.log10(np.abs(v[-len(v) // 20:]).max() / np.abs(v).max() + 1e-15)), 1)
    e1, e3 = 0, 1   # columns: excited near-P (port 1) and near-N (port 3)
    s = lambda j, col: S[:, j - 1, col]
    sdd11 = 0.5 * (s(1, e1) - s(1, e3) - s(3, e1) + s(3, e3))
    sdd21 = 0.5 * (s(2, e1) - s(2, e3) - s(4, e1) + s(4, e3))
    scd21 = 0.5 * (s(2, e1) + s(4, e1) - s(2, e3) - s(4, e3))
    t, z = tdr(sdd11, 2 * z0)
    dp, dn = slope_delay(s(2, e1)), slope_delay(s(4, e3)); dd = slope_delay(sdd21)
    win = (t > 20e-12) & (t < 2 * dd + 20e-12)
    # continuity gate: every driven line must pass at the lowest solved frequency, else the model is broken (open or short)
    dc = [float(db(s(2, e1))[9]), float(db(s(4, e3))[9])]
    r = dict(valid=min(dc) > -0.5, leg_s21_db_0p1GHz=[round(v, 2) for v in dc], evidence='SIMULATED openEMS FDTD, cropped-window model; PEC copper, dielectric loss only', mesh=m['mesh'], case=m['case'], cells=m['cells'],
             voltage_tail_db=decay,
             sdd21_db={g: round(at(db(sdd21), float(g) * 1e9), 3) for g in ('1.25', '2.5', '5')},
             sdd11_db={g: round(at(db(sdd11), float(g) * 1e9), 2) for g in ('1.25', '2.5', '5')},
             sdd11_worst_to_2p5=worst(db(sdd11), 2.5e9), sdd11_worst_to_5=worst(db(sdd11), 5e9),
             sdd21_worst_to_2p5=worst(-db(sdd21), 2.5e9),
             scd21_worst_to_5=worst(db(scd21), 5e9),
             delay_dd_ps=round(dd * 1e12, 2), delay_p_ps=round(dp * 1e12, 2), delay_n_ps=round(dn * 1e12, 2), skew_ps=round((dp - dn) * 1e12, 3),
             tdr_min_ohm=round(float(z[win].min()), 1), tdr_max_ohm=round(float(z[win].max()), 1),
             tdr_median_ohm=round(float(np.median(z[(t > 0.5 * dd) & (t < 1.5 * dd)])), 1),
             passivity_max=round(float(max(np.sqrt((np.abs(S[:, :, k]) ** 2).sum(axis=1)).max() for k in range(2))), 3))
    if n == 8:
        nxt = 0.5 * (s(5, e1) - s(5, e3) - s(7, e1) + s(7, e3)); fxt = 0.5 * (s(6, e1) - s(6, e3) - s(8, e1) + s(8, e3))
        r.update(next_worst_to_0p48=worst(db(nxt), 0.48e9), next_worst_to_2p5=worst(db(nxt), 2.5e9), next_worst_to_5=worst(db(nxt), 5e9),
                 fext_worst_to_0p48=worst(db(fxt), 0.48e9), fext_worst_to_2p5=worst(db(fxt), 2.5e9))
    res[key] = r
    np.savez_compressed(os.path.join(os.path.dirname(out) or '.', f's_{key}.npz'), f=F, S=S)
    print(key, json.dumps(r))
json.dump(res, open(out, 'w'), indent=1)
