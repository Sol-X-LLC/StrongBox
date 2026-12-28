#!/usr/bin/env python3
"""Collect coupon runs into results/: one csv, plots, touchstones of the 20 mm lines, 2D references.
usage: make_results.py <runs dir> <results dir>      (runs dir holds <stackup>-<variant>/ and <stackup>/ref2d.json)"""
import csv, glob, json, os, re, shutil, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

runs, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rows = []
for f in sorted(glob.glob(os.path.join(runs, "*-*", "results.csv"))):
    d = os.path.basename(os.path.dirname(f))
    stack, variant = d.split("-", 1)
    for r in csv.DictReader(open(f)):
        r = dict(stackup=stack, variant=variant, line=r["tag"].split("/")[-1], **{k: v for k, v in r.items() if k != "tag"})
        rows.append(r)
conv = []
for f in sorted(glob.glob(os.path.join(runs, "*-*", "*_L*", "run.log"))):
    case = f.split(os.sep)[-2]; d = f.split(os.sep)[-3]
    txt = open(f, errors="ignore").read()
    e = re.findall(r"Timestep:\s*(\d+).*?Speed:\s*([0-9.]+) MC/s.*?Energy:\s*~?\s*[0-9.eE+-]+\s*\(-\s*([0-9.]+)dB\)", txt)
    size = re.findall(r"FDTD simulation size: (\S+) --> ([0-9.]+) FDTD cells", txt)
    mx = re.findall(r"Max. number of timesteps: (\d+)", txt)
    mn = re.findall(r"Minimal cell size, x: ([0-9.]+), y: ([0-9.]+) z: ([0-9.]+)", txt)
    t = re.findall(r"(START|GEOM_DONE|SIM_DONE|POST_DONE) (\S+)", txt)
    conv.append(dict(run=d, case=case, grid=size[-1][0] if size else "", cells=size[-1][1] if size else "",
                     min_cell_um="/".join(mn[-1]) if mn else "", max_steps=mx[-1] if mx else "",
                     last_step=e[-1][0] if e else "", final_energy_dB="-" + e[-1][2] if e else "",
                     speed_MCps=e[-1][1] if e else "", start=dict(t).get("START", ""), sim_done=dict(t).get("SIM_DONE", ""),
                     rc="0" if "RC=0" in txt else "FAIL"))
