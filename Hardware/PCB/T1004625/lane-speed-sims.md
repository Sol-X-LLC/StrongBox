# Speed Lane B: parallel SI, thermal and ngspice sweeps (T1004625, StrongBox PR #4)

Status: **preliminary engineering estimates**. Nothing here is measured or qualified. The board is not fab-ready (DRC/ERC not run here).
Checkpoint: `0a57eddfd9f8c9672a59fb7cb7ddda50e236f809`. Data, scripts and rerun steps: `sims/speed-sweeps/` (`NOTES.md`).

## Headline
- **Geometry:** w 0.34 / gap 0.20 mm gives 89.9 ohm masked differential (L1 mesh), 89.1 ohm at the finest mesh (L3). All four ±0.02 mm etch corners stay within 90 ± 4.5 ohm (85.8 to 94.2). As routed (0.28/0.27) is 103.8 ohm (103.0 at L3) and fails 90 ± 9.
- **Thermal:** unchanged conclusion. As routed (4 holes, no vias) is not adequate: 62.0 K hub rise at 0.72 W, R_sink 1 K/W.
- **5 V distribution:** with the assumed source, eFuse and cable values, port VBUS fails 4.75 V for every multi-port load step.
- **Speed:** the same 24-case workload took 689.0 s serially and 348.5 s across 8 sandboxes (1.98x). A first serial run took 599.9 s (1.72x). Quote 1.7 to 2.0x, not more.

## Lane actually used
- Coordination: Oracle. Solves, builds and aggregation: Daytona sandboxes only. No Mini workdir.
- Code: `si_jobs.py`, `si_agg.py`, `th_sweep.py`, `th_agg.py` were authored by Mini cc-pooled seats (stdin prompt, no tools, no Mini workdir). Everything else, including `ng.py`, `fan.py` and `d4_case.py`, was authored by the Oracle coordinator seat after ADDENDUM-1.
- Reused unchanged from the checkpoint: `fdtd_msl.py`, `si_common.py`, `thermal_fv.py`, `ccx_crosscheck.py`.

## ADDENDUM-1.md (lane architecture superseded)
Done. The pending Mini ngspice seat call was stopped and `ng.py` was written on Oracle. Mini-authored files stand and are listed above. Everything else followed BRIEF.md.

## D1. openEMS (v0.37.0 commit 974294b, CSXCAD 0.7.0, 0.1 to 7.5 GHz, 149 points)
Mask model (assumed): Dk 3.5, 25 um over laminate, 15 um over copper. Zdiff = 2 x Zodd at 2.5 GHz. All 25 grid points plus as-routed were solved masked, odd and even, at L1; none dropped.

Measured mask factors (replace the x0.951 extrapolation; bare values reused from the checkpoint):

| w/gap mm | bare | masked | factor | old estimate error |
|---|---|---|---|---|
| 0.32/0.17 | 94.18 | 89.39 | 0.949 | +0.20 % |
| 0.36/0.24 | 94.45 | 90.53 | 0.958 | -0.77 % |
| 0.28/0.17 | 100.00 | 94.60 | 0.946 | +0.54 % |
| 0.28/0.27 | 108.76 | 103.85 | 0.955 | -0.40 % |
| 0.32/0.20 | 97.06 | 92.46 | 0.953 | -0.17 % |

Masked Zdiff grid (ohm):

| w \ gap | 0.14 | 0.17 | 0.20 | 0.24 | 0.28 |
|---|---|---|---|---|---|
| 0.28 | 90.35 | 94.60 | 98.03 | 101.65 | 104.49 |
| 0.30 | 87.86 | 91.91 | 95.13 | 98.61 | 101.27 |
| 0.32 | 85.54 | 89.39 | 92.46 | 95.72 | 98.28 |
| 0.34 | 83.37 | 87.02 | **89.94** | 93.03 | 95.47 |
| 0.36 | 81.34 | 84.82 | 87.59 | 90.53 | 92.83 |

