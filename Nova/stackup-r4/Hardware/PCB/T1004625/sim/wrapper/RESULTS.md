# RESULTS — coupon validation of the Antmicro flow on the T1004625 stackups

> **NONCOMPLIANT / COMPARISON-ONLY:** every "final" (Isola 370HR FR-4) number below belongs to a board material
> the owner has rejected. The "stored" RO4003C/RO4450F rows are tool validation on an older Rogers stackup, **not**
> on construction R1 (rows sha256 37776ac2...). What transfers to Rogers, with verdicts: `TRANSFER-ROGERS.md`.

Evidence classes: **SIMULATED** = openEMS v0.37.0 through gerber2ems 61136c9 with the patches named per row;
**CALCULATED** = 2D cross-section solver (`../../stackup/solver/xs2d.py`) or closed form (`ref2d.py`);
**TOOL** = read from a design file. Nothing here is built or measured. Run date Dec 27 2026 (UTC).

Stackups:
- **final** = 8-layer Isola 370HR, 1.588 mm, `../../stackup/STACKUP.json` as it was then (that path now holds R1; status final then; sha256 of the STACKUP.json used
  838f7141...; the coupon generator's copy is `results/stackup-used-fr370.json`, sha256 ea23df6a...). Pair geometries from that file: outer layer
  0.14 mm trace / 0.11 mm gap on 0.127 mm prepreg, 43 um copper; In2 0.11 / 0.13 mm, 0.102 mm core to In1,
  0.245 mm prepreg to In3, 18 um copper.
- **stored** = the Rogers RO4003C / RO4450F stackup still inside the board file (`../../si-geometry.json`),
  superseded by the final one; kept because it is the case that exposes the plane-drop defect.

Coupons are generated boards (`coupon/make_sim_coupon.py`): one edge-coupled pair, 10 mm and 20 mm long, on
the outer layer (microstrip, "ms") and on In2 (stripline, "sl"), ground planes on the neighbouring layers,
45 ohm lumped ports (differential reference 90 ohm). They contain no part of the product routing, so no
board hash applies to them; the stackup file is their only design input.

How the numbers are extracted (`mixed_mode.py`): pair impedance from the 2-port of each line (uniform-line
formula); loss per cm and effective permittivity from the 10 mm and 20 mm lines together (eigenvalues of
T20 x inverse(T10)), which removes the port launch. Mesh 25 um in x/y unless stated.

## 1. Impedance and effective permittivity, lossless runs

| stackup | line | model (patches) | Zdiff 3D, 1 / 2.5 GHz, ohm (SIMULATED) | 2D cross-section of the same model, ohm (CALCULATED) | 3D vs 2D | eeff 3D / 2D | verdict |
|---|---|---|---|---|---|---|---|
| final | sl | zero-thickness copper (0001) | 99.7 to 100.6 | 99.58 | +0.1 to +1.0 % | 4.001 / 4.002 | PASS as a tool check; not the real line |
| final | sl | thick copper (0001+0004) | 90.8 to 91.5 | 88.81 | +2.3 to +3.0 % | 4.004 / 4.005 | PASS (within 3 % at 25 um mesh) |
| final | ms | zero-thickness copper (0001) | 112.0 to 112.9 | 115.2 | -2.0 to -2.8 % | 2.647 / 2.655 | PASS as a tool check; not the real line |
| final | ms | thick copper, no mask (0001+0004) | 99.4 to 99.8 | 97.12 (no mask) | +2.3 to +2.8 % | 2.352 / 2.327 | PASS for the no-mask cross-section |
| final | ms | real line with solder mask | not possible in this flow | 88.84 (20 um mask, Dk 3.5) | n/a | n/a / 2.779 | UNMEASURED in 3D: mask is not modelled |
| stored | sl | zero-thickness (0001) | 106.4 to 107.4 | 105.97 | +0.4 to +1.3 % | 3.533 / 3.533 | PASS as a tool check |
| stored | sl | thick copper (0001+0004) | 97.9 to 98.6 | 95.13 | +2.9 to +3.7 % | 3.532 / 3.531 | **FAIL** the 3 % tool gate on Z; eeff PASS |
| stored | ms | zero-thickness (0001) | 111.8 to 112.6 | 113.63 | -0.9 to -1.6 % | 2.418 / 2.423 | PASS as a tool check |
| stored | ms | thick copper, no mask (0001+0004) | 101.2 to 101.7 | 98.45 (no mask) | +2.7 to +3.3 % | 2.215 / 2.191 | **FAIL** the 3 % tool gate on Z (no-mask); eeff PASS |
| stored | ms | unpatched gerber2ems | no line: SDD21 -54 to -57 dB | 113.63 | n/a | n/a | FAIL: ground plane In1 dropped from the model |
| final | ms, sl | unpatched gerber2ems | same as zero-thickness rows within 0.01 ohm | | | | PASS by luck of the thickness values (see DECOMPILE.md section 5) |

Impedance ranges are the 1 and 2.5 GHz values; at 5 and 8 GHz the single-line extraction hits half-wave
singularities (for example 7.98 ohm) and is not used. Reading: the 3D model reproduces the 2D cross-section solve of
*the same cross-section* to within 4 % for the eight patched combinations; the two thick-copper Rogers lines
exceed the 3 % tool gate. The stored-stackup stripline here uses the 0.305 / 0.101 mm
dielectrics exactly as written in `si-geometry.json`, which is why its 2D value is 95.1 ohm and not the
90.1 ohm of the si-solver lane (that lane used a pressed prepreg of 0.084 mm).

What this does and does not confirm for the final stackup:
- In2 stripline pair: 3D 90.8 to 91.5 ohm against a 90 ohm +/-10 % target (81 to 99). PASS in simulation,
  scope: straight coupled line, ideal rectangular copper, nominal Dk, no weave, no etch taper.
- Outer pair: only the no-mask cross-section could be simulated in 3D (99.4 to 99.8 ohm). The masked line is
  88.8 ohm in the 2D cross-section solve. UNMEASURED in 3D; the 8 ohm mask term rests on the 2D solver alone.

## 2. Loss per cm at 2.5 and 5 GHz, final stackup

Closed form (CALCULATED, `ref2d.py`): dielectric = 8.686 pi f sqrt(eeff) q tan-delta / c; conductor = smooth
copper, Wheeler incremental inductance on the 2D solve, 1.72e-8 ohm m; no roughness.

| line (final, 370HR, comparison-only) | f GHz | dielectric, 3D thick copper | dielectric, closed form | conductor+dielectric, 3D sheet copper | closed form total, real cross-section |
|---|---|---|---|---|---|
| sl | 2.5 | 0.096 | 0.098 | 0.194 | 0.184 |
| sl | 5 | 0.199 | 0.196 | (sheet run is exact at 2.5 only) | 0.317 |
| ms (no mask) | 2.5 | 0.051 | 0.055 | 0.135 | 0.125 |
| ms (no mask) | 5 | 0.119 | 0.111 | (sheet run is exact at 2.5 only) | 0.217 |

Units dB/cm. SIMULATED (3D) and CALCULATED (closed form). Source: `results/summary.md`, `results/ref2d-fr370.json`.
No Rogers loss variant was run in 3D: Rogers loss is UNMEASURED in this flow (closed form only, `results/ref2d-ro4003.json`).

Reading:
- Dielectric loss (thick-copper model, conductivity fitted at the stated frequency) is within 2 % of the
  closed form for the stripline at the fit frequency. Away from the fit frequency it is wrong by the
  frequency ratio (the model's loss in dB/cm is flat with frequency), so use one run per frequency of interest.
- Conductor loss exists only on the zero-thickness sheet model, whose impedance is 9 to 15 ohm high; its
  loss reads 11 to 22 % above the smooth-copper closed form of the real cross-section at 2.5 GHz. No
  roughness in either. The stackup lane's own loss numbers (0.381 dB/in outer, 0.557 dB/in inner at 2.5 GHz,
  with roughness) are the ones to design to; this flow can only show that nothing is grossly different.
- No single run of this flow gives a trustworthy total insertion loss: thick copper has no conductor loss,
  sheet copper has the wrong impedance. The table adds the two separately simulated parts where it says "sum".

## 3. Convergence

Energy decay: every run in the tables ended at -60 dB or lower (column in `results/coupon_results.csv`,
per-case log data in `results/convergence.csv`). The unpatched stored-stackup microstrip stopped at the step
limit with only -13 dB, which is the signature of the dropped plane.

Mesh refinement, final stackup, thick copper (clean-room sandbox runs):

| line | 35 um | 25 um | 17.5 um | 2D same cross-section |
|---|---|---|---|---|
| sl Zdiff, 10 mm line, 1 GHz, ohm | 92.13 | 90.81 | 90.71 | 88.81 |
| ms Zdiff, 10 mm line, 1 GHz, ohm | 97.95 | 99.39 | 98.04 | 97.12 |
| sl eeff (two-length), 1 GHz | 4.002 | 4.003 | not available | 4.005 |
| ms eeff (two-length), 1 GHz | 2.354 | 2.352 | 2.330 | 2.327 |

Stripline is settled within 0.1 ohm from 25 to 17.5 um; its remaining +2.1 % is not a mesh effect of this range.
Microstrip is not monotonic: treat about 1.4 ohm as its mesh uncertainty. At 17.5 um the 20 mm stripline case was
cut off (-46 dB, sandbox stopped), so only the 10 mm line is reported. Files: `results/cleanroom/`.
This study is on the FR-4 coupons. **Rogers mesh convergence: UNMEASURED** (25 um only).

Clean-room reproduction: a second sandbox created from `kicad/kicad:10.0`, `install.sh` then
`run_coupons.sh`, gave the same impedance as the main sandbox to 0.01 ohm (for example stripline thick copper
90.81 / 91.04 ohm at 1 GHz in both; zero-thickness 99.724 / 100.031 against 99.724 / 100.030).

## 4. Real-board section

One pair window, J1_RX1, routing of PR #4 commit a26c121 with the 370HR stackup applied to a simulation copy
(sha256 20a020b4...). **Superseded routing and NONCOMPLIANT material: comparison-only.** Thick copper, 50 um mesh,
1.57 M cells, PLANE_CHECK=OK. Differential line value 94.4 / 95.4 ohm at 1 / 2.5 GHz, SDD21 -0.09 / -0.11 dB
(SIMULATED). Final energy was -31 dB against the -60 dB health criterion, so the verdict is **UNMEASURED**: the
numbers are indicative only. The 25 um solve was stopped unfinished. Files: `results/section/`.

## 5. Withdrawn runs (kept out of the tables)

- Thick-copper patch version 1 (in commit 41df8b4): microstrip lumped port crossed the extruded plane
  (+0.08 dB gain); after the port fix, inner copper still ate into the dielectric spacing and copper faces
  could fall off the mesh (stored-stackup stripline eeff 4.86, impossible).
- Version 2: a 6.5 mm air cell above the outer copper (final-stackup microstrip 60 ohm).
- Version 3 (commit a860844 and later) is the one in every table above.

## 6. Files in `results/`

`coupon_results.csv` (every variant, 1 / 2.5 / 5 / 8 GHz), `summary.md` (same at 2.5 and 5 GHz beside the 2D
and closed-form values), `convergence.csv` (cells, smallest cell, steps, final energy, speed per case),
`ref2d-*.json`, `stackup-used-*.json`, gzipped touchstone files of the 20 mm lines (`*_data_se.s4p.gz`,
`*_data_sdd.s2p.gz`), plots `fr370_ms.png`, `fr370_sl.png`, `ro4003_ms.png`, `ro4003_sl.png`, `cleanroom/`
(second-sandbox csv), `section/` (real-board section).
In file names `fr370` = final stackup, `ro4003` = stored stackup; variant `zfix` = zero-thickness copper,
`thick` = thick copper, `cond` / `loss2p5` = sheet conductor loss without / with dielectric loss.
