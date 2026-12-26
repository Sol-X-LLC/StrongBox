# Lane 3: simulations, CAD and impact (T1004625, StrongBox PR #4)

Status: **preliminary engineering estimates.** Nothing here is measured or fab-qualified. The board is not fab-ready. Files are under `sims/`; run notes are in each subdirectory's `NOTES.md`.

## Where and with what
- Solvers ran in Daytona sandboxes only. No Mac Mini. Oracle was used only for coordination and file staging. A Python venv on Oracle failed (`ensurepip` missing), so no solver ran on the host.
- SI: sandbox `t1004625-si`, Debian trixie. openEMS v0.37.0 (974294b), CSXCAD 0.7.0, KiCad 10.0.9, antmicro wrapper f224b2e (si-wrapper 0.9.0), gerber2ems 61136c9.
- Thermal: sandbox `python:3.12-bookworm`. Python 3.12.16, numpy 2.5.5, scipy 1.18.1, pyamg 5.4.1, CalculiX ccx 2.20.
- CAD: sandbox `python:3.12-bookworm`. CadQuery 2.8.0 / cadquery-ocp 7.9.3.1.1.
- Impact: sandbox. Own Timoshenko beam FEA (numpy/scipy), CalculiX 2.20 solid, gmsh 5.0.0.
- Lane wall-clock: about 1 h 25 min (22:55Z to about 00:20Z), across the first run and the resume. The first coordinator hit its seat limit during SI, and SI was resumed from its state.

## 1. SI: differential microstrip coupon (`sims/si/`)

Method, primary: direct openEMS 2.5-D driver (`fdtd_msl.py`). Odd and even modes with PEC or PMC wall at the centre plane. 0.1–7.5 GHz (149 points). Mesh L0 25 µm, L1 16.7 µm, L2 12.5 µm, L3 8.5 µm target cell. Mask modelled as Dk 3.5, 25 µm over laminate and 15 µm over copper (assumed). Zdiff = 2 × Zodd.

Also run: a 2-D finite-volume cross-section solver (`xsec2d.py`, independent of openEMS), and the antmicro wrapper (KiCad coupon → si-wrapper → gerber2ems) at 8 / 12.5 / 25 µm. **The wrapper results are inconsistent with the analytic and direct solutions (below) and are not used for any verdict.**

### Differential impedance at 2.5 GHz (bare copper, 35 µm)

| Case (w / gap mm) | direct openEMS, L1 | L0 / L2 | Hammerstad-Jensen | HJ, zero thickness | IPC-2141 recompute | 2-D FV | masked (direct) |
|---|---|---|---|---|---|---|---|
| as routed (0.28 / 0.27) | **108.8 Ω** | 108.2 / 107.4 | 109.0 | 115.0 | 104.5 | 108.7 | **103.8 Ω** |
| lane-c recommended (0.28 / 0.17) | **100.0 Ω** | 99.6 / 99.5 | 98.8 | 104.3 | 94.8 | 99.9 | **94.6 Ω** |
| lane-c alternative (0.32 / 0.20) | **97.1 Ω** | 96.7 / 96.6 | 95.6 | 100.5 | 90.8 | 97.0 | **92.5 Ω** |

- Mesh convergence (L0–L2 spread): as routed 1.3 %, lane-c 0.5 %, alternative 0.5 %. Single-ended 0.44 mm validation line: 50.87 → 50.24 → 49.62 → 49.32 Ω across L0–L3, against H-J 49.20 Ω (0.2 % at L3).
- Frequency flatness: Zdiff changes under 0.2 % from 1 to 7.5 GHz.
- Odd-mode eeff at 2.5 GHz: 2.35 (as routed), 2.28 (lane-c), 2.33 (alternative). Masked: about 2.55–2.58 across the three cases (≈2.58 as routed). Even-mode Zeven at 2.5 GHz: 141.7, 148.8, 135.8 Ω — UNVERIFIED: these look like 2×Zeven (the Zdiff = 2×Zodd factor possibly applied to the PMC run too); check `fdtd_msl.py` before using them (halved: 70.9 / 74.4 / 67.9 Ω).
- Odd-mode delay, bare: about 5.1 ps/mm (as routed), 5.0 ps/mm (lane-c). Derived from eeff, not from a 2-port.