- Within 90 ± 9: 22 of 26. Within 90 ± 4.5: 12 of 26.
- Best point 0.34/0.20: Zodd 44.97, Zeven 64.08, eeff 2.594, 5.37 ps/mm, 89.57 to 90.08 ohm across the band. All per-geometry values: `results/si/grid.csv`.
- **Not delivered:** Sdd11/Sdd21. The reused driver reports port (characteristic) impedance and eeff only.

Mesh convergence, masked (criterion stated in advance: L2 to L3 < 1 %):

| geometry | L0 25 um | L1 16.7 | L2 12.5 | L3 8.5 | L2 to L3 | verdict |
|---|---|---|---|---|---|---|
| 0.34/0.20 | 89.74 | 89.94 | 89.31 | 89.14 | 0.18 % | pass |
| 0.28/0.14 | 90.29 | 90.35 | 89.54 | 89.37 | 0.20 % | pass |
| 0.28/0.27 | 103.44 | 103.85 | 102.38 | 103.01 | 0.61 % | pass |

Richardson extrapolation is **invalid** for all three (non-monotonic, or observed order outside 0.3 to 4). Treat L1 grid values as about 1 ohm uncertain.

Etch corners, L1 masked (w and gap ± 0.02):

| nominal | -w -g | -w +g | +w -g | +w +g |
|---|---|---|---|---|
| 0.34/0.20 (89.94) | 90.49 | 94.20 | 85.81 | 89.16 |
| 0.28/0.14 (90.35) | 89.33 | 96.11 | 84.60 | 90.68 |

All corners are within 90 ± 9. 0.28/0.14 has two corners outside ± 4.5. BGA breakout and fab minimum gap were not checked for either.

## D2. Thermal (own FV; CalculiX 2.20 cross-check; vacuum conduction)
Python 3.12, numpy 2.5.5, scipy 1.18.1, pyamg 5.4.1. Full factorial: 4 configs x 3 powers x 5 R_sink x 2 footprints (120 rows). Regulator loss at 85 % is always included. OpenFOAM was not used: there is no fluid in vacuum conduction, so it adds no physics.

0.72 W/hub, R_sink 1 K/W, 3x3 mm source (8x8 in brackets):

| config | hub rise K | TJ at sink 25/60/85 C | max sink C, TJ<=125 / <=110 / board<=85 |
|---|---|---|---|
| 4 holes, no vias (as routed) | 62.0 (40.0) | 96 / 131 / 156 | 54 / 39 / 23 |
| 4 holes, vias | 39.5 (37.5) | 73 / 108 / 133 | 77 / 62 / 45 |
| edge strip, vias | 20.7 (18.7) | 54 / 89 / 114 | 96 / 81 / 64 |
| backside plate, vias | 12.2 (10.8) | 46 / 81 / 106 | 104 / 89 / 73 |

Max R_sink K/W, 0.72 W, 3x3 ("-" = infeasible even at R = 0.01):

| config | TJ<=125 at 25 / 60 / 85 | TJ<=110 at 25 / 60 / 85 |
|---|---|---|
| holes, no vias | 16.0 / - / - | 7.9 / - / - |
| holes, vias | 28.7 / 9.1 / - | 20.1 / 1.7 / - |
| edge, vias | 41.3 / 20.8 / 6.5 | 32.5 / 12.1 / - |
| backside, vias | 46.1 / 25.6 / 11.0 | 37.3 / 16.8 / 2.8 |

All powers and footprints: `results/thermal/sweep.csv`, `rmax.csv` (R values between solves are PCHIP-interpolated). Board maximum equals the hub maximum.

Sensitivities (subsets): k x0.5 / x1 / x2 (3x3, 0.72 W, R=1) rise: holes no vias 121 / 62 / 32 K; holes vias 76 / 40 / 21; edge 39 / 21 / 11; backside 21 / 12 / 7. **k is still the largest uncertainty.** TIM 0.5 and 1 K/W add about 1.1 to 2.5 K (R=1). Emissivity 0.8 against 0 (R=1, environment = sink) lowers TJ by 8 to 11 K with the holes sink, 1 to 2 K edge, about 0.1 K backside; energy residual at most 1.0e-5.

