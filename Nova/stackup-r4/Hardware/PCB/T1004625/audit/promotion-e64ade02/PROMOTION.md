# Promotion of the composed board to the default branch

Simulation, calculation and file checks only. Nothing was built or measured. The board is not ready for fabrication.

| | Previous default | Now |
|---|---|---|
| Board sha256 | `49fd5eef1ddced6e050883526c8bb141023b36e6884852bee164ffb441f20cd8` | `e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec` |
| Construction, rows sha256 | R4, `bf458058...` | R4B, `22b3a378...` (R4 materials, two press cycles, blind vias from the top layer to In2; ASSUMED, no board maker asked) |
| Multiplexers | HD3SS3220 on all eight ports | HD3SS3212 + TUSB321AI on the six downstream ports J3 to J8; HD3SS3220 still on the two upstream ports |
| SuperSpeed signal vias over the 0.38 mm stub limit | 24 of 24 | 0 of 24 (16 blind vias, two pairs moved to the bottom layer) |
| Rule checks, project settings (ERC / DRC / open / parity) | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Rule checks with the nine default-off check types on | 24 warnings | 0 / 0 / 0 / 0 |

## What was composed, in order (each is one commit and can be reverted on its own, newest first)

| Step | Commit | Board after |
|---|---|---|
| 1. Base: the six-port multiplexer board | `cbf1706` | `88f9d731...` |
| 2. Stub transform (rule R4-BLIND, `tools/r4_stub_replan.py`, `tools/r4_stub_blindvia.py`) | `b63aae5` | `d6d2a530...` |
| 3. Impedance centring (`tools/r4_zcentre.py`) | `4035e18` | `887f4b9b...` |
| 4. Construction R4B: stackup block and pair widths (`stackup/apply_stackup.py`, `tools/r4b_widths.py`) | `d51f248` | `e936f403...` |
| 4b. Board thickness attribute set to the exact row sum 1.6555 mm; `stackup/STACKUP.json` is the R4B rows file | `2288d2e` | `e64ade02...` |

Every step was checked with the project settings and with all nine default-off check types on: 0 / 0 / 0 / 0 each time.
The all-types-on run was proven live once with a planted defect (a via moved 1 um off its track end: 0 with project
settings, 2 with all types on). No check was switched off and no exclusion was added.

Not composed: the removal of the upstream multiplexers and any upstream connector change. **The upstream ports J1 / J2
are pending a change to a USB 3 Standard-B receptacle without a multiplexer**, prepared on another branch. The
Standard-A files in the tree are a superseded option, off by default. `copper-near-upstream-ports.json` lists the copper
this composition changed within 15 mm of J1, J2, UM1 and UM2, by net and layer, for whoever replays that change.

## Results on this board

| Item | Previous default board | This board | Limit | Verdict |
|---|---|---|---|---|
| Return loss, channels over -10 dB (near / far), all 32 as built, nominal | 11 / 13 | 0 / 0 (worst -10.31 dB) | -10 dB, working | nominal inside; with the ply and via-impedance sweeps 1 of 32 (-9.81 dB): FAIL MARGINAL |
| Same, 28 channels without an upstream multiplexer (simulation of the ruled topology) | not run | 0 / 0, worst with sweeps -10.42 dB | -10 dB | inside in 2D; upstream rows UNMEASURED until the new connector is routed |
| Insertion loss at 2.5 GHz, worst with sweeps | 2.29 dB | 1.68 dB | 2.5 dB | PASS (downstream); upstream pending |
| Crosstalk, worst SuperSpeed couple | -37.3 dB | -37.0 dB | -37 dB working (was -34) | at the limit, no margin |
| Impedance of the target geometry, root-sum-square corner | 83.5 to 96.9 / 84.7 to 95.2 ohm | 84.4 to 97.7 / 83.5 to 96.3 ohm | 81 to 99 | PASS (design verdict) |
| Same, all tolerances at worst | 76.6 to 108.8 / 79.3 to 103.3 ohm | 77.4 to 109.4 / 76.9 to 106.3 ohm | 81 to 99 | FAIL |
| Finished thickness, all tolerances at worst | 1.312 to 1.872 mm | 1.344 to 1.921 mm | 1.44 to 1.76 | FAIL (root-sum-square 1.562 to 1.741 passes) |
| Stackup symmetry | symmetric | not symmetric (the blind-via sub-assembly is plated once more) | symmetric | FAIL, new with R4B |
| Pair copper at the class target width (pre-check), SuperSpeed / USB 2.0 | 62.8 / 66.8 % | 59.2 / 68.0 % | 100 % | FAIL |
| Geometry pre-check with solved R4B rows, PASS / FAIL / UNMEASURED | 154 / 108 / 65 (R4 table) | 198 / 133 / 13 | 0 FAIL | FAIL (36 of the FAIL lines are tolerance corners that the R4 table left ungated) |
| USB 2.0 pair vias over the stub limit | 36 of 72 | 36 of 72 | 0.38 mm | FAIL, not re-planned |
| 3D windows (impedance, crosstalk) | solved on earlier boards | not solved; the window re-check says DIFFERENT | - | UNMEASURED ON THIS BOARD |
| Thermal, design load: warmest plate with every part in rating (hubs against 105 C) | 73.9 C, set by a multiplexer | 70.1 C on the base mesh and 68.7 C on the fine-mesh check, set by a Type-C controller (67.0 C with hubs against 85 C); after the load model was corrected for the new parts | 63 C target | PASS at zero margin, FAIL with a 10 K margin (60.1 / 58.7 C); see `../../sim/openfoam/results-r4b-composed/README.md` |
| Thermal, hubs U1 / U2 at a +70 C plate, design load | 88.3 / 89.6 C | 86.9 / 88.0 C | 85 C ambient table (conservative) / 105 C | FAIL against 85, inside 105 |
| Thermal, warmest Type-C controller at a +70 C plate, design load | part not on that board (warmest multiplexer 81 C) | 84.9 C base mesh, 86.3 C fine-mesh check | 85 C | FAIL (judged on the highest reading; the VCONN heat share is ASSUMED) |

Files here: `gates.json`, `allon.json`, `precheck-r4b.txt` (config `tools/pcb-check.r4b.json`, every routed pair geometry
solved on the R4B rows), `precheck-r4-table.txt` (the earlier R4 table config, for comparison), `netlist.txt`
(339 of 339 nets both ways), `pair-neighbour.txt`, `package-check.txt`, `3d-window-recheck.txt`,
`copper-near-upstream-ports.json`. Cascade: `../../sim/openems/rogers-R4/integrated/`. Trace: `../../sysml/trace.csv`.

## How to read the PASS rows

Every PASS is a calculation or a file check. Margins of a few tenths of a dB come from a 2D cascade with a vendor
S-parameter file for the switch; connector breakouts and capacitor lands are not solved in 3D on this board. Construction
R4B, its second press cycle, plating and blind-hole aspect are assumptions that no board maker has confirmed.
