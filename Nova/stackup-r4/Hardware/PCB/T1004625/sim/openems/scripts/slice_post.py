#!/usr/bin/env python3
"""Post-process one gerber2ems slice (SIMULATED, 3D FDTD; the loss model is read from simulation.json and written into the label).

usage: slice_post.py <slice_dir> <out_dir> <label> [--board-sha SHA] [--stackup NAME]
Reads ems/results/data_se.s4p written by gerber2ems (ports: P_near, N_near, P_far, N_far; 45 ohm),
writes <label>.s4p, <label>.json (mixed-mode metrics, TDR impedance, skew, notch search) and <label>.png.
"""
import sys, json, argparse, pathlib, re, numpy as np, skrf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mtl2d import mixed_mode, db, tdt_delay

ap = argparse.ArgumentParser(); ap.add_argument("slice"); ap.add_argument("out"); ap.add_argument("label")
ap.add_argument("--board-sha", default="?"); ap.add_argument("--stackup", default="?")
a = ap.parse_args(); d = pathlib.Path(a.slice); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
nw = skrf.Network(str(d / "ems/results/data_se.s4p")); f = nw.f; S = nw.s; z0 = float(np.real(nw.z0[0, 0]))
mm = mixed_mode(S); sdd21, sdd11, sdd22 = mm["dd"][:, 1, 0], mm["dd"][:, 0, 0], mm["dd"][:, 1, 1]
scd21 = mm["cd"][:, 1, 0]; scc21 = mm["cc"][:, 1, 0]
log = (d / "g2e.log").read_text(errors="ignore") if (d / "g2e.log").exists() else ""
cfg = json.load(open(d / "simulation.json"))
MODEL = ("PEC copper" + (" extruded to stackup thickness" if cfg.get("copper_3d") else " (zero thickness)") + ", " +
         ("dielectric loss modelled" if cfg.get("loss", {}).get("dielectric") else "loss-free laminate") + ", no conductor loss")


def at(x, fq):
    return float(np.interp(fq, f, x))


def worst(x, lo, hi):
    m = (f >= lo) & (f <= hi); i = np.argmax(x[m]); return float(x[m][i]), float(f[m][i])


def tdr(s11, zref, rise_2080=50e-12):
    """differential TDR impedance profile from SDD11 (step, gaussian edge)."""
    fmax = f[-1]; df = 10e6; fu = np.arange(0, fmax + df, df)
    re_ = np.interp(fu, np.r_[0, f], np.r_[s11[0].real, s11.real]); im_ = np.interp(fu, np.r_[0, f], np.r_[0, s11.imag])
    sig = rise_2080 / 1.683                                    # gaussian step: t20-80 = 1.683 sigma
    H = (re_ + 1j * im_) * np.exp(-0.5 * (2 * np.pi * fu * sig) ** 2)
    n = 2 * (len(fu) - 1) * 4; h = np.fft.irfft(H, n=n); step = np.cumsum(h); t = np.arange(n) / (n * df)
    z = zref * (1 + step) / (1 - step); return t, z


