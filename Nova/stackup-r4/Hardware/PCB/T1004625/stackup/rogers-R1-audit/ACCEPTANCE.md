# ACCEPTANCE CRITERIA: T1004625 on Rogers R1 (SI, thermal, package, stackup)

Written by lane audit (independent Fable audit), 2026-12-27, v1.1 (v1 05:18 UTC; v1.1 05:24 UTC: rule 0.3 now carries the wrapper lane's recomputed bias, no limit changed; v1.2 05:45 UTC: section 2a added, earlier-run limits kept beside the guideline limits). For lanes stackup, si, thermal, board, wrapper, sysml.
Bound to: STACKUP-ROGERS.json rows_sha256 `37776ac2...` (candidate at time of writing; re-bind when "final"), copper PR #4 head `bbe2880` (board sha256 `c9da2fdd...`).

Everything here is a limit for a **calculated or simulated** number. Nothing is built or measured. No verdict below can make the board ready for fabrication. Any fabricator or vendor step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed).

## 0. Rules for every verdict

1. One row per requirement: ID, value, unit, limit, **limit source**, verdict, stackup `rows_sha256`, board sha256, evidence path.
2. Verdicts: PASS, FAIL, UNMEASURED. No other word. "PASS" means the nominal value **and** the stated corner both meet the limit. If nominal meets and a corner does not, write FAIL (corner) and give both numbers.
3. A value closer to the limit than the method's own known error is MARGINAL: keep the PASS or FAIL from the number, add the word MARGINAL, and do not describe it as margin. Known errors: 2D solver to solver 1 % (stackup lane); Antmicro wrapper 3D against 2D on the RO4003 coupons +2.7 to +3.7 % high (wrapper lane commit fae0911, recomputed by the audit from `sim/wrapper/results/coupon_results.csv`; one mesh only, old Rogers rows, no mask). So a 3D impedance within 3.7 % of 81 or 99 ohm is MARGINAL.
4. A limit marked WORKING has no standard behind it. A PASS against a WORKING limit is written "PASS (working limit)".
5. A limit may not change between the r3 result and the bbe2880 result of the same check. If a lane changes a limit it says so in its report header, with the old and new value.
6. No requirement owner has imposed a PCB standard (OWN-PRD E-7: none). Limits taken from ECSS or IPC are marked REFERENCE. They produce PASS / FAIL against that reference, reported as such; they are not project requirements until the owner adopts one.
7. Evidence class on every number: VENDOR (data sheet), CALCULATED, SIMULATED, ASSUMED, TOOL (KiCad check). Never "measured", "verified on hardware", "fab-ready", "released", "qualified".
8. A result on Isola 370HR is comparison-only and carries that label in the same line.

## 1. Stackup (STK)