### Sweep (w 0.24–0.36 mm, gap 0.12–0.30 mm, bare, L1; 30 points)
Full grid: `sims/si/results/sweep_zdiff.csv`. Masked values are **estimated** as bare × 0.951, the mean of the three measured mask factors. They are not solved per point.
- 19 of 30 points estimate to 81–99 Ω masked, which is the 90 ± 9 Ω window.
- Closest to 90 Ω masked: **w 0.32 / gap 0.17 mm** (bare 94.2, masked est. 89.6) and **w 0.36 / gap 0.24 mm** (bare 94.5, masked est. 89.9). Neither was run with the mask in the direct solver. Run that before choosing.

### Verdicts (SI)
- **As routed (0.28 / 0.27) is not 90 Ω:** 108.8 Ω bare, 103.8 Ω masked. This is outside 90 ± 9 Ω. This matches the earlier "~115 Ω" figure only with zero copper thickness.
- **Lane-c recommended (0.28 / 0.17) is 94.6 Ω masked:** inside the window at nominal only, 4.6 Ω above 90; no tolerance stack-up (Dk, etch, finished copper, mask) has been run, so in-window at fab is not shown. The earlier estimate of "~94.8 bare, ~90 masked" was low by about 5 % because IPC-2141 under-predicts for these geometries.
- Dk process variation (3.38 vs 3.55): the analytic Zdiff rises by +2.1 %. Not run in the solver.
- Not evaluated: etch tolerance, vias, DRC/ERC, loss budget. The mask model is an assumption.

### Wrapper discrepancy (open)
gerber2ems S-parameters at 2.5 GHz give Zdiff of 124–139 Ω (100 Ω reference), and an eeff of about 2.0. Analytic eeff for these lines is 2.6–2.7 and the direct solver gives 2.3–2.4. Mesh convergence within the wrapper is good (≤ 2 %), so the error is systematic. Suspect the MSL port setup, the reference plane or port impedance, or the s2p reference. **Not diagnosed.** The wrapper S2P files are kept in `sims/si/results/wrapper_s2p/` for whoever picks this up.

### Deviations from the brief
- Wrapper route was run but not trusted. The direct openEMS 2.5-D driver is the primary result.
- The direct driver gives Z(f) and eeff(f), not a 2-port S-matrix.
- Solder mask was modelled directly with assumed parameters.

## 2. Electro-thermal (`sims/thermal/`)

Method: own 3-D cell-centred finite-volume conduction code (`thermal_fv.py`, 15 explicit stackup layers, dx = 0.5 mm, 234,784 unknowns), cross-checked by CalculiX 2.20 steady-state heat transfer (C3D8). Vacuum case: no convection. Conduction to a cold sink through mounting holes, an edge strip or the full backside. Radiation as a sensitivity. Loss 0.644 / 0.720 / 1.0 W per hub, plus a regulator loss at 85 % efficiency (about 0.1765 × P) on U5 and U6. Not run: OpenFOAM, Elmer, FEniCSx.

Validation: (a1) multilayer 1-D slab with film, relative error 6e-15. (a2) slab with volumetric source, order 2.00. (a3) 3-D orthotropic cosine mode, order 2.00. (b) mesh refinement at dx 1.0 / 0.5 / 0.25 mm; Richardson differences up to 0.3 %. CalculiX vs FV on hub maximum: −1.8 % to −2.2 % (−8.4 % at dx = 1 mm). (c) energy balance closed below 1e-11 on refinement cases.

