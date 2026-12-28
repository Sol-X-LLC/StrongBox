# Stackup as stored in the board file (class TOOL: read from the .kicad_pcb)

Board: `T1004625-Orin-Camera-Connection.kicad_pcb` sha256 `e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec`

| # | Layer | Type | Thickness mm | Material | Dk | Df |
|---|---|---|---|---|---|---|
| 1 | F.SilkS | Top Silk Screen | - | - | - | - |
| 2 | F.Mask | Top Solder Mask | 0.020 | LPI solder mask | 3.5 | 0.025 |
| 3 | F.Cu | copper | 0.065 | - | - | - |
| 4 | dielectric 1 | prepreg | 0.200 | RO4450F | 3.52 | 0.004 |
| 5 | In1.Cu | copper | 0.018 | - | - | - |
| 6 | dielectric 2 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| 7 | In2.Cu | copper | 0.040 | - | - | - |
| 8 | dielectric 3 | prepreg | 0.181 | RO4450F | 3.52 | 0.004 |
| 9 | In3.Cu | copper | 0.018 | - | - | - |
| 10 | dielectric 4 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| 11 | In4.Cu | copper | 0.018 | - | - | - |
| 12 | dielectric 5 | prepreg | 0.187 | RO4450F | 3.52 | 0.004 |
| 13 | In5.Cu | copper | 0.018 | - | - | - |
| 14 | dielectric 6 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| 15 | In6.Cu | copper | 0.018 | - | - | - |
| 16 | dielectric 7 | prepreg | 0.200 | RO4450F | 3.52 | 0.004 |
| 17 | B.Cu | copper | 0.043 | - | - | - |
| 18 | B.Mask | Bottom Solder Mask | 0.020 | LPI solder mask | 3.5 | 0.025 |
| 19 | B.SilkS | Bottom Silk Screen | - | - | - | - |

- Copper layers: 8
- Sum copper: 0.238 mm; sum dielectric: 1.378 mm; sum solder mask: 0.040 mm
- Sum copper + dielectric: 1.616 mm
- Sum with solder mask (what KiCad calls board thickness): 1.656 mm
- `(general (thickness ...))` in the board: 1.6555 mm
- Board property STACKUP: 8L Rogers RO4003C core + RO4450F bondply, construction R4B, 1.655 mm, two press cycles, top-to-In2 blind vias; WORKING, plating and pressed thickness ASSUMED
- Copper finish: ENIG; dielectric constraints: yes
- Thickness against requirement: stored stackup sums to 1.656 mm with solder mask (1.616 mm copper + dielectric): +0.056 mm (+3.47 %) from the 1.6 mm nominal, inside the +-10 % thickness tolerance (1.44..1.76 mm); it is NOT arithmetically 1.6 mm

## Comparison with STACKUP.json (status: working; name: 8L Rogers RO4003C core + RO4450F bondply, construction R4B: R4 materials with top-to-In2 blind vias, two press cycles)

- Layers compared: 17; STACKUP.json solved against board sha256 `None`
- 90-ohm geometry outer (F.Cu): width 0.28 mm, gap 0.19 mm, cross-section solves to 90.14 ohm differential (CALCULATED (2D quasi-static); VENDOR core and bondply figures carried from R4; ASSUMED plating, pressed thickness and press sequence)
- 90-ohm geometry inner (In2.Cu): width 0.135 mm, gap 0.15 mm, cross-section solves to 89.57 ohm differential (CALCULATED (2D quasi-static); VENDOR core and bondply figures carried from R4; ASSUMED plating, pressed thickness and press sequence)

## Checks

- PASS: 8 copper layers; stored stackup sums to 1.656 mm with solder mask (1.616 mm copper + dielectric): +0.056 mm (+3.47 %) from the 1.6 mm nominal, inside the +-10 % thickness tolerance (1.44..1.76 mm); it is NOT arithmetically 1.6 mm; (general (thickness)) equals the stackup sum; board stackup equals STACKUP.json

