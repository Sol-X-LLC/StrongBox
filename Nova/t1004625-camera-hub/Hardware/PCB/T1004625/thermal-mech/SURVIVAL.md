# T1004625 unpowered survival, 0..+125 C (2026-12-27)

Computed on the board with 25 M3 screws (3.4 mm holes), 15 edge grips and 10 posts, file SHA-256 ffd338fc...
Simulation and calculation only; nothing built or measured. Unpowered case only; operating is `TEMPERATURE.md`.
The floor is now 0 C (the board never goes below it), so cold survival is not a concern. Script: `survival.py`,
results `survival.json`. Tags: [C] computed, [S] sourced (list at the end), [A] assumed.

## 1. Verdict

**Survival to +125 C is NOT met, and insulation alone cannot meet it.** With everything around the assembly at
+125 C for long enough, every part reaches +125 C. **The cold end is met**: no part's lower limit is above 0 C
(camera storage is -25 C).

## 2. What the fitted parts allow hot (storage figure where one exists, else operating)

| Item | Qty | Top C | Short at +125 |
|---|---|---|---|
| Camera MU051CG-SY | 6 | +70 (one place in the manual says +60) [S1] | 55 K |
| A-to-C and C-to-C cables | 8 | +80; C-to-C unpublished [S2] | 45 K / unknown |
| Sync pigtails and M5 | 6 | +80 [A] | 45 K |
| USB-C receptacle J1-J8 | 8 | +85 operating [S3] | 40 K |
| Micro-Fit J9-J11 | 3 | +105 operating [S4] | 20 K |
| MLCCs, ferrites, inductors, polymer caps, crystals | 266 | +125 | none, zero margin |
| Hubs, muxes, ICs, TVS, ESD arrays | 63 | +150 storage or more | none |
| Chip resistors | 149 | +155 | none |

Board and enclosure alone: **0..+85 C**. Whole assembly: **0..+70 C** (+60 if the lower camera figure holds).

## 3. Time the insulation buys (board enclosure only, start 25 C, surroundings and sink +125 C) [C on A]

| Configuration | tau h | h to 70 C | h to 85 C | h to 105 C |
|---|---|---|---|---|
| Strap fixed to sink (current design) | 0.46 | 0.28 | 0.42 | 0.74 |
| Heat switch open (ON/OFF 100:1) | 2.28 | 1.37 | 2.09 | 3.68 |
| Switch open, isolation improved to 0.03 W/K | 5.96 | 3.57 | 5.47 | 9.60 |

With the strap to a colder sink: the sink must be at or below 69 C to keep the plate at 80 C. No heat switch is
selected. Published switches reach ON/OFF 20:1 to 130:1 [S6].

## 4. Options that close the hot end

| Option | What it achieves | Catch |
|---|---|---|
| A. Unpowered profile 0..+60 C | whole assembly on published figures (C-to-C unrated) | requirement change |
| B. Limit the hot soak | 1.4 h to 70 C, 2.1 h to 85 C with the switch | needs a stated duration |
| C. Radiator viewing deep space behind a switch | 101 cm2 holds 70 C (clean, sunlit), 235 cm2 dusty, 59 cm2 for 85 C | impossible if it sees only 125 C; left connected with no sun it falls to -21 C, below the floor |
| D. Phase-change mass | about 0.3 kg for 6 h | about 22 kg for a lunar day |
| E. +105 parts (hub, mux, receptacle) | board rating to +105 C | still short of 125; cameras unchanged |

**Recommended:** A for cameras and cables, with a shaded or buried mounting location.

## 5. Thermal expansion, 0..+125 C, assembled at 25 C [C on A]

- Bolt pattern: 6061 against the board moves 0.086 mm hot and -0.021 mm cold at 89 mm radius; 3.4 mm holes give
  0.2 mm radial clearance.
- Solder (Engelmaier leadless estimate, indicative only, cycles to 50 % failure): hub QFN-88 corner about 85 over
  the full 0..+125 C (17-469 across assumed CTE mismatch and joint height), about 370 over 0..+70 C; 0805 MLCC
  about 1100; crystal about 670. About 12.4 lunar cycles a year. The hub joint remains a life risk; thermal-cycle
  test owed.

## 6. Vacuum outgassing (ASTM E595 screen: TML <= 1.0 %, CVCM <= 0.10 %)

Values from NASA's outgassing database [S8]; they are for database samples of that material, not for our
lots or part numbers.

| Material / use | TML % | CVCM % | Screen |
|---|---|---|---|
| Rogers RO4003 laminate (board) | 0.06 | 0.00 | pass; RO4450F bondply not found, ask the fabricator |
| NEMA G-10 spacers (median of 36 G-10 entries) | 0.34 | 0.01 | pass |
| Gap pad Laird Tflex 50000 (maker figure, not in database) | 0.29 | 0.04 | pass on maker figure |
| Arathane 5750 conformal coat (5 entries) | 0.71-0.85 typical | 0.00 | mostly pass; one entry fails; specify mix and cure |
| DC 93-500 silicone (median of 28) | 0.18 | 0.02 | mostly pass; 6 entries fail |
| LCP (median of 18) | 0.04 | 0.00 | pass; prefer LCP connector housings |
| ETFE (Tefzel) wire/ties (median of 19) | 0.15 | 0.01 | pass |
| Nylon (median of 193) | 1.94 | 0.04 | **fails** (mostly water); check Micro-Fit and cable-housing resin |
| PVC (median of 27) | 2.11 | 0.21 | **fails**; exclude |
| TPE / Hytrel cable jackets (median of 27) | 0.54 | 0.10 | marginal; the Newnex jacket compound is unknown |

Not screened: cameras and their adapters, MLI, adhesives, labels, heater adhesive, thermostat internals.
Other vacuum points: the camera has no vacuum rating; Micro-Fit contacts are tin (space programmes usually
forbid pure tin for whisker risk [R]).

## 7. Owed

Programme figures for unpowered duration, sky view and mounting location; camera and cable vendor storage
data; heat switch and radiator selection and CAD; thermal-vacuum and thermal-cycle tests. Export
classification (EAR 9A515 / ITAR) is undetermined and must be settled before any fabrication or vendor step;
none was taken.

## Sources
- S1 XIMEA xiMU technical manual, environment table (search extract, 2026-12-26): https://www.ximea.com/Downloads/Documents-downloads/xiMU-Smallest-USB-industrial-cameras_Technical-manual-DWL_manual-pdf
- S2 `ratings.csv`
- S3 Molex family sheet 987651-4081 and distributor listings: https://www.content.molex.com/dxdam/c9/c924179b-a897-4f79-a5ae-cfdc94fc73cb/987651-4081.pdf , https://www.farnell.com/datasheets/3669346.pdf
- S4 https://heilind.com/mol43045-0412.html
- S5 TI HD3SS3220 SLLSES1E, absolute maximum Tstg -65..150: https://www.ti.com/lit/ds/symlink/hd3ss3220.pdf
- S6 https://www.1-act.com/wp-content/uploads/2015/07/Thermal-switch-ICES-paper.pdf and search extracts of JPL and USPTO documents
- S7 https://orbi.uliege.be/bitstream/2268/190689/1/IAC-11C281x10157.pdf (search extract; values not re-read)
- S8 https://data.nasa.gov/docs/legacy/Outgassing_Db/Outgassing_Db_rows.csv