Key numbers, 0.72 W per hub plus 85 %-efficiency buck loss (1.69 W total), 3 × 3 mm source, R_sink = 1 K/W, k × 1. TJ = T_sink + hub rise + 0.72 W × θJC 12 °C/W. All limits below are at 0.72 W/hub, not the 1.0 W/hub BGA-limit worst case (linear scaling ×1.389 would put the as-routed sink limits near 27 °C for TJ ≤ 125 °C and −1 °C for board ≤ 85 °C; not simulated):

| Configuration | hub rise over sink (K) | TJ at sink 25 / 60 / 85 / 125 °C | local board (85 °C rating) at sink 25 / 60 °C |
|---|---|---|---|
| 4 holes, no vias (as routed) | 62.0 | 96 / 131 / 156 / 196 | 87 / 122 |
| 4 holes, thermal vias | 39.5 | 73 / 108 / 133 / 173 | 65 / 100 |
| edge strip, vias | 20.7 | 54 / 89 / 114 / 154 | 46 / 81 |
| backside plate, vias | 12.2 | 46 / 81 / 106 / 146 | 37 / 72 |

- Max sink temperature for TJ ≤ 125 °C, R = 1 K/W, 0.72 W: as routed 54 °C; holes + vias 77 °C; edge + vias 96 °C; backside + vias 104 °C. For TJ ≤ 110 °C: 39 / 62 / 81 / 89 °C. For the board ≤ 85 °C: 23 / 45 / 64 / 73 °C.
- **Sensitivity:** k_eff × 0.5 / × 1 / × 2, 3 × 3 mm, no vias: 121 / 62 / 32 K rise. Largest single uncertainty.
- Sink resistance (no vias, 3 × 3, 0.72 W per hub plus buck loss): R 0.01 / 1 / 3 / 10 / 30 / 100 K/W gives rise 59 / 62 / 67 / 80 / 116 / 236 K.
- Radiation: with a 1 K/W sink, emissivity 0.8 lowers the hub by 9–12 K. With no conductive sink and radiation only at 25 °C environment, hub 109 °C (no vias) or 89 °C (vias) at emissivity 0.8.
- **thetaJA = 35 °C/W is invalid in vacuum.** It is a still-air convective figure. The conduction model gives 71 K junction-to-sink rise at R = 1 K/W, holes and no vias (about 98 K/W per hub with both hubs powered).
- 5 V distribution Joule heat: at 1.46 A, at most 0.07 W (about 4 % of the board total, 0.07/1.69 = 4.1 %), so it is left out. At 7 A through the drawn 2 mm tracks it is 1.1–1.5 W and is **not negligible**. The plane case assumes stitching vias that do not exist in the as-routed board.

Verdict: **as routed, the thermal design is not adequate.** A 62 K hub (board) rise — 71 K junction-to-sink including θJC — needs a sink at or below about 54 °C to hold TJ ≤ 125 °C, and about 23 °C to hold the board at ≤ 85 °C. Thermal vias plus a backside or edge cold plate help substantially. A 125 °C sink cannot be met by any layout or sink change in this model. These are design estimates, not a thermal qualification.

## 3. CAD: SolidCraft `.sc` census, parametric frame, STEP and STL (`sims/cad/`)