ph_p = np.unwrap(np.angle(S[:, 2, 0])); ph_n = np.unwrap(np.angle(S[:, 3, 1]))
band = (f >= 0.5e9) & (f <= 2.5e9)
dly_p = float(np.mean(-ph_p[band] / (2 * np.pi * f[band]))); dly_n = float(np.mean(-ph_n[band] / (2 * np.pi * f[band])))
t, z = tdr(sdd11, 2 * z0); t2, zb = tdr(sdd22, 2 * z0)
win = (t > 30e-12) & (t < 2 * max(dly_p, dly_n) + 30e-12)
notch_db, notch_f = worst(-db(sdd21), 0.2e9, f[-1])
m = re.search(r"Total number of cells: ~([\d.]+M)", log); m2 = re.search(r"Minimal cell size, x: ([\d.]+), y: ([\d.]+) z: ([\d.]+)", log)
steps = re.findall(r"Max. number of timesteps: (\d+)", log); en = re.findall(r"Energy: ~[\d.e+-]+ \(-\s*([\d.]+)dB\)", log)
rt = re.search(r"RUNTIME_S=(\d+)", log)
res = dict(label=a.label, evidence="SIMULATED (openEMS v0.37.0 FDTD via si-wrapper 0.9.0 + gerber2ems; " + MODEL + ")",
           board_sha256=a.board_sha, stackup=a.stackup, port_z0_ohm=z0, f_start_GHz=f[0] / 1e9, f_stop_GHz=f[-1] / 1e9,
           mesh=dict(cells=m.group(1) if m else None, min_cell_um=[float(v) for v in m2.groups()] if m2 else None,
                     grid=cfg.get("grid"), timesteps=int(steps[0]) if steps else None, excitations=len(steps),
                     final_energy_db=-float(en[-1]) if en else None, runtime_s=int(rt.group(1)) if rt else None,
                     ports_in_slice=len(cfg["ports"])),
           sdd21_db={k: round(at(db(sdd21), v), 3) for k, v in (("1.25GHz", 1.25e9), ("2.5GHz", 2.5e9), ("5GHz", 5e9), ("7.5GHz", 7.5e9), ("10GHz", 1e10))},
           sdd11_db={k: round(at(db(sdd11), v), 2) for k, v in (("1.25GHz", 1.25e9), ("2.5GHz", 2.5e9), ("5GHz", 5e9))},
           sdd22_db={k: round(at(db(sdd22), v), 2) for k, v in (("1.25GHz", 1.25e9), ("2.5GHz", 2.5e9), ("5GHz", 5e9))},
           sdd11_worst_db_to_2p5GHz=[round(v, 2) for v in worst(db(sdd11), 0.2e9, 2.5e9)],
           sdd11_worst_db_to_5GHz=[round(v, 2) for v in worst(db(sdd11), 0.2e9, 5e9)],
           sdd22_worst_db_to_5GHz=[round(v, 2) for v in worst(db(sdd22), 0.2e9, 5e9)],
           scd21_db={k: round(at(db(scd21), v), 2) for k, v in (("1.25GHz", 1.25e9), ("2.5GHz", 2.5e9), ("5GHz", 5e9))},
           scd21_worst_db_to_5GHz=[round(v, 2) for v in worst(db(scd21), 0.2e9, 5e9)],
           phase_delay_p_ps=round(dly_p * 1e12, 2), phase_delay_n_ps=round(dly_n * 1e12, 2), intra_pair_skew_ps_phase=round((dly_p - dly_n) * 1e12, 2),
           tdt_delay_p_ps=round(tdt_delay(f, S[:, 2, 0]) * 1e12, 2), tdt_delay_n_ps=round(tdt_delay(f, S[:, 3, 1]) * 1e12, 2),
           intra_pair_skew_ps_tdt=round((tdt_delay(f, S[:, 2, 0]) - tdt_delay(f, S[:, 3, 1])) * 1e12, 2),
           tdr_zdiff_ohm_50ps=dict(near_min=round(float(z[win].min()), 1), near_max=round(float(z[win].max()), 1),
                                   far_min=round(float(zb[win].min()), 1), far_max=round(float(zb[win].max()), 1)),
           deepest_sdd21_dip=dict(db=round(-notch_db, 2), f_GHz=round(notch_f / 1e9, 2)))
json.dump(res, open(out / f"{a.label}.json", "w"), indent=1)
nw.comments = f"T1004625 slice {a.label}; SIMULATED openEMS FDTD via si-wrapper+gerber2ems, {MODEL}; board sha256 {a.board_sha}; stackup {a.stackup}; ports P_near N_near P_far N_far"
nw.write_touchstone(str(out / a.label))
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].plot(f / 1e9, db(sdd21), label="SDD21"); ax[0].plot(f / 1e9, db(scd21), label="SCD21 (mode conv.)")
ax[0].plot(f / 1e9, db(sdd11), label="SDD11"); ax[0].plot(f / 1e9, db(sdd22), label="SDD22")
ax[0].set_ylim(-60, 2); ax[0].set_xlabel("GHz"); ax[0].set_ylabel("dB"); ax[0].legend(); ax[0].grid(True); ax[0].set_title(f"{a.label} mixed-mode (3D, no conductor loss)")
ax[1].plot(f / 1e9, db(sdd21)); ax[1].set_ylim(-3, 0.5); ax[1].grid(True); ax[1].set_xlabel("GHz"); ax[1].set_title("SDD21 zoom")
ax[2].plot(t[win] * 1e12, z[win], label="from near end"); ax[2].plot(t2[win] * 1e12, zb[win], label="from far end")
ax[2].axhline(90, color="k", lw=0.5); ax[2].axhline(75, color="r", lw=0.5, ls="--"); ax[2].axhline(105, color="r", lw=0.5, ls="--")
ax[2].set_xlabel("ps (round trip)"); ax[2].set_ylabel("ohm diff"); ax[2].set_title("TDR Zdiff, 50 ps (20-80 %) edge"); ax[2].legend(); ax[2].grid(True)
fig.tight_layout(); fig.savefig(out / f"{a.label}.png", dpi=110)
print(json.dumps(res, indent=1))
