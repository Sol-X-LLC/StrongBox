# DECOMPILE — antmicro/kicad-si-simulation-wrapper and the solver bridge behind it

Lane decompile-wrapper, run blaze-t100-stackup-sim-20261226, 2026-12-27. Read end to end from source and then
run in a `kicad/kicad:10.0` sandbox (KiCad 10.0.9, Debian 13, Python 3.13.5). Evidence classes: statements about
code are SOURCE (file and function named); numbers are SIMULATED or CALCULATED and live in `RESULTS.md`.
Nothing here is built or measured. Skill `decompile` freshness unverified (no local copy on the coordinator host);
this is a manual read of every Python file in both repositories.

| component | version pinned | licence | lines of Python |
|---|---|---|---|
| antmicro/kicad-si-simulation-wrapper (`si-wrapper` 0.9.0) | `f224b2eb5a28a227315809842e9ee7698973bb98` (2026-11-18, 78 commits) | Apache-2.0 | 1 986 |
| antmicro/gerber2ems | `61136c9299acc6f844f48b40b02c4dbb6ff01b14` (2026-12-11, 268 commits) | Apache-2.0 | 4 469 |
| thliebig/openEMS-Project | tag `v0.37.0` (the tag gerber2ems' README and Dockerfile pin) | GPL-3.0 (openEMS), LGPL-3.0 (CSXCAD) | C++ |

The licences matter for the fork decision: our patches to the two Antmicro repos are Apache-2.0 derivative
work (keep the notice, state changes); openEMS is only executed, never linked into anything we ship.

## 1. What "the wrapper" is

Two programs, not one. The repository named in the owner request only prepares input:

```
board.kicad_pcb ──si-wrapper settings──▶ net_configs/<pair>.json
                ──si-wrapper slice────▶ slices/<pair>/<pair>.kicad_pcb   (cropped board + Simulation_Port footprints)
                                         slices/<pair>/simulation.json   (ports, pair definition)
                                         slices/<pair>/netinfo.json      (net names, lengths, widths)
slice.kicad_pcb ──kicad-cli (or Antmicro kmake)──▶ fab/*.gbr, fab/*-PTH.drl, fab/*-pos.csv
                 (nobody in either repo writes fab/stackup.json: upstream gets it from `kmake`; we script it)
fab/ + simulation.json ──gerber2ems -g──▶ ems/geometry/geometry.xml (CSXCAD model + mesh)
                       ──gerber2ems -s──▶ ems/simulation/<port>/port_ut_*, port_it_*, Sx<port>.csv   (openEMS FDTD)
                       ──gerber2ems -p──▶ ems/results/Port_N_data.csv, data_se.s4p, data_sdd.s2p, S_x*.png,
                                           SDD_Diff.png, Z_diff.png, delay.png, pulse_channel_response.png
```

`si-wrapper` never imports openEMS. `gerber2ems` never reads a KiCad file: its only geometry input is Gerber.

## 2. si-wrapper modules (src/si_wrapper)

| file | role |
|---|---|
| `main.py` | Typer app; registers `settings`, `slice`, `renumerate`, `gerber2png`, plus `kicad2net_img`, `overlay_render` |
| `create_settings.py` | `settings`: loads the single `*.kicad_pcb` in the cwd with `pcbnew.LoadBoard`, picks nets by net class, writes one config json per net or pair |
| `generate_slices.py` | `slice`: orchestrates one slice per config |
| `pcbslicer.py` | `PCBSlice`: every pcbnew operation (crop, terminate, port placement) |
| `config.py` | `Settings` (reads a slice config), `PortConfig` (writes simulation.json), `NetInformation` (netinfo.json) |
| `renumerator.py` | `renumerate`: after hand-deleting SP footprints, renumbers them and prunes simulation.json |
| `gerber2png.py`, `kicad2net_img.py`, `overlay_render.py` | pictures only (gerbv / kicad-cli svg / inkscape + wand) |
| `footprint/Simulation_Port.kicad_mod` | crosshair footprint on F.Fab, reference `SPn` |
| `constant.py` | `REGEX_IMPEDANCE_PATT = r"^\d+Ohm-(\w|\d|-)*"`, default frequency 0.2 to 4 GHz, config format "1.2" |

How it reads the board: **pcbnew Python API only** (`LoadBoard`, `GetTracks`, `GetPads`, `Zones`, `FootprintLoad`,
`Save`). No kicad-cli, no Gerber, no s-expression parsing. It therefore needs the KiCad whose `pcbnew.py` is
on the system Python path, and it inherits whatever file versions that KiCad can load.

What `slice` does, in order (`generate_slices.main`, `PCBSlice`):
1. `check_netname`: at least one track of the designated nets must be in a class matching `^\d+Ohm-...`,
   otherwise `sys.exit(1)` "Net is not in controlled impedance class".
2. `get_selected_track_info`: length, width, endpoints; nominal impedance is parsed from the leading digits of
   the class name. If the class name contains `se` the number is the single-ended impedance; otherwise the
   port impedance is hard-set to **50** and the number is kept only as `diff_impedance`.
3. `get_port_pads`: pads of the designated nets on F.Cu or B.Cu only. A pad touched by one track end is an
   endpoint; pads with several track directions are treated as pass-through and dropped when at least two
   endpoints exist. `included_pads` / `excluded_pads` filter by footprint reference.
4. `place_simulation_port`: one `Simulation_Port` footprint at each chosen pad centre, `SP1..`; type
   `vertical` in simulation.json; the first port of each net gets `"excite": true`.
5. `create_edge_cuts`: bounding box of the nets plus `board_offset`; `footprint_to_pad` rewrites every
   footprint into one footprint per pad; pads and tracks outside are deleted; tracks crossing the box are
   clipped and terminated: an impedance-class net gets a `Simulation_Port` (type `lumped`, to the next
   inner layer), anything else gets a 0.05 mm buried GND via; zones are clipped to the box; a new
   rectangular Edge.Cuts is drawn and the aux origin is set to its bottom-left.
6. Neighbouring impedance-class nets inside the box also get ports (not excited), and neighbouring pairs
   with exactly four ports are added to `differential_pairs`.
7. `save_slice`.

## 3. gerber2ems modules (src/gerber2ems)

| file | role |
|---|---|
| `main.py` | CLI: `--vertical`, `-g`, `-s`, `-p`, `-a`, `--export-field`, `--update-config` |
| `config.py` | serde dataclasses for simulation.json (format 1.4), stackup loader, pnp csv reader, `guidelines.yml` interface limits |
| `importer.py` | gerbv Gerber to PNG (`pixel_size` um per pixel), nanomesh triangulation, triangle merging to polygons, excellon reader, stackup.json reader |
| `gerber_io.py` | own Gerber X2 parser: apertures, traces per net, pads with `%TO.P,ref,pin*%` attributes (for mesh lines and vertical ports) |
| `grid_gen.py` | non-uniform mesh: lines at trace and pad edges, graded fill between, z lines per dielectric |
| `preprocess_vertical.py` | resolves `vertical` ports: pad size and the nearest GND pads of the same component from Gerber attributes, writes them back into simulation.json |
| `simulation.py` | builds the CSXCAD model, adds ports, runs openEMS, reads port voltages and currents |
| `postprocess.py` | S-parameters, impedance, SDD, group delay, plots, touchstone |
| `channel_response.py` | pulse response of the pair with a simple RC transceiver model (default 500 Mbit/s) |

### 3.1 Geometry (`Simulation`, `importer`)
- Copper: each `*_Cu.gbr` is rasterised by gerbv, cropped to the Edge.Cuts rectangle, triangulated, merged
  into polygons and added as **zero-thickness** `AddPolygon` on a `AddMetal` property (perfect conductor)
  at the layer's z. Copper thickness in stackup.json is ignored.
- Dielectric: one box per `core`/`prepreg` layer over the whole slice, `AddMaterial(epsilon=...)`.
  `lossTangent` is in the stackup format and is never read. No dispersion, no solder mask, no anisotropy.
- Vias: every hole in `*-PTH.drl` becomes a 12-sided barrel through the **whole** board (`add_via`), with
  `via.plating_thickness` and `via.filling_epsilon`. Blind, buried and back-drilled vias cannot be
  expressed; NPTH is ignored. Pads and antipads come from the Gerber raster.
- Boundary: `set_boundary_conditions(pml=False)` is hard-coded in `main.geometry`; MUR on all six faces.
  Air margin `grid.margin.xy` 1.5 mm, `grid.margin.z` 2 mm.

### 3.2 Mesh controls (simulation.json `grid`)
`optimal` (default 50 um, at metal edges), `diagonal`, `perpendicular` (200), `max` (500, also capped at
lambda/10 at `frequency.stop` in Dk 4.13), `inter_layers` (4 z cells per dielectric, forced even),
`cell_ratio.xy` 1.2 and `.z` 1.5, `margin.from_trace` (mesh only around the nets of interest).
`pixel_size` (5 um) sets the raster resolution of the copper. Mesh refinement only follows the nets named in
`differential_pairs[].nets` / `traces[].nets` or netinfo.json; everything else is meshed coarsely.

### 3.3 Ports and excitation
| type | openEMS object | geometry | written by |
|---|---|---|---|
| `msl` | `AddMSLPort` | strip from `layer` to `plane`, axis-aligned, rotation multiple of 90 deg, `width` x `length` | hand, upstream examples |
| `lumped` | `AddLumpedPort` | square of `width` at the position, from `layer` to `plane` | si-wrapper for traces cut at the slice edge |
| `vertical` | `AddLumpedPort` + helpers | from the pad up to a virtual ground patch 0.36 mm above the board, stitched down to nearby GND pads | si-wrapper for pads |

Excitation is a Gaussian pulse centred on `(start+stop)/2`. One FDTD run per port with `"excite": true`;
all other ports are terminated in their `impedance`. Run length: `sim_length` x pulse length (default 5)
or `max_steps`; openEMS also stops at -60 dB residual energy.

### 3.4 S-parameters, renormalisation, mixed mode (`postprocess.py`)
- `S[j][i] = u_ref[j] / u_inc[i]` from openEMS `CalcPort(..., ref_impedance=port.impedance)`: every
  S-parameter is referenced to the **per-port impedance in simulation.json**. There is no renormalisation
  step and no de-embedding of the port discontinuity.
- Differential: there is **no differential excitation**. `calculate_diff_sparams` forms
  `SDD = 0.5 (Spp - Spn - Snp + Snn)` from the two single-ended runs. Only SDD11 and SDD21 are plotted;
  `data_sdd.s2p` is written with reference `2 x port impedance`; `data_se.s4p` holds the single-ended
  4-port (order start_p, start_n, stop_p, stop_n). SCC, SCD, SDC are not produced.
- Columns for ports that were not excited are filled by reciprocity, then **end-to-end symmetry**
  (`_build_matrix`), which is only true for a symmetric channel.
- "Z_diff" is `z0 (1+G)/(1-G)` of a reflection built from the near-end S block: the input impedance of
  the terminated line versus frequency, not the characteristic impedance of the pair.
- 1001 linearly spaced points from `frequency.start` to `frequency.stop`.

## 4. KiCad 10 support

Upstream already targets KiCad 10: README "requires KiCad 10.0.x ... tested with KiCad 10.0.8 and Debian 13",
Dockerfile `FROM kicad/kicad:10.0`, GitHub workflow on the same image. Verified here on KiCad 10.0.9 with
boards of file version 20260206:

| step | result |
|---|---|
| `si-wrapper settings` + `slice` on a generated coupon | works as is |
| `slice` on the T1004625 board as committed | **fails**: `[ERRO] Net is not in controlled impedance class` (classes are `USB3_SS_90R`, `USB2_HS_90R`); `settings` with `"netclass":"all"` writes 0 configs |
| same on a copy with classes renamed `90Ohm-USB3-diff` / `90Ohm-USB2-diff` (`prep_board_copy.py`) | `settings` writes 48 pair configs; pairs whose nets end `_P_M/_N_M` (16 AC-cap mid nets) and `_DP/_DM` (8 USB2 pairs) are skipped by the suffix rule and need a hand-written config |
| `slice` with `excluded_pads` or `included_pads` set | **crashes on KiCad 10**: `AttributeError: 'BOARD_ITEM_CONTAINER' object has no attribute 'GetReference'` (`pcbslicer.get_port_pads`, `pad.GetParent().GetReference()`); fixed by patch 0003 |
| real pair J1_RX1 (F.Cu + In2, 2 vias per net), `excluded_pads: ["D101"]`, patch 0003 | slice 13.5 x 7.3 mm, 28 ports, pair definition correct; kicad-cli fab export and `gerber2ems --vertical -g` work (5.40 M cells at 25 um) |

So: the file format is not the problem. The wrapper's conventions (net-class names, pair suffixes) and one
pcbnew API call are.

## 5. Defects found by running it on this board's stackup

1. **Planes silently vanish (gerber2ems `grid_gen.generate_z`).** The z mesh lines are produced with
   `int(x)` from floating-point layer offsets; `0.102 mm` is `1019.9999999999999` grid units and truncates to
   1019 while the copper polygon is written at 1020. openEMS does not snap a 2D polygon that is off the
   grid, so that copper layer is not in the simulation. Whether it bites depends on the thickness values:
   on the Rogers stackup stored in the board (first prepreg 0.102 mm) it removes In1, the ground under the
   outer microstrip; on the final 370HR stackup (0.127 / 0.102 / 0.245 mm) no layer happens to truncate and
   the unpatched tool gives the same numbers as the patched one (run `fr370-stock` = `fr370-zfix` within
   0.01 ohm). A change of one thickness value can bring it back, so the patch and `coupon/check_planes.py`
   stay in the flow. No error or warning is printed. Symptom on the coupon: SDD11 -0.01 dB, SDD21 -57 dB, port impedance of an
   18 fF capacitor. Patch 0001 (`round`).
2. **No loss anywhere** (section 3.1). Stock SDD21 of a matched line is 0 dB within numerical noise. Patch 0002
   adds an opt-in `loss` block.
3. **Zero-thickness copper** overstates the impedance of tightly coupled pairs: the outer pair here
   (0.14/0.11 mm, 43 um copper) reads about 112 ohm; with real copper thickness and no solder mask the
   2D cross-section solve gives 97, with mask 89. Patch 0004 adds opt-in `copper_3d`: copper is extruded to
   its stackup thickness, the dielectric that receives an inner copper layer is grown by that thickness (so
   stackup dielectric thicknesses stay face-to-face distances, the convention of the 2D solves and of the
   KiCad stackup table), copper planes and faces are pinned to z mesh lines, and the z mesh is graded.
   Two earlier versions of this patch were wrong (copper ate into the dielectric spacing; copper faces
   were merged off the mesh by `dedup_grid`, which averages close lines; a 6.5 mm air cell was left above
   the outer copper). Each was caught by a physically impossible coupon result, which is why the coupons
   and the 2D comparison are part of the delivery.
4. **Thread count** comes from the visible CPUs; in a container with a CPU quota this oversubscribes. Not
   patched: run under `taskset`.
5. **Drill regex** `X([0-9]+.[0-9]+)Y([0-9]+.[0-9]+)` accepts no minus sign: holes with negative coordinates
   are skipped without a message. Not patched: export with `--drill-origin plot` and the aux origin at the
   bottom-left (si-wrapper sets that on a slice).

## 6. Limitations that remain after the patches

- 3D full-wave, but only of a cropped slice; whole-board runs are out of reach (section 8).
- Connectors, cables, packages, ESD parts, AC caps: not modelled. si-wrapper has a helper that bridges
  capacitors and 0-ohm resistors with a track (`replace_resistors_and_capacitors`), which the `slice`
  command never calls.
- Vias are always full-height barrels: a back-drill or blind via cannot be studied; stubs are always in.
- Dielectric loss is a conductivity fitted at one frequency (tan delta proportional to 1/f away from it);
  no Djordjevic-Sarkar or Debye dispersion, constant Dk.
- Conductor loss is either the openEMS conducting-sheet model on zero-thickness copper (smooth, no roughness,
  and with the impedance error of defect 3) or none (`copper_3d`). The two cannot be combined.
- No solder mask. On this board's outer pair (0.11 mm gap, 43 um copper) the conformal mask is worth about
  8 ohm in the 2D cross-section solve (97.1 ohm without, 88.8 ohm with 20 um mask at Dk 3.5, CALCULATED), so
  an outer-layer result from this flow is a no-mask number and reads high by about that much. A mask would
  need a conformal dielectric around the outer copper at a mesh of 10 um or finer; not built. No etch trapezoid, no resin-rich layers, no
  glass-weave skew.
- Plane cut-outs, splits and antipads are modelled as drawn (they come from the Gerber), which is the
  wrapper's real strength over a 2D solver.
- MUR boundaries by default; PML is a one-word switch after patch 0002 (`"boundary": "pml"`).
- Mixed-mode output is limited to SDD11 / SDD21 at 2 x port impedance; `mixed_mode.py` here adds the rest.
- The pass/fail limits in `guidelines.yml` are Antmicro's interface table (impedance window, skew); they are
  not a USB-IF channel compliance check and there is no eye or BER tool beyond the single-pulse response.

## 7. What we added (all in this directory)

| file | closes |
|---|---|
| `patches/0001-gerber2ems-z-grid-round-not-truncate.patch` | defect 1 |
| `patches/0002-gerber2ems-loss-model-and-pml-switch.patch` | defect 2; `"loss": {"dielectric", "conductor", "ref_frequency", "conductivity"}`, `"boundary": "pml"` |
| `patches/0003-si-wrapper-kicad10-pad-parent-reference.patch` | KiCad 10 crash with included/excluded pads |
| `patches/0004-gerber2ems-copper-thickness-extrusion.patch` | defect 3; `"copper_3d": true` |
| `run_board_section.sh` | one command: any board head + one net -> renamed copy, slice, fab export, mesh, plane check, solve |
| `coupon/check_planes.py` | fails when a copper plane or face is not on a z mesh line (defect 1 and its relatives) |
| `prep_board_copy.py` | net-class naming: simulation-only copy with renamed classes; hand pair configs |
| `mixed_mode.py` | SDD/SCC/SCD/SDC, renormalisation to 90 ohm, line impedance from the 2-port, loss per cm and eeff from two lengths |
| `coupon/` | short coupon generator, fab-input writer, run scripts |
| `ref2d.py` | 2D reference (xs2d) and closed-form loss for the same coupons |
| `install.sh`, `run_coupons.sh` | pinned install and one-command run |

## 8. Runtime scaling (measured, 4 vCPU sandbox)

Explicit FDTD: cost = cells x timesteps x excitations. The timestep follows the smallest cell (25 um in z
for a 0.1 mm dielectric at 4 cells; 13 to 18 um once copper thickness or fine pad edges are meshed).

| case | cells | steps per excitation | wall time |
|---|---|---|---|
| 10 mm coupon, 25 um mesh | 0.25 M | 15 k to 79 k | 0.5 to 1.1 min for two excitations at 400 to 900 MCells/s |
| 20 mm coupon, 25 um mesh | 0.33 M | 19 k | about 1 min |
| real section J1_RX1, 13.5 x 7.3 mm, 28 ports | 5.40 M | 86 k | see RESULTS.md |

A whole 150 x 140 mm board at this resolution would be of the order of 10^9 cells: not possible. The method
is one slice per pair, 10 to 40 mm, and a cascade for anything longer.

## 9. Upstream patch or fork

Decision: **carry the four patches as patch files against pinned SHAs (this directory); do not fork; offer
0001 and 0003 upstream when the owner approves contact.** No upstream issue or PR has been opened.

Evidence:
- 0001 and 0003 are one-line defect fixes with a reproducer each (this document, sections 4 and 5); they
  are upstream material and have no design opinion in them.
- 0002 and 0004 are opt-in features (default off), 86 and 221 patch-file lines. 0004 also changes the z-grid
  de-duplication for everyone (fixed lines are no longer averaged), which upstream would need to review. They
  apply cleanly with `patch -p1` at 61136c9; a fork would have to track a repository with 268 commits and
  activity this month (last commit 2026-12-11) for no benefit.
- Both repositories are Apache-2.0, so carrying patches is permitted; the notice is kept by not
  redistributing their source at all (install.sh clones it).
- The net-class convention is a wrapper design choice, not a bug: handled outside it (`prep_board_copy.py`)
  rather than by patching the regex, so the deliverable board keeps its own class names.
- Re-pin rule: when either SHA is moved, `install.sh` must still apply all patches without fuzz and
  `run_coupons.sh ... zfix thick` must reproduce RESULTS.md within 1 ohm; otherwise stay on the old pin.