- **Census (all fetched branches, plus upstream `main` and `Blaze-CAD`):** zero STEP/STP/STL/IGES files. The `.sc` thruster files embed one 16.5 kB AP242 STEP blob. It is a 4.0 × 4.0 × 5.5 mm, 49 mm³ thruster part, **not the frame**; saved as `embedded_thruster_part_NOT_FRAME.step`.
- **`.sc` mesh decode** (`sc_mesh.py`, undocumented format, layout inferred and checked by record length): the main `StrongBoxDesign.sc` envelope is 504.8 × 504.8 × 609.6 mm. **304.8 mm in the `.sc` is the inner gap between corner columns, not the envelope** (100 + 304.8 + 100 = 504.8). The sources disagree: drawing 404 × 404 × 340.5 mm; README/brief 340.5 mm cube; `.sc` 504.8 × 504.8 × 609.6 mm (main) or 504.8 × 504.8 × 350.5 mm (Blaze-CAD, params only). None was silently chosen.
- **Parametric model** (CadQuery 2.8.0): 12 edge members, square tube, butt-jointed (no overlaps). Not modelled: welds, holes, notches, cross members, motor tube. Baseline is the 340.5 mm cube (README/brief; the drawing is 404 × 404 × 340.5 mm and is not modelled). The `.sc`-faithful model is `sc_main`. The brief's 304.8 mm cube is kept for comparison and matches no source envelope.
- **Export:** STEP (CadQuery default AP214) + STL for five cases. Each STEP re-imports as 12 valid solids with relative volume error below 1e-6.

| Case (101.6 mm section) | wall (mm) | frame mass (kg, 304L 7900 kg/m³) | Ixx (kg·m²) | Izz (kg·m²) |
|---|---|---|---|---|
| 340.5 cube (baseline) | 3.175 | 24.3 | 0.611 | 0.617 |
| 340.5 cube | 4.775 | 35.9 | 0.901 | 0.909 |
| 340.5 cube | 6.35 | 47.0 | 1.176 | 1.186 |
| 304.8 cube (brief) | 3.175 | 20.1 | 0.384 | 0.390 |
| `.sc` main 504.8 × 609.6 | 6.35 | 92.7 | 7.600 | 6.224 |

Mass reconciliation (frame tubes only):
- **13.9 kg (drawing): impossible** for any of these frames, even 3.175 mm wall with a 304L build of the drawn geometry (about 85 kg at a 10 mm wall, 57 kg even at 6.35 mm). The drawing lists both "Default" and 304L material.
- **27 kg (frame doc vehicle):** possible only with the 3.175 mm wall, 2.7 kg payload left. It must also hold 4 × 2.5 lb CO₂ (4.5 kg) plus bottles, motors and electronics, so it does not close.
- **50 kg (thruster doc):** leaves 25.7 / 14.1 / 3.0 kg for the 340.5 cube at the three walls (at 6.35 mm the 3.0 kg remainder cannot carry the CO2 alone, by the same test applied to the 27 kg case). It does not close for the `.sc` main frame at 6.35 mm. Mass and envelope must be frozen by the owner before any impact result is decision-grade.

## 4. Static 40 g and 100 mph stopping (`sims/impact/`)

**Method:** own 3-D Timoshenko beam-frame FEA (`frame_fea.py`), CalculiX 2.20 solid (C3D10, `solid_ccx.py`) for corner loads, hand calculations (`impact.py`). **No explicit dynamics, contact, plasticity or weld model was run.** OpenRadioss was not attempted.

Validation: cantilever tip, cantilever uniform and axial bar match analytic to below 1e-12. Subdivision: the face case settles within 0.4 % from n = 8 to 32. Reactions balance in every run. 432 static cases in `static_40g.csv`.

Beam, 50 kg at 101.6 mm section, 3.175 mm wall (load 19.6 kN):
- Face load: max von Mises 2.6 MPa (1.2 % of 215 MPa yield).
- Diagonal on one corner: 19.9 MPa, deflection 0.047 mm (9.3 %).
- Worst beam case overall: 47 MPa (22 %), 504.8 envelope, 3.175 mm wall, diagonal corner.

Solid cross-check (340.5 cube, 101.6 mm section, 50 kg, 3.175 mm wall):
- Face load: deflection 0.015 mm, p99 3.2 MPa.
- Corner load: deflection 0.95 mm (about 20 × the beam), p99.9 114 MPa. Thin-wall crumpling at the loaded corner. Peak stress at re-entrant corners is singular (up to about 450 MPa) and does not converge with mesh. Local yield at a sharp corner contact cannot be ruled out even at 40 g. Use the solid numbers for corner cases.
- Corner patch radius of 15 mm is an assumption.

