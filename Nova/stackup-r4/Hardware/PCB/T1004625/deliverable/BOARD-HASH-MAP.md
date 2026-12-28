# T1004625 board file hashes: which result belongs to which board

> **This branch (candidate, not the default): board `266763e364b84d68cd8e97555f7f2db035a111df92b1a4cfa9f7f90b070b81c3`.** It is board `49fd5eef...` plus
> `tools/r4_warnfix.py`: track ends brought onto via centres, U1/U2 thermal holes marked as heatsink pads, 7 ground vias under
> UM1/UM4. Rule checks 0/0/0/0, also with the nine switched-off check types on (`../audit/warnings-49fd5eef/`). Text below that
> names another board as "this package" describes that earlier board. Simulation, calculation and file checks only.


A result (rule check, simulation, calculation) is bound to the SHA-256 of the board file it was taken on.
The board file changed several times in this run without any copper being moved. This table says which
hashes carry the same copper and the same stackup, so results stay attributable. Class of every line: TOOL
(text comparison of the files). Proof files: `conversion-evidence/board-hash-chain.txt`; re-run with
`python3 deliverable/tree_tools.py same-except-title OLD NEW`.

## Current routing (round 5, PR #4 at `bbe2880`), Rogers R1

| Board sha256 | What it is | Copper | Stackup | Title block |
|---|---|---|---|---|
| `c9da2fddd85150ade3a7e0abc863361429e9cb727c751b863d53365cd0feb5f9` | round-5 board as pushed to PR #4 | round 5 | earlier Rogers rows 1.600 mm | none |
| `a1aa48c4bef0818b49b0944b941da03ac725cd5209307b5c62b93dff1515e378` | the above after `stackup/apply_stackup.py` (the simulation copy) | identical | R1, rows `37776ac2...` | none |
| `db5ba4634317fa20df7ccc6e82698ca82eb3f72e2d5cae1a7019237d1e4448f2` | title-block step applied; previous board of this branch (commit `d7bcd52`) | identical | identical to `a1aa48c4` | rev B-PRELIM |
| `6fa12f9905a3bb4b31d2a673a94f8d1eb789d45a10c6bc81dfe1ab29ed6ec3ad` | the above after `tools/routefix_si.py` and `tools/refill_zones.py`; board of the previous package | **changed on 25 nets** (12 vias removed) | identical | rev B-PRELIM |
| `af6aa5d33fb6d2dd240091eb27bb0c45e253a8c05d939a17f3b31047e487cba9` | board of an earlier package: the above after `tools/r4_envelope.py` (hub part value CYUSB3314-88LTXS, also in title-block comment 2), `tools/r4_keepouts.py` (20 B.Cu rule areas, 29 ground vias) and `tools/refill_zones.py` | track segments identical to `6fa12f99` (0 removed, 0 added); **29 GND vias added**, zone fill differs round them | identical: **R1, rows `37776ac2...`** | rev B-PRELIM |
| `f0d31c2277ca827fdc319e057875a81455365d6117d5335f9ab84d51554cae80` | board of an earlier package: `af6aa5d3...` after `tools/r4_apply.sh` (R4 rows, R4 net classes, pairs re-drawn by `tools/r4_widen.py`, length match by `tools/r4_tune.py`) | **pair tracks re-drawn** (76.6 % of the coupled pair length at the target geometry, 21.7 % compact, 1.6 % neck); other nets' tracks and parts unchanged; 12 GND vias moved by 0.025 to 0.15 mm (corrected: the vias were not all unchanged) | R4, rows `bf458058...` | unchanged |
| `982745b4e590ded95adc93630333e579daa2bf888bec6a39d7ae4eba553db2da` | **board on this branch and in this package**: `f0d31c22...` after `tools/r4_push.py` and `tools/r4_snap_ends.py` (runs moved apart for crosstalk and spacing) | pair tracks of DS4, DS5 HTX, DS8 HTX and power / ID tracks moved sideways; 61.6 % of all pair copper at the target geometry; vias and parts unchanged | R4, rows `bf458058...` | unchanged |

`checks/copper-unchanged.txt`: the committed board is NOT copper-identical to `db5ba463` / `c9da2fdd`: it lists the changed nets
(pictures: `routing-old-vs-new.svg` for `db5ba463` to `6fa12f99`, `board-change-old-vs-new.svg` for `6fa12f99` to `af6aa5d3`).
Pair copper on `af6aa5d3` is the pair copper of `6fa12f99`: pair results taken on `6fa12f99` carry over by copper but were not re-run on the new hash.
Replaying `apply_stackup.py`, the title-block step, `routefix_si.py` and `refill_zones.py`
on the PR #4 board gives `6fa12f99` byte for byte (proved on that board; the replay to `af6aa5d3` was not re-proved). Results on `db5ba463` are history; bind to the new hash.

