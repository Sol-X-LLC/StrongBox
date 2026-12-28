# T1004625 SI 2D cascade on construction R4

**Simulation and calculation only. Nothing was built or measured. Working construction R4 (rows `bf458058...`), not confirmed
by any fabricator. Not ready for fabrication; any fab or vendor step waits on export classification (EAR 9A515 / ITAR,
unresolved, counsel owed).**

One command, from the design directory, on any board that carries the R4 stackup block:

    bash sim/openems/rogers-R4/run_r4.sh <design-dir holding the board> <outdir> [label]

It runs `../rogers-R1/scripts/extract.py`, then `scripts/nets_r4.py` five times (nominal; pressed ply thin 0.164 / 0.147 mm
and thick 0.236 / 0.223 mm; via impedance 30 and 60 ohm) and `scripts/make_req_r4.py`, which writes
`<outdir>/REQUIREMENTS-R4.md` and `requirements.json`. About 40 s on 4 vCPU. Needs KiCad 10 pcbnew, numpy, scipy, scikit-rf.

## What differs from the R1 cascade
`scripts/nets_r4.py` is a copy of `../rogers-R1/scripts/nets.py` with one change of method. The R1 script knows one
geometry per layer: a sample is "coupled at the design geometry" or it is modelled as two isolated 0.10 mm traces. The
re-drawn board carries several coupled geometries (target 0.30/0.17 mm outer and 0.16/0.125 mm In2, compact 0.21/0.11 and
0.15/0.10 mm stretches, routed 0.14/0.11 and 0.11/0.13 mm necks, transition jogs). So every 0.05 mm sample of the P leg
now takes its own class = (its track width, its edge gap to the partner leg, both rounded to 0.005 mm); each class is
solved on the board's stackup rows with the same 2D solver and used in the cascade and in the delay sum. A sample with no
parallel partner within 0.30 mm edge to edge is uncoupled and is modelled as before.
Per channel the result carries `share_pct`: target geometry / other geometry inside 81 to 99 ohm nominal / coupled out
of band / uncoupled.

Limits of the method, stated in the affected rows: the N leg is assumed to have the P leg's classes; uncoupled legs are
two isolated 0.10 mm traces whatever their drawn width; crosstalk solves both pairs at the target geometry; only the
ply-thickness corner is solved for the non-target geometries; no 3D slice exists for this board; the mux is a
datasheet-typical behavioural model and by itself is above the -10 dB working return-loss limit.

## Results in this folder
`results/`: the run on the default board of this branch, sha256 in `results/board.sha256` (f0d31c22...), made by
`tools/r4_apply.sh --outer '0.30,0.17;0.21,0.11;0.15,0.10;0.145,0.10' --inner '0.16,0.125;0.14,0.10;0.125,0.10'` with
`tools/r4_nudge.py` as the --pre step. An earlier candidate run was replaced by this one. Re-run the command above
whenever the board changes.
