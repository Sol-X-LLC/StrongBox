# SI: differential microstrip coupon, L1 over GND (T1004625 lane 3)

Preliminary. Bare-copper and masked numbers are solver estimates. Nothing here is measured or fab-qualified.

## What ran, where, versions
- Lane: Daytona sandbox `t1004625-si` (id 5d5e576b, Debian trixie, shape 4 vCPU / 8 GiB), created 2025-12-25 22:56 (VM clock). Oracle has no openEMS; no Mini.
- openEMS v0.37.0 (commit 974294b), CSXCAD 0.7.0, openEMS Python bindings 0.37.0.
- antmicro `kicad-si-simulation-wrapper` f224b2e (si-wrapper 0.9.0); gerber2ems 61136c9 (v0.99.0-136); KiCad 10.0.9 `pcbnew` and `kicad-cli`.
- Python 3.13.5 venv, numpy 2.2.4, scipy 1.17.0.
- Stackup as specified: F.Cu 35 um / RO4003C 203 um (Dk 3.55, tan d 0.0027) / B.Cu ground 35 um. Edge-coupled pair, copper only on F.Cu, ground on B.Cu.

## Two solver paths
1. **Direct openEMS 2.5-D driver** `fdtd_msl.py` (primary, used for all verdicts). Half-domain with PEC wall (odd) or PMC wall (even) at the centre plane, PML ends, MSL-style V/I extraction as in openEMS MSLPort, 0.1–7.5 GHz, 149 points, Gaussian excitation 3.8 GHz. Results: `results/runs_json/*.json`, `results/all_runs.csv`, `results/mesh_convergence.csv`, `results/sweep_zdiff.csv`.
   - Zdiff = 2 × Z_odd (per-conductor odd-mode Z from V/I of a single line). Single-ended validation case uses Z directly.
   - Mesh levels L0/L1/L2/L3 = 25 / 16.7 / 12.5 / 8.5 um cell target.
2. **Wrapper route** (`run_gerber2ems.sh`): si-wrapper slice of a KiCad coupon (`make_coupon.py`, 10 mm long, MSL ports at 10 mm spacing) → kicad-cli gerber/drill/pos export → `g2e_config.py` → `gerber2ems -a` (openEMS). Ran at 8 / 12.5 / 25 um mesh for three cases. **Results disagree with both the analytic and the direct solver (see below). Not used for any verdict.**
3. Independent 2-D quasi-static finite-volume cross-section solver `xsec2d.py` (not openEMS), finite thickness: odd, even, single. `xsec2d_t0.py` = zero-thickness variant.

## Cases
| name | w (mm) | gap (mm) | role |
|---|---|---|---|
| as_routed | 0.28 | 0.27 | as-routed |
| lane_c_rec | 0.28 | 0.17 | lane-c recommended start |
| w032_g020 | 0.32 | 0.20 | lane-c alternative |
| sweep | 0.24–0.36 | 0.12–0.30 | 5 × 6 grid, 30 points, bare copper, L1 |
| val_single | 0.44 | — | single-ended microstrip validation |

Masked variants: LPI mask modelled as Dk 3.5, 25 um over the laminate and 15 um over the copper. **These mask values are assumptions, not measured.**

## Results: differential impedance at 2.5 GHz (odd mode, Zdiff = 2 Zodd)

| case | direct openEMS L1 (bare) | L0 / L2 (bare) | direct, masked | Hammerstad-Jensen (35 um) | HJ (zero thickness) | IPC-2141 recompute | xsec2d FV (bare) |
|---|---|---|---|---|---|---|---|
| as_routed | **108.8** | 108.2 / 107.4 | **103.8** | 109.0 | 115.0 | 104.5 | 108.7 |
| lane_c_rec | **100.0** | 99.6 / 99.5 | **94.6** | 98.8 | 104.3 | 94.8 | 99.9 |
| w032_g020 | **97.1** | 96.7 / 96.6 | **92.5** | 95.6 | 100.5 | 90.8 | 97.0 |

- Mesh convergence (bare Zdiff spread across L0–L2 or L3): as_routed 1.3 % (L0–L3 range 107.4–108.8), lane_c 0.5 %, w032 0.4 %. Val_single (single-ended, 0.44 mm): 50.87 → 50.24 → 49.62 → 49.32 ohm at L0–L3 vs H-J 49.20 ohm (converging to 0.2 %).
- Frequency flatness: Zdiff varies < 0.2 % from 1 to 7.5 GHz for all three cases (as_routed 108.7 → 108.9; lane_c 99.9 → 100.1).
- Even mode at 2.5 GHz: as_routed 141.7 ohm, lane_c 148.8 ohm, w032 135.8 ohm (Zeven, two-line convention).
- Odd-mode eeff at 2.5 GHz: as_routed 2.35, lane_c 2.28, w032 2.33 (bare); masked 2.59 / 2.57 / 2.59. Single-ended validation eeff 2.76 (L3; H-J single 2.73).
- Delay (direct, odd, bare): as_routed 5.11 ps/mm; lane_c ~5.04 ps/mm (eeff 2.28); derived from eeff, not from a 2-port S-matrix.
- Analytic `HJ` and `IPC-2141` in `results/analytic_reference.csv`.