<!-- board-status:begin (written by deliverable/r4_docs.py) -->
Board of this package: `982745b4...`, construction R4 (rows `bf458058...`), made from board `f0d31c22...` by `tools/r4_push.py` (pairs and power
tracks moved apart for crosstalk and spacing; pair length mismatch unchanged) and `tools/r4_snap_ends.py`. Change record (`checks/copper-unchanged.txt`, TOOL): tracks changed on 31 nets, of which not pair nets: +3V3_A +3V3_B J4_ID_N J5_ID_N VBUS_J4 VBUS_J5 VBUS_J7; vias 0 removed, 0 added; rule areas 0 removed, 0 added; footprint values changed 0.
Pair copper (TOOL, `r4-fix-census.json`, counted per leg): 4130 leg-mm on 72 pairs; 61.6 % of ALL pair copper is at the target width and gap (67.7 % of the coupled part alone); 800 leg-mm (19.4 %) is in no in-band geometry (close necks, loose stretches, uncoupled fan-out).
Solved nominal impedance per geometry (CALCULATED, `stackup/pair-ladder.json`, rows `bf458058...`): outer target 0.3 / 0.17 mm = 89.06 ohm; compact 0.21 / 0.11 mm = 89.53 ohm; compact 0.15 / 0.1 mm = 95.39 ohm; compact 0.145 / 0.1 mm = 96.25 ohm; outer neck 0.14 / 0.11 mm = 100.68 ohm; inner target 0.16 / 0.125 mm = 89.38 ohm; inner neck 0.11 / 0.13 mm = 103.27 ohm. Window 81..99 ohm. Outside the window at nominal: 0.14 / 0.11 mm = 100.68 ohm, 0.11 / 0.13 mm = 103.27 ohm. Tolerance corners are solved for the target geometries only (all-worst corner FAILS); for the compact and neck geometries they are UNMEASURED.
Intra-pair length after matching (TOOL, `skew-report.md`): SuperSpeed worst 0.053 mm over 48 channels; USB2 worst 0.063 mm over 16 channels; budget 0.12 mm.
Pair to power track, 0.6 mm construction distance: FAIL (`tools/pair_neighbour_check.py`, record `../stackup/pair-neighbour-record.json`).
Less than 100 % of the pair copper at the target geometry is a FAIL against the owner's 90 ohm wording, with these numbers.
R4 is a WORKING construction: no fabricator has confirmed it, Rogers technical-service review is owed (`R4-AUDIT-NOTES.txt`).
Construction R1 (`../stackup/rogers-R1/`) and the Isola 370HR FR-4 stackup (`../stackup/comparison-370HR/`, NONCOMPLIANT / comparison-only) are kept for comparison.
<!-- board-status:end -->

## History, comparison only: round 3, PR #4 at `6174776` / `d023507` / `40423fd`: same board blob in all three)

| Board sha256 | What it is | Copper | Stackup | Title block |
|---|---|---|---|---|
| `ffd338fcfd71203d28624ba08ff9f6045dbdad3173269f17e9f5bb363053e2f4` | round-3 board as pushed to PR #4 | round 3 | Rogers RO4003C / RO4450F 1.600 mm (old) | none |
| `20a020b4e39cdbfe964caa6ddd450c97f4cb1d4a6e9ae796cc5c90eb4097fad6` | the above after `stackup/apply_stackup.py` (the simulation copy) | identical to `ffd338fc` | 8L Isola 370HR, 1.588 mm | none |
| `2e2462a90752efbad97190b6aa7bc2139cb4c488c27bf5f369b841785b45bf8a` | board of the FR-4 pass: the above after `deliverable/tree_tools.py title-block` | identical to `ffd338fc` | identical to `20a020b4` | rev B-PRELIM, "PRELIMINARY - NOT FOR FABRICATION" |

- `ffd338fc` -> `20a020b4`: 72 lines differ, all inside the stackup block, `(general (thickness))` and the
  `STACKUP` property; with those three items masked the files are identical.
- `20a020b4` -> `2e2462a9`: 9 added lines, the `(title_block ...)`; with the title block removed the new
  file hashes to `20a020b4...` exactly. **Copper, zones, footprints, rules and stackup are identical**, so a
  signal-integrity or thermal result taken on `20a020b4` is a result on the committed board `2e2462a9`.
- A result taken on `ffd338fc` has the same copper but the old Rogers stackup: geometry results (lengths,
  skew in mm, coupling, rule check) carry over; impedance, loss, delay and thermal results do not.

## Superseded routing (PR #4 at `2bca242`, before round 3)

| Board sha256 | What it is |
|---|---|
| `23ebad302b6b4270c5258f06d2fc612ac25a25011f92e080388d23b22330a80c` | old routing, Rogers stackup |
| `33113b48322189a1a17e70410711945f62bc3821534142179665d9f22c1f0b35` | old routing + 370HR stackup (this branch from `34fa9e2` to `41df8b4`) |
| `d73fa8c8a7a540e3663edace68e68448ad287810b8fce00893811fe2e38540e3` | old routing + 370HR + title block: proven identical to `33113b48` outside the title block, never pushed (the routing head moved first) |

Results on these three hashes are results on the superseded routing. They are not results on the committed board.

## Re-applying on a newer routing head

    python3 stackup/apply_stackup.py                                   # stackup block, thickness, STACKUP property
    python3 deliverable/tree_tools.py title-block T1004625-Orin-Camera-Connection.kicad_pcb
    python3 tools/routefix_si.py T1004625-Orin-Camera-Connection.kicad_pcb    # SI fixes; fails if the routing it edits has moved
    python3 tools/refill_zones.py T1004625-Orin-Camera-Connection.kicad_pcb
    tools/r4_apply.sh                      # R4 rows, pair geometry, length match, documents; fails unless the rule checks are 0
    deliverable/regen_tree.sh --write      # schematic + symbol library saved by KiCad 10; then checks format + replay
    python3 deliverable/tree_tools.py fp-pin T1004625.pretty T1004625.pretty   # only if a new footprint without ids was added

The stackup and title-block steps are text transforms that touch no copper; `routefix_si.py` moves copper and is idempotent.
Nothing here is built or measured; the board is not released for fabrication.
