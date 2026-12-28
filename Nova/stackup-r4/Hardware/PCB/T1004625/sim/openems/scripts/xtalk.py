#!/usr/bin/env python3
"""Pair-to-pair crosstalk of a uniform parallel run (CALCULATED, 2D 4-conductor lossy MTL).

usage: xtalk.py <stackup src> <out_dir> <tag> [--board-sha SHA]
Case: DS5_HTX beside DS5_HRX on F.Cu, 0.14/0.11 pairs, 0.105 mm edge gap between the pairs, 21.5 mm parallel
(DS8_HTX/HRX: 0.110 mm, 16.5 mm) - geometry from bt100fs-defect-hunt out/hunt_xtalk_runs.csv (TOOL).
Also solved: the same run at the TI '5W' spacing (0.70 mm) for comparison.
Ports 45 ohm; aggressor pair driven differentially at the near end, all other ends terminated.
"""
import sys, json, argparse, pathlib, numpy as np, skrf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mtl2d import line_s, db
from stackio import load_stackup, section
ap = argparse.ArgumentParser(); ap.add_argument("stack"); ap.add_argument("out"); ap.add_argument("tag"); ap.add_argument("--board-sha", default="?")
a = ap.parse_args(); st = load_stackup(a.stack); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
F = np.arange(10e6, 10e9 + 1, 10e6); w, s = 0.14, 0.11
res = dict(tag=a.tag, stackup=st["name"], board_sha256=a.board_sha, evidence="CALCULATED (2D 4-conductor quasi-TEM MTL, mtl2d.py); nothing measured", cases={})
fig, ax = plt.subplots(1, 1, figsize=(7, 4))
CASES = (("DS5_HTX-HRX F.Cu gap 0.105 mm, 21.5 mm", 0.105, 21.5), ("DS8_HTX-HRX F.Cu gap 0.110 mm, 16.5 mm", 0.110, 16.5),
         ("same 21.5 mm run at 5W spacing (0.70 mm)", 0.70, 21.5))
if a.tag.startswith("r3"):   # r3 routing: side-by-side lengths as measured by bt100fs-improvement REPORT section 4 (TOOL, their script)
    CASES = (("DS5_HTX-HRX F.Cu gap 0.105 mm, 42.9 mm", 0.105, 42.9), ("DS8_HTX-HRX F.Cu gap 0.110 mm, 33.5 mm", 0.110, 33.5),
             ("same 42.9 mm run at 3W spacing (0.42 mm)", 0.42, 42.9), ("same 42.9 mm run at 5W spacing (0.70 mm)", 0.70, 42.9))
for name, gap, L in CASES:
    x0 = 0.0; tr = [(x0, x0 + w), (x0 + w + s, x0 + 2 * w + s)]; x1 = x0 + 2 * w + s + gap; tr += [(x1, x1 + w), (x1 + w + s, x1 + 2 * w + s)]
    X, _ = section(st, "F.Cu", tr, hmin=0.002); at = X.rlgc(1.0); S = line_s(at, L * 1e-3, F, 45.0)
    r = 1 / np.sqrt(2); M = np.zeros((4, 8)); M[0, 0], M[0, 1] = r, -r; M[1, 2], M[1, 3] = r, -r; M[2, 4], M[2, 5] = r, -r; M[3, 6], M[3, 7] = r, -r
    D = M @ S @ M.T                                             # diff ports: A_near, B_near, A_far, B_far
    nxt, fxt, thru = D[:, 1, 0], D[:, 3, 0], D[:, 2, 0]
    wst = lambda x, hi: [round(float(db(x)[F <= hi].max()), 1), round(float(F[F <= hi][np.argmax(db(x)[F <= hi])] / 1e9), 2)]
    g = lambda x, fq: round(float(np.interp(fq, F, db(x))), 1)
    res["cases"][name] = dict(gap_mm=gap, length_mm=L, next_dd_db={"1.25GHz": g(nxt, 1.25e9), "2.5GHz": g(nxt, 2.5e9), "5GHz": g(nxt, 5e9)},
                              next_dd_worst_db_to_2p5GHz=wst(nxt, 2.5e9), next_dd_worst_db_to_5GHz=wst(nxt, 5e9),
                              fext_dd_db={"2.5GHz": g(fxt, 2.5e9), "5GHz": g(fxt, 5e9)}, fext_dd_worst_db_to_5GHz=wst(fxt, 5e9),
                              sdd21_aggressor_db_2p5GHz=g(thru, 2.5e9))
    ax.plot(F / 1e9, db(nxt), label="NEXT " + name); ax.plot(F / 1e9, db(fxt), ls="--", label="FEXT " + name)
    if gap < 0.106:
        nw = skrf.Network(frequency=skrf.Frequency.from_f(F, unit="Hz"), s=S, z0=45.0, name=f"xtalk_{a.tag}_DS5")
        nw.comments = f"T1004625 DS5_HTX/HRX parallel run {name}, gap 0.105 mm, F.Cu; CALCULATED 2D MTL; stackup {st['name']}; board sha256 {a.board_sha}; ports near A_P A_N B_P B_N, far A_P A_N B_P B_N"
        nw.write_touchstone(str(out / f"xtalk_{a.tag}_DS5_HTX_HRX"))
ax.axhline(-40, color="r", lw=0.6, ls="--"); ax.set_ylim(-90, 0); ax.set_xlabel("GHz"); ax.set_ylabel("dB (differential)"); ax.grid(True); ax.legend(fontsize=6); ax.set_title(f"pair-to-pair crosstalk ({a.tag})")
fig.tight_layout(); fig.savefig(out / f"xtalk_{a.tag}.png", dpi=110)
json.dump(res, open(out / f"xtalk_{a.tag}.json", "w"), indent=1); print(json.dumps(res, indent=1))