| ID | Check | Limit | Source of limit |
|---|---|---|---|
| STK-01 | Materials | Every core RO4003C, every bondply RO4450F, no other laminate | Owner addendum 2026-12-26 (requirement); OWN-PRD F-1 |
| STK-02 | Finished thickness, nominal | 1.44 to 1.76 mm (1.6 mm ±10 %) | OWN-PRD F-1 (1.6 mm); ±10 % is WORKING (usual fabrication tolerance, not owner-stated) |
| STK-03 | Finished thickness, all-worst corner | inside 1.44 to 1.76 mm using Rogers' **published** tolerances: cores ±0.025 mm (0.305) and ±0.038 mm (0.406); **RO4450F ply 0.102 ±0.018 mm (0.0040 ±0.0007 in)**; outer copper 0.033 to 0.050 mm | RO4000 data sheet PUB 92-004 p.4; RO4450F / RO4460G2 data sheet p.1 "Standard Thicknesses". Note: the plan lane used ±10 % for plies; Rogers publishes ±17.5 % |
| STK-04 | Copper to be filled by one RO4450F ply | sum of facing copper thicknesses ≤ 0.046 mm (0.0018 in) per bondply opening, counted over the whole panel layer including thieving and vent patterns | Rogers PUB 92-005 rev 010323 p.2 |
| STK-05 | Bondply between two plane layers | 0 openings (R1 has none: each ply faces one signal or foil layer). If the In5 copper fraction is above 0.5, report it as plane-like | Rogers PUB 92-005 p.2, item (3) of the "contact technical services" list |
| STK-06 | Differential impedance of routed geometry, nominal, each pair layer in use (F.Cu, In2, B.Cu) | 81 to 99 ohm | OWN-PRD D-10 / A-9 (90 ohm ±10 %) |
| STK-07 | Same, tolerance corners | 81 to 99 ohm at: pressed ply = (0.101 ±0.018 mm) minus fill, core Dk process 3.38 ±0.05 and design 3.55, bondply Dk 3.52 ±0.05 (and the 3.42 to 3.62 bracket for 2.5 GHz), width ±10 %, outer copper 0.033 to 0.050 mm, mask 0 to 0.025 mm. Report single-parameter extremes and root-sum-square | Same data sheets; ±10 % width is WORKING (OWN-PRD F-3 ±0.005 mm is BLOCKED-EXTERNAL) |
| STK-08 | Solver agreement | at least two independent field solvers within 2 % of each other per structure; mesh halving changes the result by less than 1 % | WORKING (audit); basis: 1 % agreement shown earlier by the stackup lane |
| STK-09 | Pair copper on In5 | 0.000 mm, by script, on the pinned board | Rule R1-IN5 in STACKUP-ROGERS.json (decision D9) |
| STK-10 | Single-ended nets on In5 crossing In4 splits | count and total length reported; no limit set (owner has none) | UNMEASURED unless counted; cannot be PASS |
| STK-11 | Via stub quarter-wave resonance | at or above 12.5 GHz (five times 2.5 GHz) for every stub on a SuperSpeed net | WORKING (audit) |
| STK-12 | Minimum dielectric between copper layers, as designed | 0.100 mm | REFERENCE: ECSS-Q-ST-70-12C Rev.1 (30 April 2025) 7.1.3 ("should", Table 137). R1 rows are 0.086 and 0.099 mm: expect FAIL against this reference |
| STK-13 | Minimum dielectric, as manufactured (worst case) | 0.070 mm | REFERENCE: ECSS-Q-ST-70-12C Rev.1 7.1.3 ("shall", non-HDI). Worst case = thinnest ply minus fill |
| STK-14 | Prepreg sheets between two copper layers | at least 2 | REFERENCE: ECSS-Q-ST-70-12C Rev.1 7.1.3 ("A minimum of two sheets of prepreg shall be used for insulation between two layers"). R1 uses 1 in all four openings: expect FAIL against this reference |
| STK-15 | Via aspect ratio (as-designed thickness / drill) | ≤ 7 | REFERENCE: ECSS-Q-ST-70-12C Rev.1 7.3.5. 1.62 mm / 0.20 mm = 8.1: expect FAIL against this reference |
| STK-16 | Fabricator confirmation of pressed thickness, foil-bonded outers, single-ply fill, 8 metal layers | none exists | UNMEASURED by definition until a fabricator answers; no lane may write PASS |

## 2. Signal integrity (SI)

Scope words: "SuperSpeed channel" = one direction of one port, board pad to board pad (connector pad to hub or mux pin), including vias and AC capacitor pads. State what is included.