Buckling and capacity (340.5 cube, 101.6 mm):
- Squash (one column / four columns): 269 / 1075 kN (3.175 mm wall); 398 / 1590 kN (4.775 mm); 520 / 2081 kN (6.35 mm).
- Euler buckling far exceeds yield. Local plate buckling stress 770 MPa (3.175 mm wall) also exceeds yield. Yield governs under static axial load.
- Plastic work (upper bound, 4 columns axial, 3 / 10 mm stroke): 3.2 / 10.7 kJ (3.175 mm); 4.8 / 15.9 kJ (4.775 mm); 6.2 / 20.8 kJ (6.35 mm). Bending (three-hinge, 4 members): 6.9 / 23.1 kJ (3.175 mm). These are optimistic.

Stopping at v = 44.704 m/s, symmetric pulses. Stroke needed for 40 g:
- Average: 2.55 m (114 ms).
- Half-sine peak: 4.00 m.
- Triangular peak: 5.09 m.

Other numbers:
- At 3 to 10 mm of frame stroke, the average force to stop 27 kg is 9.0 to 2.7 MN (10,000 to 34,000 g). The four-column squash capacity is 1.07 to 2.08 MN. The frame cannot do the stopping; the ground or a crush structure must.
- Kinetic energy at 44.7 m/s: 13.9 kJ (13.9 kg), 27 kJ (27 kg), 50 kJ (50 kg).
- Regolith bearing (assumed sensitivity, not lunar data): at 100 kPa and 27 kg, the stopping depth on a full face is 2.3 m at 44 g average. At 300 kPa it is 0.78 m at 131 g. At 1000 kPa it is 0.23 m at 438 g.
- PCB and mounts: board estimate about 51 g. Total mount load at 40 g: 20 N, or 5 N per mount. Crude strip model gives first mode about 220 Hz. No shock-response analysis.

**Verdict on 40 g:**
- **Can mean:** a quasi-static design load. Beam model ≤ 22 % of yield; the solid corner p99.9 is 114 MPa (53 % of yield) with local corner yield unresolved, so 'passes comfortably' applies to the beam bulk only.
- **Cannot mean:** the 100 mph impact. 40 g average requires 2.55 m of stroke, 4 to 7 times the vehicle size. No isolation or crush system providing that is designed.
- "Survives with 3–10 mm permanent bend" is **not demonstrated.** Anything that stops the vehicle within 0.23 m averages over 400 g, and electronics, bottles and welds have not been assessed at that level.

## Blockers and open items
1. **Wrapper SI discrepancy** (above). Not diagnosed.
2. **Mask parameters are assumptions** (Dk 3.5, 25 / 15 µm). The sweep mask values are extrapolated from three cases.
3. **Frame mass and envelope conflict** (drawing 13.9 kg; frame doc 27 kg; thruster doc 50 kg; `.sc` 504.8 mm envelope vs 340.5 mm drawing). The owner must freeze these before the impact work is decision-grade.
4. Thermal: k_eff uncertainty (×2 range on the hub rise), sink and TIM assumptions, and no cold plate designed.
5. No explicit impact dynamics, contact, weld, or regolith model was run.
6. Board not analysed for DRC/ERC, vias, or etch tolerance.

## Files
- `sims/README.md`: how to rerun, versions, limits.
- `sims/si/`, `sims/thermal/`, `sims/cad/`, `sims/impact/`: scripts, results (CSV, JSON, TXT), STEP/STL, per-directory `NOTES.md`.
- `sims/si/results/`: all 50 openEMS runs as JSON, mesh convergence, sweep, analytic reference, 2-D FV results, trimmed logs, wrapper S2P (`results/wrapper_s2p/`). The wrapper S4P files (about 650 kB each) are not committed.