Convergence (0.72 W, R=1, dx 1.0 / 0.5 / 0.25 mm): holes no vias 61.64 / 61.96 / 62.08 K (+0.51 %, +0.20 %); backside vias 11.81 / 12.19 / 12.19 K (+3.2 %, +0.04 %). Energy closure about 1e-12.
CalculiX against FV, hub maximum: -0.7 % (backside 3x3, 0.644 W, R 5), -2.1 % (holes no vias, 1.0 W, R 0.25), -3.1 % (edge 8x8, 1.0 W, R 1), -2.4 % (holes vias 8x8, 0.72 W, R 2).

## D3. ngspice 39 (reltol 1e-4, abstol 1e-10, vntol 1e-6)
### Power (63 cases)
Assumptions are in `results/ngspice/assumptions.json`: 5.00 V source, 500 nH, input 100 uF, base board 1.46 A constant power, two eFuses (4 ports each, 4 A limit), 25 mOhm ESR on port bulk, 0.25 ohm cable round trip, 0.9 A per-port step with 1 us edge. Criterion: board-side port VBUS stays within 4.75 to 5.25 V.

Minimum port VBUS (V), 150 uF, Ron 50 mOhm, plane, by source resistance:

| step | 0.02 | 0.05 | 0.1 | 0.2 ohm |
|---|---|---|---|---|
| 1 port | 4.90 pass | 4.83 pass | 4.70 | 4.45 |
| 4 ports | 4.70 | 4.55 | 4.28 | 3.75 |
| 6 ports | 4.66 | 4.45 | 4.09 | 3.37 |
| 8 ports | 4.62 | 4.35 | 3.90 | 2.98 |

- 12 of 63 pass at the port (1-port steps at 0.02/0.05 ohm, static 1.46/1.69/2.37 A). 6 of 63 pass at the device end (static only).
- Six ports draws 6.86 A (at the 7 A ceiling); eight ports draws 8.66 A, **outside** the design envelope.
- Static 7 A: 4.60 V (plane) / 4.43 V (track), fail.
- Six-port step at 0.05 ohm: droop 0.47 V with 47 or 150 uF, 0.46 V with 470 uF; recovery 78 / 229 / 594 us; ripple <= 1.3 mV; eFuse peak 0.66 W (1.31 W at 100 mOhm). Source resistance dominates; more bulk does not help the droop.
- Regulator input margin over the assumed 4.5 V dropout: +0.13 V (six ports, plane), -0.007 V (six ports, track).

### SI (146 cases)
Differential half circuit, matched differential swing 0.8 Vpp, PRBS7 at 5 Gbps. Geometries: as routed 103.8 ohm, lane-c 94.6, best-new 89.94.
- **Eye** (RLGC ladder, 2.5 ps sections): board 10 to 100 mm, all terminations and edges: height 0.69 to 0.84 V, width >= 197 ps. At 90 ohm, 100 ps edge, 100 mm: 0.744 / 0.746 / 0.752 V (as routed / lane-c / best-new).
- **1 m cable added** (assumed 30 ohm/m per conductor): height 0.48 to 0.52 V, width about 198 ps. This depends on the assumed loss.
- **Step** (LTRA without dielectric loss; ideal line for lossless): overshoot <= 0.16 %; 2 % settling about 100 to 730 ps on the board and 7 to 9 ns with cable; measured reflection at 90 ohm termination about -0.066 / -0.021 / +0.002.
- These are uniform lines: no vias, connectors, package or crosstalk. No USB compliance verdict is implied.

Convergence: timestep UI/100 against UI/200: eye height 0.16 %, width 0.24 %, settling 0.14 %. Section 2.5 ps against 1.25 ps: eye height 0.10 %. Power 20 ns against 10 ns: below 0.05 % on every metric.

Corrections made during the run (superseded outputs are not committed): ngspice LTRA took minutes per PRBS case, and ideal delay-line segments did too, so the eye uses a ladder. The ladder showed false 1 to 5 % overshoot (a lossless ideal line gives 0.00004 %), so step metrics come from LTRA instead. 5 ps sections were not converged and were replaced by 2.5 ps.

