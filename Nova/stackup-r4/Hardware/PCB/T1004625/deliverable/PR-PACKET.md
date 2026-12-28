# PR packet: T1004625 Rogers stackup and KiCad 10 deliverable (draft text, NOT posted)

<!-- board-status:begin (written by deliverable/r4_docs.py) -->
> The text below was written for board `db5ba463...` on branch `fable/stackup-sim-20261226` and construction R1. The package beside it is now built from
> board `982745b4...` (construction R4, pairs re-drawn; `BOARD-HASH-MAP.md`, `README.md`). Revise the text below before any use. Not posted anywhere.
<!-- board-status:end -->


Branch `fable/stackup-sim-20261226` on `barkleesanders/StrongBox`, containing PR #4 up to
`bbe2880`. Nothing has been merged into PR #4 or main, posted, sent or ordered. Design data only: nothing is built
or measured; the board is NOT ready for fabrication. Export classification (EAR 9A515 / ITAR) is unresolved,
counsel owed, before any vendor step.

---

## Title

T1004625: Rogers RO4003C / RO4450F 8-layer 1.6 mm working stackup on the round-5 routing, KiCad 10 project and deliverable (design data, not for fabrication)

## Summary

- **Board.** PR #4 routing at `bbe2880` (board `c9da2fdd...`), copper unchanged (`checks/copper-unchanged.txt`),
  plus two scripted text steps: the Rogers stackup (`stackup/apply_stackup.py`) and the title block. Board on this
  branch: `db5ba463...`.
- **Stackup.** Working construction R1, not confirmed by any fabricator: RO4003C cores 0.305 / 0.406 / 0.305 mm,
  four single RO4450F plies, foil-bonded outers, one press cycle, 1.620 mm with mask. Rows sha256 `37776ac2...`.
  Pressed thickness ASSUMED. The routed geometry is kept (outer 0.14 / 0.11, inner 0.11 / 0.13 mm): nominal
  86.5 / 90.8 ohm, inside 81..99; tolerance corners FAIL the window (CALCULATED, `stackup/STACKUP.json`).
  The Isola 370HR FR-4 set of the previous pass is NONCOMPLIANT and kept only for comparison
  (`stackup/comparison-370HR/`).
- **New rule.** No differential pair copper on In5.Cu: 0.000 mm, checked by `deliverable/in5_rule.py` and by
  `T1004625-Orin-Camera-Connection.kicad_dru` (shown to fire on a planted track).
- **Deliverable.** `deliverable/make_deliverable.sh` regenerates Gerbers, drill, IPC-2581, ODB++, IPC-D-356,
  pick-and-place, BOM, PDFs, STEP, per-file sha256 manifests and a zip.

## Rule checks (KiCad 10.0.9, zones refilled)

| Check | Result |
|---|---|
| ERC / DRC / unconnected / schematic parity | 0 / 0 / 0 / 0, author tree and fresh clone |
| Exclusions | 0. The project's inherited severity settings switch off 4 ERC and 5 DRC check types (listed in `gates/GATES.txt`). With all of them on: ERC 0; DRC 23 (21 track_not_centered_on_via, 2 footprint_type_mismatch), unconnected 0, parity 0 |
| Generator BOM against schematic | agrees: 489 parts, 0 without a part number |
| KiCad 10 format | 9 of 9 project files |
| Sources replay to the committed board | byte for byte (`deliverable/regen_tree.sh --check`) |

`pcb_gate.py`: **6 PASS, 1 FAIL, 9 UNMEASURED**. G3 pair coupling FAIL (DS3 and DS6 USB 2.0 at 79.0 % / 79.1 %, under the assumed
80 % screen). G4 (claims): C4 and C5 are re-run on board `982745b4` (2D cascade, `../sim/openems/rogers-R4/results/`); the older simulated values on earlier boards are superseded.

## Simulation

SI and thermal results on the R1 rows are filed separately under `sim/`; no pass / fail from them is
claimed here. Results on FR-4 or earlier boards are comparison-only.

## Open owner decision and tolerance findings

R1 is a working construction, not a final one. With Rogers' published ply tolerance and every other term at its
worst the thickness is 1.374 to 1.816 mm, outside the 1.44 to 1.76 mm window at both ends. It fails ECSS-Q-ST-70-12C (a reference, not an imposed standard)
on two-ply, 0.100 mm dielectric and via aspect. Foil type is not chosen; inner copper is 0.5 oz only.
See `deliverable/R1-AUDIT-NOTES.txt`.

## Open items

Full list with owners: `deliverable/FAB-READINESS-GAPS.md`. Main ones: fabricator confirmation of the stackup;
export classification; pair-coupling gate; impedance tolerance corners; SI and thermal verdicts to be read from their reports; parts below the
temperature range; screw-lock connector decision; no prototype.

## Do not

Merge without the design owner's explicit approval; send files to any vendor; treat any number here as measured.