| ID | Check | Limit | Source of limit |
|---|---|---|---|
| SI-01 | SuperSpeed differential impedance along the routed channel (2D cascade per segment; 3D for breakouts) | 81 to 99 ohm for uniform sections; report the length fraction outside it | OWN-PRD D-10 |
| SI-02 | Share of SuperSpeed pair copper at the solved width and gap, and coupled over the channel | reported in % per channel; limit 100 % is the owner's D-10 wording, so anything less is FAIL with the number | OWN-PRD D-10 |
| SI-03 | SuperSpeed insertion loss per channel at 2.5 GHz, conductor + dielectric + vias | ≤ 2.5 dB | USB 3.0 link budget, device-side routing allocation (20 dB total = 10 host + 7.5 cable + 2.5 device), applied to every channel on this board as the conservative figure. SECONDARY source (Glenair AN0001 quoting the USB-IF budget); the USB-IF white paper was not read first-hand |
| SI-04 | Same at 5 GHz | reported, no limit (5 Gbps link: 2.5 GHz is the Nyquist frequency) | none: UNMEASURED cannot be PASS |
| SI-05 | Differential return loss per channel, 0.1 to 2.5 GHz | ≤ -10 dB | WORKING (no board-only return-loss limit exists in the USB specification; r3 result was -15.3 dB) |
| SI-06 | SuperSpeed intra-pair skew, in time, including via and layer differences | ≤ 0.12 mm × delay of the layer = 0.64 ps (outer, 5.37 ps/mm) or 0.75 ps (In2, 6.27 ps/mm); recompute with the final delays | 5 mil pair matching: TI SLLU149E (confirmed by search); Infineon AN91378 is quoted in OWN-PRD for the same figure but was not read first-hand by the audit |
| SI-07 | USB 2.0 intra-pair skew, in time, including the extra via | ≤ 1.25 mm × delay of the layer = 6.7 ps (outer) or 7.8 ps (inner); a pair with legs on two layers uses the smaller | 50 mil: AN91378 as quoted in OWN-PRD D-10 (the earlier run's "6.9 ps" was the same rule at the FR-4 delay). Context only, not the verdict: USB 2.0 high-speed unit interval is 2083 ps |
| SI-08 | Delay per mm per layer | reported at 2.5 and 5 GHz with the Dk used; no limit | none |
| SI-09 | Crosstalk between adjacent pairs (DS5 / DS8 side-by-side case first) | the **same limit the r3 FAIL was judged against**, quoted with its source; if that limit had no source it is WORKING and says so | Rule 0.5 above |
| SI-10 | 3D mesh convergence on each headline slice | between the two finest meshes: insertion loss at 2.5 GHz changes ≤ 0.1 dB and impedance ≤ 2 %; otherwise every number from that slice is UNMEASURED | WORKING (audit); the earlier run found a coarse-mesh result invalid |
| SI-11 | Reference plane under every pair segment | solid ground as nearest plane for 100 % of pair length; length over a gap or over split power reported in mm, any non-zero length is FAIL with the number | Stackup rule (D9) and OWN-PRD D-10 |
| SI-12 | Dielectric constants used | core 3.55 design (state 3.38 process sensitivity); bondply 3.52 at 10 GHz with the 2.5 GHz value stated as UNMEASURED and bracketed 3.42 to 3.62 | RO4000 data sheet p.3; RO4450F data sheet p.2 |
| SI-13 | Solder mask in the 3D model | if not modelled, outer-layer 3D impedance is biased high: state the bias from the 2D with-mask / no-mask pair, and do not issue an outer-layer impedance PASS from the 3D number alone | wrapper lane limit ("mask not modelled") |
| SI-14 | Eye, jitter, bit error rate, compliance | no simulation here produces them | UNMEASURED; needs hardware |
| SI-15 | Test coupon specification | present, names layer, width, gap, reference layers, target 90 ohm ±10 %, and the pressed thickness it will reveal | Package completeness; WORKING |

### 2a. Two limits, two verdicts (v1.2)

The limits in SI-03, SI-06, SI-07, STK-11 and SI-02 are routing-guideline figures and are tighter than the limits the earlier run judged against. Rule 0.5 forbids swapping one for the other. Report **both rows**, each with its own verdict, and never let a guideline FAIL read as a specification FAIL or a specification PASS hide a guideline FAIL.

| Check | Guideline limit (this file) | Earlier-run limit (as recorded by the SI lane and the requirements model; source as that lane cites it) |
|---|---|---|
| SuperSpeed insertion loss per channel at 2.5 GHz | 2.5 dB | 5.0 dB |
| SuperSpeed intra-pair skew | 0.64 / 0.75 ps | 15 ps |
| USB 2.0 intra-pair skew | 6.7 / 7.8 ps | 100 ps |
| Via stub resonance | 12.5 GHz | 7.5 GHz |
| Pair copper at solved geometry and coupled | 100 % | 80 % |
| Return loss | -10 dB to 2.5 GHz | same, plus -6 dB to 5 GHz |

## 3. Thermal, materials, vias (THM)

| ID | Check | Limit | Source of limit |
|---|---|---|---|
| THM-01 | Each part, each case: junction or case or ambient temperature (whichever the data sheet rates) | ≤ the data sheet maximum of **that** part, quoted with document and page | Part data sheets. Operating floor 0 °C (confirmed by the requirement owner, 2026-12-26). A part with no quoted rating is UNMEASURED |
| THM-02 | Derated junction temperature, informative column | ≤ the lower of 110 °C and (rated maximum minus 40 °C) | REFERENCE, recalled from ECSS-Q-ST-30-11C / NASA EEE-INST-002 and **not read first-hand by the audit**: report the column, give no PASS on it until someone quotes the clause |
| THM-03 | Plate cases | 0, +85, +105, +125 °C each reported; a case where a part exceeds its rating is FAIL for that case, not averaged away | Lane brief; OWN-PRD E-1 (not met at +125 °C is an allowed, honest result) |
| THM-04 | Vacuum case | conduction and radiation only, no convection term anywhere in the case; reported separately from the Earth-lab case | OWN-PRD E-5 |
| THM-05 | Laminate temperature | hottest dielectric cell ≤ 125 °C (the environment limit) and reported against Tg > 280 °C | OWN-PRD E-1; RO4000 data sheet. **Tg is not a continuous-use limit.** Rogers publishes no continuous operating temperature in the files on hand and warns that hydrocarbon materials change dielectric properties with prolonged exposure in an oxidative environment (PUB 92-005 p.4): long-term use at temperature is UNMEASURED |
| THM-06 | Dielectric conductivity used | RO4003C 0.71, RO4450F 0.65 W/m·K (through thickness); in-plane value not published: state the assumption and a ×0.5 / ×1.5 sensitivity | Data sheets |
| THM-07 | Energy balance per case | heat out within 1 % of heat in | WORKING (audit) |
| THM-08 | Mesh study | hottest-part temperature rise changes ≤ 5 % (or ≤ 2 K) between the two finest meshes; otherwise the matrix is UNMEASURED | WORKING (audit); earlier mesh study had to be corrected |
| THM-09 | Power map | each case names its electrical architecture (5 V as built, or the 12 V / 900 mA design that is **not on the board**) and total dissipation in W | Lane brief |
| THM-10 | Plated through via barrel fatigue | cycles to failure reported for 0 to +125 °C and -40 to +125 °C, plating 20 and 25 µm, strain concentration 1.0 and 2.5, with the copper constants named. **No required cycle count exists**, so the verdict is UNMEASURED; a comparison with 370HR is allowed as a ratio | IPC-TR-579 method (constants partly recalled: say which) |
| THM-11 | Via aspect ratio and plating | as STK-15; plating thickness is the fabricator's | REFERENCE (ECSS) |
| THM-12 | Outgassing, each material in the build | total mass loss ≤ 1.0 %, collected volatile condensable material ≤ 0.10 % (125 °C, 24 h, vacuum) | ASTM E595 screen as stated in Rogers PUB 92-304 and NASA; ECSS-Q-ST-70-12C Rev.1 (RML < 1.0 %, CVCM < 0.1 %). RO4003C: NASA row GSC24339 0.06 / 0.00: PASS (NASA data). RO4450F 0.37 / 0.05: **vendor data only, no NASA row: UNMEASURED** with the vendor value shown. Solder mask, legend ink, any coating or pad: UNMEASURED |
| THM-13 | Moisture | RO4003C 0.06 %, RO4450F 0.04 % (D24/23) reported; bake-before-assembly stated as a fabrication note | Data sheets; no limit: report only |
| THM-14 | Flammability | RO4003C has no UL 94 rating ("N/A"); RO4450F is V-0 | Data sheets. No project limit: report as a risk, not a verdict |

## 4. Package and board (PKG)

| ID | Check | Limit | Source of limit |
|---|---|---|---|
| PKG-01 | KiCad version | 10.0.x for every project file (board, schematic, symbols, footprints), by file format token | Owner request ("KiCad 10 format") |
| PKG-02 | ERC, DRC, unconnected, schematic parity | 0 / 0 / 0 / 0 with **zero exclusions**, on the author tree and on a fresh clone | Lane brief |
| PKG-03 | Stackup in the board file | rows recomputed from the board file hash to the `rows_sha256` in STACKUP-ROGERS.json; thickness 1.62 mm; material strings exactly `RO4003C` and `RO4450F` | Shared contract |
| PKG-04 | Copper unchanged | every track, via, zone and pad identical to PR #4 head bbe2880 (hash of the board with the stackup block, thickness line and title block removed) | Decision D10 |
| PKG-05 | In5 rule | pair copper on In5 = 0.000 mm, checked by script in the gate run | Decision D9 |
| PKG-06 | Package contents | Gerbers for all 8 copper layers + masks + paste + legend + outline, drill, IPC-2581, ODB++, position file, BOM, PDFs, STEP, MANIFEST with sha256 per file, zip sha256; every hash re-verified after writing | Lane brief |
| PKG-07 | Layer count and thickness in every output | 8 copper layers; stackup table in the fab drawing equals STK rows | Consistency |
| PKG-08 | Material wording | no flight-labelled document names 370HR or FR-4 as the selected stackup; the comparison set sits under `stackup/comparison-370HR/` with its label | Owner addendum |
| PKG-09 | Fab notes carry | "WORKING construction, not confirmed by any fabricator"; pressed thickness ASSUMED; Rogers technical-service review owed (more than six metal layers, single plies, about 750 psi); CU4000 foil; impedance coupon; export classification gate before any vendor step | Rogers PUB 92-005 p.1-2; lane rules |
| PKG-10 | Forbidden words | zero occurrences of "fab-ready", "ready for fabrication", "released for manufacture", "measured", "qualified", "flight-ready" as a claim about this board (a sentence saying it is **not** is fine) | Lane rules |
| PKG-11 | Gap list | FAB-READINESS-GAPS lists at least: fabricator confirmation, export classification, the three ECSS reference failures if the owner adopts ECSS (STK-12/14/15), OWN-PRD F-2 and F-3 tolerances (BLOCKED-EXTERNAL), STEP models missing, mask outgassing | This file |
| PKG-12 | Readiness verdict | the package verdict is "NOT ready for fabrication"; no lane may write PASS for readiness | Lane rules |
| PKG-13 | Head read-back | pushed SHA read back with `git ls-remote`, recorded with board sha256 and rows hash | Lane rules |

## 5. Wrapper (WRP) and requirements model (SysML)

| ID | Check | Limit | Source |
|---|---|---|---|
| WRP-01 | RO4003 coupon, 3D wrapper against 2D solver | difference stated in % per coupon from the run outputs; above 2 % it is recorded as a tool bias and applied under rule 0.3 | WORKING (audit) |
| WRP-02 | Mesh convergence evidence | as SI-10 | WORKING |
| WRP-03 | Patch 0001 (plane dropped by integer rounding) | applied, and a test shows the In1 plane present on the Rogers rows | wrapper notes |
| SYS-01 | Every requirement row | verdict UNMEASURED until bound to an evidence path, a stackup hash and a board hash | sysml brief |
| SYS-02 | Checker | accepts the model and rejects a planted error | sysml brief |
| SYS-03 | Material requirement | Rogers RO4003C + RO4450F is a requirement row with the owner addendum as source, not an option | Owner addendum |

## 6. What the audit will do with your report

After your REPORT.md is final the audit re-checks each verdict against the evidence path you give: confirm, downgrade or reject. Three things get a downgrade every time: a number with no hash binding, a PASS against a limit with no source, and a 3D number from a mesh with no convergence pair.
