# T1004625 construction R4 and the R4 board: independent audit

**Simulation, calculation and file inspection only. Nothing was built or measured. R4 is a working construction that no
fabricator has confirmed. The board is not ready for fabrication. Any fabricator or vendor step waits on export
classification (EAR 9A515 / ITAR, unresolved, counsel owed).**

- Board audited: `T1004625-Orin-Camera-Connection.kicad_pcb`, sha256 `f0d31c2277ca827fdc319e057875a81455365d6117d5335f9ab84d51554cae80`
- Stackup rows: R4, rows sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6` (recomputed here from the published definition: equal)
- Branch head read: `e90516c`; the later head `332c002` carries the same board and the same package zip
- Compared against: the pinned routing (PR #4 head `bbe2880`, board `c9da2fdd...`) and the previous default board (`af6aa5d3...`)
- This audit wrote no board and no simulation model of the branch. It read the files with its own scripts (`scripts/`),
  ran KiCad 10.0.9 itself, and ran its own multi-conductor line solve on the published rows. Every number below is on the
  board hash and rows hash above. "leg-mm" is copper length counted per pair leg.

## What it comes to

The rule-check, netlist, hash and package claims hold. The pair-copper headline numbers are kinder than the board:
62 % of all pair copper is at the target geometry (the branch says 76.6 % of the coupled part), and 19 % sits in no
in-band geometry (the branch headline says 1.6 % neck). Widening moved pairs closer to each other and to power tracks.
Two crosstalk verdicts change: USB 2.0 DS4 beside DS5 is a FAIL, not a pass, and SuperSpeed crosstalk now fails on two
port pairs where the previous board had none. The rule "0.6 mm from a pair to any same-layer copper" is met for the
copper pour only.

## Verdict per claim

| # | Claim (where it is made) | Verdict | What this audit measured |
|---|---|---|---|
| 1 | Rule check 0 violations, 0 unconnected, 0 schematic mismatches, 0 electrical-rule errors (`deliverable/gates/GATES.txt`) | **confirmed** | Own run: 0 / 0 / 0 / 0. A scratch copy with one segment removed and one widened gave 4 violations and 1 unconnected, so the check does react (`results/rule-check.json`) |
| 2 | Connectivity unchanged (`deliverable/BOARD-HASH-MAP.md`) | **confirmed** | Pad-to-net map identical on all 2130 netted pads from the pinned board to this one. Own copper-overlap check: each of the 331 nets without a plane or pour is one copper island. No dangling, duplicate or zero-length pair segment |
| 3 | Copper change is pair copper and fill only (`deliverable/checks/copper-unchanged.txt`) | **confirmed, one sentence downgraded** | Pinned board to this board: tracks changed on 144 nets, all of them pair nets; no other net's track changed. Also changed, each named in the branch record: 12 pair vias removed (SI fixes), 29 ground vias added (mux lands), 20 B.Cu rule areas, hub part value, F.Cu pour 33.84 to 32.55 mm2. The table cell "other nets' tracks, vias and parts unchanged" is wrong on vias: 12 ground vias were moved 0.025 to 0.15 mm in the R4 step |
| 4 | 76.6 % of coupled pair length at the target geometry (`r4-widen-report.json`) | **downgraded** | By measured width and gap (gap within 0.0075 mm): 2546 leg-mm at target = 73.1 % of the 3483 mm the branch calls coupled, and 61.7 % of all 4128 mm of pair copper |
| 5 | 1.6 % (57.4 mm) left at the routed neck | **downgraded** | The figure is the generator's own count of one case. On the board: 109 leg-mm at the routed width beside its partner (gap up to 0.135 mm), 252 leg-mm at the routed width 0.135 to 0.30 mm from its partner (110 to 132 ohm), 371 leg-mm with no partner within 0.30 mm. In no in-band geometry: 795 leg-mm, 19.3 % of pair copper. The SI table of the branch (SI-01d, 10.2 to 24.4 % per channel) agrees with this; the headline does not |
| 6 | Neck lengths; the 2D cascade covers them | **confirmed, with three things not covered** | Longest unbroken out-of-band stretch 7.7 mm; one stretch of 7.5 mm or more, 65 between 3 and 7.5 mm, 965 shorter. The cascade models every 0.05 mm at its own width and gap, including the loose and uncoupled classes. Not covered: legs of unequal width side by side (134 leg-mm, about 65 of them differing by more than 0.02 mm), copper beside the pair (rows 9, 10), width steps |
| 7 | Nominal impedance of each rung (`stackup/pair-ladder.json`) | **confirmed** | Own geometry build: outer 89.2 / 89.8 / 95.7 / 96.6 ohm, outer neck 101.0; inner 89.7 / 89.2 / 92.8, inner neck 103.7. All within 0.4 ohm of the branch. Tolerance corners of the compact rungs stay UNMEASURED, as the branch says |
| 8 | Intra-pair length mismatch worst 0.053 mm SuperSpeed, 0.063 mm USB 2.0, budget 0.12 mm (`skew-report.md`) | **confirmed in budget; worst figure downgraded** | Total copper per leg: SuperSpeed worst 0.065 mm (DS5_HTX), the same figure the branch's own ledger prints. USB 2.0 legs run on different layers; their time figure (5.1 ps of 6.62 ps) was not re-derived here |
| 9 | 0.6 mm from pair tracks to same-layer pour (`.kicad_dru` rule R4-POUR) | **confirmed for pour; rejected as the stated construction rule** | Pour: minimum 0.6005 mm (previous board 0.1005 mm, 2.85 leg-mm under 0.6). The construction rule reads "0.6 mm from pair edge to any same-layer copper" (`deliverable/R4-AUDIT-NOTES.txt` E). Against tracks, pads and vias of other nets: 2082 leg-mm (50 %) are within 0.6 mm, 922 within 0.3 mm, 280 within 0.15 mm. No rule checks this |
| 10 | Power and control tracks beside pairs (no claim made; found here) | **new finding** | Non-pair tracks within 0.3 mm of a pair leg: 91 leg-mm before widening, 189 after; within 0.17 mm: 33, then 64. Longest: +3V3_B beside USB_HRX 27 mm (was 2.6), +3V3_A beside USA_HRX 17.5 mm (was 2.8), VBUS_J7 beside DS8_HTX 10.8 mm and DS7_HRX 9.6 mm at 0.122 mm (new). A 0.25 mm track 0.125 mm from one leg pulls the target pair from 89.2 to 86.1 ohm and unbalances the legs by 9 % (CALCULATED). The root-sum-square corner of 83.5 ohm would then sit near 80.4, under the 81 ohm limit (ESTIMATE: the shift applied to the corner) |
| 11 | SuperSpeed crosstalk SI-09a "FAIL MARGINAL", -30.5 dB on DS8 (`REQUIREMENTS-R4.md`) | **FAIL confirmed; "marginal" rejected** | Own solve gives -30.5 dB for DS8_HRX beside DS8_HTX (17 mm at 0.33 mm): 3.5 dB over the working limit. DS5_HRX beside DS5_HTX is -32.4 dB with the measured gap profile (19.6 mm at 0.30 to 0.35 mm, 23.5 mm at 0.40 to 0.50 mm); the branch passes it at -34.2 dB by solving one run at the median gap. The previous board had no SuperSpeed pair within 0.70 mm of another: widening brought this back |
| 12 | USB 2.0 crosstalk SI-09b PASS, -37.7 dB | **rejected: FAIL** | DS4 beside DS5 on In2.Cu runs 10.6 mm at 0.10 to 0.125 mm (minimum 0.102; 0.150 before widening) and 8.9 mm at 0.125 to 0.15 mm. With that profile: -30.6 dB up to 0.48 GHz against -34 dB. The branch solves one 49.7 mm run at the median gap of 0.305 mm. The same method here gives -38.1 dB, so the difference is the method, not the solver |
| 13 | Connector rows after widening (no claim made) | **new finding, small** | TX2 beside RX2 at the receptacles: minimum gap 0.115 to 0.127 mm on six ports (0.31 mm before), under 1 mm long below 0.3 mm. Solved -37.7 dB: inside the working limit |
| 14 | Disabled rule-check types (`GATES.txt`) | **confirmed** | The project file carries no severity override and no exclusion. The five board and four schematic check types ignored are the KiCad defaults; none concerns clearance or connection. The rule check does not judge pair width or gap against target, length match, or distance to other copper |
| 15 | Package bound to board and rows (`deliverable/`) | **confirmed, one gate gap** | Zip sha256 `39d6c6ad...e413` equals its record; the board inside is `f0d31c22...`; the manifest names commit `f6df4dc` and the board hash. No file changed after packaging is inside the zip. Gap: on this board the ledger gate prints "no copper path pad to pad" for the DS8 USB 2.0 pair (0 such lines on the previous board). The net is connected (rows 1, 2), so that channel's length match is unjudged in the ledger |
| 16 | No pair copper on In5.Cu | **confirmed** | Pair tracks exist on F.Cu, In2.Cu and B.Cu only |
| 17 | At least 9 ground vias in each mux land | **confirmed** | 9, 9, 9, 9, 9, 9, 11, 9 |
| 18 | Wording: nothing claimed as built, measured or ready for fabrication | **confirmed** | No such wording in the R4 files. Overstatements are rows 3, 4, 5, 11, 12, and the commit title of `f6df4dc` ("pairs re-drawn at 0.30/0.17 and 0.16/0.125 mm": true for 62 % of the pair copper) |

Limits used: 81 to 99 ohm from the project requirement D-10; -34 dB is the branch's working crosstalk limit, with no
standard behind it; 0.12 mm from the vendor layout guide quoted in the branch.

## Requirement verdicts that change

| ID | Branch verdict | Audit verdict | Value | Limit | Evidence |
|---|---|---|---|---|---|
| SI-09a | FAIL MARGINAL | FAIL | -30.5 dB (DS8), -32.4 dB (DS5) | <= -34 dB, working | `results/solve-neighbour-crosstalk.json`, `results/proximity-f0d31c22.json` |
| SI-09b | PASS (working limit) | FAIL | -30.6 dB to 0.48 GHz | <= -34 dB, working | same |
| R4-GEO | FAIL, 76.6 % | FAIL, 73.1 % of coupled, 61.7 % of all pair copper | 2546 of 4128 leg-mm | 100 % less pin necks | `results/census-f0d31c22.json` |
| R4-NECK | FAIL, 1.6 % | FAIL, 19.3 % in no in-band geometry | 795 leg-mm | pin necks only | `results/out-of-band-runs-f0d31c22.json` |
| Pair to any same-layer copper | not judged | FAIL | 2082 leg-mm within 0.6 mm | 0.6 mm (construction rule) | `results/census-f0d31c22.json` |
| SI-01a on stretches with a neighbour | not judged | UNMEASURED per stretch; 86.1 ohm for the solved case | 64 leg-mm within 0.17 mm of a non-pair track | 81 to 99 ohm | `results/solve-neighbour-crosstalk.json` |

All other rows of `sim/openems/rogers-R4/results/REQUIREMENTS-R4.md` were read and not contradicted.

## What other work has to change

- Routing: open DS8_HRX / DS8_HTX and DS5_HRX / DS5_HTX on F.Cu to 0.70 mm or more; open DS4 / DS5 on In2.Cu where they
  run 0.10 to 0.15 mm apart (19.5 mm); move +3V3_A, +3V3_B and VBUS_J7 away from the hub-side receive pairs.
- Rules: add a pair-to-other-copper clearance for tracks, so the construction rule is checked and not only stated.
- SI cascade: solve crosstalk over the gap profile, not one run at the median gap; add same-layer neighbours to the
  impedance classes.
- Documents: quote the share at target against all pair copper as well; replace the 1.6 % headline with the out-of-band
  total; correct the "vias unchanged" cell.
- Ledger gate: fix the path search that loses the DS8 USB 2.0 pair on wide tracks.

## Limits of this audit

- Two-dimensional, lossless, nominal rows only. No 3D solve, no tolerance corner, no part model.
- Crosstalk uses the target pair geometry for both pairs and the gap profile in order of increasing gap; the true order
  along the route was not used. One case solved at the compact geometry differed by 0.3 dB.
- The neighbour is modelled as grounded copper of 0.25 mm width.
- The Laplace kernel is the repository's `stackup/solver/xs2d.py`; the geometry build and the line solve are this audit's.
- Not re-run: thermal, 3D slices, eye, the stackup tolerance study.

## Files

- `scripts/extract.py` board to plain data (KiCad Python); `analyze.py` pair census; `detail.py` gap profiles;
  `runs.py` out-of-band stretches; `diff.py` board-to-board changes; `conn.py` copper islands; `misc.py` land vias;
  `audit_mtl.py` neighbour and crosstalk solve.
- `results/census-*.json` (this board, the previous default, the pinned board), `proximity-*.json`,
  `out-of-band-runs-f0d31c22.json`, `chain-diff.txt`, `connectivity-and-lands.txt`, `rule-check.json`,
  `solve-neighbour-crosstalk.json`. `SHA256SUMS` lists every file here.