## Notes on construction R4B (two press cycles, blind vias from the top layer to In2)

```
# Construction R4B: R4 materials with top-to-In2 blind vias (working construction)

Calculation and simulation only. Nothing was built or measured. No board maker has confirmed any figure. Blind vias for the via-stub rule have been accepted, which makes this the working construction.

Rows file: `../../../../stackup/rogers-R4/STACKUP-ROGERS-R4B.json`, rows sha256 `22b3a37849be0a51f4186c0dd65acafa94619f5752eae43e2aec33abf3ea6e9d` (R4 was `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`).

## Rows that change against R4
| Row | R4 | R4B | Why (ASSUMED) |
|---|---|---|---|
| F.Cu | 0.043 (0.033 to 0.050) | 0.065 (0.055 to 0.075) | plated twice: sub-assembly vias, then through vias |
| In2.Cu | 0.018 (0.015 to 0.020) | 0.040 (0.030 to 0.050) | plated once, with the sub-assembly vias |
| Bondply In2 to In3 | 0.187 (0.147 to 0.223) | 0.1815 (0.1415 to 0.2175) | more In2 copper to fill |
| Board thickness, nominal | 1.617 | 1.655 | |
| Board thickness, root-sum-square | 1.524 to 1.702 | 1.562 to 1.741 | window 1.44 to 1.76: PASS |
| Board thickness, all-worst | 1.312 to 1.872 | 1.344 to 1.921 | window 1.44 to 1.76: **FAIL** |

## Press sequence
1. Press 1: top foil + 2 x RO4450F + core In1/In2 (RO4003C 0.203 mm). In1 is imaged before this press.
2. Drill 0.20 mm through the sub-assembly (about 0.48 mm), plate, fill and cap the vias, then image In2. F.Cu and In2 gain plating.
3. Press 2: sub-assembly + 2 x RO4450F + core In3/In4 + 2 x RO4450F + core In5/In6 + 2 x RO4450F + bottom foil.
4. Drill the through vias, plate (F.Cu and B.Cu gain plating), image F.Cu and B.Cu.

## What the second press cycle adds (engineering consequences)
- One extra lamination, and a drill, plate, fill and cap step on the sub-assembly before the second press.
- Registration: the sub-assembly is pressed twice and drilled twice, so layer-to-layer registration stacks one more operation. Not quantified; annular ring at the blind and through vias needs the maker's figure (UNMEASURED).
- Blind via: 0.526 mm deep at 0.20 mm drill, aspect ratio 2.63 to 1. Through vias: 1.655 / 0.20 = 8.3 to 1 (R4: 8.1), above the 7 to 1 reference already reported as a FAIL on R4.
- Thicker outer copper narrows the finest gap the maker can etch: with about 65 um copper the 0.09 to 0.10 mm gaps of the compact stretches need confirmation (UNMEASURED; no maker figure).
- Money and lead time: no public figure is cited here, so none is given. ASSUMED: more expensive and slower than one press cycle.
- Panel plating is assumed. Button plating on the via pads only would keep trace copper near R4 and change the table below; the maker's process decides.

## Widths: the R4 widths do not hold on R4B
F.Cu 0.30/0.17 reads 85.2 ohm and fails the root-sum-square corner; In2 0.16/0.125 reads 80.5 ohm, outside 81 to 99. B.Cu is unchanged. `tools/r4b_widths.py` + `.json` apply new widths at the **same pitch** (centre lines do not move):

| Layer | Old w/g | New w/g |
|---|---|---|
| F.Cu | 0.30/0.17 | 0.28/0.19 |
| F.Cu | 0.21/0.11 | 0.195/0.125 |
| F.Cu | 0.17/0.10 | 0.16/0.11 |
| In2 | 0.16/0.125 | 0.135/0.150 |
| In2 | 0.14/0.10 | 0.115/0.125 |

Apply it after every transform that adds or reshapes pair copper. Net-class widths and the In2 optimum rule are not changed by it.

## Impedance, ohm; limit 81 to 99 (published tolerances; CALCULATED 2D)
| Geometry (layer w/g) | R4 nom. | R4 RSS | R4 all-worst | R4B nom. | R4B RSS | R4B all-worst |
|---|---|---|---|---|---|---|
| F.Cu 0.3/0.17 | 89.2 | 83.5 to 96.9 | 76.6 to 108.8 | 85.2 | 79.7 to 92.6 | 72.9 to 103.9 |
| B.Cu 0.3/0.17 | 89.2 | 83.5 to 96.9 | 76.6 to 108.8 | 89.2 | 83.5 to 96.9 | 76.6 to 108.8 |
| In2.Cu 0.16/0.125 | 89.7 | 84.7 to 95.2 | 79.3 to 103.3 | 80.5 | 74.9 to 86.6 | 68.8 to 95.7 |
| F.Cu 0.21/0.11 | 89.8 | 82.9 to 100.7 | 75.6 to 114.7 | 83.9 | 77.0 to 94.4 | 70.0 to 107.7 |
| B.Cu 0.21/0.11 | 89.8 | 82.9 to 100.7 | 75.6 to 114.7 | 89.8 | 82.9 to 100.7 | 75.6 to 114.7 |
| F.Cu 0.17/0.1 | 92.5 | 84.5 to 105.4 | 77.0 to 121.0 | 85.7 | 77.8 to 98.0 | 70.5 to 112.7 |
| F.Cu 0.15/0.1 | 95.7 | 87.2 to 109.6 | 79.6 to 126.3 | 88.4 | 80.0 to 101.6 | 72.6 to 117.2 |
| In2.Cu 0.14/0.1 | 89.2 | 83.7 to 95.4 | 78.8 to 103.6 | 78.8 | 72.5 to 85.8 | 66.9 to 95.0 |
| In2.Cu 0.15/0.35 (split legs widened beside vias) | 108.6 | 102.4 to 114.8 | 94.5 to 125.5 | 100.2 | 93.8 to 106.5 | 85.3 to 118.1 |
| F.Cu 0.14/0.26 | 130.4 | 122.5 to 142.8 | 112.7 to 161.2 | 124.0 | 116.4 to 135.5 | 107.0 to 152.5 |
| In2.Cu 0.11/0.39 | 124.3 | 117.2 to 131.7 | 108.3 to 144.3 | 113.7 | 106.4 to 121.4 | 96.8 to 134.9 |

| Chosen on R4B | nom. | RSS | all-worst |
|---|---|---|---|
| F.Cu 0.28/0.19 | 90.1 | 84.4 to 97.7 | 77.4 to 109.4 |
| In2.Cu 0.135/0.15 | 89.6 | 83.5 to 96.3 | 76.9 to 106.3 |
| F.Cu 0.195/0.125 | 89.9 | 83.1 to 100.4 | 75.8 to 114.1 |
| In2.Cu 0.115/0.125 | 89.6 | 82.9 to 97.2 | 76.7 to 107.5 |
| F.Cu 0.16/0.11 | 90.5 | 82.7 to 102.8 | 75.2 to 117.9 |

The narrow-gap geometries F.Cu 0.195/0.125 and 0.16/0.11 (short compact stretches) fail the root-sum-square corner on R4B as their R4 forms did on R4: centred is the best they reach.

The split-leg row is a case where 2D and 3D disagree: the 2D figure assumes a long uniform line, the legs are a few millimetres beside a via, and the 3D window reads them well below 2D (see README). The 3D result is what set that width.

All-worst fails for every geometry, before and after. Root-sum-square is the design verdict; all-worst stays visible as FAIL.

## Fab note under R4B
The controlled-impedance note (`FAB-NOTE-IMPEDANCE.md`) applies with the R4B widths above, pressed bondply 0.200 mm (outer) and 0.1815 mm (In2 to In3), finished thickness 1.44 to 1.76 mm (all-worst 1.344 to 1.921 mm, so the thickness screen is needed).
```
