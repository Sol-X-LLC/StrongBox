# T1004625 signal-integrity simulation with openEMS through the Antmicro flow (lane openems-si)

**Simulation and calculation only. Nothing here was built or measured.** Verdicts per requirement: `REQUIREMENTS.md`.
Coupon for fab correlation: `coupon/COUPON-SPEC.md`. Written 2026-12-27 by a Fable lane.

> **Material banner (owner correction, Dec 26 2026):** the flight-intended board must be Rogers RO4003C core + RO4450F bondply.
> Every result here on the Isola 370HR FR-4 stackup (tags `r3`, `final`) is on a **NONCOMPLIANT stackup / comparison-only**.
> The tool chain, case files, mesh settings and geometry findings carry over; material-dependent numbers must be re-run on a
> buildable Rogers construction (`REQUIREMENTS.md` section 6 lists the cases with their cell counts and wall times).

**Rogers R1 results (the current material) are in [`rogers-R1/`](rogers-R1/README.md).**

## What the Antmicro flow does and does not model (read this first)

The Antmicro flow is two tools. `si-wrapper` cuts a rectangle of the KiCad board around one differential net, puts ports on
the pads at its ends and terminates the neighbouring controlled-impedance nets. `gerber2ems` turns the Gerbers of that
cut-out into an openEMS 3D model, runs the field solver and writes S-parameters.

It **does** model: the real copper shapes on every layer of the cut-out, the layer thicknesses and Dk from the stackup,
every drilled hole as a full-height barrel (so via stubs are in), the pads of the parts at both ends, plane cut-outs,
neighbouring traces.

It **does not** model:
- **Loss.** Copper is a perfect conductor of zero thickness and the laminate is loss-free (gerber2ems does not read the
  loss tangent). A slice's SDD21 is therefore mismatch only. In this lane, loss comes from a separate 2D solver
  (`scripts/mtl2d.py`, conductor + dielectric loss + roughness) and is added when the pieces are cascaded.
- Solder mask, copper roughness, Dk change with frequency.
- The parts: the HD3SS3220 mux, the hub package, the USB-C connector body, the ESD array capacitance, the AC capacitors
  (ideal shorts). The mux, the ESD capacitance and the hub-side vias of 2D-modelled nets are datasheet-fitted or
  estimated models in the cascade (`scripts/channel.py`).
- Decoupling: power islands inside a slice float; power nets cut at the slice edge are tied to ground.
- Anything outside the rectangle. A slice is the bounding box of the whole net plus 1.5 mm, so long diagonal nets make
  huge models; the short connector-side nets and straight inner-layer nets are run in 3D, the rest is 2D line sections.
- A fully rung-down run: gerber2ems stops after about 5 pulse lengths (field energy about -20 dB here), so narrow
  resonances are under-resolved.

The connector breakout results apply to the **current USB-C receptacle footprint**. Blaze prefers a screw-lock connector;
if that changes the footprint or the breakout, cases `cases/r3/J1_RX1.json` and `J1_TX2.json` must be re-run.

## Boards simulated

| Tag | Copper | Stackup | Board sha256 | Status |
|---|---|---|---|---|
| `r3` | r3 routing, PR head 6174776 (board sha256 ffd338fc...e2f4) | Isola 370HR 1.588 mm, applied to a simulation copy with `stackup/apply_stackup.py` | 20a020b4...fad6 (the board on the branch at 8e3adff, 2e2462a9...bf8a, is this copy plus a title block; `deliverable/tree_tools.py same-except-title` PASS) | board of record of this run (coordinator decisions D5, D7; frozen at r3); **NONCOMPLIANT stackup / comparison-only** |
| `r3rogers` | r3 routing, PR head 6174776 | RO4003C/RO4450F rows as drawn in the PR #4 board (not buildable as drawn per the stackup lane) | ffd338fc...e2f4 | provisional Rogers numbers on the current routing |
| `final` | routing before round 3 (2bca242) | Isola 370HR 1.588 mm | 33113b48...0b35 | superseded routing; NONCOMPLIANT stackup / comparison-only |
| `rogers` | routing before round 3 (2bca242) | RO4003C/RO4450F 1.600 mm rows as drawn | 23ebad30...a80c | superseded routing; provisional rows |

## What runs where
| Step | Tool | Evidence class |
|---|---|---|
| Cut a board region around one differential net, place ports, terminate neighbours | antmicro `si-wrapper` 0.9.0 (commit f224b2e) on KiCad 10.0.9 `pcbnew` | TOOL |
| Gerbers, drill, port positions, `stackup.json` for the slice | `scripts/make_fab.py` (`kicad-cli` 10.0.9 + pcbnew) | TOOL |
| 3D FDTD of the slice, 4-port S-parameters | antmicro `gerber2ems` (commit 61136c9) driving openEMS v0.37.0 | SIMULATED |
| Mixed-mode conversion, TDR, skew, notch search, plots | `scripts/slice_post.py` | derived from SIMULATED |
| Line impedance, delay, loss per layer; 4-conductor crosstalk | `scripts/mtl2d.py`, `lines.py`, `xtalk.py` (own 2D quasi-TEM solver with conductor and dielectric loss) | CALCULATED |
| Board facts quoted in verdicts (lengths, vias, layers, zones) | `scripts/board_geom.py` (pure Python) | TOOL |
| End-to-end channel: 2D lines + mux model + via model + 3D slices, eye estimate | `scripts/channel.py` | CALCULATED (with SIMULATED blocks) |
| Requirements table | `scripts/make_requirements.py` (reads `results/*.json`, pure Python) | - |

