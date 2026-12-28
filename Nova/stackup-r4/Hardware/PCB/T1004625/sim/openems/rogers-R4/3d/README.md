# R4 3D signal-integrity runs (openEMS), board 982745b4

**These numbers are for a board whose geometry gates FAIL** (copper-width share, breakout corridor, via stub, thermal holes, tolerance corners). Everything here is simulation or calculation. Nothing was built or measured. Nothing here is a release to any vendor.

Board sha256 `982745b4e590ded95adc93630333e579daa2bf888bec6a39d7ae4eba553db2da`; stackup rows sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`.

## Method and limits
- Windows cut from the real board copper (`scripts/build_cases.py`: KiCad 10 polygons to CSXCAD), lumped 45 ohm ports, mixed-mode S from the port probes (`scripts/post.py`). These are custom windows, not gerber2ems slices.
- **Open boundaries:** PML_8 on all four sides of every window. A z face is PEC only where it sits on a solid ground plane (both z faces of the In2 uniform line, the lower face of the outer uniform lines) or behind the In1 plane (J1M floor); otherwise PML_8. Per-case faces are in `results/open/port_gate.json`. Ground copper and dielectric run into the PML margin; signal copper stops at the window.
- Port gate (`scripts/gate.py`): at 0.1 GHz every driven leg passes (above -0.5 dB) the near-end P to N coupling is below -20 dB, and no side face is PEC. All 13 quoted cases pass.
- **PEC copper: no conductor loss.** Dielectric loss only, at 2.5 GHz conductivity. Other signal nets are left out of each window.
- A window is a piece of a channel. No full-channel return loss or insertion loss is computed in 3D, and no eye or jitter.
- Solves stop at -40 dB residual energy (tested on one case: S changes by under 5e-5 up to 5 GHz compared with -50 dB).
- **Figure of record: CPU** (openEMS v0.37.0) for J1M, VIA, VIAN and the uniform lines. The GPU cross-check on the fine VIA case differs by 0.017 (linear S up to 2.5 GHz, tolerance 1e-3: FAIL), so CPU stands. **XT was solved on GPU only, one mesh**: indicative, not a figure of record.
- An earlier set of solves used a closed metal box. Those numbers are superseded and removed.

## Cases
| Case | What it covers |
|---|---|
| J1M | outer F.Cu SuperSpeed breakout J1_RX2 + J1_TX2 with solder mask; near- and far-end crosstalk |
| VIA / VIAN | inner In2 SuperSpeed pair USA_HTX, F.Cu to In2 via with / without its 1.052 mm unused barrel |
| XT | USB 2.0 pairs DS4 (driven) and DS5 on In2, 42 mm: the USB 2.0 pair case and the tightest pair-to-pair spacing |
| U_IN2, U_OUT, U_OUTM | uniform target-geometry lines, 12 mm (In2; F.Cu without and with mask) |

## Results (fine mesh unless noted)
| Case | SDD21 dB at 1.25 / 2.5 / 5 GHz | worst SDD11 dB to 2.5 / 5 GHz | Zdiff TDR min-max (median) ohm | delay ps | NEXT dB to 2.5 | FEXT dB to 2.5 |
|---|---|---|---|---|---|---|
| J1M | -0.040 / -0.099 / -0.122 | -17.3 / -15.7 | 88.8-100.6 (99.6) | 68.1 | -40.6 | -58.9 |
| VIA | -0.025 / -0.039 / -0.129 | -24.7 / -16.6 | 87.7-102.6 (98.3) | 92.7 | - | - |
| XT (coarse, GPU) | -0.286 / -0.592 / -2.269 | -16.2 / -16.2 | 82.9-98.4 (83.2) | 323 | -31.4 | -42.5 |
| U_IN2 | -0.020 / -0.026 / -0.042 | -27.7 / -22.5 | 85.2-90.2 (85.6) | 78.1 | - | - |
| U_OUT | -0.014 / -0.016 / -0.014 | -31.8 / -31.8 | 89.0-89.9 (89.2) | 63.2 | - | - |
| U_OUTM | -0.019 / -0.020 / -0.028 | -46.0 / -26.8 | 87.0-89.7 (87.2) | 65.5 | - | - |

XT also: NEXT -43.5 dB to 0.48 GHz. Inside this window the DS4 legs differ by about 39 ps (coarse), because `DS4_DP` takes a two-via 0.8 mm B.Cu jumper and `DS4_DM` takes its vias elsewhere. This is local to the cut; whole-channel USB 2.0 skew (SI-07) was not re-judged. The skew raises mode conversion and the window's insertion loss.

Delay per mm from the uniform lines (port effects not de-embedded): In2 6.50 ps/mm, F.Cu 5.27 (no mask), 5.46 (mask). 2D: 6.27 and 5.30.

## 2D to 3D
| Quantity | 2D (CALCULATED) | 3D (SIMULATED) |
|---|---|---|
| Zdiff F.Cu 0.30/0.17 uniform | 89.1 | 87.2 masked, 89.2 unmasked |
| Zdiff In2 0.16/0.125 uniform | 89.6 | 85.6 |
| Via piece return loss at 2.5 / 5 GHz, dB | -23.3 / -17.4 (target-width lines) | -24.7 / -16.6 (as-routed copper) |
| Via piece insertion loss at 2.5 GHz, dB | -0.152 (with conductor loss) | -0.039 (no conductor loss) |
| NEXT J1_RX2 to J1_TX2 to 2.5 GHz, dB | -45.1 | -40.6 |
| NEXT DS4 to DS5 to 0.48 GHz, dB | -40.2 | -43.5 (one mesh) |

## Requirement rows
Limits and limit sources are those of `../results/REQUIREMENTS-R4.md`. Every row binds to board 982745b4 and rows bf458058.

| ID | Before | After | Number and limit | Evidence |
|---|---|---|---|---|
| SI-01e impedance in 3D | UNMEASURED | **FAIL (marginal)** | J1 breakout max 100.6 ohm (masked), via transition max 102.6 ohm (no mask); limit 81-99. Uniform lines 85.2-90.2 pass | results/open/results.json |
| SI-04 loss at 5 GHz | UNMEASURED | UNMEASURED | no limit exists; 3D gives dielectric-only loss of pieces, not channel loss | results/open/results.json |
| SI-05 return loss | FAIL | FAIL (unchanged) | 11 of 32 channels above -10 dB (2D); full channels not solved in 3D | results/rl/rl_bound2.json |
| SI-08 delay | UNMEASURED | UNMEASURED | no limit; numbers above | results/open/results.json |
| SI-09a crosstalk (SuperSpeed) | PASS (working) | PASS (working) | 3D -40.6 dB, limit -34 dB (working) | results/open/results.json |
| SI-09b crosstalk (USB 2.0) | PASS (working, 2D) | PASS (working, 2D) | 3D -43.5 dB to 0.48 GHz agrees, one mesh, GPU only | results/open/results.json |
| SI-10 mesh convergence | UNMEASURED | UNMEASURED | limit loss <= 0.1 dB and Z <= 2 %. Met by J1M, VIA, VIAN, U_IN2, U_OUT, U_OUTM (largest 0.023 dB, 1.2 %). XT fine mesh not solved | results/open/results.json |
| SI-13 solder mask in 3D | UNMEASURED | **PASS (bias stated)** | uniform F.Cu: mask lowers Zdiff 2.0 ohm and adds 2.3 ps per 12 mm. VIA and XT have no F.Cu mask | results/open/results.json |
| SI-14 eye / jitter / BER | UNMEASURED | UNMEASURED | not computed; needs hardware | - |
| SI-15 coupon specification | UNMEASURED | **PASS (specification only)** | R4 coupon drawn; not built | ../../../../coupon/COUPON-SPEC.md |
| SI-16 via stub | FAIL | FAIL (unchanged) | 24 of 24 SuperSpeed vias over 0.38 mm | ../results/nominal/nets.json |

## Via stub: what 3D shows
Same VIA window with and without the unused barrel and the signal pads below In2 (CPU, open boundaries):

| | with stub (today) | stub removed |
|---|---|---|
| worst SDD11 to 2.5 GHz, dB | -24.7 | -16.7 |
| worst SDD11 to 5 GHz, dB | -16.6 | -12.8 |
| SDD21 at 5 GHz, dB | -0.129 | -0.266 |
| delay, ps | 92.7 | 85.5 |

**Removing the stub alone did not improve this transition.** The stub's capacitance partly offsets the inductance of the 0.11 mm neck that follows the via. A re-plan that removes stubs should bring that neck to the target width in the same change, and be re-solved. Both variants remain better than -10 dB. The 3D result by itself does not argue for removing the stub; the vendor layout rule (SI-16) still does. Limits: one window, one method, and the stub-free TDR had not returned to 90 ohm by the end of its time window (about 83 ohm), which is not explained.

## Candidate board 49fd5eef
The 3D inputs for J1M and VIA built from 49fd5eef are identical to those from 982745b4 (both meshes, display colours ignored), so those results carry over. The XT inputs differ (copper around the widened USB 2.0 pairs changed) and XT was **not** re-solved with open boundaries on 49fd5eef.

## Return loss and copper width (item 9)
No safe copper-only fix was found (`results/rl/`, 2D cascade, CALCULATED).

| Substitution on all 32 SuperSpeed channels | over -10 dB | worst dB |
|---|---|---|
| as routed | 11 | -7.31 |
| coupled off-target copper to target | 19 | -7.60 |
| uncoupled 0.10 mm copper to target | 1 | -9.83 |
| both | 8 | -8.70 |

Blockers per failing row:
| Row | Number | Limit | What unblocks it |
|---|---|---|---|
| SI-05 (11 channels) | -7.31 to -9.84 dB | -10 dB | shorter uncoupled escape legs (routing), and a measured or vendor mux/ESD model: mux + ESD alone is -7.71 dB |
| Breakout corridor J1-J8 | 0.600 mm | 0.95 mm | the necked breakout is kept by decision, so this stays FAIL |
| Breakout corridor U1/DS5, U2/DS8 | 0.600 / 0.602 mm | 0.625 mm | local re-placement |
| Via stubs | max 1.083 mm | 0.38 mm | re-plan (no back-drill) |
| Copper-width share | SS 62.8 %, USB 2.0 64.3 % | 100 % | follows from the corridor and escape legs |

## Reproduce
`build_cases.py <board> <STACKUP-ROGERS-R4.json> <out> coarse|fine`, solve each `leg.xml` with openEMS, then `post.py <solve dir> <meta dir> <out.json>` and `gate.py <dir with s_*.npz and meta/>`.
