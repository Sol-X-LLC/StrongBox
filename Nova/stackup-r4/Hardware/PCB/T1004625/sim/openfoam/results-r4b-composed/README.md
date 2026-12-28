# Thermal cases on the composed board (construction R4B, six converted ports)

Simulation and calculation only. Nothing was built or measured. Not ready for fabrication.
Board sha256 `e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec`, stackup rows sha256 `22b3a378...` (R4B).
Same solver, case definitions and method as `../results-r4/` (see `../README.md`); cases built by
`../results-r4/scripts/make_cases_r4.py` with `stackup/rogers-R4/STACKUP-ROGERS-R4B.json`.

## Model input fix (done before any case was run)

The load extraction looked for the multiplexer on a 5 V rail. The converted ports carry an HD3SS3212 on 3.3 V and a
TUSB321AI on 5 V, so six ports got no heat and no supply current. `thermal-mech/pcbread.py`, `electrothermal.py`,
`ratings_board.py` and `ratings.csv` now know both parts.

| Load case | Heat before the fix, W | Heat after, W | Input current before, A | After, A |
|---|---|---|---|---|
| typical | 1.799 | 1.822 | 1.461 | 1.466 |
| design | 2.766 | 3.104 | 1.693 | 1.817 |
| bound | 4.642 | 4.997 | 3.520 | 3.644 |
| 900 mA on six ports | 4.687 | 5.063 | 5.917 | 6.041 |

Old default board (HD3SS3220 on all eight ports), design case: 3.173 W and 1.831 A. The data sheets give about
12 mW less per converted port; 3.173 - 6 x 0.0117 = 3.103 W, which the fixed model reproduces (3.104 W).
Per converted port the model now assigns: switch 0.8 mA at 3.6 V = 2.9 mW (TI SLASE74F p6, maximum); controller
70 uA at 5.5 V = 0.4 mW (TI SLLSER2A p5) plus half of the VCONN power (ASSUMED share, as before, now placed in the
controller, which holds the VCONN switch). Files: `loads-before-fix.json`, `loads.json`.

## Results

Board temperature under the part, C. "Earlier board" is `../results-r4-holes36/` (board `f774f3e4...`, HD3SS3220 on all eight ports, construction R4).

| Case | Hubs U1 / U2 | Earlier board | Warmest switch | Warmest Type-C controller | Parts over rating (hubs at 85 / at 105) | Warmest plate with every part in rating, hubs at 85 / at 105 (set by) | Energy closure |
|---|---|---|---|---|---|---|---|
| design load, plate 0 C | 16.9 / 18.0 | 18.3 / 19.6 | UM8 7.5 | UC8 15.4 | 0 / 0 | 67.0 (U2) / 69.6 (UC8) | -3.0e-12 |
| design load, plate +70 C | 86.9 / 88.0 | 88.3 / 89.6 | UM8 77.0 | UC8 84.9 | 2 / 0 | 67.0 (U2) / 70.1 (UC8) | 3.0e-12 |
| design load, plate +85 C (soft case) | 101.9 / 103.0 | 103.3 / 104.6 | UM8 91.9 | UC8 99.8 | 24 / 22 | 67.0 (U2) / 70.2 (UC8) | -1.3e-12 |
| design load, plate +105 C | 121.9 / 122.9 | - | UM8 111.7 | UC8 119.6 | 27 / 27 | 67.1 (U2) / 70.4 (UC8) | -1.1e-12 |
| design load, plate +125 C | 141.8 / 142.9 | - | UM8 131.5 | UC8 139.4 | 345 / 345 | 67.1 (U2) / 70.6 (UC8) | -9.8e-13 |
| bound load, plate +70 C | 95.7 / 97.3 | 98.0 / 99.9 | UM8 78.9 | UC8 86.7 | 5 / 3 | 57.7 (U2) / 68.3 (UC8) | 1.7e-11 |
| 900 mA on six ports, plate +70 C (soft case) | 88.2 / 89.2 | 89.7 / 90.9 | UM8 83.9 | UC8 91.3 | 9 / 7 | 63.7 (UC8) / 63.7 (UC8) | 5.2e-11 |
| 900 mA on six ports, plate +85 C (soft case) | 103.2 / 104.2 | - | UM8 98.8 | UC8 106.2 | 25 / 23 | 63.8 (UC8) / 63.8 (UC8) | -3.3e-12 |
| design load, plate +70 C, maximum part power | 95.2 / 96.9 | 97.5 / 99.4 | UM8 77.3 | UC8 85.2 | 3 / 1 | 58.1 (U2) / 69.8 (UC8) | 3.0e-12 |
| mesh check h3_250: design load, plate +70 C, part heat only | 86.7 / 87.8 | 88.2 / 89.5 | UM8 78.0 | UC8 85.8 | 4 / 2 | 67.2 (U2) / 69.2 (UC8) | 4.4e-12 |
| mesh check u250 (5.0 million cells): design load, plate +70 C, part heat only | 86.9 / 88.0 | 88.4 / 89.7 | UM8 78.5 | UC8 86.3 | 4 / 2 | 67.0 (U2) / 68.7 (UC8) | -4.0e-11 |

Verdict against the +63 C plate design target, design load, calculation only:

| Basis | Warmest allowed plate, zero margin | With 10 K margin | Limit | Verdict |
|---|---|---|---|---|
| hubs against the 85 C of their ambient table (conservative) | 67.0 C (set by U2) | 57.0 C | 63 C | PASS at zero margin, FAIL with 10 K margin |
| hubs against 105 C | 70.1 C (set by UC8) | 60.1 C | 63 C | PASS at zero margin, FAIL with 10 K margin |

Parts with a rating in `bom.csv`: 495; rated below +105 C: 22; below +125 C: 27 (those plates cannot be met whatever the solve says).

What changed against the earlier board, like for like (hubs against 105 C, design load): the warmest plate that keeps
every part in rating went from 73.9 C (set by the HD3SS3220 of port 7) to 70.1 C (set by the TUSB321AI of port 8,
rated +85 C). The hubs run about 1.5 K cooler. The controller is a small package that the model loads with 50.4 mW, of
which 50 mW is the ASSUMED half share of the VCONN power and 0.4 mW is its own supply; with no VCONN load it would sit
close to the board around it (about 80 C at a +70 C plate). The limit is therefore set by an assumption and by a cable
condition, and should be read as a conservative figure until the VCONN share is settled.
At a +70 C plate the controller of port 8 reads 84.9 C on the base mesh, 0.1 K inside its +85 C rating. The two mesh
checks (part heat only, so slightly less heat) read 85.8 C and 86.3 C for the same part. The margin is smaller than the
mesh sensitivity, so the row is judged on the highest reading: FAIL at a +70 C plate. On the fine mesh the warmest
allowed plate is 68.7 C (hubs against 105 C), 58.7 C with a 10 K margin. The hubs carry a mesh correction; the small
parts do not, which is why the mesh checks are used directly here.

`therm_judge.py <design dir> <this dir> > summary.json` rebuilds the summary from `runs/`. Ratings are the `temp_c`
column of `bom.csv`. The hubs are judged against the 85 C of their data sheet ambient table (conservative basis) and
shown against 105 C. Hub temperatures include the +2.08 K mesh correction of the R4 mesh study, carried and not
re-derived on this board. The +85 C plate case and the 900 mA case are soft cases (not ruled as hard requirements):
their numbers are shown, pass or fail.
