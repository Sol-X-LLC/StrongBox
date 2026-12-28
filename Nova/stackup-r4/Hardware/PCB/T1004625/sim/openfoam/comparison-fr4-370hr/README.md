# NONCOMPLIANT / COMPARISON-ONLY: Isola 370HR FR-4 thermal runs

The project requires Rogers RO4003C + RO4450F. Nothing in this folder is a verdict for the flight-intended board.
Simulation and calculation only; nothing built or measured.

Board solved: PR #4 head d023507
(board ffd338fc) with the 370HR stackup applied (sim copy 20a020b4). `superseded-board-23ebad30/`: older routing.

- `runs/`: 36 case results and solver logs, produced with `etlib_as_run_for_production.py` (via-barrel area capped at
  0.5 per cell). That cap clips barrels on cells smaller than a barrel, so `tables/mesh_study.csv` and the
  `m_design_70_fine` / `xfine` runs are a discretisation artefact.
- `mesh-study-corrected/`: the same five mesh cases with the barrel spread over the cells it covers
  (`../scripts/etlib.py`). Hub rise 18.0 / 19.2 / 20.2 / 21.3 K at 0.5 / 0.25 / 0.125 / 0.0625 mm hub cells.
- `tables/`: made from `runs/` (the old mesh rule). `verification/`: closed-form checks.
