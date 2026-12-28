# R4 pair re-route: PARTIAL, FAILS DRC. Not a board of record.

Nothing here replaces the board in the folder above. (When this was written that board kept the R1 pair widths. Update 2026-12-27: the board above is now on the R4 rows with the pairs re-drawn in place by tools/r4_apply.sh, rule checks 0; this folder stays as the record of the router attempt that did not finish.)
Geometry and rule checks only: nothing built or measured; not fabrication-ready. Export classification (EAR 9A515 / ITAR)
is unresolved and counsel review is owed before any fabricator or vendor step.

Target: F.Cu / B.Cu pairs 0.30 / 0.17 mm, In2.Cu 0.16 / 0.125 mm (construction R4).

## Pair routing with the automatic router (pairs only, empty board, 72 pairs = 144 nets, 216 routing units)
| run | units clean | pair nets blocked | pairs blocked |
|---|---|---|---|
| Present widths (control), no necks | 205 / 216 | 22 / 144 | 11 / 72 |
| R4 widths, no necks | 195 / 216 | 40 / 144 | 20 / 72 |
| R4 widths, breakouts necked to 0.14 / 0.11 mm | 198 / 216 | 34 / 144 | 17 / 72 |

The control shows the router alone does not reach a complete route even at the present widths: the committed board also
carries hand-designed connector templates and later edits. The B-row pairs run coupled through a 0.6 mm corridor between
the receptacle pad rows; a 0.30 / 0.17 mm pair needs 0.95 mm with clearances, so the present template cannot take R4
widths without a neck or a new escape.

## The partial board
Pair stage of the necked full run, with the R4 stackup and net classes written into the copy. Single-ended and power nets
are NOT routed. Gate result (KiCad 10.0.9): DRC 249 (88 shorts, 88 mask bridges, 63 isolated copper, 8 clearance,
2 footprint mismatch), unconnected 499, schematic parity 46, ERC 0. 85 % of its pair copper is at full width.

## Replay (KiCad 10, g++, numpy; scratch copy of the design folder)
`GEOM=neck python3 tools/r4_feas.py` (pairs only), `GEOM=neck python3 tools/r4_route.py` (full),
`python3 tools/r4_fit.py <board> <out.json>` (widen-in-place bound), `python3 tools/r4_netclasses.py <project.kicad_pro>`.
