# T1004625 unpowered survival, -40..+125 C (2026-12-26)

Computed on the board with 25 M3 screws and 15 edge grips, file SHA-256 2f537728...

Simulation and calculation only; nothing built or measured. This is the **unpowered** case. The powered
(operating) case is `DESIGN.md` s9 and `refit_electrothermal.json`; it is not repeated here.
Script: `survival.py` (run by `run_refit.sh`), results `survival.json`. Tags: [C] computed here,
[S] sourced (list at the end), [A] assumed, [R] recalled and not re-fetched.

## 1. Verdict

**Survival over -40..+125 C is NOT met, and insulation alone cannot meet it.** With everything around the
assembly at +125 C for long enough, every part reaches +125 C. Insulation only sets how long that takes.
At the cold end the fitted receptacles, cameras and cables are rated above -40 C.

## 2. What the fitted parts allow (storage figure where one exists, else operating)

| Item | Qty | Band C | Short at +125 | Short at -40 | Basis |
|---|---|---|---|---|---|
| Camera MU051CG-SY | 6 | -25..+70 (one place in the manual says +60) | 55 K | 15 K | storage [S1] |
| A-to-C cables W01-W02 | 2 | -30..+80 | 45 K | 10 K | reseller operating figure [S2] |
| C-to-C cables W03-W08 | 6 | not published | unknown | unknown | treat as fail |
| Sync pigtails and M5 | 6 | -25..+80 | 45 K | 15 K | Binder-class assumption [S2] |
| USB-C receptacle J1-J8, Molex 105450-0101 | 8 | -30..+85 | 40 K | 10 K | operating [S3] |
| Micro-Fit J9-J11 | 3 | -40..+105 | 20 K | 0 | operating [S4]; some Micro-Fit variants list +125, these part numbers not confirmed |
| C101, C201 (no part number) | 2 | unknown | unknown | unknown | BOM gap |
| MLCCs, ferrites, inductors, polymer caps, crystals | 264 | -55/-40..+125 | 0 K (no margin) | 0 K or better | bom.csv; series figures partly [R] |
| Hubs, muxes, ICs, TVS, ESD arrays | 63 | -65..+150 (TVS -55) | none | none | storage; HD3SS3220 [S5], others [R] |
| Chip resistors | 149 | -55..+155 | none | none | [R] |

So on published figures, with no margin:
- **Board and enclosure alone: -30..+85 C** (limited by the receptacle; C101/C201 excluded as unknown).
- **Whole assembly with cameras and cables: -25..+70 C** (+60 if the lower camera figure holds; C-to-C unknown).
- With a 10 K design margin, subtract 10 K from each end.

## 3. Time the insulation buys (transient, board enclosure only) [C on A]

Heat capacity 724 J/K (6061 base and lid from the STEP, board, parts). Start 25 C, surroundings and sink at
+125 C. Cameras and cables are outside this enclosure and are **not** covered: they have little mass and
no modelled insulation, so assume they follow the environment.

| Configuration | G W/K | tau h | h to 70 C | h to 85 C | h to 105 C | Cold: h to -25 C at -40 |
|---|---|---|---|---|---|---|
| Strap fixed to sink (current design) | 0.434 | 0.46 | 0.28 | 0.42 | 0.75 | 0.68 |
| Heat switch open (ON/OFF 100:1) | 0.0875 | 2.30 | 1.38 | 2.11 | 3.70 | 3.38 |
| Switch open and isolation improved to 0.03 W/K | 0.034 | 6.00 | 3.59 | 5.50 | 9.67 | 8.83 |

The third row needs thinner or longer camera cables, which dominate the leak; no design for that exists.

**Heat switch:** it must be open when unpowered (normally open, held closed by power), or be a diode that
conducts only from the plate to the sink. A wax switch that closes when the plate warms would connect the
plate to the sink exactly in the hot soak. No part is selected. Published paraffin and two-phase switches
reach ON/OFF from 20:1 to 130:1 [S6], and one JPL unit spans 0.015-0.45 W/K, the range needed here.
Mass, 40 g rating and vacuum qualification are open.

## 4. Options that close the hot end (each changes a requirement or the hardware)

