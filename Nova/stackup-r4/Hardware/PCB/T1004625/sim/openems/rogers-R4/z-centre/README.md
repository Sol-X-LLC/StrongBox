# Impedance centring, tolerance corners, crosstalk limit and R4B

Calculation and simulation only. Nothing was built or measured. Not ready for fabrication. The geometry precheck still FAILs.

| File | Content |
|---|---|
| `R4B.md` | working construction with top-to-In2 blind vias: rows, press sequence, impedance before and after, new widths |
| `FAB-NOTE-IMPEDANCE.md` | proposed controlled-impedance and thickness note |
| `CROSSTALK-LIMIT.md` | what the documents say about a crosstalk limit |
| `../../../../tools/r4_zcentre.py` + `.json` | applied to the board on this branch: necked and split stretches centred |
| `../../../../tools/r4b_widths.py` + `.json` | R4B pair widths; **not** applied to the board on this branch, apply after other copper transforms |

## Where the 3D excess was (before changing anything)
The uniform coupled lines read at or under 90 ohm in 3D (In2 85.6 median, masked outer 87.2), so the stackup widths were not re-centred on R4. The high readings (100.6 ohm at the J1 breakout, 102.6 ohm at the F.Cu to In2 via) come from local structures: 2D per segment gives 101 ohm for the 3.2 mm long 0.14/0.11 stretch after the J1 protection array, 124 ohm for the split 0.11 mm In2 legs after the via, and 130 ohm for the split escape at the multiplexer pads (left unchanged: breakout).

## What the transform changed on the board (R4)
| Item | Before | After |
|---|---|---|
| 0.14/0.11 stretches, 25.4 mm | 101.0 ohm | 0.17/0.10: 92.5 ohm |
| split escape legs, 217 mm | 0.10 to 0.15 mm wide; for example In2 124 ohm (2D) | widened in place: outer to at most 0.30 mm, In2 to at most 0.15 mm (109 ohm in 2D, about 90 in the 3D via window) |
| ERC / DRC / unconnected / parity, standard and all check types on | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| geometry precheck, unchanged config | 154 PASS / 108 FAIL / 65 UNMEASURED | 151 / 112 / 72 |
| geometry precheck with 2D rows solved for the new widths | - | 156 / 107 / 72 |
| 2D cascade, SuperSpeed channels over -10 dB return loss | 11 of 32, worst -7.31 dB | 4 of 32, worst -8.02 dB |
| same with legs up to 0.6 mm apart solved as routed | 9 of 32, worst -8.02 dB | 5 of 32, worst -8.43 dB |
| worst insertion loss at 2.5 GHz | 2.29 dB | 2.08 dB |
| worst intra-pair skew | 0.49 ps | 0.50 ps |

The default cascade models legs with no partner within 0.30 mm as isolated 0.10 mm traces, so part of the 11 to 4 improvement is that model changing class. The 9 to 5 row is the more careful reading. The extra FAIL lines of the unchanged-config precheck are widths without a solved row, plus USB 2.0 copper now at the target width, where the all-worst corner already failed.

Left as routed on purpose: 0.15/0.10 stretches (95.8 ohm, inside the window; widening them made the cascade worse); single legs with no partner within 0.6 mm (the cascade cannot see them); everything within 3 mm of a hub pad and 0.8 mm of a pair's own multiplexer pads.

## Tolerance corners on R4
No width inside the R4 construction brings all-worst (published tolerances) inside 81 to 99 ohm: outer spans are 29 to 35 ohm and inner 24 to 26 ohm against a window of 18 (`corners.json`). R6 does not either (outer 79.4 to 108.8, inner 78.9 to 103.2). A much wider outer pair (0.36/0.25) passes all-worst only with a tighter tolerance box, and does not fit the breakouts. Choice: root-sum-square is the design verdict, the all-worst row stays visible as FAIL, and the board maker holds the impedance on a coupon (`FAB-NOTE-IMPEDANCE.md`).

## 3D spot check
openEMS, open (PML) boundaries, 45 ohm lumped ports, port and continuity gates PASS on every row. Differential TDR at 50 ps rise, window 81 to 99 ohm. Cropped windows with PEC copper and no solder mask; on outer layers solder mask lowers the reading by about 2.0 ohm (measured in simulation on the uniform line). Files in `3d-spot/`. SIMULATED; nothing built or measured.

| Window (fine mesh) | before, min to max | after, min to max | with mask bias, after | verdict |
|---|---|---|---|---|
| J1 breakout, R4 | 88.8 to 100.6 | 89.2 to 97.5 | about 87.2 to 95.5 | FAIL -> PASS |
| F.Cu to In2 via, R4 | 87.3 to 102.0 | 83.8 to 94.7 | F.Cu end about 2 lower; In2 part unchanged | FAIL -> PASS |
| J1 breakout, R4B | - | 89.8 to 96.0 | about 87.8 to 94.0 | PASS |
| F.Cu to In2 blind via, R4B (**coarse mesh**) | - | 87.9 to 92.6 | about 2 lower on F.Cu | PASS (fine mesh not completed) |

The first version of this change widened the split In2 legs beside vias to 0.19 to 0.20 mm, chosen from the 2D solver. The 3D window then read 80.0 ohm, under the floor, so the rule was capped at 0.15 mm and re-solved. 2D over-reads short split legs; treat split-leg widths away from the two windows above as not checked in 3D. Outer-layer split legs other than in these windows are likewise 2D only.

Via window intra-pair skew after the change: 0.15 ps (R4, fine), 2.0 ps (R4B, coarse).