## D4. Measured wall-clock
Workload: 8 openEMS (masked odd L1) + 8 FV thermal + 8 ngspice cases, `d4_case.py`, identical settings, 2 vCPU / 4 GiB sandboxes. End to end includes create, upload, setup, solve, harvest, delete.

| arm | sandboxes | create | upload | setup | solve | harvest | delete | **total s** |
|---|---|---|---|---|---|---|---|---|
| BEFORE serial (alone) | 1 | 14.5 | 100.1 | 49.2 | 484.5 | 29.5 | 10.2 | **689.0** |
| serial, first run (overlapped other launches) | 1 | 11.5 | 65.1 | 41.3 | 474.5 | 5.2 | 2.5 | **599.9** |
| AFTER parallel, critical shard d4par-6 | 8 | 18.8 | 92.4 | 54.8 | 108.9 | 51.8 | 21.5 | 348.4 (run: **348.5**) |

- Speedup 1.98x (1.72x against the first serial run). Parallel efficiency at N=8: 25 % (22 %).
- Case time only: 468.4 s serial against 79.5 s for the longest parallel shard (5.9x). The rest is overhead.
- Upload is the largest overhead. Each file is a separate `dt put` CLI call, and Oracle has 2 vCPU, so contention there is the likely cause (not verified). Bundling inputs into one archive is an untested improvement.
- The eight openEMS odd-mode impedances agree between serial and parallel within 0.0013 ohm.

Cold against warm (one openEMS case, one sandbox):

| | create | upload | setup | solve | total s |
|---|---|---|---|---|---|
| cold (build openEMS from source) | 11.5 | 36.1 | 258.0 | 56.9 | 368.4 |
| warm (prebuilt 22 MB archive) | 9.0 | 73.9 | 49.0 | 62.5 | 219.8 |

The case itself took 49.5 s cold and 49.9 s warm. Geometry and mesh build are inside the solve and are not cached.

## Fan-out actually launched (UTC 2026-12-26; per-shard rows in `timing/`)
| batch | sandboxes | launched | outcome |
|---|---|---|---|
| builder | 1 | 00:25 | ok, 213 s build |
| thermal | 12, then 5 retried | 00:38, 00:40 | 5 hit the disk cap, all ok on retry |
| openEMS grid | 12 | 00:38 (all capped), 00:40 | ok, 430 s batch |
| openEMS convergence + corners | 14 | 00:48 | ok, 845 s batch |
| ngspice | 8 per launch, 5 launches | 00:48 to 01:46 | last launch ok (569 s); earlier ones aborted or superseded |
| D4 and cache | 1 + 8 + 1 + 1 + 1 | 01:05 to 01:41 | ok; first 8-way launch refused by a new `dt` policy (nothing created) |

Peak: 22 of this lane's sandboxes launched together at 00:48.

**Cap evidence:** `Failed to create sandbox: Total disk limit exceeded. Maximum allowed: 300GiB.` The org held 30 sandboxes (300 GiB), mostly other lanes, which were not touched. Rerouted with 3 to 4 GB disks and create retry. Mid-run the shared `dt` tool also began refusing auto-stop above 15 minutes; the launcher was changed to 15.

## Cost
74 recorded shard runs total 6.5 sandbox-hours at 2 vCPU / 4 GiB; at the lane README rate of $0.1656/h that is about $1.08. This is computed, not a bill, and excludes the builder, the aggregation sandbox and two aborted ngspice batches, which have no timing rows.

## Cache
`cache-manifest.csv`: 11 REUSED (3 masked L1 grid points and 8 bare-result entries used for mask factors), 322 RERUN. One rerun of a checkpoint case reproduced its Z within 0.005 %. Thermal values at R = 1 agree with the checkpoint (62.0, 39.5, 20.7, 12.2 K). No wall-clock saving is claimed for reuse, because it was not measured.

## Limits and blockers
- No Sdd11/Sdd21 (D1).
- Sensitivities are subsets, as listed.
- Power and SI values rest on assumed parasitics; none are measured.
- Brief skill-freshness lines: the brief had no dispatcher-appended skill verdict lines, and no freshness check was run.