if rows:
    with open(os.path.join(out, "coupon_results.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(os.path.join(out, "convergence.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(conv[0].keys())); w.writeheader(); w.writerows(conv)
for f in glob.glob(os.path.join(runs, "*", "ref2d.json")):
    shutil.copy(f, os.path.join(out, "ref2d-%s.json" % os.path.basename(os.path.dirname(f))))
for f in glob.glob(os.path.join(runs, "*", "stackup-used.json")):
    shutil.copy(f, os.path.join(out, "stackup-used-%s.json" % os.path.basename(os.path.dirname(f))))
for f in glob.glob(os.path.join(runs, "*-*", "*_L20", "ems", "results", "data_s*.s?p")):
    p = f.split(os.sep)
    shutil.copy(f, os.path.join(out, "%s_%s_%s" % (p[-5], p[-4], p[-1])))
# plots per stackup: loss per cm and pair impedance versus frequency for every variant with an npz
for stack in sorted({r["stackup"] for r in rows}):
    ref = {}
    rp = os.path.join(runs, stack, "ref2d.json")
    if os.path.exists(rp):
        ref = json.load(open(rp))["cases"]
    for line in ("ms", "sl"):
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
        for f in sorted(glob.glob(os.path.join(runs, stack + "-*", line + "_pair.npz"))):
            v = os.path.basename(os.path.dirname(f)).split("-", 1)[1]
            if v.startswith("stock"):
                continue
            z = np.load(f); fg = z["f"] / 1e9
            ax[0].plot(fg, z["alpha_dB_per_cm"], label=v, lw=1)
            ax[1].plot(fg, np.real(z["z_long"]), label=v, lw=1)
            ax[2].plot(fg, 20 * np.log10(np.abs(z["sdd21_long"])), label=v, lw=1)
        if line in ref:
            xs = [float(k.split()[0]) for k in ref[line]["loss"]]
            ax[0].plot(xs, [ref[line]["loss"][k]["real"]["total_dB_per_cm"] for k in ref[line]["loss"]], "ko", label="closed form, real xsec")
            ax[0].plot(xs, [ref[line]["loss"][k]["as_fdtd"]["total_dB_per_cm"] for k in ref[line]["loss"]], "k^", mfc="none", label="closed form, zero-thickness xsec")
            ax[1].axhline(ref[line]["real"]["zdiff_ohm"], color="k", ls="--", lw=0.8, label="2D real xsec")
            ax[1].axhline(ref[line]["as_fdtd"]["zdiff_ohm"], color="k", ls=":", lw=0.8, label="2D zero-thickness xsec")
            if "as_fdtd_thick" in ref[line] and line == "ms":
                ax[1].axhline(ref[line]["as_fdtd_thick"]["zdiff_ohm"], color="k", ls="-.", lw=0.8, label="2D thick copper, no mask")
        ax[0].set_ylabel("loss, dB per cm (two-length)"); ax[0].set_ylim(-0.05, 0.6)
        ax[1].set_ylabel("pair impedance from 20 mm line 2-port, ohm"); ax[1].set_ylim(70, 130)
        ax[2].set_ylabel("SDD21 of 20 mm line, dB (ref 90 ohm)"); ax[2].set_ylim(-1.5, 0.3)
        for a in ax:
            a.set_xlabel("GHz"); a.grid(True, lw=0.3); a.legend(fontsize=6)
        fig.suptitle("%s  %s   SIMULATED (openEMS v0.37.0 via patched gerber2ems), not measured" % (stack, {"ms": "outer microstrip pair", "sl": "inner stripline pair"}[line]), fontsize=9)
        fig.tight_layout(); fig.savefig(os.path.join(out, "%s_%s.png" % (stack, line)), dpi=110); plt.close(fig)
# summary.md: one row per stackup / line / variant at 2.5 and 5 GHz, beside the 2D cross-section and closed-form values
XS = {"zfix": "as_fdtd", "stock": "as_fdtd", "loss2p5": "as_fdtd", "loss5": "as_fdtd", "cond": "as_fdtd"}
with open(os.path.join(out, "summary.md"), "w") as fh:
    fh.write("| stackup | line | variant | f GHz | Zdiff 10 mm / 20 mm line, ohm (SIMULATED) | 2D cross-section Zdiff, ohm (CALCULATED) | eeff (SIMULATED) | 2D eeff | loss dB/cm (SIMULATED) | closed form dB/cm: dielectric + smooth conductor = total | SDD11 10 mm dB | final energy dB |\n")
    fh.write("|" + "---|" * 12 + "\n")
    for r in rows:
        if r["f_GHz"] not in ("2.5", "5.0"):
            continue
        rp = os.path.join(runs, r["stackup"], "ref2d.json")
        ref = json.load(open(rp))["cases"][r["line"]] if os.path.exists(rp) else None
        key = next((v for k, v in XS.items() if r["variant"].startswith(k)), "as_fdtd_thick")
        z2 = e2 = cf = ""
        if ref and key in ref:
            z2 = "%.1f (%s)" % (ref[key]["zdiff_ohm"], key); e2 = "%.3f" % ref[key]["eeff_odd"]
            lk = "%g GHz" % float(r["f_GHz"])
            if lk in ref["loss"]:
                L = ref["loss"][lk][key]; cf = "%.4f + %.4f = %.4f" % (L["diel_dB_per_cm"], L["cond_smooth_dB_per_cm"], L["total_dB_per_cm"])
        fh.write("| %s | %s | %s | %s | %.1f / %.1f | %s | %.3f | %s | %.4f | %s | %.1f | %s |\n" % (
            r["stackup"], r["line"], r["variant"], r["f_GHz"], float(r["Zdiff_line_short_ohm"]), float(r["Zdiff_line_long_ohm"]),
            z2, float(r["eeff"]), e2, float(r["loss_dB_per_cm"]), cf, float(r["SDD11_short_dB"]), r["final_energy_dB_long"]))
print("rows", len(rows), "runs", len(conv))