| Option | What it achieves | Cost and catch |
|---|---|---|
| A. Change the unpowered profile | -25..+60 C: whole assembly on published figures (C-to-C unrated). -30..+85 C: board only | Requirement change; owner Barklee/Blaze |
| B. Limit hot-soak duration | With the switch: 1.4 h to 70 C, 2.1 h to 85 C | Needs a stated duration; a lunar day is about 354 h |
| C. Phase-change mass (n-octacosane, 61 C, 244 kJ/kg [A, S7]) | 0.29 kg holds <=70 C for 6 h, 1.4 kg for 24 h | 22 kg for a lunar day: not viable |
| D. Radiator that sees deep space, behind a second switch, surroundings still 125 C | Indefinite: 101 cm2 holds <=70 C (clean OSR, sunlit), 235 cm2 if dust raises absorptance to 0.30, 59 cm2 for <=85 C | Needs a sky view; a vertical face seeing half hot surface needs 2883 cm2; **impossible if all it sees is 125 C**. Left connected in a -40 C environment with no sun it falls to -52 C. Not in the CAD |
| E. Re-rate parts to +125 C | J9-J11 to Harwin Datamate (-55..+125; out of stock 2026-12-25); J1-J8 to a high-temperature connector family (none found for USB-C: Amphenol MUSBRM1CBQ0 stops at 105); custom ETFE/PTFE cables; choose C101/C201 | Still zero margin at 125 C on the passives; no 125 C storage camera identified, so cameras still need option A or D |

**Recommended:** A for the cameras and cables (state -25..+60 C unpowered), D or a shaded and buried mounting
location to hold them there, and E only for J9-J11 and C101/C201. No passive choice gives -40..+125 C
for the assembly as specified.

## 5. Cold end and heaters

Unpowered at -40 C everything reaches -40 C; the switch and MLI only delay it (table above). Electronics pass
on storage figures; receptacles, cameras and cables do not. Closing it needs a part change or a **powered**
keep-alive, which is no longer "unpowered" survival:

| Board enclosure held at -20 C, environment -40 C [C] | Power | Energy for a 354 h night |
|---|---|---|
| Strap fixed | 8.7 W | 3.1 kWh |
| Switch open | 1.8 W | 620 Wh |
| Switch open, improved isolation | 0.67 W | 238 Wh |

The existing 47 ohm film (12.3 W at 24 V) and independent cutouts (`DESIGN.md` s4) cover these. Camera zone
heaters are not sized here (no camera thermal model or housing data).

## 6. Material CTE, -40..+125 C (assembled at 25 C) [C on A]

- **Bolt pattern:** 6061 grows more than the RO4003C/RO4450F board (23.6 vs about 14 ppm/K). Over the 89 mm
  bolt-pattern radius the difference is 0.086 mm hot, -0.056 mm cold, against 0.1 mm radial clearance for M3
  in the board's 3.2 mm holes: **inside the clearance with only 0.014 mm left**, before hole position tolerance.
  Recommended to the layout owner: 3.4 mm holes (0.2 mm radial). The 15 edge grips clamp the outline, where the
  differential is larger (about 0.1 mm at the board corners): the grip pads must slide or be compliant.
- **Solder joints** (Engelmaier leadless estimate, SnPb constants, indicative only; cycles to 50 % failure):
  hub QFN-88 corner about 52 cycles over the full -40..+125 C (range 10-305 for CTE mismatch 3-7 ppm/K and
  joint height 50-100 um), about 230 over -20..+70 C; 0805 MLCC about 760; crystal about 440. A lunar site
  sees about 12.4 day/night cycles a year. **The hub joint is a real life risk if the unpowered assembly
  follows the full range**; thermal-cycle test owed (IPC-9701 type). The estimate ignores the soldered centre
  pad, which usually helps.
- **Gap pads** take the plate-to-board differential in compression and shear; pad modulus and compression set
  in vacuum are unverified. G-10 spacers and titanium screws: preload change not analysed.

## 7. Vacuum outgassing (ASTM E595 screen: TML <= 1.0 %, CVCM <= 0.10 %)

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

## 8. Owed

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
