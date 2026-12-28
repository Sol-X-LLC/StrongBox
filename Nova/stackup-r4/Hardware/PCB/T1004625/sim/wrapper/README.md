# sim/wrapper — reproducible Antmicro KiCad to openEMS signal-integrity setup for T1004625

**Read `TRANSFER-ROGERS.md` first.** FR-4 results here are NONCOMPLIANT / comparison-only.

Everything here is simulation. Nothing was built or measured, and no fabricator or upstream project was contacted.

## Read this first: known limits of the tool chain

1. **Unpatched, the flow gives wrong answers on this board without any error.** gerber2ems at the pinned
   commit drops a copper layer whenever a stackup thickness is not exactly representable (0.102 mm is one):
   the ground plane under the outer pair disappears and the result is SDD21 of about -50 dB. This happens
   with the Rogers stackup stored in the board file; with the final 370HR thicknesses it happens not to, and
   one changed thickness can bring it back. Always use the patched command `g2e` that `install.sh` creates,
   never plain `gerber2ems`, and keep the `PLANE_CHECK=OK` line in each run.log.
2. **Stock gerber2ems has no loss model**: perfect-conductor copper, loss-free dielectric. Insertion loss from
   an unpatched run means nothing. Loss needs the `loss` block from patch 0002.
3. **Stock copper has zero thickness.** For the tightly coupled pairs on this board that reads 9 to 15 ohm
   high. Impedance needs `"copper_3d": true` from patch 0004. The two loss mechanisms cannot be combined in
   one run: `copper_3d` gives impedance and dielectric loss; the zero-thickness sheet run gives conductor
   plus dielectric loss at a wrong impedance. `RESULTS.md` states which run every number comes from.
4. **Solder mask is not modelled.** On the outer pair it is worth about 8 ohm (2D cross-section solve: 97.1 ohm
   without mask, 88.8 ohm with), so every outer-layer impedance from this flow is a no-mask number that
   reads high by about that much. Inner layers are not affected.
   Also not modelled: copper roughness, etch shape, dielectric dispersion (loss tangent is
   exact at one chosen frequency), connectors, cables, IC packages, ESD parts, AC capacitors, blind or
   back-drilled vias (every via is a full-height barrel).
5. Only a cropped section of the board (10 to 40 mm) can be solved, not the board.
6. The wrapper's slicer needs net classes named like `90Ohm-USB3-diff`. This board's classes are
   `USB3_SS_90R` / `USB2_HS_90R`, so the slicer is run on a renamed simulation-only copy
   (`prep_board_copy.py`); the deliverable board is not changed.
7. Differential results are built from single-ended excitations; reference impedance is twice the port
   impedance (ports are set to 45 ohm here so SDD is referenced to 90 ohm).

Full source-level description: `DECOMPILE.md`. Numbers and comparisons: `RESULTS.md`.

## Pinned versions

| what | pin |
|---|---|
| container | `kicad/kicad:10.0` (KiCad 10.0.9, Debian 13, Python 3.13.5) |
| openEMS | `thliebig/openEMS-Project` tag `v0.37.0` |
| gerber2ems | `61136c9299acc6f844f48b40b02c4dbb6ff01b14` + patches 0001, 0002, 0004 |
| kicad-si-simulation-wrapper | `f224b2eb5a28a227315809842e9ee7698973bb98` + patch 0003 |

## Install (once, in a clean kicad/kicad:10.0 container, about 5 minutes)

```bash
bash install.sh            # workdir ~/si-flow; set JOBS=<n> to the CPU quota, never to nproc of the host
export PATH=$HOME/bin:$PATH
```

## Run the coupons (one command per stackup)

```bash
bash run_coupons.sh ../../si-geometry.json   ~/runs/current          # stackup stored in the design directory
bash run_coupons.sh ../../stackup/STACKUP.json ~/runs/final          # stackup lane's file
# optional explicit variant list: stock zfix thick thick-diel2p5 thick-diel5 sheet-loss2p5 sheet-loss5
```

Each variant writes `<out>/base-<variant>/results.csv` (loss per cm, effective permittivity, pair impedance,
SDD11, SDD21 at 1, 2.5, 5 and 8 GHz) and per case `ems/results/` (touchstone `data_se.s4p`, `data_sdd.s2p`,
plots) and `run.log` (mesh size, timesteps, energy decay). Expected values and tolerances: `RESULTS.md`.
A run is healthy when (a) the log line "Energy" ends at or below -60 dB, (b) every copper z in
`ems/geometry/geometry.xml` is on a z mesh line (`coupon/check_planes.py <case dir>` exits 0), and
(c) SDD21 of the 10 mm line is within 1 dB of 0.

## Run a section of the real board (any head: the board path is an argument)

```bash
bash run_board_section.sh <path>/T1004625-Orin-Camera-Connection.kicad_pcb J1_RX1_N ../../stackup/STACKUP.json ~/sec geom
#   stage: slice | geom (stops after the mesh; prints the cell count) | all (also solves)
```

The same steps by hand:

```bash
python3 prep_board_copy.py ../../T1004625-Orin-Camera-Connection.kicad_pcb ~/board-sim   # renamed copy
cd ~/board-sim
echo '{"netclass":"","nets":["J1_RX1_N"]}' > init.json
~/venv-siw/bin/si-wrapper settings -i init.json -o cfg          # then set "excluded_pads": ["D101"] in cfg/*.json
~/venv-siw/bin/si-wrapper slice -f cfg/J1_RX1_Diff.json
cd slices/J1_RX1_Diff && mkdir fab
kicad-cli pcb export gerbers --no-protel-ext -o fab/ *.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin plot -o fab/ *.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin -o fab/J1_RX1_Diff-pos.csv *.kicad_pcb
# fab/stackup.json: python3 <this dir>/coupon/stackup_json.py <STACKUP.json> fab/stackup.json
# simulation.json: set frequency, port impedance 45, "copper_3d": true, "loss": {...}
taskset -c 0-3 g2e --vertical && taskset -c 0-3 g2e -g && taskset -c 0-3 g2e -s && taskset -c 0-3 g2e -p
```

A pass-through part on the pair (ESD diode, AC capacitor) gives the slicer three pads per net; exclude it
with `excluded_pads` (needs patch 0003 on KiCad 10) or delete the extra ports and run `si-wrapper renumerate`.

## Files

| file | purpose |
|---|---|
| `DECOMPILE.md` | how the two Antmicro tools work, what they support, defects, patch-or-fork decision |
| `RESULTS.md`, `results/` | coupon and board-section numbers, comparison with the 2D solver and closed form |
| `install.sh`, `run_coupons.sh` | install and run |
| `patches/` | four patch files against the pinned SHAs |
| `coupon/make_sim_coupon.py` | generates the 10 and 20 mm microstrip and stripline coupon boards (KiCad 10) |
| `coupon/make_fab.py` | writes stackup.json, port position csv, simulation.json for a coupon |
| `coupon/run_case.sh`, `coupon/run_variant.sh` | one case, one variant |
| `coupon/check_planes.py`, `coupon/stackup_json.py` | geometry sanity check, stackup converter |
| `mixed_mode.py` | mixed-mode S-parameters, 90 ohm renormalisation, two-length loss extraction |
| `ref2d.py` | 2D solver reference (uses `../../stackup/solver/xs2d.py`) and closed-form loss |
| `prep_board_copy.py` | simulation-only board copy with wrapper-compatible net-class names |

Export classification of this design (EAR 9A515 / ITAR) is unresolved and counsel is owed before any
fabricator or outside party sees files; running these simulations does not involve one.
