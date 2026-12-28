# T1004625 thermal results on construction R4 (simulation only)

Simulation and calculation only. Nothing was built or measured; the design files are not fab-ready. Export
classification (EAR 9A515 / ITAR) is unresolved and counsel is owed before any fabricator or vendor step.
Construction R4 is a WORKING construction that no fabricator has confirmed.

Binding: stackup rows sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`, board sha256
`f0d31c2277ca827fdc319e057875a81455365d6117d5335f9ab84d51554cae80` (branch commit e90516c). The later default board
`982745b4...` (commit f4606be: same parts, vias, holes, zones and stack; tracks moved) was checked on the key cases:
no part temperature moves more than 0.02 K (`head_board_delta.csv`).

Ratings from `bom.csv`: U1/U2 CYUSB3314-88LTXS -40..+105 C (Infineon 002-11899 Rev *E p2, p41, p45); multiplexers
UM1-UM8 -40..+85 C; receptacles J1-J8 -30..+85 C; J9-J11 -40..+105 C. Many other rows have no data-sheet page
quoted, so no part-temperature case is written PASS. Hub power is taken as for -88LTXI (1.0 W design, 1.573 W rail
maximum); it was not re-read from the -88LTXS sheet.

## Result
Plate limit = warmest mounting plate that keeps every part inside its rating, design load, vacuum + radiation, all
conductivities x0.5, zero part margin. Subtract 10 K for a 10 K part margin.

| Configuration | Plate limit C | In the design? |
|---|---|---|
| As designed | 73.9 (73.1 with the whole-board mesh change) | yes |
| As designed, bound load | 71.8 | yes |
| 900 mA on all six ports | 65.4 | yes |
| 22 K/W hub-top strap | 74.1 | no, strap undesigned |
| 8 mm multiplexer lands | 80.4 | no |
| Stepped hub pedestal + 8 mm multiplexer lands | 80.4 (bound load 75.4) | no |
| 36-hole hub field | 73.9 (what-if; the board has 16 holes) | no |

The multiplexers set the limit, not the hubs, because the hubs are now +105 C parts. The plate limit rose from
65.4 C (R1 results, -88LTXI hubs) for that reason; R4 itself runs the hubs 1.1 K hotter than R1 did.
The mesh change is not added to the other rows.

## Files
`REQUIREMENTS.md` / `verdicts.csv` (THM verdicts), `sweep.csv` (every case), `load_cases.csv`, `r1_vs_r4.csv`,
`mesh_study.csv`, `mesh_strapped.csv`, `mesh_global.csv`, `runs/` (one file per solved case),
`head-board-check/` (later board), `scripts/`.

## Reproduce (image `opencfd/openfoam-default:2412`, 4 vCPU / 8 GiB / 10 GiB disk)
python3 with numpy scipy pillow matplotlib pyamg. From `sim/openfoam`, with OpenFOAM sourced, the solver built
(`cd solver/electroThermalFoam && wmake`), `PYTHONPATH=<design dir>/thermal-mech`, `OMP_NUM_THREADS=1`:

    python3 <design>/thermal-mech/pcbread.py <board> RUN/board.json
    python3 scripts/loads_from_board.py <design>/thermal-mech <board> RUN/loads.json
    python3 results-r4/scripts/make_cases_r4.py RUN/board.json <abs>/stackup/rogers-R4/STACKUP-ROGERS-R4.json RUN
    results-r4/scripts/run_r4.sh python3 RUN WORK
    python3 results-r4/scripts/run_cases_r4.py RUN/board.json RUN/loads.json RUN/cases.json WORK/w1 RUN/res <case>...

`run_r4.sh` runs the matrix present when it is called; cases listed in `cases.json` that it did not run (the two
extra anchors and the pedestal cases) are run with the last line, anchors first. Each coupled anchor writes about
1.5 GB of fields: four at once plus earlier mesh directories filled a 10 GiB disk, so clear WORK between stages.
`results-r4/scripts/gate_tables.sh python3 <board f0d31c22>` re-derives the committed tables from `runs/`.
