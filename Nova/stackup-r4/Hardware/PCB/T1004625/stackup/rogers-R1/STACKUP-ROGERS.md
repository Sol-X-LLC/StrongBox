# T1004625 Rogers R1 stackup (RO4003C core + RO4450F bondply, 8 layers, 1.620 mm)

Status: rows and numbers **final**; construction **WORKING** (no fabricator has confirmed it). Evidence: CALCULATED (2D field solvers), VENDOR (Rogers publications), ASSUMED (pressed thickness, finished copper, mask, etch, roughness), TOOL (board census). Nothing is built or measured; not for fabrication. Any fabricator step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed).

Binding: rows_sha256 `37776ac2fa7e7f9aa32cef0050eac3d958d2da029026a5e61ee4f959c6563144`, board sha256 `c9da2fddd85150ade3a7e0abc863361429e9cb727c751b863d53365cd0feb5f9` (PR #4 head bbe2880). FR-4 / Isola 370HR is comparison-only (kept in stackup/).

## Layers

| Layer | Type | Material | mm | Range mm | Dk | Df | Evidence |
|---|---|---|---|---|---|---|---|
| F.Mask | soldermask | LPI solder mask | 0.020 |  | 3.5 | 0.025 | ASSUMED |
| F.Cu | copper | copper | 0.043 | 0.033 to 0.050 |  |  | ASSUMED |
| dielectric 1 | prepreg | RO4450F | 0.099 | 0.081 to 0.117 | 3.52 | 0.004 | ASSUMED |
| In1.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 2 | core | RO4003C | 0.305 | +-0.025 | 3.55 | 0.0027 | VENDOR |
| In2.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 3 | prepreg | RO4450F | 0.086 | 0.064 to 0.104 | 3.52 | 0.004 | ASSUMED |
| In3.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 4 | core | RO4003C | 0.406 | +-0.038 | 3.55 | 0.0027 | VENDOR |
| In4.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 5 | prepreg | RO4450F | 0.086 | 0.064 to 0.104 | 3.52 | 0.004 | ASSUMED |
| In5.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 6 | core | RO4003C | 0.305 | +-0.025 | 3.55 | 0.0027 | VENDOR |
| In6.Cu | copper | copper | 0.018 |  |  |  | VENDOR |
| dielectric 7 | prepreg | RO4450F | 0.099 | 0.081 to 0.117 | 3.52 | 0.004 | ASSUMED |
| B.Cu | copper | copper | 0.043 | 0.033 to 0.050 |  |  | ASSUMED |
| B.Mask | soldermask | LPI solder mask | 0.020 |  | 3.5 | 0.025 | ASSUMED |

Thickness: nominal 1.620 mm; root-sum-square [1.547, 1.685]; all-worst [1.374, 1.816]; window 1.44 to 1.76 mm (all-worst is outside at both ends).

## Reference planes

| Signal layer | Nearest plane | Far plane | Pair copper on bbe2880 | Rule |
|---|---|---|---|---|
| F.Cu | In1 GND, 0.099 mm | none | 2130.1 mm | routed 0.14 / 0.11 |
| In2.Cu | In3 GND, 0.086 mm | In1 GND, 0.305 mm | 1627.6 mm | routed 0.11 / 0.13 |
| In5.Cu | In4 split POWER, 0.086 mm | In6 GND, 0.305 mm | 0.0 mm | R1-IN5: pairs forbidden |
| B.Cu | In6 GND, 0.099 mm | none | 336.4 mm | routed 0.14 / 0.11 |

Single-ended In5 nets (57 nets, 913.7 mm): 16 touch two or more In4 islands; 24 have a split or void under them (14.6 mm over no In4 copper, own-via antipads within 0.6 mm excluded). No owner limit; listed, not passed.

| In5 net | In5 mm | mm over no In4 copper | In4 islands under it |
|---|---|---|---|
| +3V3_A | 99.4 | 3.0 | +1V2_A +1V2_B +3V3_A +5V_A |
| +3V3_B | 90.5 | 1.2 | +1V2_B +3V3_B +5V_B |
| +5V_A | 72.3 | 0.6 | +1V2_A +3V3_A +5V_A |
| +5V_B | 66.8 | 0.3 | +1V2_B +3V3_B +5V_B |
| J1_SHIELD | 8.5 | 0.9 | +5V_A |
| J2_SHIELD | 8.6 | 1.0 | +5V_B |
| J3_SHIELD | 8.4 | 0.8 | +5V_A |
| J4_SHIELD | 8.5 | 0.8 | +5V_A |
| J5_SHIELD | 8.5 | 0.8 | +5V_A |
| J5_VBUSDET | 4.4 | 0.1 | +3V3_A +5V_A |
| J6_SHIELD | 8.4 | 0.8 | +5V_B |
| J7_ID_N | 20.9 | 0.4 | +1V2_B +3V3_B |
| J7_SHIELD | 8.6 | 0.8 | +5V_B |
| J7_VBUSDET | 5.1 | 0.1 | +3V3_B +5V_B |
| J8_PORT | 4.9 | 0.1 | +3V3_B +5V_B |
| J8_SHIELD | 8.5 | 0.7 | +5V_B |
| RET4 | 30.9 | 0.1 | +3V3_B +5V_B |
| STRAP_A_US_OVRCURR | 8.0 | 0.4 | +1V2_A +3V3_A |
| STRAP_B_DS4_PWREN | 7.8 | 0.4 | +1V2_B +3V3_B |
| STRAP_B_US_OVRCURR | 7.7 | 0.4 | +1V2_B +3V3_B |
| VBUS_J3 | 72.2 | 0.1 | +3V3_A +5V_A |
| VBUS_J4 | 17.8 | 0.6 | +1V2_A +3V3_A |
| VBUS_J6 | 67.0 | 0.2 | +3V3_B +5V_B |
| VBUS_J7 | 14.2 | 0.0 | +1V2_B +3V3_B |

## Differential impedance, routed geometry, nominal (target 90, window 81 to 99 ohm)

| Layers | A xs2d (mesh 2/1/0.5 um, extrapolated) | B fd2d | C atlc | Verdict nominal |
|---|---|---|---|---|
| F.Cu, B.Cu | 86.24/86.36/86.42, 86.47 | 86.57 | 86.97 at 2 um (+0.04 % vs solver A on the same pixel geometry), 85.94 at 1 um (-0.49 % vs solver A on the same pixel geometry) | PASS |
| In2.Cu | 90.51/90.67/90.75, 90.81 | 90.92 | 90.25 at 2 um (-0.45 % vs solver A on the same pixel geometry), 91.36 at 1 um (+0.76 % vs solver A on the same pixel geometry) | PASS |

A and B are separate codes from the same project; C is the independent third-party solver. Tolerance runs use a 2 um mesh (about 0.25 % below the extrapolated value). Pour beside pairs: none within 0.5 mm on all but 1.1 mm of F.Cu pair copper, so no coplanar correction.

## Tolerance: outer pairs

| Parameter (low / high) | ohm at low | ohm at high |
|---|---|---|
| pressed bondply h (ply 0.102+/-0.018, CU4000 foil): 0.081 / 0.117 | 80.4 | 90.6 |
| bondply Dk (3.52+/-0.05 at 10 GHz; 2.5 GHz unpublished): 3.42 / 3.62 | 87.0 | 85.5 |
| finished copper: 0.033 / 0.05 | 89.3 | 84.3 |
| mask thickness: 0 / 0.025 | 94.5 | 84.8 |
| etch trapezoid per side: 0 / 0.01 | 86.2 | 89.5 |
| etched width +-10 % (WORKING): 0.126 / 0.154 | 92.6 | 80.1 |
| root-sum-square, without width | 79.9 | 96.7 |
| all-worst, without width | 76.7 | 108.0 |
| root-sum-square, with width +-10 % | 77.4 | 98.4 |
| all-worst, with width +-10 % | 71.1 | 115.5 |

## Tolerance: inner pairs

| Parameter (low / high) | ohm at low | ohm at high |
|---|---|---|
| pressed bondply (ply 0.102+/-0.018 and fill): 0.064 / 0.104 | 81.5 | 95.5 |
| core thickness: 0.28 / 0.33 | 90.3 | 90.7 |
| core Dk 3.38+/-0.05 process to 3.55 design: 3.33 / 3.55 | 91.6 | 90.5 |
| bondply Dk (2.5 GHz unpublished): 3.42 / 3.62 | 91.3 | 89.7 |
| inner copper: 0.015 / 0.02 | 92.1 | 89.5 |
| etch trapezoid per side: 0 / 0.005 | 90.5 | 93.1 |
| etched width +-10 % (WORKING): 0.099 / 0.121 | 95.8 | 85.6 |
| root-sum-square, without width | 81.4 | 96.5 |
| all-worst, without width | 79.7 | 102.4 |
| root-sum-square, with width +-10 % | 80.1 | 98.6 |
| all-worst, with width +-10 % | 75.2 | 108.4 |

Pressed-thickness sweep, ohm: inner {"0.064": 81.64, "0.068": 83.59, "0.082": 89.31, "0.086": 90.67, "0.101": 94.99, "0.104": 95.72}; outer {"0.081": 80.51, "0.099": 86.36, "0.108": 88.7, "0.117": 90.73, "0.126": 92.5} (0.108 and 0.126 are the LoPro cases).

**Corner verdict: FAIL on both pair classes.** Nominal is inside the window; the stated corners are not. Outer low corner: 77.4 ohm root-sum-square, 71.1 all-worst (with width).

## Width trim OPTION for the routing owner (not applied)

| Layers | width / gap for 90 ohm at the same pitch |
|---|---|
| F.Cu, B.Cu | 0.1316 / 0.1184 mm (pitch 0.25) |
| In2.Cu | 0.1111 / 0.1289 mm (pitch 0.24) |

Trimmed outer (0.1316 / 0.1184): root-sum-square [83.37, 100.77] without width error, [81.13, 102.38] with; all-worst [74.74, 119.91]. It lifts the low corner inside the window and pushes the high corner out. The root-sum-square spread is wider than the 18 ohm window, so no single width passes every corner; tighter pressed thickness, mask and etch control from a fabricator would be needed. The inner pairs are already centred.

## Delay and loss

| Layers | delay ps/mm | 2.5 GHz dB/mm (dielectric + conductor) | 5 GHz dB/mm | Rq bracket 1.0 to 2.8 um at 2.5 / 5 GHz |
|---|---|---|---|---|
| F.Cu, B.Cu | 5.377 | 0.0135 (0.0026 + 0.0109) | 0.0214 | 0.0112-0.0140 / 0.0192-0.0218 |
| In2.Cu | 6.268 | 0.0169 (0.0014 + 0.0155) | 0.0259 | 0.0137-0.0177 / 0.0228-0.0265 |

Layer velocity difference 0.891 ps/mm. Roughness Rq 2.0 um is ASSUMED (Hammerstad). Dk has no dispersion model; core Df 0.0021 at 2.5 GHz, 0.0023 at 5 GHz (interpolated), bondply 0.004 (10 GHz value, ASSUMED). Conductor loss by Wheeler's rule.

## Via stubs (through vias on pair nets, 108 total)

| Transition | count | unused barrel mm | quarter-wave GHz (er 3.52) |
|---|---|---|---|
| F.Cu<->In2.Cu | 60 | 1.097 | 36 |
| F.Cu<->B.Cu | 36 | 0.000 | no stub |
| In2.Cu<->B.Cu | 12 | 0.465 | 86 |

The quarter-wave figure ignores pad and antipad capacitance, which lowers it.

## Fabricator must confirm (none done)

- Pressed thickness of one RO4450F ply over In2/In3 and In4/In5 and under the outer foil on this copper pattern
- Foil-bonded outers: CU4000 or CU4000 LoPro foil, and peel strength under connector pads
- Single-ply fill at about 750 psi with 0.036 mm facing copper
- Rogers technical-service review: more than six metal layers (PUB 92-005 p.2)
- Etched width tolerance on 0.11/0.14 mm lines, finished copper, mask product and thickness
- Layer registration, 0.20 mm drill in 1.62 mm (aspect 8.1), plating thickness
- Bondply shelf life (6 months from shipment) and stock
- All of the above only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed); R1 was selected without vendor contact

## Open owner decision

- Which PCB standard applies. Against ECSS-Q-ST-70-12C Rev.1 (reference only) R1 fails: two prepreg sheets per opening (R1 has 1), 0.100 mm designed dielectric (0.086/0.099), via aspect ratio <=7 (8.1).

Thermal, CTE, via fatigue and outgassing: lane rogers-thermal (bt100rg-thermal).

## Files

STACKUP-ROGERS.json; census.py + census.json; solve.py, atlc_run.py, trim_check.py, make_final.py and their results. solve.py needs xs2d.py, fd2d_ref.py, stack.py from ../solver. Sources: Rogers PUB 92-004, 92-005 and the RO4400 data sheet (hashes in the JSON rows).
