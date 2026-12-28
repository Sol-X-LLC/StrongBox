# T1004625 stackup: Rogers RO4003C core + RO4450F bondply, 8 layers, construction R4

Status of STACKUP.json: **final** as a WORKING construction: no fabricator has confirmed it. Nothing built or measured.
Export classification (EAR 9A515 / ITAR) is unresolved, counsel owed: nothing goes to a fabricator before that.

- Board sha256: `982745b4e590ded95adc93630333e579daa2bf888bec6a39d7ae4eba553db2da`
- Layer rows sha256: `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`
- Sum with mask 1.617 mm; without mask 1.577 mm; window [1.44, 1.76] mm.
- Evidence class: CALCULATED (2D quasi-static field solvers); VENDOR (Rogers published core thickness, Dk, Df); ASSUMED (pressed bondply thickness, finished copper, mask, etch); nothing built or measured; WORKING construction, no fabricator has confirmed it

| Layer | Type | Thickness mm | Material | Dk | Df |
|---|---|---|---|---|---|
| F.Mask | soldermask | 0.020 | LPI solder mask | 3.5 | 0.025 |
| F.Cu | copper | 0.043 | - | - | - |
| dielectric 1 | prepreg | 0.200 | RO4450F | 3.52 | 0.004 |
| In1.Cu | copper | 0.018 | - | - | - |
| dielectric 2 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| In2.Cu | copper | 0.018 | - | - | - |
| dielectric 3 | prepreg | 0.187 | RO4450F | 3.52 | 0.004 |
| In3.Cu | copper | 0.018 | - | - | - |
| dielectric 4 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| In4.Cu | copper | 0.018 | - | - | - |
| dielectric 5 | prepreg | 0.187 | RO4450F | 3.52 | 0.004 |
| In5.Cu | copper | 0.018 | - | - | - |
| dielectric 6 | core | 0.203 | RO4003C | 3.55 | 0.0027 |
| In6.Cu | copper | 0.018 | - | - | - |
| dielectric 7 | prepreg | 0.200 | RO4450F | 3.52 | 0.004 |
| B.Cu | copper | 0.043 | - | - | - |
| B.Mask | soldermask | 0.020 | LPI solder mask | 3.5 | 0.025 |

## 90 ohm geometry (target width/gap, CALCULATED; other geometries on the board: pair-ladder.json and the review notes)

| Where | Width mm | Gap mm | Zdiff ohm | Window ohm |
|---|---|---|---|---|
| outer (F.Cu, B.Cu) | 0.3 | 0.17 | 89.4 | [81, 99] |
| inner (In2.Cu) | 0.16 | 0.125 | 89.9 | [81, 99] |

R4 pair geometry. NOT the routed geometry of any board before the re-route. Nominal and root-sum-square pass; the all-worst corner FAILS.

## Rules

- IN5: No differential pair copper on In5.Cu (about one opening from split power In4).
- CU: Signal layers 0.5 oz only.
- PAIR: Pairs F.Cu/B.Cu 0.30 / 0.17 mm, In2.Cu 0.16 / 0.125 mm width / gap; keep 0.6 mm from pair edge to any same-layer copper; solder mask over pairs never absent (0.010 to 0.025 mm).
- R4-FOIL: Outer foil: CU4000 (rows carry it). CU4000 LoPro adds about 0.009 mm and raises the outer pairs; changing foil needs a re-solve.

## Review findings

```
R4 review notes (rows bf458058...; CALCULATED from published figures and the stackup solve in stackup/rogers-R4/; not confirmed by any fabricator)
A. Construction: 8L Rogers RO4003C core + RO4450F bondply, construction R4: foil-bonded outers, one press cycle, three 0.203 mm cores, two RO4450F plies in every bondply opening. Bondply openings: 2 x RO4450F (0.187 mm); 2 x RO4450F (0.200 mm). Cores: 0.203 / 0.203 / 0.203 mm RO4003C.
B. Finished thickness: 1.617 mm with mask against 1.44..1.76 mm. Root-sum-square 1.524..1.702 mm; all-worst 1.312..1.872 mm: FAIL.
C. Impedance of the target geometries, nominal: outer 89.4, inner 89.9 ohm, inside 81..99. Published-tolerance corners: root-sum-square outer 83.54..96.93 (PASS), inner 84.65..95.17 (PASS); all-worst outer 76.62..108.76 (FAIL), inner 79.29..103.35 (FAIL). With the proposed fab-note tolerances: all-worst outer 81.25..100.2 (FAIL), inner 82.56..100.87 (FAIL).
D. The board also carries compact and necked pair stretches (not the target geometry): Pair copper (TOOL, r4-fix-census.json, counted per leg): 4130 leg-mm on 72 pairs; 61.6 % of ALL pair copper is at the target width and gap (67.7 % of the coupled part alone); 800 leg-mm (19.4 %) is in no in-band geometry (close necks, loose stretches, uncoupled fan-out). Solved nominal impedance per geometry (CALCULATED, stackup/pair-ladder.json, rows bf458058...): outer target 0.3 / 0.17 mm = 89.06 ohm; compact 0.21 / 0.11 mm = 89.53 ohm; compact 0.15 / 0.1 mm = 95.39 ohm; compact 0.145 / 0.1 mm = 96.25 ohm; outer neck 0.14 / 0.11 mm = 100.68 ohm; inner target 0.16 / 0.125 mm = 89.38 ohm; inner neck 0.11 / 0.13 mm = 103.27 ohm. Window 81..99 ohm. Outside the window at nominal: 0.14 / 0.11 mm = 100.68 ohm, 0.11 / 0.13 mm = 103.27 ohm. Tolerance corners are solved for the target geometries only (all-worst corner FAILS); for the compact and neck geometries they are UNMEASURED.
E. Rules of the construction: IN5: No differential pair copper on In5.Cu (about one opening from split power In4). CU: Signal layers 0.5 oz only. PAIR: Pairs F.Cu/B.Cu 0.30 / 0.17 mm, In2.Cu 0.16 / 0.125 mm width / gap; keep 0.6 mm from pair edge to any same-layer copper; solder mask over pairs never absent (0.010 to 0.025 mm). R4-FOIL: Outer foil: CU4000 (rows carry it). CU4000 LoPro adds about 0.009 mm and raises the outer pairs; changing foil needs a re-solve.
F. WORKING construction, not a release. Owed before any fabrication step, and only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed): Pressed thickness of two RO4450F plies on this copper pattern, one press cycle; Rogers technical-service review: more than six metal layers (PUB 92-005 p.2); Finished line width, outer copper and mask tolerances; layer registration; 0.20 mm drill in this thickness; All only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed); no vendor has been contacted.
G. Via aspect ratio 8.1 (1.617 mm / 0.20 mm drill) against 7 in ECSS-Q-ST-70-12C Rev.1 (a reference, not an imposed standard): open owner decision.
H. Alternative on file, not applied: R6 (STACKUP-ROGERS-R6.json; same pair geometry; puts every pad and both outer pair layers on RO4003C core; offer to a fabricator).
```

## Comparison only

The Isola 370HR FR-4 set of the previous pass is NONCOMPLIANT / COMPARISON-ONLY: `comparison-370HR/`.
Files still beside this one other than STACKUP.json, STACKUP.md, apply_stackup.py pair-ladder.json, rogers-R1/ and rogers-R4/ belong to that FR-4 pass.
