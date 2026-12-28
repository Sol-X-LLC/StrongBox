# T1004625 stackup: 8 layers, 1.6 mm, high-Tg FR-4 (Isola 370HR)

> **NONCOMPLIANT / COMPARISON-ONLY: the owner requires Rogers RO4003C core + RO4450F prepreg/bondply for the flight-intended board (owner correction Dec 26 2026 8:27 PM PT). The Isola 370HR FR-4 stackup in this board file and every material-dependent result (impedance, loss, skew in ps, thermal conductivity, cost, via-fatigue) is a comparison study, not the selected final stackup. Do not fabricate from this package.**
>
> (Banner added by the packaging lane on 27 Dec 2026. The body below is unchanged and reads "final" in the sense of the comparison study only.)

Status: **final**. Evidence classes: CALCULATED (2D field solvers, arithmetic), VENDOR (datasheets, dated), TOOL (KiCad 10.0.9 rule check, board geometry). Nothing is built or measured; pressed thicknesses and impedance need a fabricator's confirmation and a coupon. Not fab-ready. Any fabricator step is subject to export classification (EAR 9A515 / ITAR), which is unresolved and owed by counsel. (cross-section) [C2]

Board the solve was made against: sha256 `23ebad30...` (PR #4 head 2bca242). Board with this stackup applied: sha256 `33113b48...`. Copper is identical in both; only the stackup block, thickness and STACKUP property differ.

## 1. In plain words

- The board was drawn on an all-Rogers microwave laminate. For 5 Gbit/s USB over at most 130 mm that buys about 0.2 dB per inch and costs roughly 4.5 to 12 times more per bare board. This stackup uses ordinary high-temperature FR-4 (Isola 370HR, glass transition 180 C), which all three fabricators already shortlisted in `fab-rfq/` either stock or build on.
- No trace was moved. The dielectric thicknesses were chosen so the widths and gaps already routed still solve to 90 ohm within tolerance: 88.8 ohm on the outer layers and 88.8 ohm on the inner layers (cross-section, three solvers within 1 %). [C2]
- The thin dielectric now sits between each inner signal layer and the solid ground plane beside it. In5 used to sit 0.1 mm from the split power layer; it now sits 0.1 mm from solid ground and 0.245 mm from the power layer.
- What gets worse: loss rises (worst SuperSpeed channel estimated -2.20 dB at 2.5 GHz, was -1.67), signals travel slower on inner layers so pairs whose two legs are on different layers gain skew (worst USB2 pair 44 to 67 ps), and the laminate conducts heat less well (0.4 against 0.71 W/m.K).

## 2. The stackup

| # | Layer | Function | Material / construction | Dk / Df (2 GHz) | Thickness mm |
|---|---|---|---|---|---|
| | F.Mask | solder mask | LPI solder mask (ASSUMED) | 3.50 / 0.025 | 0.020 |
| L1 | F.Cu | signal + components: SuperSpeed/USB2 pairs as masked microstrip over In1 | copper, 0.5 oz (17.5 um) foil + ~25 um plating = 43 um finished nominal (33-50) | | 0.043 |
| | dielectric 1 | prepreg | Isola 370HR 1 x 2116, 56 % resin; table 0.130 mm; 0.127 after fill of the In1 plane | 4.04 / 0.021 | 0.127 |
| L2 | In1.Cu | GND plane, solid: reference for F.Cu; NEAR reference (0.102 mm) for In2 | copper, 0.5 oz | | 0.018 |
| | dielectric 2 | core | Isola 370HR 0.004 in core, 1 x 106 + 1 x 1080, 60 % resin; In2 traces sit on this core | 3.97 / 0.022 | 0.102 |
| L3 | In2.Cu | signal: SuperSpeed/USB2 pairs as offset stripline (near In1 GND, far In3 GND) | copper, 0.5 oz | | 0.018 |
| | dielectric 3 | prepreg | Isola 370HR 2 x 2116, 56 % resin; table 2 x 0.130 mm; 0.245 = In2 trace top to In3 plane after resin fill | 4.04 / 0.021 | 0.245 |
| L4 | In3.Cu | GND plane, solid: far reference for In2; return plane for the In4 power islands | copper, 0.5 oz | | 0.018 |
| | dielectric 4 | core | Isola 370HR 0.016 in core, 2 x 7628, 46 % resin | 4.25 / 0.019 | 0.406 |
| L5 | In4.Cu | POWER, split islands (+5V/+3V3/+1V2 A/B): now the FAR plane (0.245 mm) for In5, never its near reference | copper, 0.5 oz | | 0.018 |
| | dielectric 5 | prepreg | Isola 370HR 2 x 2116, 56 % resin; as dielectric 3 | 4.04 / 0.021 | 0.245 |
| L6 | In5.Cu | signal: USB2/SuperSpeed pairs as offset stripline (near In6 GND 0.102 mm, far In4 POWER 0.245 mm) | copper, 0.5 oz | | 0.018 |
| | dielectric 6 | core | Isola 370HR 0.004 in core, 1 x 106 + 1 x 1080, 60 % resin; In5 traces sit on this core | 3.97 / 0.022 | 0.102 |
| L7 | In6.Cu | GND plane, solid: reference for B.Cu; NEAR reference (0.102 mm) for In5 | copper, 0.5 oz | | 0.018 |
| | dielectric 7 | prepreg | Isola 370HR 1 x 2116, 56 % resin; as dielectric 1 | 4.04 / 0.021 | 0.127 |
| L8 | B.Cu | signal + components: SuperSpeed/USB2 pairs as masked microstrip over In6 | copper, 0.5 oz foil + plating, 43 um finished nominal | | 0.043 |
| | B.Mask | solder mask | LPI solder mask (ASSUMED) | 3.50 / 0.025 | 0.020 |

**Thickness sum (explicit):**

- copper: 0.043 + 0.018 + 0.018 + 0.018 + 0.018 + 0.018 + 0.018 + 0.043 = **0.194 mm**
- dielectric: 0.127 + 0.102 + 0.245 + 0.406 + 0.245 + 0.102 + 0.127 = **1.354 mm**
- solder mask: 0.020 + 0.020 = **0.040 mm**
- total over mask: 0.194 + 1.354 + 0.040 = **1.588 mm** (-0.7 % from 1.600). Without mask: 1.548 mm.
- allowed: 1.6 mm +/-10 % = 1.440 to 1.760 mm. Worst case if every dielectric is +10 % or -10 % together and outer copper is 0.050 / 0.033: 1.737 / 1.433 mm, inside the window.
- KiCad `(general (thickness ...))` is set to 1.588, the sum KiCad itself computes from the stackup rows (mask included).

Build: one lamination cycle, foil-laminated outer layers, three cores (0.102 / 0.406 / 0.102 mm, each 0.5 oz both sides) and four prepreg openings. It is symmetric about the centre of the 0.406 mm core in thickness, material, glass style and copper weight. Copper balance is not symmetric in pattern: In3 is a solid plane and In4 is split islands (warp risk is the fabricator's to review).
Thickness convention: rows sum to the total. A prepreg row is the pressed distance from the top of the embedded traces (or plane surface) to the next copper; Isola's table values (0.130 mm per 2116 ply at 56 % resin) are reduced for resin that flows into the copper pattern.

### Layer functions and reference planes

| Pair layer | Type | Nearest plane (distance) | Other plane (distance) |
|---|---|---|---|
| F.Cu | microstrip | In1 GND, solid (0.127 mm) | none |
| In2.Cu | offset stripline | In1 GND, solid (0.102 mm core) | In3 GND, solid (0.245 mm) |
| In5.Cu | offset stripline | In6 GND, solid (0.102 mm core) | In4 POWER, split (0.245 mm) |
| B.Cu | microstrip | In6 GND, solid (0.127 mm) | none |

Every SuperSpeed and USB2 pair layer now has a solid ground plane as its adjacent, nearest reference. Layer functions are unchanged from the routed board (no net moved layer), so no zone or via changes are needed.

## 3. Audit of the stackup the board carried (8L RO4003C / RO4450F)

| Question | Finding | Class |
|---|---|---|
| Thickness sum | copper 2 x 0.035 + 6 x 0.018 = 0.178; dielectric 2 x 0.102 + 2 x 0.305 + 2 x 0.101 + 0.406 = 1.422; total **1.600 mm without mask**, 1.620 with the 2 x 0.010 mask rows in the file. With 0.043 finished outer copper and 0.020 mask: about 1.656 mm (+3.5 %). Inside 1.6 +/-10 %. | CALCULATED |
| Are the cores real? | Yes. RO4003C is sold in 0.008 / 0.012 / 0.016 / 0.020 / 0.032 / 0.060 in; 0.305 and 0.406 mm are the 0.012 and 0.016 in cores. | VENDOR (Rogers RO4000 data sheet) |
| Is the bondply real? | Partly. RO4450F exists in one thickness only: each ply bonds to 0.004 in (0.101 mm), so one-ply openings are the only way to get 0.10 mm and nothing between 0.10 and 0.20 mm is available for tuning. One ply fills at most 0.0018 in (46 um) of total copper; the In2/In3 and In4/In5 openings carry 36 um, inside the limit. | VENDOR (Rogers RO4400 fabrication guidelines) |
| 0.084 mm above the inner traces | The earlier solve took "ply minus copper" (0.102 - 0.018). RO4450F is a high-fill, low-flow bondply; the real spacing depends on copper density and is not 0.084 by rule. The inner 90 ohm figure rested on that assumption. | CALCULATED / ASSUMED (cross-section) [C2] |
| Foil-laminated outer layers | Allowed by Rogers, with its own CU4000 / CU4000 LoPro foil recommended. That is a special-order foil, not the fabricator's stock foil. | VENDOR |
| All-Rogers 8-layer | Buildable in principle, but a niche build: laminate about 7 to 12 times FR-4 per panel, bondply with a 6-month shelf life, and RO4003C carries no UL 94 V-0 rating (its data sheet lists flammability "N/A"; RO4350B is the V-0 grade). | VENDOR |
| Reference planes | In5 pairs sat 0.101 mm from the split In4 power layer and 0.305 mm from ground: 233 mm of pair copper on In5, of which 152 mm over +3V3, 66 mm over +5V islands (defect-hunt lane, board 23ebad30). | TOOL |
| Cost | No public price exists for this construction; `fab-rfq/cost-leadtime.md` had every cost cell UNMEASURED. Estimated 4.5 to 12 times a high-Tg FR-4 board (section 8). | CALCULATED estimate |

Verdict: buildable as drawn only as a special-material order with one fixed bondply thickness and an unverified inner spacing; it is not the cost-effective choice for 5 Gbit/s.

## 4. Materials compared

Full table with one source URL per value: `materials-comparison.csv` (12 materials, 28 columns), construction tables `constructions.csv` (195 rows), source list `MATERIALS-SOURCES.md`. Values marked UNVERIFIED there were not confirmed from a fetched page.

| Material | Dk / Df near 2 GHz | Tg C | Td C | z-CTE below / above Tg ppm/C | 50-260 C % | Moisture % | NASA outgassing TML / CVCM % | Loss on the routed pairs at 2.5 GHz, outer / inner dB/inch |
|---|---|---|---|---|---|---|---|---|
| RO4003C + RO4450F (current) | 3.55 design / 0.0021; bondply 3.52 / 0.004 (10 GHz) | >280 | 425 / 390 | 46 / none | about 1.0 (calc.) | 0.06 / 0.09 | 0.06 / 0.00 (NASA GSC24339); bondply 0.37 / 0.05 (Rogers) | 0.23 / 0.33 |
| **Isola 370HR (chosen)** | 4.04 / 0.021 | 180 | 340 | 45 / 230 | 2.8 | 0.15 | UNMEASURED (no entry) | 0.38 / 0.56 |
| Isola 185HR | 4.01 / 0.020 | 180 | 340 | 40 / 220 | 2.7 | 0.15 | UNMEASURED | 0.37 / 0.54 |
| ITEQ IT-180A | 4.3 / 0.015 | 175 | 345 | 45 / 210 | 2.7 | 0.12 | UNMEASURED | 0.34 / 0.50 |
| Shengyi S1000-2M | 4.6 / 0.018 (1 GHz) | 175-180 | 355 | 41 / 208 | 2.4 | 0.08 | UNMEASURED | 0.38 / 0.56 |
| Isola FR408HR | 3.68 / 0.0092 | 190 | 360 | 55 / 230 | 2.8 | 0.06 | UNMEASURED | 0.27 / 0.40 |
| Isola I-Speed | 3.64 / 0.0059 | 180 | 360 | 45 / 230 | 2.5 | 0.06 | UNMEASURED | 0.24 / 0.36 |
| TUC TU-872 SLK | 3.9 / 0.008 (5 GHz) | 200 | 340 | not published | 2.3 | 0.13 | UNMEASURED | 0.27 / 0.40 |
| Panasonic Megtron 4 | 3.8 / 0.005 (1 GHz) | 176 | 360 | 35 / 265 | not published | 0.14 | UNMEASURED | 0.24 / 0.36 |
| Panasonic Megtron 6 | 3.62 / 0.0046 (13 GHz) | 185 | unverified | 45 / 260 | not published | unverified | UNMEASURED | 0.23 / 0.35 |
| Arlon 85N polyimide | 4.39 / 0.008 (1 MHz) | 250 | >407 | 50 / not captured | 1.2 | 0.20 | 0.78 / 0.01 (NASA GSC22315) | 0.28 / 0.42 |

Loss column: CALCULATED for the routed geometry (0.14 / 0.11 mm outer, 0.11 / 0.13 mm inner). Conductor loss from Wheeler's incremental-inductance rule on the field solve (smooth copper: outer 0.146, inner 0.218 dB/inch) times a Hammerstad roughness factor of 1.43 for 1.0 um RMS roughness (ASSUMED); dielectric loss from the data-sheet Df. Vias, connectors, ESD parts and glass-weave effects are not in it. Conductor loss in these narrow traces is the larger part, and no laminate changes it.

Other columns of the brief, same for all the FR-4 class materials: CAF resistance is a data-sheet claim only ("CAF resistant"; IT-180A states a pass to IPC-TM-650 2.6.25) with no test on this design's 0.2 mm drill at 0.4 mm and 0.5 mm pitch: UNMEASURED. UL maximum in-use temperature is published for 370HR and TU-872 SLK only (130 C). Fabricator availability: Sierra Circuits lists 370HR, FR408HR, Megtron, Rogers RO4000 and Arlon 85NT; PNC names 370HR as its standard high-Tg laminate plus Megtron 6, Rogers and polyimide; AdvancedPCB publishes no laminate list. None of the three lists S1000-2M, IT-180A or I-Speed (public pages read 2026-12-27; no vendor was contacted). [C5]

### Is Rogers needed for USB 3 Gen 1?

| Requirement | Limit and source | Result | Verdict |
|---|---|---|---|
| Insertion loss of the on-board SuperSpeed channel at 2.5 GHz, board 23ebad30, 370HR stackup | 10 dB host-side PCB allocation; 2.5 dB device-side allocation (USB-IF channel loss budget as quoted in Glenair AN0001 section 4.2; the USB 3.2 specification section 6 itself was not read: UNVERIFIED first-hand) | worst channel DS3_HRX (64.8 mm): 2.20 dB estimated = 1.67 dB simulated on Rogers (Sonnet lane cascade) + 0.53 dB added dielectric loss (CALCULATED). All 48 SuperSpeed channels are at or under this. | PASS against 10 dB; PASS against 2.5 dB with 0.3 dB margin, on a cross-section and cascade estimate. Not an S-parameter result on this stackup: the openEMS lane owns that. [C5] |

Rogers saves 0.53 dB on the worst channel. TI SLLA656 Table 2-1 gives 0.5 dB per inch for FR-4 at 2.5 GHz, which agrees with the 0.56 dB per inch calculated here for the inner layers. Rogers is not needed for loss. If more margin is wanted later, FR408HR (Df 0.0092) recovers about 60 % of the difference at a fraction of the Rogers cost; its lower Dk would need the thicknesses re-solved.

## 5. Impedance of the routed geometry on this stackup (cross-section) [C2]

Cross-section results at 2.5 GHz. Target 90 ohm +/-10 % (81 to 99). Primary solver `solver/xs2d.py` (2D finite volume, full cross-section, written by the Fable SI-solver lane and reused with attribution), second method `solver/fd2d_ref.py` (the repository's own 2D finite-difference solver, different author and formulation), third `atlc` 4.6.1. Validation of the primary solver against the exact zero-thickness coupled-stripline solution: -0.73 % and -0.69 % (1 um-class mesh). [C2]

| Layers | Structure | w / gap mm | xs2d 2 / 1 / 0.5 um, extrapolated | fd2d 2 / 1 / 0.5 um | atlc | Zcommon | eps_eff (odd) | Delay ps/mm | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| F.Cu, B.Cu | masked microstrip, h 0.127, t 0.043, mask 0.020 | 0.14 / 0.11 | 88.61 / 88.73 / 88.79, **88.84** | 88.76 / 88.87 / 88.92 | 89.3 / 88.3 (2 / 1 um) | 36.2 | 2.78 | 5.562 | PASS (-1.3 % from 90) |
| In2.Cu, In5.Cu | offset stripline on the 0.102 core, 0.245 to the far plane, t 0.018 | 0.11 / 0.13 | 88.53 / 88.70 / 88.76, **88.81** | 88.68 / 88.83 / 88.89 | 90.0 / 89.4 (2 / 1 um) | 28.6 | 4.00 | 6.675 | PASS (-1.3 % from 90) |

Geometry that solves to exactly 90 ohm at the same pitch: outer 0.137 / 0.113 mm, inner 0.107 / 0.133 mm, that is 3 um narrower than routed, well inside what a fabricator adjusts on its own artwork for an impedance-controlled order. No re-route is needed or asked for. (cross-section) [C2]

Single-ended lines: the board has no impedance-controlled single-ended net. For reference, 50 ohm is 0.207 mm wide on the outer layers and 0.115 mm on the inner layers; the existing 0.10 / 0.14 / 0.25 mm widths solve to 67.49 / 59.51 / 45.38 ohm outer and 53.16 / 45.67 / 33.19 ohm inner. (cross-section) [C2]

### Sensitivity (xs2d, 1 um mesh; ohm)

**Outer pairs, F.Cu / B.Cu** (nominal 88.73)

| Change | Zdiff | Delta | In 81-99? |
|---|---|---|---|
| Dk -0.2 (3.84) | 90.19 | +1.46 | yes |
| Dk +0.2 (4.24) | 87.35 | -1.38 | yes |
| Dk 4.4 (S1000-2M / IT-180A class at 1 GHz) | 86.28 | -2.45 | yes |
| h -10% (0.114) | 86.20 | -2.53 | yes |
| h +10% (0.140) | 90.83 | +2.10 | yes |
| h 0.119 (2116 52% RC alt) | 86.68 | -2.05 | yes |
| w -10% (0.126/0.124) | 95.22 | +6.49 | yes |
| w +10% (0.154/0.096) | 82.35 | -6.38 | yes |
| w -0.02 (0.12/0.13) | 98.07 | +9.34 | yes |
| w +0.02 (0.16/0.09) | 79.60 | -9.13 | **no** |
| t 0.033 | 91.99 | +3.26 | yes |
| t 0.035 (prior model) | 91.30 | +2.57 | yes |
| t 0.050 | 86.67 | -2.06 | yes |
| trapezoid 5 um/side | 90.53 | +1.80 | yes |
| trapezoid 10 um/side | 91.99 | +3.26 | yes |
| mask 10 um | 92.19 | +3.46 | yes |
| mask 30 um | 86.00 | -2.73 | yes |
| mask 20 um, gap filled | 84.92 | -3.81 | yes |
| no mask | 96.95 | +8.22 | yes |
| mask Dk 3.3 | 89.19 | +0.46 | yes |
| mask Dk 4.0 | 87.66 | -1.07 | yes |
| corner low: Dk+0.2, h-10%, w+10%, t50, mask30 gapfill | 72.08 | -16.65 | **no** |
| corner high: Dk-0.2, h+10%, w-10%, t33, mask10, trap10 | 109.98 | +21.25 | **no** |

**Inner pairs, In2.Cu / In5.Cu** (nominal 88.70)

| Change | Zdiff | Delta | In 81-99? |
|---|---|---|---|
| Dk -0.2 both | 91.00 | +2.30 | yes |
| Dk +0.2 both | 86.56 | -2.14 | yes |
| Dk 4.4 both (S1000-2M / IT-180A class) | 84.62 | -4.08 | yes |
| core Dk 4.23 (1x2116 47% RC core) | 87.29 | -1.41 | yes |
| near core -10% (0.092) | 86.24 | -2.46 | yes |
| near core +10% (0.112) | 90.76 | +2.06 | yes |
| near 0.114 (0.0045 in core, Dk 4.14) | 90.19 | +1.49 | yes |
| near 0.127 (0.005 in core, Dk 4.08) | 92.63 | +3.93 | yes |
| far -10% (0.220) | 88.18 | -0.52 | yes |
| far +10% (0.270) | 89.06 | +0.36 | yes |
| w -10% (0.099/0.141) | 93.87 | +5.17 | yes |
| w +10% (0.121/0.119) | 83.88 | -4.82 | yes |
| w -0.02 (0.09/0.15) | 98.42 | +9.72 | yes |
| w +0.02 (0.13/0.11) | 80.14 | -8.56 | **no** |
| t 0.015 | 90.32 | +1.62 | yes |
| t 0.030 (1 oz) | 83.09 | -5.61 | yes |
| trapezoid 5 um/side | 90.90 | +2.20 | yes |
| corner low: Dk+0.2, near-10%, far-10%, w+10% | 79.12 | -9.58 | **no** |
| corner high: Dk-0.2, near+10%, far+10%, w-10%, trap5 | 101.42 | +12.72 | **no** |

Reading: each single tolerance (Dk +/-0.2, any thickness +/-10 %, width +/-10 %, copper and mask range) keeps both pair types inside 81 to 99 ohm. A width error of 0.02 mm (14 to 18 % of the trace) reaches the low limit, exactly as it did on the Rogers stackup. Root-sum-square of the independent tolerances: outer +/-8.6 ohm (80.2 to 97.3), inner +/-6.6 ohm (82.1 to 95.3). The outer low end is 0.8 ohm below the 81 ohm limit; with the 3 um width trim above it is centred. All tolerances at their worst together (the two "corner" rows) fall outside the window, so this board needs an impedance-controlled order with a test coupon; a non-controlled build is not acceptable. Verdict on "+/-10 %": PASS at nominal and for single tolerances (CALCULATED); the full-tolerance stack is UNMEASURED until a fabricator states its own process tolerances. (cross-section) [C2]

### Every routed pair geometry, old stackup against new (xs2d, 1 um; ohm differential)

| Geometry on the board (w / gap mm) | Rogers stackup | 370HR stackup | Change |
|---|---|---|---|
| outer 0.14/0.11 | 89.7 | 88.7 | -0.9 |
| outer 0.14/0.26 | 105.3 | 107.7 | +2.4 |
| outer 0.14/0.50 | 110.7 | 115.1 | +4.4 |
| outer 0.14/1.0 | 112.8 | 118.1 | +5.3 |
| outer 0.10/0.11 | 100.9 | 98.5 | -2.4 |
| outer 0.10/1.0 | 129.4 | 134.0 | +4.6 |
| inner 0.11/0.13 | 90.0 | 88.7 | -1.3 |
| inner 0.11/1.0 | 102.3 | 102.0 | -0.3 |
| inner 0.10/0.10 | 88.8 | 86.8 | -1.9 |
| inner 0.10/0.11 | not solved | 88.8 |  |
| inner 0.10/1.0 | 106.7 | 106.3 | -0.5 |
| inner 0.14/1.0 | not solved | 91.3 |  |
| inner 0.15/0.14 | 79.3 | 78.8 | -0.5 |
| inner 0.15/1.0 | 88.0 | 88.2 | +0.2 |

The 90 ohm families move by about 1 ohm. Uncoupled outer sections (two legs far apart) rise by 4 to 5 ohm because the outer dielectric is thicker (0.127 against 0.102 mm); they were already outside the window (113 to 129 ohm) and stay outside. That is a routing defect owned by the routing run, not a stackup effect. (cross-section) [C2]

## 6. What the change does to earlier signal-integrity numbers

| Earlier number (source, board 23ebad30, Rogers) | On this stackup | Class |
|---|---|---|
| Outer cross-section 89.89 ohm (fd2d), 89.3 to 91.8 (three solvers) | 88.84 ohm (xs2d), 88.92 (fd2d), atlc 89.3 / 88.3 (2 / 1 um) | CALCULATED [C2] |
| Inner cross-section 90.2 to 90.4 ohm (fd2d) | 88.81 ohm (xs2d), 88.89 (fd2d), atlc 90.0 / 89.4 (2 / 1 um) | CALCULATED [C2] |
| In5 pair over a slot in In4 (then the near plane): 0.2 / 0.5 / 1.0 / 2.0 mm slot = 91.1 / 103.6 / 111.2 / 112.3 ohm from a 90.0 baseline | In4 is now the far plane: 88.6 / 89.1 / 89.9 / 90.1 ohm from a 88.5 baseline; In4 edge under the pair centre 89.4. Largest change +1.5 ohm. Common-mode impedance still moves 28.6 to 31.6 ohm over a wide slot. | CALCULATED (cross-section) [C2] |
| In5 reference: 233 mm of pair copper whose nearest plane was split power | Nearest plane is In6 ground for all of it; ground copper is present on In6 under 95.9 % of that length (9.5 mm has no In6 copper within the sample band, at antipads and plane edges). About 29 % of the return current still uses In4 (plane-distance ratio 0.102 / (0.102 + 0.245)), so 20 reference-region changes on In4 remain a common-mode and emissions concern, not an impedance one. | TOOL + CALCULATED (cross-section) [C2] |
| Delay 5.53 ps/mm outer, 6.27 ps/mm inner (defect-hunt lane) | 5.562 ps/mm outer, 6.675 ps/mm inner | CALCULATED |
| USB2 skew from legs on different layers: worst 44.2 ps (DS4), 4 of 8 channels over 6.9 ps | worst 66.8 ps (DS4), then 54.8 (USB), 29.9 (DS8), 27.6 (DS5), 8.1 (DS7); 5 of 8 over 6.9 ps. **Worse by about 1.5 times.** | CALCULATED |
| SuperSpeed layer skew: worst 3.2 ps (J3_RX2) | worst 5.1 ps (J3_RX2) | CALCULATED |
| Worst SuperSpeed insertion loss -1.67 dB at 2.5 GHz (DS3_HRX) | -2.20 dB estimated (dielectric loss difference added; not re-cascaded) | SIMULATED + CALCULATED (cross-section) [C2] |
| 144 vias with 1.11 mm stubs | Stub length changes with the new layer depths: a via from F.Cu to In2 now leaves 1.548 - 0.043 - 0.127 - 0.018 - 0.102 - 0.018 = 1.24 mm unused below In2 (was 1.12 mm from the Rogers depths). The quarter-wave stub resonance drops about 16 % (longer stub, higher Dk) to roughly 30 GHz, still far above 2.5 GHz. Not re-simulated here. | CALCULATED |
| S-parameters, return loss, channel Touchstone files in `si/results/` | STALE for this stackup: they were cascaded with Rogers Dk and loss. The openEMS lane re-runs its headline cases on this stackup. | - (cross-section) [C2] |

The routing fix the defect-hunt lane already named (put each USB2 pair on one layer, off In5) is what removes the layer skew on either stackup; this lane does not route. Until then USB2 skew on DS4 and USB is 55 to 67 ps against the 6.9 ps figure that lane used (and against 100 ps commonly quoted for high-speed USB 2.0 pairs: UNVERIFIED limit, no requirement id).

## 7. Manufacturing limits against the shortlisted fabricators

| Feature on the board (from `.kicad_pro` rules) | Value | Published standard capability (Sierra / PNC / AdvancedPCB, vendor self-claims) | Verdict |
|---|---|---|---|
| Minimum track | 0.09 mm rule; pairs 0.11 and 0.14 mm; other nets 0.10 mm | 4 mil (0.102) / 3 mil (0.076) / 3.5 mil inner (0.089) | 0.10 mm tracks are below Sierra's standard 4 mil and at the edge for 0.5 oz plated outer copper: advanced tier or PNC / AdvancedPCB. MARGINAL |
| Minimum clearance | 0.09 mm rule; pair gaps 0.11 / 0.13 mm | same as above | 0.09 mm is below Sierra standard; advanced tier. MARGINAL |
| Drill | 0.2 mm finished-hole class via in 1.588 mm: aspect ratio 7.9 : 1 | min mechanical drill 5.9 / 6 / 5.9 mil (0.15 mm); aspect 10:1 / 12:1 / 10:1 | PASS on paper |
| Annular ring | via pad 0.4 mm on 0.2 mm drill = 0.10 mm ring | Sierra 4 mil (0.10 mm), 6 mil on its standard product page; others not stated | At the limit; IPC Class 3 would need a larger pad or teardrops. MARGINAL |
| Thickness tolerance / impedance tolerance | +/-10 % / +/-10 % | +/-10 % / +/-10 % standard (+/-5 % advanced) at all three | PASS on paper (cross-section) [C2] |
| Lamination | single cycle, through vias only | standard | PASS on paper |

No fabricator publishes an 8-layer 1.6 mm stackup with glass styles, so whether each one stocks the 0.004 in 106/1080 core and 2116 prepreg at 56 % resin is UNMEASURED; all are "Standard" offerings in Isola's own table. A fabricator may substitute its house equivalents and re-solve the widths; that is expected and is why the order must be impedance-controlled. (cross-section) [C2]

## 8. Cost against the all-Rogers assumption (ESTIMATE, not a quote)

Board 150 x 140 mm (210 cm2), 8 layers, ENIG, +/-10 % impedance. Public price pages only; one offshore fabricator's published price tables are the only numeric source, so the ratio is more trustworthy than the dollars. Details and links: `EVIDENCE.md` section 2. (cross-section) [C7]

| Build | Per board, 5-10 pieces | Per board, 100 pieces |
|---|---|---|
| High-Tg FR-4 (this stackup) | $50 to $110 | $18 to $35 |
| Hybrid, Rogers outer + FR-4 inner | $90 to $240 | $35 to $80 |
| All-Rogers RO4003C / RO4450F (previous) | $230 to $660 | $80 to $210 |

Saving from leaving Rogers: roughly **$200 to $500 per board at prototype quantity and $60 to $180 at 100 pieces**, a factor of about 4.5 to 12. At a US AS9100 / ITAR-registered fabricator every figure is expected to be several times higher (assumed 3 to 8 times, unsourced). The hybrid was rejected: the pairs also run on In2 and In5, so Rogers on the outer openings only would help half the copper, and mixed-material lamination adds cost and warp risk for about 0.15 dB per inch.

## 9. Where this stackup does not meet -40 to +125 C or lunar conditions

| Item | Number | Verdict |
|---|---|---|
| Glass transition margin | Tg 180 C (DSC) against +125 C: 55 C margin. UL maximum in-use temperature of 370HR is 130 C: 5 C margin, and any self-heating above +125 C ambient (hubs rise about 23 K) puts local board temperature above the UL rating. | Tg PASS (VENDOR); continuous use above 130 C board temperature NOT MET [C6] |
| Via barrel fatigue, 0.2 mm drill in 1.6 mm (8:1) | IPC-TR-579 (Engelmaier) model: barrel strain 0.44 % per -40/+125 C cycle; mean life 25000 cycles for an ideal barrel, 1100 cycles with a strain concentration of 2.5 (20 um plating). Ordinary FR-4 at 70 ppm/C: 2100 / 230 cycles. Unheated lunar surface swing (-173 to +127 C): 2400 / 250 cycles. The model was fitted to 0.25 to 0.5 mm holes and is accurate to a factor of two at best; the copper constants are recalled, not read from the report. | CALCULATED only. No coupon, no IST or thermal-cycle data: cycles to failure UNMEASURED. ECSS-Q-ST-70-60C asks 200 cycles over at least 200 C on test boards. |
| Annular ring and 0.10 mm tracks under cycling | 0.10 mm ring, no teardrops in the file | Pad cracking and breakout risk not assessed: UNMEASURED |
| Below -40 C | Isola publishes no CTE, modulus or toughness below room temperature for 370HR. ECSS-Q-ST-70-60C: use below -55 C or above +85 C needs project-specific qualification. | NOT MET / UNMEASURED for unheated lunar night (about -173 C) [C6] |
| Outgassing | No NASA outgassing entry exists for 370HR or any other candidate FR-4 (12,859-row NASA table searched); generic FR-4 rows read TML 0.12 to 0.42 %, CVCM up to 0.02 %. Limit TML 1.0 %, CVCM 0.10 % (ASTM E595). RO4003C does have an entry (0.06 / 0.00). | UNMEASURED for this laminate: an E595 test or a bake-out is owed. This is a real loss against Rogers. |
| Solder mask | No mask product is selected; Dk 3.5 and 20 um are assumptions. Only a white Taiyo ink was found with E595 data (TML 0.87 %, CVCM 0.03 %, close to the 1.0 % limit). Mask Tg and CTE at +125 C: not found. | UNMEASURED |
| ENIG finish | No temperature limit found for ENIG itself in a fetched source; intermetallic growth and black-pad risk under long +125 C storage not assessed. | UNMEASURED |
| CAF (conductive filament growth) | Data-sheet claim "CAF resistant" only; 0.2 mm drills at tight pitch, bias and humidity history on the ground before flight | UNMEASURED; no CAF test on this hole pitch |
| Moisture | 0.15 % absorption (370HR) against 0.06 % (RO4003C): bake before reflow and before vacuum exposure | Process control owed |
| Thermal conductivity | 0.4 W/m.K against 0.71 for RO4003C: board spreading through the dielectric is lower; the electro-thermal lane must re-run on this value | Open until re-run |
| Would polyimide fix it? | Arlon 85N: Tg 250 C, 1.2 % z expansion to 260 C, NASA outgassing entry (TML 0.78 %, close to the limit), moisture 0.20 %. It removes the 130 C rating limit and halves high-temperature z expansion, at higher cost. It does not fix parts: 21 parts on the BOM are rated +85 C (other lane). | Named as the option if the +125 C attempt becomes a hard requirement; not chosen for cost |

Honest summary: the laminate is suitable on paper for -40 to +125 C exposure and for use up to about 130 C board temperature. It is not shown suitable for unheated lunar night, vacuum outgassing, or a stated number of thermal cycles; each of those needs a test. [C6]

## 10. Applying it to a board

`python3 stackup/apply_stackup.py` rewrites the `(stackup ...)` block, `(general (thickness ...))` and the `STACKUP` property of the board, the `STACKUP` text variable of the project, and regenerates `si-geometry.json`, all from `STACKUP.json`. It is a text transform that touches no copper and is idempotent (`--check` exits 0 when already applied), so it can be re-run on any newer head of the board. Net classes and design rules are unchanged because the routed widths and gaps are kept.

Rule check after applying (KiCad 10.0.9, zones refilled, schematic parity on, no rule or exclusion edited): see `checks/`.

## 11. Files

`STACKUP.json` (machine-readable, source of truth), `apply_stackup.py`, `gen_stackup_json.py`, `gen_md.py`, `materials-comparison.csv`, `constructions.csv`, `MATERIALS-SOURCES.md`, `EVIDENCE.md`, `solver/` (scripts, inputs, `results_final.json`, `results_atlc.json`, `derived.json`, logs), `checks/` (KiCad rule-check outputs before and after).

## 12. Owner addendum of 26 Dec 2026: 0 C in-use floor, screw-lock connectors [C6]

The owner confirmed that the board will not go below 0 C in use, that +125 C stays the target on the hot side with heat sinks for parts not rated for it, and that screw-lock connectors are preferred. The material choice is unchanged: the hot side sets Tg and expansion, not the cold side. [C6]

| Range | Swing | Barrel strain per cycle | Calculated mean life, ideal barrel / strain concentration 2.5 | Tg margin | Verdict |
|---|---|---|---|---|---|
| 0 to +125 C, in-use (confirmed baseline) | 125 K | 0.33 % | 130000 / 2400 cycles | 55 C below Tg 180 C; 5 C below the 130 C UL rating | On paper suitable; life CALCULATED, cycles UNMEASURED [C6] |
| -40 to +125 C, attempt case | 165 K | 0.44 % | 25000 / 1100 cycles | same | On paper suitable; life CALCULATED, cycles UNMEASURED |

Same model, constants and caveats as section 9 (IPC-TR-579, 0.2 mm drill smaller than the holes the model was fitted to, accuracy a factor of two at best). Raising the floor from -40 to 0 C cuts the strain per cycle by a quarter and roughly doubles to quintuples the calculated life. What still cannot be shown for either range: a cycle count from hardware, outgassing of this laminate and of the mask, CAF at this hole pitch, and board temperature above 130 C where a hot part sits on the board (a heat sink lowers the part's rise; it does not raise the laminate's rating).

Screw-lock connector variant (board about 150 x 182 mm instead of 150 x 140 mm; the board was not changed here): the stackup itself is unaffected, the same construction and impedance geometry apply. Cost sensitivity (ESTIMATE): area grows 210 to 273 cm2 (x1.30). Prototype prices scale with area: this stackup $65 to $143 per board at 5-10 pieces (was $50 to $110), all-Rogers $299 to $858 (was $230 to $660), so the saving from leaving Rogers grows to roughly $230 to $715 per board. At panel quantity the count per panel decides: on an 18 x 24 inch panel (usable 420 x 570 mm and 5 mm spacing ASSUMED) both sizes fit 6 and 6 boards, so the larger board costs little extra per piece on this laminate, while a Rogers panel costing $180 to $400 in laminate alone keeps its 7 to 12 times penalty. A longer board also lengthens the longest pairs if connectors move outward; each added inch costs 0.56 dB at 2.5 GHz on the inner layers. (cross-section) [C6]


## 13. Gate output (pcb_gate.py, ledger `design-evidence.json`, this board)

Claim ids in square brackets refer to that ledger. G3 fails on routed copper that the stackup lane did not touch; G5 to G10 and G12 are outside this lane. Not fab-ready: G10 is not passed.

```
G0 HEAD PASS
G1 PROVENANCE PASS
G2 RULECHECK PASS
G3 DIFFPAIR FAIL
G4 CLAIMS PASS
G5 MECH UNMEASURED
G6 BOM UNMEASURED
G7 THERMAL UNMEASURED
G8 POWER UNMEASURED
G9 HARNESS UNMEASURED
G10 FAB UNMEASURED
G11 CHANGE PASS
G12 LANES UNMEASURED
RESULT: 5 PASS, 1 FAIL, 7 UNMEASURED, 0 NA -> exit 2
```
