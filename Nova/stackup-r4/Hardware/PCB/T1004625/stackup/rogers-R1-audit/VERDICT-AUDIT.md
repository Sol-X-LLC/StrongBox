# Audit of lane verdicts on Rogers R1 (T1004625)

Auditor: independent audit lane, claude-fable-5-2, 2026-12-27. Bound to stackup rows `37776ac2...`, board `db5ba463...` (same copper as PR #4 head `bbe2880`, board `c9da2fdd...`).
Method: each lane's verdict table was read, then the evidence file it names was opened and, where a number could be recomputed from files without a solver, it was recomputed. The audit ran no simulation and no KiCad. "Confirm" means the evidence file supports the verdict as written. It does not mean the board works.

Nothing is built or measured. Nothing below makes the board ready for fabrication. Export classification (EAR 9A515 / ITAR) is unresolved and gates every fabricator or vendor step.

## 1. Result in one table

| Lane | Verdicts audited | Confirmed | Downgraded | Rejected | Overreaching claims found |
|---|---|---|---|---|---|
| wrapper (3D tool transfer) | 11 | 11 | 0 | 0 | 0 |
| stackup (R1 rows, impedance) | 17 | 17 | 0 | 0 | 1 wording point ("final") |
| requirements model (SysML) | 9 deliverable rows; 168 requirement rows all UNMEASURED | 9 | 0 | 0 | 0 |
| board and package | 16 | 14 | 2 (qualified) | 0 | 2 wording points (rule-check summary; thickness corner) |
| signal integrity (lane incomplete) | 24 | 22 (three MARGINAL) | 2 (loss to PASS MARGINAL; 3D skew to UNMEASURED on two slices) | 0 | 1 (O6) |
| thermal | 35 | 35 (one MARGINAL) | 0 | 0 verdicts; 1 summary reading rejected | 1 (O5) |

## 2. Wrapper lane (commit fae0911)

| ID | Lane verdict | Audit | Reason |
|---|---|---|---|
| WRP-04 3D vs 2D impedance, outer, no mask | FAIL, +2.7 to +3.3 % | **Confirm** | Recomputed from `sim/wrapper/results/coupon_results.csv` and `ref2d-ro4003.json`: 101.157 to 101.680 against 98.45 ohm = +2.75 to +3.28 % |
| WRP-05 same, stripline | FAIL, +2.9 to +3.7 % | **Confirm** | 97.865 to 98.617 against 95.13 ohm = +2.88 to +3.67 % |
| WRP-03 energy decay | PASS, -60.0 to -64.6 dB | **Confirm** | `convergence.csv`, four thick-copper runs: -60.00, -62.83, -64.58, -61.23 dB. -60 dB is also the stop criterion, so this shows the runs ended normally, nothing more |
| WRP-06 effective permittivity | PASS, +1.1 % / 0.0 % | **Confirm** | 2.2146 against 2.1912 (odd mode) |
| WRP-01, WRP-02 install, planes on mesh | PASS | **Confirm on the record given** | log files exist; not re-run by the audit |
| WRP-07 to WRP-11 | UNMEASURED | **Confirm** | Only one mesh size was run on Rogers; no 3D loss; mask cannot be modelled; R1 itself was never meshed |

What this means for every other lane: the 3D flow reads 2.7 to 3.7 % high on the only Rogers coupons that exist, those coupons use the **older** Rogers rows and not R1, and there is no mesh study on Rogers. A 3D impedance number on R1 is therefore not validated, and any 3D value within 3.7 % of 81 or 99 ohm is MARGINAL. The lane had corrected its predecessor's hand-written PASS on these rows; that correction is right.

## 3. Stackup lane (commits 096d20c, 9c43333)

Rows hash recomputed by the audit from the final file: `37776ac2...`, equal to the candidate. Sum of rows 1.620 mm.

| ID | Lane verdict | Audit | Reason |
|---|---|---|---|
| STK-01 materials | PASS | **Confirm** | every dielectric row is RO4003C or RO4450F |
| STK-02 nominal thickness | PASS (working limit) | **Confirm** | 1.620 mm |
| STK-03 all-worst thickness | FAIL (corner), 1.374 to 1.816 mm | **Confirm** | Audit arithmetic with mask and fill held fixed gives 1.440 to 1.794 mm (cores ±0.088, plies ±0.072, outer copper -0.020 / +0.014); the lane also varies mask and fill, which explains the wider figure. Either way the thick corner is outside 1.76 mm |
| STK-04 fill | PASS | **Confirm** | 0.036 mm against 0.046 mm |
| STK-05 ply between planes | PASS, In5 copper fraction 0.10 | **Confirm** | fraction now read from the board (`census.json`), not assumed |
| STK-06 nominal impedance | PASS, 86.5 / 90.8 ohm | **Confirm** | three 2D solvers within 0.76 %. Outer is 3.9 % below target |
| STK-07 corner impedance | FAIL (corner), both pair classes | **Confirm** | root-sum-square outer 77.4 to 98.4, inner 80.1 to 98.6 ohm; all-worst 71.1 to 115.5 and 75.2 to 108.4. This is the most important number of the run: **R1 does not hold 90 ohm ±10 % across Rogers' own published tolerances** |
| STK-08 solver agreement | PASS (working limit) | **Confirm** | |
| STK-09 pair copper on In5 | PASS, 0.000 mm | **Confirm** | the board lane's independent script gives the same and fails on a planted segment |
| STK-10 single-ended nets over splits | UNMEASURED, counted | **Confirm** | 16 nets, no limit exists |
| STK-11 stub resonance | PASS (working limit) | **Confirm** | about 36 GHz |
| STK-12 to STK-15 | FAIL (reference) | **Confirm** | as-manufactured minimum is now 0.064 mm (below the audit's own 0.068, because the measured In2 copper fraction is lower than assumed) |
| STK-16 fabricator confirmation | UNMEASURED | **Confirm** | |

Wording point: the file's `status` is "final". The lane added `status_scope` saying the construction is WORKING and unconfirmed. That is acceptable, but any text that says "final stackup" without that sentence overreaches.

## 4. Requirements model lane (commit 408ed67)

| Item | Lane verdict | Audit | Reason |
|---|---|---|---|
| 168 requirement rows | all UNMEASURED, 0 bound | **Confirm** | counted in `requirements.csv`: 168 of 168 |
| Checker accepts the model, rejects planted errors | PASS, 3 of 3 | **Confirm** | `check-result.txt`: exit 0 on the model, exit 2 on each planted file with the planted line reported |
| Rogers material as a requirement | present (STK-02, owner-stated) | **Confirm** | |
| ECSS rows | four REFERENCE rows, open owner decision | **Confirm** | |
| Other deliverable rows | PASS | **Confirm on the record given** | generator self-test not re-run |

Two notes. First, the lane's requirement IDs and this audit's checklist IDs use the same prefixes for different checks; quote audit rows as `ACC:<id>`. Second, the lane replaced its earlier limits with the audit's (insertion loss 5.0 to 2.5 dB, SuperSpeed skew 15 ps to 0.64 / 0.75 ps, USB 2.0 skew 100 ps to 6.7 / 7.8 ps). The audit's limits are tighter design-guideline figures; the earlier ones are specification-level figures. **Both should be kept as two rows each**, so a FAIL against a routing guideline is not read as a FAIL of the USB specification, and the reverse. See section 8.

## 5. Board and package lane (head d65fb86, package built from 313c8fc)

| ID | Lane verdict | Audit | Reason |
|---|---|---|---|
| PKG-01 KiCad 10 format | PASS | **Confirm on the record given** | |
| PKG-02 rule checks 0 / 0 / 0 / 0, zero exclusions | PASS | **Downgrade to PASS with a stated limit** | `GATES.txt` shows 0 violations and 0 exclusions, and also that the project turns **off** five board check types and four schematic check types. One of the five is `tuning_profile_track_geometries`, the check that compares routed pair geometry with the impedance profile. So "0 violations" says nothing about pair geometry, which the hardware gate separately reports as FAIL (G3). The lane states the ignored checks; its summary sentence does not |
| PKG-03 stackup in board equals the shared file | PASS | **Confirm** | rows hash recomputed by the audit |
| PKG-04 copper unchanged | PASS | **Confirm, independently** | audit ran `git diff` of the board file between `bbe2880` and the branch head: 25 lines added, 10 removed, all of them stackup thickness, material, permittivity and loss rows, the stackup property and the title block. No track, via, zone or pad line differs |
| PKG-05 In5 rule | PASS | **Confirm** | 0.000 mm; planted segment fails |
| PKG-06 package and manifest | PASS | **Confirm, independently** | audit re-hashed all 99 manifest entries: 99 match, 0 differ; zip sha256 `87a3569f...` matches |
| PKG-07, PKG-09, PKG-11 | PASS | **Confirm on the record given** | gap list carries the audit items (rows 35, 39 to 42) |
| PKG-08, PKG-10 wording | PASS | **Confirm** | audit scan of the package text found no claim of readiness, measurement or qualification |
| PKG-12 readiness | stated NOT ready, no PASS | **Confirm** | |
| PKG-13 read-back | PASS | **Confirm** | |
| STK-03 in the package notes | FAIL (corner), 1.440 to 1.794 mm | **Downgrade: number incomplete** | holds mask and fill fixed; the stackup lane's 1.374 to 1.816 mm is the complete figure. The package and the stackup document now give two different worst cases for one check |
| STK-07 in the package notes | FAIL (corner) | **Confirm** | the "material and process" root-sum-square line (inner 81.39 to 96.55) leaves out etched width and by itself reads as a pass; the full line follows it |
| Hardware gate | 5 PASS, 2 FAIL, 9 UNMEASURED | **Confirm** | reported in full, not softened |

## 6. Signal integrity lane (commits c66af9d to ea215e0; the lane reports itself incomplete)

The lane's own count is 8 PASS, 12 FAIL, 4 UNMEASURED over 24 checks; the audit counted the same from its table. It marks itself incomplete because one 3D model did not converge. Numbers below marked "recomputed" were recomputed by the audit from `sim/openems/rogers-R1/results/nets.json` and `lines_R1.json` at the pushed head.

| ID | Lane verdict | Audit | Reason |
|---|---|---|---|
| SI-01a nominal impedance | PASS, 86.24 / 90.55 ohm | **Confirm** | agrees with the stackup lane's 86.5 / 90.8 within 0.3 % (a fourth 2D solver) |
| SI-01b, SI-01c corner impedance | FAIL | **Confirm** | same result as the stackup lane's STK-07 by a separate calculation. The inner low end (80.2) is inside the solver's own 1 % error of 81: MARGINAL, still FAIL |
| SI-01d uncoupled breakout legs | FAIL, 8.3 to 20.1 % of each channel at about 126 / 108 ohm | **Confirm** | a routing defect, independent of the laminate |
| SI-02 coupled share | FAIL, 79.9 to 91.7 % | **Confirm** | recomputed range matches. Against the earlier-run limit of 80 % the worst channel (79.9 %) also fails |
| SI-03 insertion loss at 2.5 GHz | PASS, 1.37 to 2.01 dB, worst sweep 2.20 dB, limit 2.5 dB | **Downgrade to PASS, MARGINAL** | Recomputed 1.37 to 2.01 dB. Two things carry the result. (1) 1.07 dB of every figure is a "data-sheet typical" multiplexer model, not a maximum. (2) The lane assumed copper roughness 1.0 µm (1.107 and 1.328 dB per 100 mm); the stackup lane assumed 2.0 µm and gets 1.35 and 1.69 dB per 100 mm for the same geometry. With the stackup lane's figures the worst channel is about 2.2 to 2.3 dB nominal and about 2.45 dB at the worst sweep (audit scaling, not a solve). Both roughness values are assumptions. Against the earlier-run limit of 5.0 dB it passes with room |
| SI-04, SI-08 | UNMEASURED (no limit) | **Confirm** | |
| SI-05 return loss | FAIL, -9.96 dB on 1 of 32 channels | **Confirm, MARGINAL** | recomputed. Fails a working limit by 0.04 dB and is set by the multiplexer model (-8.98 dB by itself). Not evidence of a board defect; not a pass either |
| SI-06 SuperSpeed skew | FAIL, 1.02 ps on 1 of 32 | **Confirm** | recomputed. Guideline limit (0.64 / 0.75 ps). Against the earlier-run limit of 15 ps it passes. Both rows should be shown |
| SI-07 USB 2.0 skew | FAIL, 10.9 to 12.0 ps on 6 of 8 pairs | **Confirm** | recomputed. Comes from unequal via counts in a lumped via model and moves from 8.3 to 15.7 ps with the assumed via impedance. Against the earlier-run limit of 100 ps it passes. Both rows should be shown |
| SI-09a SuperSpeed crosstalk | PASS (working limit) | **Confirm** | the previous failure is gone because the pairs were moved; the same code reproduces the old failure on the old board (-22.2 / -22.6 dB), which is a proper control. SuperSpeed next to power and control nets was not solved |
| SI-09b USB 2.0 crosstalk | FAIL, -30.1 dB | **Confirm** | limit is borrowed from the SuperSpeed case; the lane says so |
| SI-10 3D mesh convergence | FAIL (two slices converged, the via-transition slice not) | **Confirm** | by the audit's rule every number from the unconverged slice is UNMEASURED; the lane applies that |
| SI-06b skew in 3D slices | FAIL | **Downgrade to UNMEASURED for two of three slices** | one slice gives 1.71 ps on one mesh and 0.06 ps on the finer one; the unconverged slice gives 2.87 and 18.86 ps. Only the first slice (1.16 / 1.40 ps) repeats. The lane writes this in the value cell but keeps one FAIL for the row |
| SI-01e impedance in 3D | UNMEASURED | **Confirm** | no mask in 3D (about 8.3 ohm high on outer layers), the tool reads 2.7 to 3.7 % high on Rogers coupons, and the 3D flow has never been checked on R1 coupons |
| SI-11 reference plane | FAIL (by the letter: 0.00 mm over splits, 68.5 mm inside via and pad clearances) | **Confirm** | honest reading of a 0 mm limit. The limit should exclude via and pad clearances; that is a change of limit for the owner, not for the lane |
| SI-12, SI-13 | PASS | **Confirm** | disclosure checks, not performance |
| SI-14 eye, jitter | UNMEASURED | **Confirm** | the eye estimate in the table is intersymbol interference only and must not be quoted as an eye result |
| SI-15 coupon | PASS (working limit) | **Confirm on the record given** | the coupon is a design file; nothing was built |
| SI-16 via stubs | FAIL, 24 of 24 SuperSpeed signal vias over 0.38 mm | **Confirm** | guideline limit; the resonance check STK-11 passes at 38 GHz. Back-drilling is a fabricator step and waits on export classification |

Three further points.
- **Binding.** The first result files carried a stackup hash of "None". The lane added the hash afterwards, after checking the rows the solver read, and added a guard that refuses to write unbound results. The pushed head now carries `37776ac2...` (audit read `nets.json` and `REQUIREMENTS.md` at the head). Accept, with the note that the binding was added after the run.
- **Label conflict in the 3D result files.** Each slice file says "PEC copper, loss-free laminate" in its evidence field and "thick copper, dielectric loss" in its stackup field. One of them is wrong. Until it is corrected, 3D loss figures are UNMEASURED.
- **Second limit set missing.** The acceptance list was extended (section 2a, 05:45 UTC) to keep the earlier run's limits beside the guideline limits. The lane used v1.1 and shows one limit per check. The integrator should add the second row for loss, both skews, stub resonance and coupled share.

## 7. Thermal lane (commit 15402d0)

Verdict counts recomputed from `sim/openfoam/results-rogers/verdicts.csv`: 16 FAIL (one of them a corner FAIL), 14 UNMEASURED, 5 PASS (two against working limits). Solved on board `a1aa48c4...`, which the lane shows equal in copper to the branch board.

| ID | Lane verdict | Audit | Reason |
|---|---|---|---|
| THM-03 / THM-04, plate 0 °C | UNMEASURED (0 parts outside the recorded rating) | **Confirm** | Correctly withheld: the ratings come from the BOM column, with no data-sheet page quoted |
| THM-03 / THM-04, plate +85, +105, +125 °C | FAIL (18, 21, 339 parts outside rating) | **Confirm** | `part_temps.csv`: hub U2 104.6 °C at plate +85 °C against an 85 °C rating. The board as fitted cannot run at these plate temperatures |
| THM-03, plate +70 °C | FAIL (corner): 89.6 °C at halved conductivity, 82.05 °C at nominal | **Confirm the FAIL; reject the "passes at nominal" reading** | See O5 below |
| THM-15 warmest allowed plate | FAIL, 65.4 °C against 70 °C | **Confirm** | follows from the row above |
| THM-01, 900 mA cases | FAIL from +85 °C | **Confirm** | |
| THM-01, 12 V cases | FAIL at +70 and +85 °C | **Confirm, as a statement about an assumed design** | the 12 V power stage is not on the board and its placement is assumed; the lane says so in every row |
| THM-02 derated junction | UNMEASURED | **Confirm** | the lane found two junction-to-case figures for the hub (1.62 and 18.9 K/W); the larger adds about 17 K |
| THM-05 laminate temperature | FAIL (163.7 °C hottest, 5 V as built, plate +125 °C at 900 mA) | **Confirm** | design load stays below 125 °C up to plate +105 °C. The lane does not present Tg as a life limit |
| THM-06, THM-09 | PASS | **Confirm** | these are reporting checks, not performance |
| THM-07 energy balance | PASS (working limit), 2.2e-11 | **Confirm** | recomputed maximum over 27 cases |
| THM-08 mesh | PASS (working limit) | **Confirm, MARGINAL** | `mesh_study.csv`: hub rise 17.66, 18.28, 19.15, 19.57 K at four mesh sizes. The last step is 0.42 K (2.2 %), inside the limit, but the steps are 0.62, 0.87, 0.42 K: the rise is still climbing and not yet settling in order. The lane adds 1.91 K to the hub temperatures for this; the remaining error past the finest mesh is unknown |
| THM-10 via fatigue | UNMEASURED | **Confirm** | no cycle requirement, constants partly recalled. Note for the owner: in this calculation the Rogers build gives **fewer** cycles than the FR-4 comparison (ratio 0.61 for 0 to +125 °C, 0.72 for -40 to +125 °C), because its expansion through the thickness below the glass transition is slightly higher. The calculation does not show a via-life benefit from Rogers in this temperature range |
| THM-11 aspect ratio | FAIL (reference) | **Confirm** | |
| THM-12a RO4003C outgassing | PASS | **Confirm** | NASA row GSC24339 read by the audit: 0.06 / 0.00 |
| THM-12b, THM-12c | UNMEASURED | **Confirm** | |
| THM-13, 14, 16, 17 | UNMEASURED | **Confirm** | |

## 8. Claims that overreach, and one correction to the audit's own criteria

| # | Where | Claim | Why it overreaches | Correct wording |
|---|---|---|---|---|
| O1 | any text calling the stackup "final" | "final stackup" | rows are frozen; the construction is unconfirmed, fails its own tolerance corners and three reference rules | "working construction R1, rows frozen" |
| O2 | board lane summary | "rule checks 0 / 0 / 0 / 0 with no exclusions" | true, but five board check types are switched off, including the pair-geometry check | add "with five check types disabled by project settings, including the tuning-profile geometry check" |
| O3 | package notes | all-worst thickness 1.440 to 1.794 mm | omits mask and fill variation | 1.374 to 1.816 mm (stackup lane) |
| O4 | audit's own ACCEPTANCE.md, SI-03 / SI-06 / SI-07 | routing-guideline limits presented as the only limits | they are tighter than the specification-level limits the earlier run used; replacing one with the other changes limits between runs, which the audit's own rule 0.5 forbids | keep both rows: guideline limit and specification limit, each with its own verdict |
| O5 | thermal lane summary | "the two USB hubs pass at nominal material conductivity (82 C against 85 C)" | 82 °C is the board temperature under the part; 85 °C is the hub's **ambient** rating. The margin (2.95 K) is no larger than what is still open: the mesh is still rising (at least 0.4 K), and the junction-to-case figure is in dispute by a factor of 12 (about 17 K). The table row itself is correctly FAIL (corner) | "at plate +70 °C the board under the hubs is 82 to 90 °C; hub junction temperature is UNMEASURED" |
| O6 | signal-integrity lane summary | "SuperSpeed board loss at 2.5 GHz is 1.37 to 2.01 dB against a 2.5 dB allocation" listed as good news | true for the stated model; the margin disappears with the other lane's roughness assumption, and more than half of each figure is a typical-value part model | add "with 1.0 µm roughness and a typical multiplexer model; MARGINAL" |

## 9. What the audited evidence supports, in plain words

1. The Rogers R1 rows are applied to the pinned routing, the copper is unchanged, and the package is internally consistent (hashes verified by the audit).
2. At nominal values the routed pairs calculate inside 81 to 99 ohm. Across Rogers' published thickness tolerances they do not, on either pair class. This is a property of the R1 construction (thin single plies), not of the routing.
3. The routing itself still has defects that no laminate fixes: uncoupled breakout legs, unequal vias on USB 2.0 pairs, two USB 2.0 pairs too close, long via stubs.
4. The parts as fitted exceed their recorded ratings from a plate temperature of about +85 °C. The +70 °C case is not shown to pass.
5. R1 fails three rules of the one public space PCB rule set read for this audit. Nobody has said that rule set applies.
6. The 3D field-solver flow is not validated on Rogers: it reads about 3 % high on old-row coupons, has no R1 coupon, no mask, and one of three board slices did not converge.
7. No calculation here shows a via-life advantage for Rogers over the FR-4 comparison between 0 and +125 °C.

None of this is a measurement. No fabricator, no vendor and no hardware is behind any number.
