# Blind vias for the four pairs that keep a stub (final stub solution of this branch)

Simulation, calculation and file checks only. Nothing here was built or measured. No fabricator has seen or
confirmed any of this, and it is not a release for fabrication.

## What it is

On this branch USA_HTX and USB_HTX are re-planned by hand onto the outer layers (see `README.md`), so their vias are
used over their whole length. The four pairs that could not be moved without making a requirement row worse,
DS3_HRX, DS4_HRX, DS6_HTX and DS7_HTX, get blind vias:

- 16 vias (two per leg) change from through vias to KiCad via type "blind", top layer to In2, same position, same
  0.20 mm drill and 0.40 mm pad. No track, part or zone outline moves.
- Transform: `tools/r4_stub_blindvia.py` with `tools/r4_stub_blindvia.json`. Vias are found by net name (every via
  on the listed pair nets); the tool stops if a net does not carry exactly the expected number of vias. `--check`
  exits 0 only if every listed via is blind on that layer pair.
- Rule added to the board rule file: `R4-BLIND`, blind vias are allowed on the SuperSpeed pair class only. A blind
  via planted on a ground net is reported by the rule check (1 violation, see `summary-blindvia.json`).

Apply order on a base board: `tools/r4_stub_replan.py` (the two manual pairs), then `tools/r4_stub_blindvia.py`,
with the `R4-BLIND` rule present in the rule file.

## Result (calculated)

| Item | Base board | Manual re-plan only | With blind vias | Limit |
|---|---|---|---|---|
| SuperSpeed vias with a stub over the limit | 24 of 24 | 16 of 24 | 0 of 24 | 0 |
| Longest SuperSpeed stub | 1.083 mm | 1.083 mm | 0.000 mm | 0.38 mm (TI SLLSES1E) |
| ERC / DRC / unconnected / parity | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 |
| Same with the nine default-off check types on | 24 warnings | 24 (same ones) | 24 (same ones) | 0 new |
| Netlist | 339 nets | 339 of 339 | 339 of 339 | identical |
| Thermal holes under each hub | 36 / 36 | 36 / 36 | 36 / 36 | 36 |

The stub figure is the unused barrel from layer centres (design pre-check, which reads the via span); it is not a
resonance result. Added length 0 and skew unchanged for the four pairs: only the via span changes.

**The 2D cascade does not see the change.** Its via model and its stub census take every via as full length, so its
channel rows for the four pairs are identical before and after (for example DS7_HTX TX2: insertion loss 2.03 dB,
return loss -9.60 / -9.48 dB at both steps) and its stub row still prints 16 of 24. The benefit of the shorter
barrel is therefore NOT shown by any number here; the cascade needs a span-aware via model before it can show it.

## Manual re-plan or blind via for USA_HTX and USB_HTX

Once one blind via exists the second press cycle is needed anyway, so the manual route has to be better on the
rows. Both pairs stay manual:

| | USB_HTX manual (applied) | USA_HTX manual (applied) | Blind via instead |
|---|---|---|---|
| Insertion loss 2.5 GHz, TX1 / TX2 | 1.39 / 1.70 -> 1.13 / 1.45 dB | 1.47 / 1.87 -> 1.22 / 1.59 dB | unchanged in the cascade |
| Return loss, hub side | -13.12 / -10.53 -> -13.94 / -10.41 dB | 0.05 / 0.12 dB worse | unchanged in the cascade |
| Return loss, far side | -12.05 / -9.71 -> -14.56 / -10.52 dB | see `summary.json` | unchanged in the cascade |
| Skew | 0.10 / 0.02 -> 0.06 / 0.02 ps | 0.13 / 0.25 -> 0.04 / 0.16 ps | unchanged |
| Vias added | 0 (4 before, 4 after) | 0 | 0 |
| Nearest ground via to the hub-side layer change, N / P leg | 0.81 / 1.14 mm (same via positions as before) | 1.39 / 1.07 mm; none can be added within 1.0 mm of the pair centre (nearest 1.22 mm) | USB_HTX: the same 0.81 / 1.14 mm |
| New neighbours | none over the working limit | one, -47.6 dB | none |
| Line on the two-press stack | bottom layer, row unchanged | bottom layer, row unchanged | In2, row must be re-solved |

The last row decides it: with two press cycles the In2 and top-layer copper get thicker and their pair widths must
be re-solved, while the bottom layer keeps its solved row. The two manual pairs run on the bottom layer. USA_HTX is
the closer call (no ground via beside its layer change, return loss a hair worse); moving it to a blind via instead
is one edit: take it out of `tools/r4_stub_replan.json` and add it to `tools/r4_stub_blindvia.json`.

## Narrow sections after the via

Not widened in this change. USA_HTX: a wider section was tried in the first round and made the 2D row worse
(`widen-after-via-trial.json`). USB_HTX: no 0.11 mm section remains; 0.21 / 0.11 mm for 7.3 mm beside the hub,
which is the solved 90 ohm bottom-layer geometry. The four blind-via pairs keep their In2 narrow sections (the
longest is DS3_HRX, 16.9 mm at 0.11 mm); no widening was tried on them, and the In2 geometry has to be re-solved
for the two-press stack first.

## What it costs: the stackup

Construction R4 is pressed once: top foil, two bondply sheets, core In1 / In2, two sheets, core In3 / In4, two
sheets, core In5 / In6, two sheets, bottom foil. A via that ends on In2 cannot be made that way with a plated
through hole.

Sequential build assumed (ASSUMED, no fabricator confirmation, no cost figure):

1. Press 1: top foil + two bondply sheets + core In1 / In2. Drill the 16 holes through this 0.48 mm sub-assembly
   and plate them. Hole depth to drill is 2.4 to 1.
2. Press 2: that sub-assembly + the rest of the stack. Then the through holes are drilled and plated as now.

Consequences (values to be re-solved on the two-press stackup rows, none of them is solved here):

- **Press cycles: 1 -> 2.** Whether the bondply and the first-pressed layers tolerate a second cycle in this stack
  is a question for the laminate maker and the fabricator.
- **In2 copper thickness** grows with the sub-assembly plating (ASSUMED about 0.018 -> 0.04 mm); every In2 pair
  geometry, including the USB 2.0 ones, must be re-solved.
- **Top copper thickness** is plated twice (ASSUMED about 0.043 -> 0.065 mm); the top-layer pair geometry must be
  re-solved. The bottom layer keeps 0.043 mm.
- **Bondply between In2 and In3, board thickness, registration** of In1 / In2 to the other cores: all change and
  must be recomputed with their tolerances.
- **Board file.** The stackup block and its row hash (`bf458058...`) are NOT changed on this branch. Every
  impedance, loss, return-loss, skew-in-time and thickness figure in this folder is bound to those rows and must be
  re-run on the two-press rows. Not bound to the rows: the gate counts, the netlist check, the via count and span.

Not chosen: drilling the blind holes to a controlled depth after a single press. A 0.20 mm hole 0.48 mm deep is
2.4 to 1; blind-hole plating is commonly quoted at about 1 to 1 (not checked with any fabricator).
