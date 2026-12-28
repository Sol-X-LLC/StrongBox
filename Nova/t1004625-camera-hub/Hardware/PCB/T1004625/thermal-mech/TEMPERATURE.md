# T1004625 temperature verdict, baseline 0..+125 C (2026-12-27)

Board file SHA-256 ffd338fc..., head d023507. Calculation only [C1]; no unit exists. Baseline (Blaze, relayed 2026-12-26): the board never goes below 0 C; as many parts as possible
to +125 C; heatsinks for the rest. Per-part table: `TEMPERATURE-TABLE.md` / `temp-table.csv`.

## Verdict

- **Operating with surroundings at +125 C: NOT met** [C1]. A heatsink cannot cool a part below its surroundings. No
  heatsink saves any part rated below 125 C, and parts rated exactly +125 C (MLCCs, the Grade 1 ICs, ferrites,
  inductors, crystals, polymer caps) sit above their rating by their own rise (about 1 to 25 K). Of 489 board
  parts plus off-board lines, only those rated 150 C or more (chip resistors, TVS) stay within rating (ESD
  arrays are rated 125 C for operating) [C1].
- **Operating with the plate strapped to a colder sink: met on paper for the board, not for the whole assembly** [C2].

| Parts fitted | Plate limit C | Warmest sink C (surroundings 125 C) | Set by |
|---|---|---|---|
| As fitted (design case, k x0.5) | 52.0 | **25** | hub rated +85, rise 23.0 K |
| Same, 0.15 mm mesh | 47.8 | 20 | mesh is not fully converged |
| Same, k x1.0 | 62.0 | 38 | |
| Electrical bound (1.58 W/hub, 0.9 A/port), k x0.5 | 38.4 | 2 | |
| Hub, mux, USB-C swapped to +105 C parts | 72.0 | **50** | hub rated +105 |
| As fitted, plus 12 V / 900 mA stage (NOT on the board) | - | about 10 or lower | +5.4 W through the 0.35 W/K strap; its local rise ignored |

- **Cameras** (MU051CG-SY, ambient 0..50 C) and **USB and M5 cables** (+80 C, C-to-C not published) are off the
  board. In 125 C surroundings nothing saves them. They have to live in a cooler zone.
- **Cold: met on ratings for every part with a rating** [C3]. Every lower limit is at or below 0 C, so no heater is needed
  at the 0 C floor. The camera's limit is exactly 0 C (no margin).

## Substitutes (stock read 2026-12-26/27; nothing ordered)

No part found lets the hub, mux or USB-C receptacle reach Grade 1 (+125 C). Best found is +105 C:

| Fitted | Substitute | Stock (DigiKey) | Catch |
|---|---|---|---|
| CYUSB3314-88LTXI (+85) | CYUSB3314-88LTXS, Automotive-S -40..+105, QFN-88 (Infineon 002-11899) | 0 | land, registers and ordering code to be checked |
| HD3SS3220 (+85) | HD3SS3212RKSRQ1, grade 2, -40..+105 | 1101 | no CC controller: schematic and layout change |
| Molex 105450-0101 (+85) | Amphenol MUSBRM1CBQ0 -40..+105 (screw lock, Blaze prefers) | 571 | about 150 x 182 mm board |
| Micro-Fit J10, J11 (+105) | Harwin M80-5102042 / M80-5101042, -55..+125 | 0 / 1597 | not drop-in; J11 pin count differs |
| Micro-Fit J9 (+105) | none selected | - | |
| Camera (0..50) | none found | - | keep outside the hot zone |

TI TUSB8041-Q1 (-40..+85, stock 418) was checked and is no better. Some Molex literature gives +125 C for the
43045 family; DigiKey gives -40..+105 C for the fitted 43045-0412 (tin), which is what is used here.

## Method and limits

`temp_table.py` reads `../bom.csv`, `../bom-stock.csv` and `refit_electrothermal.json` (rerun on this board).
Sink limit: Tp = rating - local rise - 10 K; Ts = Tp - (Q + Gp (125 - Tp)) / Gs, Q = 3.29 W, Gs = 0.35 W/K,
Gp = 0.084 W/K. Junction offsets use assumed powers and theta. Camera self-rise 5 K is assumed. Sink
temperature, strap conductance and where the cameras sit are programme inputs nobody has given. No OpenFOAM
result existed when this was written (run `blaze-t100-stackup-sim-20261226`, lane openfoam-thermal, still
running); none is cited. Export classification (EAR 9A515 / ITAR) must be settled before any fab or vendor step.