## Validation
- Single-ended 0.44 mm: direct solver converges to H-J (49.32 vs 49.20 ohm at L3; 0.2 %).
- Direct odd-mode Z matches Hammerstad-Jensen with the 35 um thickness correction to within 1–2 % on all three cases. It matches the independent FV solver within 0.3 %.
- The IPC-2141 expression used in the earlier lane-c estimate is 4–5 % low for these geometries relative to the direct solver and HJ. The "~94.8 bare, ~90 masked" lane-c starting point is therefore optimistic on the high-Z side; the solver gives 100.0 bare and 94.6 masked.

## Sweep: bare and masked estimate (w 0.24–0.36, gap 0.12–0.30)
- Masked estimate = bare × 0.951 (mean of the three measured mask factors: 0.955, 0.946, 0.953). **Extrapolated, not computed per point.**
- Bare 30-point grid: `results/sweep_zdiff.csv`.
- Points with estimated masked Zdiff within 90 ± 9 Ω (81–99): 19 of 30. Closest to 90 Ω masked: **w 0.32 / gap 0.17** (bare 94.2, masked est. 89.6) and **w 0.36 / gap 0.24** (bare 94.5, masked est. 89.8). Both are the best candidates for the 90 Ω target. Neither has been run with the mask in the direct solver; do this before choosing.
- As-routed (0.28 / 0.27) fails the 90 ± 9 window in both states: 108.8 bare, 103.8 masked.

## Dk sensitivity
- Design Dk 3.55 vs process 3.38: analytic (HJ) differential Z rises by +2.1 % at 3.38. Not run in the solver.

## Wrapper route: unresolved discrepancy
- gerber2ems `data_sdd.s2p` (9 files: 3 cases × 3 meshes, copied to `results/wrapper_s2p/`) gives Zdiff from S11 with 100 ohm reference of 122–140 ohm at 2.5 GHz (as_routed 139, lane_c 131, w032 124).
- Effective permittivity from the S21 phase slope over 1.5–3.5 GHz is about 2.0 (delay ~4.7 ps/mm). Analytic eeff for these lines is 2.6–2.7 (single-ended H-J), and the direct solver gives 2.3–2.4 for odd mode.
- The wrapper mesh convergence is good (≤ 2 % across 8/12.5/25 um), so the discrepancy is systematic, not discretisation.
- **Not diagnosed.** Suspect the MSL port set-up or reference plane / port impedance in the wrapper configuration (`g2e_config.py` sets `type=msl`, `width=w*1000`, `length=1000`, `plane=1`), or the 100 ohm reference in the s2p conversion. Left open. Do not use wrapper numbers as SI evidence.
- Wrapper stackup and port CSV are in `results/wrapper_summary.csv`; the S4P files (~650 kB each) are omitted to save space and remain in the sandbox.

## Known limits and deviations from the brief
- The brief asked for the wrapper path. The wrapper path was run, but its output is inconsistent with analytic and direct solutions, so the direct openEMS 2.5-D driver is the primary result. This is a deviation.
- The direct driver gives Z and eeff per frequency, not a 2-port S-matrix. The wrapper S2P is the only 2-port data and is flagged as unreliable.
- Solder mask is modelled in the direct driver with assumed Dk/thickness. Wrapper mask modelling is not used.
- Copper thickness 35 um, finite; zero-thickness is a sensitivity only (HJ zero-t 115.0 ohm for as_routed; that is where the "~115 ohm analytic" figure in the brief comes from).
- Zero vias, no DRC/ERC, no etch-tolerance study. Not fab-ready.
- Dielectric loss: tan d 0.0027 is included in the direct driver (kappa from tan d at 2.5 GHz). No insertion-loss budget verdict is given.
- Sweep was run at L1 mesh only; convergence was checked at L0–L2 for three cases.

## How to rerun
- Direct: `python3 make_jobs.py` (writes `jobs_conv.json` and `jobs_sweep.json`), then `python3 fdtd_msl.py jobs_sweep.json runs 3` and `python3 fdtd_msl.py jobs_conv.json runs 3`. Needs openEMS 0.37.0 Python bindings with CSXCAD. About 40–520 s per job at 3 processes on 4 vCPU.
- 2-D FV: `python3 xsec2d.py` (writes `xsec2d.json`); `python3 xsec2d_t0.py` for the zero-thickness variant.
- Summaries: `PYTHONPATH=$PWD python3 scripts/summarize_fdtd.py <runs_dir> results` and `python3 scripts/analyze_g2e.py <raw_root> <out.csv>`.
- Wrapper: `bash run_gerber2ems.sh <case> <w> <gap> <mesh_um> <outroot>` (needs KiCad 10 `pcbnew`, si-wrapper, gerber2ems).
