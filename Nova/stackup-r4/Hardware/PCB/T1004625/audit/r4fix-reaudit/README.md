# Independent re-audit of the last fix round on the R4 board (T1004625)

**Simulation, calculation and file inspection only. Nothing was built or measured. Construction R4 is a working
construction that no fabricator has confirmed. The board is not ready for fabrication; no fabricator or vendor step
follows from this note; any such step is on hold pending owner review.**

Subject: branch `fable/stackup-r4-20261227`, the commits after `3b42528` up to `f4606be`, and the package carried at
`2868bf4`. Everything below was reproduced from a fresh clone with KiCad 10.0.9 by the auditor's own commands; the
auditor did not write the work under audit. Board sha256 `982745b4e590ded95adc93630333e579daa2bf888bec6a39d7ae4eba553db2da`,
stackup rows sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`, package zip sha256
`b82806c88c28b07c2eb0eada0089837090ae4cb98224db4a2f987f82b907f237`. Date of the audit: 2026-12-27.

## Result in plain words

The numbers of the fix round reproduce. No claim was found to be false. Four things are weaker than the headline
figures suggest, and the owner should read them before relying on a PASS:

1. The rule check is 0 / 0 / 0 / 0 only with nine check types switched off (KiCad defaults). With them on, this
   board has **24 warnings**: 22 tracks not centred on their via and 2 footprint-type mismatches.
2. Every crosstalk PASS is a nominal 2D result against a working limit that has no sourced value, with both pairs
   modelled at the target width and gap even where the copper is narrower.
3. Of the 11 PASS rows only one (no pair copper on In5) is a plain measured-against-a-rule pass. The others are
   nominal-only, against a working limit, against the weaker earlier limit, or a statement of inputs.
4. Two of the eight multiplexers (UM1, UM4) have no ground via inside their exposed pad; the nearest ground via
   is 2.3 mm from the pad centre. The others have 1 to 4.

## Findings

| # | Claim under audit | Verdict | What the re-run gave |
|---|---|---|---|
| 1 | Crosstalk DS8 -37.3 dB, DS5 -38.0 dB, USB 2.0 DS4 beside DS5 -40.2 dB | CONFIRMED | Same three values from `sim/openems/rogers-R4/run_r4.sh` on this board. The five `nets.json` files match the committed ones except the last digit of one delay value |
| 2 | The gap profile was solved, not the median gap | CONFIRMED | `crosstalk()` cascades 8, 14 and 36 gap sections for the three cases. Limits of the method: sections are ordered along the long axis of the run (not the true route order), one leg per couple is used, both pairs are solved at the target geometry |
| 3 | The limit is the one in the acceptance list | CONFIRMED (working limit) | -34 dB is the limit the earlier FAIL was judged against. It has no source, so each PASS is "PASS (working limit)" |
| 4 | All listed couples pass | CONFIRMED | 7 cases, worst -37.3 dB. For DS5 the far-end figure (-37.5 dB) is worse than the near-end figure that is quoted (-38.0 dB); both pass. DS4 beside DS5 is judged to 0.48 GHz only; to 2.5 GHz its near-end figure is -27.1 dB, which is outside the USB 2.0 band and outside this check |
| 5 | The list of couples is complete | REFUTED in part, no failing couple found | The list holds parallel runs of 3 mm or more. The auditor's scan (`pair_scan.py`: any same-layer pair copper closer than 0.70 mm edge to edge, 3 mm or more) finds 34 couples against 7 listed. The other 27 are breakouts at the receptacles and hubs, 3.2 to 6.9 mm long, closest approach 0.10 to 0.20 mm. Solved with the project's own solver down to 1 mm of parallel run: 47 cases, 0 above -34 dB, worst unlisted case -41.5 dB. Not covered by any of this: other layers, power or control tracks as the aggressor, tolerance corners, 3D |
| 6 | Failing rows of the SI table went from 11 to 9 | CONFIRMED | Current scripts on the earlier board `f0d31c22...`: 9 PASS / 11 FAIL / 6 UNMEASURED with -30.3, -30.8, -32.1 dB. On this board: 11 / 9 / 6. The table committed before the fix shows 10 FAIL because it used the older median-gap method |
| 7 | ERC / DRC / unconnected / schematic parity 0 / 0 / 0 / 0 | CONFIRMED, with the scope below | KiCad 10.0.9, all severities, also with zones refilled and all track errors reported: 0 / 0 / 0 / 0, no exclusions, no severity overrides in the project file |
| 8 | Check types that are off | LISTED | DRC: `missing_courtyard`, `track_not_centered_on_via`, `tuning_profile_track_geometries`, `footprint_filters_mismatch`, `footprint_type_mismatch`. ERC: `single_global_label`, `four_way_junction`, `simulation_model_issue`, `footprint_filter`. With all nine set to warning on a copy of the project: DRC 24 warnings (22 `track_not_centered_on_via`, 2 `footprint_type_mismatch`), ERC 0. A zero with the check off is not a pass for these two types. The 0.6 mm custom rule covers zone fill beside pair tracks only; track-to-track distance is not a rule and stays FAIL in the pair-to-power check |
| 9 | Evidence-ledger gate: 6 PASS / 1 FAIL / 9 UNMEASURED | CONFIRMED | Identical output once the package is unpacked where the README says. Without that step the gate reads 4 / 2 / 10. The FAIL is the pair-coupling gate (DS3 79.0 %, DS6 79.1 %). The gate's first line records the upstream branch head as read at 13:50 UTC; that head is unchanged. The gate reads the rule-check counts from the ledger; finding 7 is the independent run |
| 10 | Precheck reading | UNMEASURED | `pcb-check precheck` on this board: PASS 0, FAIL 0, UNMEASURED 121, exit 3. The repository carries no precheck configuration, so no class is gated. The five figures the fix round quoted were read by hand |
| 11 | Package manifest 118 of 118 | CONFIRMED | 118 manifest lines, all match the zip by sha256 and size. The zip holds 120 files: the 118 plus `MANIFEST.tsv` and `MANIFEST.sha256`. Board, schematic, project and rule file inside the package are byte-identical to the tree. 84 package files have a byte-identical file in the tree; the other 36 are generated outputs that exist only in the zip. Regenerated from the tree board: 8 copper layers, board edge and both drill files are identical to the package apart from date lines |
| 12 | Stale content in the package | FOUND (minor) | `docs/STACKUP.json` and `docs/STACKUP-TABLE.md` still say the stackup was solved against board `6fa12f99...`, an earlier board. `checks/contract-old-vs-new/` is history, as the README says. The manifest header names commit `203b886`, one commit before the one that carries the package |
| 13 | SI table 11 PASS / 9 FAIL / 6 UNMEASURED | CONFIRMED | Recounted from the table and from `requirements.json`, and regenerated: same rows, same verdicts |
| 14 | Via count unchanged (1451) | CONFIRMED | 1451 on `f0d31c22...` and on this board |
| 15 | Pair to power track, leg-mm inside 0.17 / 0.3 / 0.6 mm = 38.9 / 141.8 / 414.0 | CONFIRMED | `tools/pair_neighbour_check.py` gives the same figures; the 0.6 mm rule itself is FAIL |
| 16 | Length mismatch 0.053 / 0.063 mm | UNVERIFIABLE here | Read from the committed `skew-report.md`; the tool was not re-run in this audit |

## The 11 PASS rows, one by one

| Row | Why it is weaker than a plain PASS |
|---|---|
| SI-01a | nominal only, and only the target geometry: 38 % of the pair copper is at another geometry (rows SI-01d, SI-01f, SI-02 are FAIL) |
| SI-03 | marginal (2.29 dB against 2.5 dB); the multiplexer loss is a typical value, copper roughness is assumed |
| SI-03e, SI-06e | the same results against the weaker limit of the earlier run; they add no evidence |
| SI-06 | nominal delays from the 2D cascade; no 3D model of this board exists |
| SI-07 | nominal; the evidence-ledger gate reads the skew of the same USB 2.0 pairs as UNMEASURED because their legs run on different layers |
| SI-09a, SI-09b | working limit, nominal, 2D, target geometry for both pairs (finding 5) |
| SI-12 | a statement of the material values used, not a check against a limit |
| STK-11 | working limit; bare stub, pad capacitance not included |
| STK-09 | plain pass: 0.000 mm of pair copper on In5 |

Counts do not change (11 / 9 / 6). Read as: 1 plain PASS, 1 statement, 4 against a working or weaker limit, 5 nominal-only.

## Fixes for the owner (the audit changed nothing on the board)

1. Centre the 22 tracks that do not end on their via centre, or turn the check on and waive each case with a reason.
   Resolve the 2 footprint-type mismatches.
2. Add ground vias in the exposed pads of UM1 and UM4 (0 now) and bring the others (1 to 4) to one count.
3. Put the precheck configuration in the repository so the five cheap geometry classes are gated by the tool.
4. Add the short breakout couples to the crosstalk list (lower the 3 mm floor to 1 mm) and solve the close ones at the
   routed geometry, not the target geometry.
5. Rebuild the package documents that still name board `6fa12f99...`.
6. Give the crosstalk and return-loss limits a source, or keep every row against them marked as a working limit.

## How to repeat

    kicad-cli sch erc --severity-all --format json -o erc.json T1004625-Orin-Camera-Connection.kicad_sch
    kicad-cli pcb drc --severity-all --schematic-parity --format json -o drc.json T1004625-Orin-Camera-Connection.kicad_pcb
    bash sim/openems/rogers-R4/run_r4.sh . <outdir>
    python3 audit/r4fix-reaudit/pair_scan.py T1004625-Orin-Camera-Connection.kicad_pcb 0.70 scan.json
    python3 tools/pair_neighbour_check.py T1004625-Orin-Camera-Connection.kicad_pcb

Machine-readable summary: `findings.json`.