## Gate output (thermal-evidence.json, this board)

```
G0 HEAD PASS
    board ffd338fcfd71
    branch Xmas-Token-Maxxing head d023507, re-read 2026-12-27T04:10Z
    stackup block 0f3e77e66f8e (impedance, loss, delay and thermal results are bound to this hash as well as to the board hash)
G1 PROVENANCE PASS
    tags: PROMPT 1 DERIVED 0 ASSUMED 0 BLOCKED 0
G2 RULECHECK UNMEASURED
    UNMEASURED: ledger has no "rule_runs" section and no not_applicable reason for G2
G3 DIFFPAIR UNMEASURED
    UNMEASURED: ledger has no "diff_pairs" section and no not_applicable reason for G3
G4 CLAIMS FAIL
    claim C4 states a survival/storage temperature without depending on G7.survival
G5 MECH UNMEASURED
    UNMEASURED: ledger has no "mounts" section and no not_applicable reason for G5
G6 BOM UNMEASURED
    UNMEASURED: ledger has no "bom" section and no not_applicable reason for G6
G7 THERMAL FAIL
    operating: ambient 125 C + rise 23 K = 148 C exceeds MU051CG-SY camera limit 50 C
    survival: ambient 125 C + rise 0 K = 125 C exceeds MU051CG-SY camera limit 70 C
    UNMEASURED: operating case operating, surroundings and sink 125 C: the mission environment is vacuum and the rise names no simulation (case "sim" id): it must come from a conduction + radiation model
    operating "operating, surroundings and sink 125 C": hot bottleneck MU051CG-SY camera (50 C), cold bottleneck MU051CG-SY camera (0 C), rise 23 K
    survival "unpowered": hot bottleneck MU051CG-SY camera (70 C), cold bottleneck MU051CG-SY camera (-25 C), rise 0 K
    operating FAIL, survival FAIL
G8 POWER UNMEASURED
    UNMEASURED: ledger has no "power" section and no not_applicable reason for G8
G9 HARNESS UNMEASURED
    UNMEASURED: ledger has no "harness" section and no not_applicable reason for G9
G10 FAB UNMEASURED
    UNMEASURED: ledger has no "fab" section and no not_applicable reason for G10
G11 CHANGE FAIL
    no old-vs-new board image on disk
    diff image is not declared same scale
    diff image is not declared same orientation
    diff image is not declared annotated
    change.old_sha256 does not match board.previous_sha256
    change record (new side) carries no board_sha256 (unbound evidence)
    no before/after counts table
G12 LANES UNMEASURED
    UNMEASURED: ledger has no "lanes" section and no not_applicable reason for G12
G13 STACKUP UNMEASURED
    UNMEASURED: no required thickness on record (ledger stackup.thickness_mm with its tolerance, from a requirement)
    UNMEASURED: no differential channels in the ledger (diff_pairs): reference planes cannot be judged
    UNMEASURED: ledger has no "stackup" section: no maker construction per dielectric row and no laminate temperature record
    ledger has no "stackup" section: only the checks the board file alone supports were run
    rows sum to 1.600 mm copper + dielectric, 1.620 mm with solder mask; the file declares 1.6 mm
    thickness UNMEASURED, reference planes UNMEASURED, materials UNMEASURED, impedance PASS
    a cross-section solve supports "the cross-section solves to N ohm" and nothing about the routed channel
G14 SIM UNMEASURED
    UNMEASURED: ledger has no "sims" section and no not_applicable reason for G14
G15 DELIVERABLE UNMEASURED
    UNMEASURED: ledger has no "deliverable" section and no not_applicable reason for G15
RESULT: 2 PASS, 3 FAIL, 11 UNMEASURED, 0 NA -> exit 2
```

G7 fails, which is the verdict above. The report lint also flags the [C1] lines (a temperature statement whose G7 gate fails); they are statements of non-compliance. Other unmeasured gates belong to `si/design-evidence.json` (other lanes).
