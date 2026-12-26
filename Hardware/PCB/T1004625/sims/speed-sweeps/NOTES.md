# speed-sweeps

Summary and verdicts: `../../lane-speed-sims.md`. Preliminary estimates only.

## Layout
- `scripts/` job generators, runners, aggregators, sandbox setup, Daytona fan-out launcher
- `configs/` openEMS shard job files and launch plans
- `results/si`, `results/thermal`, `results/ngspice` merged CSV; `results/si/runs/` raw openEMS JSON
- `timing/` per-shard create/upload/setup/solve/harvest/delete seconds
- `logs/` trimmed solver logs and the disk-cap error
- `cache-manifest.csv`

## Versions
openEMS v0.37.0 (974294b), CSXCAD 0.7.0, Debian trixie, Python 3.13.5 (openEMS). Thermal: Python 3.12 bookworm, numpy 2.5.5, scipy 1.18.1, pyamg 5.4.1, ccx 2.20. ngspice 39 (bookworm), numpy 2.5.5.

## Rerun (inside a sandbox; unchanged solvers come from `../si` and `../thermal`)
- Build openEMS: `bash build_openems.sh` (as root on debian:trixie; produces `/work/openems-0.37.0.tgz`).
- SI: `python3 si_jobs.py grid 10`; `... conv 0.34:0.20,0.28:0.14 6`; `... corners 0.34:0.20,0.28:0.14 8`; then `python fdtd_msl.py <shard>.json out 2`; merge with `python si_agg.py <rundir> <checkpoint runs_json dir> <outdir>`.
- Thermal: `python th_sweep.py main:holes_novia:3 out` (also `keff:`, `tim:`, `rad:`, `conv:`, `ccx:`); `python th_agg.py <indir> <outdir>`.
- ngspice: `BEST_ZDIFF=89.94 BEST_EEFF=2.594 BEST_W=0.34 python ng.py run <k> 8 out`; `python ng.py agg <indir> <outdir>`.
- Fan-out: `plan.py <kind>` then `fan.py out/plan_<kind>.json`. `fan.py` and `plan.py` use the coordinator's run-directory layout and `~/tools/daytona-lane/dt`; adjust paths before reuse.

## Limits
See the lane document. `results/ngspice/ltra_xcheck.json` is an early LTRA step check that led to the step-model change.