## Install (clean `kicad/kicad:10.0` container: Debian 13, Python 3.13.5, KiCad 10.0.9; 4 vCPU / 8 GiB / 10 GiB)
```bash
bash Hardware/PCB/T1004625/sim/openems/scripts/install.sh ~/w 4
```
Pinned: openEMS-Project tag `v0.37.0`; gerber2ems `61136c9299acc6f844f48b40b02c4dbb6ff01b14`; si-wrapper
`f224b2eb5a28a227315809842e9ee7698973bb98` plus `patches/si-wrapper-f224b2e-kicad10-excluded-pads.patch`.
Three things the script does that the upstream instructions do not:
1. `--njobs=4` on `update_openEMS.sh`. Its default is the host core count (96 here) and the build is OOM-killed in a small container.
2. Sets `include-system-site-packages = true` in the venv so it can import KiCad's `pcbnew` (the script's own `--python-venv-mode site` did not).
3. Applies the two-line KiCad 10 patch (below).

## KiCad 10 compatibility of the wrapper
`si-wrapper slice` runs on the KiCad 10.0.9 board (file version 20260206) with **one two-line patch** and three input
adaptations. All adaptations are made on a simulation copy of the project (`scripts/prep_sim_project.py`), never on the product files.
- **Patch** (`patches/`): `pad.GetParent().GetReference()` fails on KiCad 10 with
  `'BOARD_ITEM_CONTAINER' object has no attribute 'GetReference'`; it must be `pad.GetParentFootprint().GetReference()`.
  The line is only reached when a case uses `excluded_pads` or `included_pads`, so simple cases run unpatched.
- **ESD arrays need `excluded_pads`.** A TPD4E02B04 pad sits on every TX2/RX1 net; the wrapper counts it as a third port
  and stops with "Too many (3) Simulation Ports". The case files exclude the ESD part (`D101`, `D102`, ...).
1. Net classes must be named like `90Ohm-<name>-diff`; the board uses `USB3_SS_90R` / `USB2_HS_90R`. The copy's `.kicad_pro` is renamed.
2. The wrapper writes 50 ohm single-ended ports and a 0.2 to 4 GHz sweep; `scripts/tune_sim.py` sets 45 ohm (90 ohm differential), 0.2 to 10 GHz, and which ports are driven (`--excite all` = true 4x4 matrix, `--excite start` = drive one end, the other half filled by reciprocity).
3. The wrapper does not make the `fab/` inputs gerber2ems needs (upstream uses `kmake`); `scripts/make_fab.py` writes them, including the port position file (the port footprint is `board_only`, so `kicad-cli pcb export pos` omits it) and `stackup.json` from the board's stackup block.
USB2 nets are named `_DP/_DM`, which the wrapper's `settings` command does not pair; a case file can name both nets explicitly.

## Reproduce (one command per case)
```bash
S=Hardware/PCB/T1004625/sim/openems
source ~/opt/openEMS/venv/bin/activate
# simulation copy of the board: r3 routing with the 370HR comparison stackup applied (expect sha256 20a020b4...fad6);
# for Rogers numbers skip apply_stackup and prep the board as pushed into run/r3rogers
python3 Hardware/PCB/T1004625/stackup/apply_stackup.py --geometry '' --check     # exit 0 = board and project already carry the 370HR stackup
python $S/scripts/prep_sim_project.py Hardware/PCB/T1004625/T1004625-Orin-Camera-Connection.kicad_pcb run/r3
bash $S/scripts/run_case.sh run/r3 $S/cases/r3/J1_RX1.json                   # connector breakout, all 4 ports driven
bash $S/scripts/run_case.sh run/r3 $S/cases/r3/J1_TX2.json --excite start    # connector breakout with AC-cap side
bash $S/scripts/run_case.sh run/r3 $S/cases/r3/USA_HTX.json --excite start   # 45.5 mm inner-layer net with two stub vias
bash $S/scripts/postall.sh run x x $S/results                                # slices -> touchstone/json/png, 2D tables, crosstalk, cascades
python3 $S/scripts/make_requirements.py $S/results $S/REQUIREMENTS.md
```
Expected: each `run_case.sh` ends with `RUNTIME_S=<n>` and leaves `run/r3/slices/<net>_Diff/ems/results/data_se.s4p`;
cell counts, time steps and wall times of the runs made here are in `REQUIREMENTS.md` section 5; the exact
`simulation.json`, slice stackup and solver log of every run are in `results/slices_<tag>/config/`.
Two solvers at a time is the most a 4 vCPU sandbox carries; three thrash (`scripts/queue.sh` runs cases one after another).
`run/rogers` and `run/final` are the same from the boards at commits 2bca242 and 34fa9e2 with `cases/*.json`.

## Results layout
`results/slices_<tag>/<case>.s4p|.json|.png` (3D slices, ports P-near N-near P-far N-far, 45 ohm; `config/` holds the exact
`simulation.json`, `stackup.json`, mesh log) - `results/convergence/` (same slice on another mesh) -
`results/lines_<tag>.json` - `results/geometry_<tag>.json` - `results/xtalk_<tag>.json|.png|.s8p` -
`results/channels/<tag>__<channel>.s4p`, `channels_<tag>.json|.png`.
