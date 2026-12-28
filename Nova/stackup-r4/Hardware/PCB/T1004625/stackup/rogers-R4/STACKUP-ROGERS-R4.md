# T1004625 Rogers R4 stackup (8 layers, 1.617 mm)

Rows and numbers **final**; construction **WORKING** (no fabricator has confirmed it). CALCULATED / SIMULATED (2D solvers), VENDOR (Rogers publications), ASSUMED (pressed thickness, finished copper, mask, etch, roughness), TOOL (board census). Nothing built or measured; not for fabrication. Any fabricator step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed).

Binding: rows_sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`, board sha256 `6fa12f9905a3bb4b31d2a673a94f8d1eb789d45a10c6bc81dfe1ab29ed6ec3ad`. R1 (stackup/rogers-R1) stays as the comparison. FR-4 is comparison-only.

## Layers

| Layer | Material | mm | Range mm | Dk | Df |
|---|---|---|---|---|---|
| F.Mask | LPI solder mask | 0.020 |  | 3.5 | 0.025 |
| F.Cu | copper | 0.043 |  |  |  |
| dielectric 1 | RO4450F | 0.200 | 0.164 to 0.236 | 3.52 | 0.004 |
| In1.Cu | copper | 0.018 |  |  |  |
| dielectric 2 | RO4003C | 0.203 | +-0.025 | 3.55 | 0.0027 |
| In2.Cu | copper | 0.018 |  |  |  |
| dielectric 3 | RO4450F | 0.187 | 0.147 to 0.223 | 3.52 | 0.004 |
| In3.Cu | copper | 0.018 |  |  |  |
| dielectric 4 | RO4003C | 0.203 | +-0.025 | 3.55 | 0.0027 |
| In4.Cu | copper | 0.018 |  |  |  |
| dielectric 5 | RO4450F | 0.187 | 0.147 to 0.223 | 3.52 | 0.004 |
| In5.Cu | copper | 0.018 |  |  |  |
| dielectric 6 | RO4003C | 0.203 | +-0.025 | 3.55 | 0.0027 |
| In6.Cu | copper | 0.018 |  |  |  |
| dielectric 7 | RO4450F | 0.200 | 0.164 to 0.236 | 3.52 | 0.004 |
| B.Cu | copper | 0.043 |  |  |  |
| B.Mask | LPI solder mask | 0.020 |  | 3.5 | 0.025 |

Thickness: nominal 1.617 mm (PASS), root-sum-square 1.524 to 1.702 (PASS), all-worst 1.312 to 1.872 (**FAIL** against 1.44 to 1.76).

## Impedance (90 ohm differential, window 81 to 99)

Outer F.Cu/B.Cu 0.30 / 0.17 mm; inner In2.Cu 0.16 / 0.125 mm (width / gap).

| Case | Nominal A / B / C | RSS | All-worst | RSS, fab-note box | All-worst, fab-note box |
|---|---|---|---|---|---|
| R4 outer, CU4000 | 89.36 / 89.46 / 88.92 at 1 um | 83.5 to 96.9 PASS | 76.6 to 108.8 FAIL | 85.4 to 93.8 PASS | 81.2 to 100.2 FAIL |
| R4 outer, LoPro | 90.59 / 90.69 / 90.45 at 2 um | 84.9 to 98.2 PASS | 78.1 to 109.9 FAIL | 86.7 to 95.0 PASS | 82.5 to 101.4 FAIL |
| R4 inner | 89.90 / 90.02 / 90.42 at 1 um | 84.7 to 95.2 PASS | 79.3 to 103.3 FAIL | 85.9 to 94.2 PASS | 82.6 to 100.9 FAIL |
| R6 outer | 89.51 / 89.61 / 89.64 at 2 um | 83.9 to 97.2 PASS | 79.4 to 108.8 FAIL | 84.6 to 94.8 PASS | 80.7 to 103.0 FAIL |
| R6 inner | 89.65 / 89.75 / 90.61 at 2 um | 84.3 to 94.9 PASS | 78.8 to 103.2 FAIL | 85.6 to 93.9 PASS | 82.3 to 100.6 FAIL |

RSS treats the two plies of an opening as independent (+/-0.0255 mm); with the plies added linearly (+/-0.036 mm) R4 gives outer 82.0 to 97.5, inner 83.9 to 95.3. Mask Dk 3.3 to 3.9 is in the box.
The fab-note box (dielectric +/-0.015, width +/-0.010 outer / +/-0.008 inner, outer copper 0.038 to 0.048, mask 0.010 to 0.025) is a PROPOSAL no fabricator has accepted.

## Tolerance drivers, R4, published box

| R4_outer: parameter | range | ohm at low | ohm at high |
|---|---|---|---|
| dielectric thickness | 0.164 to 0.236 | 83.2 | 93.7 |
| dielectric Dk | 3.42 to 3.62 | 90.1 | 88.3 |
| finished copper | 0.033 to 0.05 | 91.3 | 87.9 |
| mask thickness | 0 to 0.025 | 94.5 | 88.2 |
| mask Dk | 3.3 to 3.9 | 89.5 | 88.6 |
| etch trapezoid per side | 0 to 0.01 | 89.2 | 91.1 |
| etched width | 0.286 to 0.314 | 92.7 | 85.7 |

| R4_inner: parameter | range | ohm at low | ohm at high |
|---|---|---|---|
| pressed bondply | 0.147 to 0.223 | 86.1 | 91.6 |
| core thickness | 0.178 to 0.228 | 88.1 | 90.8 |
| core Dk | 3.33 to 3.55 | 91.0 | 89.7 |
| bondply Dk | 3.42 to 3.62 | 90.4 | 89.0 |
| inner copper | 0.015 to 0.02 | 91.2 | 88.7 |
| etch trapezoid per side | 0 to 0.005 | 89.7 | 91.7 |
| etched width | 0.149 to 0.171 | 94.0 | 85.5 |

Pressed-thickness sweep, ohm: outer {"0.164": 83.3, "0.1745": 85.25, "0.185": 87.02, "0.2": 89.29, "0.215": 91.29, "0.2255": 92.56, "0.236": 93.72}; inner {"0.147": 86.23, "0.1615": 87.76, "0.172": 88.69, "0.187": 89.82, "0.202": 90.74, "0.2125": 91.28, "0.223": 91.77}.

## One-ply geometries raised by an outside review (R1 outer dielectric)

| Width / gap on dielectric | Zdiff ohm | On the board? |
|---|---|---|
| 0.30 / 0.17 on 0.099 | 66.0 | no |
| 0.30 / 0.17 on 0.101 | 66.7 | no |
| 0.20 / 0.20 on 0.099 | 83.6 | no |
| 0.16 / 0.17 on 0.099 | 90.3 | no |
| 0.14 / 0.11 on 0.099 | 86.4 | yes (routed) |

## Delay and loss (Rq 2.0 um ASSUMED)

| Layers | ps/mm | 2.5 GHz dB/mm | 5 GHz dB/mm |
|---|---|---|---|
| R4 outer | 5.298 | 0.0082 | 0.0133 |
| R4 inner | 6.270 | 0.0129 | 0.0200 |

## Board census (before the re-route)

Pair copper by layer, mm: {"F.Cu": 2126.7, "In2.Cu": 1632.9, "B.Cu": 336.4}. In5: 0.000 (PASS). Pair vias 96. Longest unused barrel on R4 heights 1.095 mm, quarter wave about 36 GHz (pad capacitance ignored).

## Fabricator must confirm (none done)

- Pressed thickness of two RO4450F plies on this copper pattern, one press cycle
- Rogers technical-service review: more than six metal layers (PUB 92-005 p.2)
- Finished line width, outer copper and mask tolerances; layer registration; 0.20 mm drill in this thickness
- All only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed); no vendor has been contacted

## Alternative to offer: R6 core-cap

`STACKUP-ROGERS-R6.json`, rows_sha256 `10c261c6358085190581bc0c90a001f467e93bd9405d74ceba7f27ef9bf831e6`, 1.613 mm: four 0.203 mm cores, two-ply openings In1-In2, In3-In4, In5-In6. Same pair geometry. Its In3-In4 bondply sits between two planes (Rogers asks to be contacted).
