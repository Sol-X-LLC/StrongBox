# T1004625 simulations: SI, electro-thermal, CAD, impact

Preliminary engineering estimates. Nothing here is measured or qualified, and the board is not fab-ready.
Results, limits and verdicts: `../lane-sims-impact.md`.
Lane used: Daytona sandboxes only (no Mac Mini, no Oracle compute for solvers). Solver versions are in each `NOTES.md`.

| Dir | What | Solver | How to rerun / versions / limits |
|---|---|---|---|
| `si/` | differential microstrip coupon | direct openEMS 2.5-D driver (primary), 2-D finite-volume cross-check; antmicro wrapper + gerber2ems run but disagree (unresolved) | `si/NOTES.md` |
| `thermal/` | vacuum conduction, 5 V Joule heat | own finite volume, CalculiX 2.20 cross-check | `thermal/NOTES.md` |
| `cad/` | `.sc` census and mesh decode, parametric frame, STEP/STL | CadQuery 2.8.0 | `cad/NOTES.md` |
| `impact/` | 40 g static, 100 mph stopping | own beam FEA, CalculiX 2.20 solid, hand calcs | `impact/NOTES.md` |

`impact/` scripts, run from that directory: `python frame_fea.py .`, `python impact.py .`,
`python solid_ccx.py ../cad .` (run it from an empty scratch directory with absolute paths, because importing
`frame_model` writes its outputs into the current directory; needs `ccx`, `gmsh`, about 8 GiB RAM).

`si/` scripts: `python3 make_jobs.py`, then `python3 fdtd_msl.py jobs_sweep.json runs 3` and `python3 fdtd_msl.py jobs_conv.json runs 3` (openEMS 0.37.0); `python3 xsec2d.py`; summaries with `PYTHONPATH=$PWD python3 scripts/summarize_fdtd.py <runs_dir> results` and `python3 scripts/analyze_g2e.py <raw_root> <out.csv>`. Wrapper flow: `bash run_gerber2ems.sh <case> <w> <gap> <mesh_um> <outroot>`.
