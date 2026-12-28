# Signal integrity on the Rogers R1 stackup (RO4003C cores, RO4450F bondply, 8 layers, 1.62 mm)

**Simulation and calculation only. Nothing was built or measured. The construction is a working one that no fabricator has
confirmed. Not ready for fabrication.** Verdicts: `REQUIREMENTS.md` (generated). The Isola 370HR FR-4 results one level up are a **NONCOMPLIANT stackup /
comparison-only**.

Inputs: copper = PR #4 head bbe2880; stackup = `../../../stackup/rogers-R1/STACKUP-ROGERS.json`, rows sha256 `37776ac2...`.

## Reproduce (from `Hardware/PCB/T1004625`, tool chain from `sim/openems/scripts/install.sh` plus `sim/wrapper/patches` 0001, 0002, 0004)
```bash
S=sim/openems/rogers-R1; B=T1004625-Orin-Camera-Connection.kicad_pcb
python3 $S/scripts/extract.py $B board.json                        # system python (pcbnew)
python $S/scripts/nets.py $B board.json out                        # openEMS venv: every channel, census, crosstalk
PLY=0.081,0.064 NO_CENSUS=1 python $S/scripts/nets.py $B board.json out_thin    # corners: PLY=outer,inner mm
ZVIA=30 NO_CENSUS=1 python $S/scripts/nets.py $B board.json out_z30             # via-model sweep
python $S/scripts/sens.py stackup/rogers-R1/STACKUP-ROGERS.json sens.json       # impedance corners
python sim/openems/scripts/prep_sim_project.py $B run
bash $S/scripts/run3d.sh run $S/cases/J1_RX1.json all 50           # 3D slice; 35 for the finer mesh
python3 $S/scripts/make_req.py
```

## Method and limits
- `nets.py` follows each pair's copper pad to pad: coupled stretches as a 2D lossy pair, uncoupled legs as isolated
  traces, vias as lumped coax with stubs (40 ohm assumed), HD3SS3220 and ESD array as behavioural models, AC capacitors
  as shorts. Hub package, connector body and cable are not in the channel. USB2 channels model one receptacle row; the
  short branch to the other row is not modelled.
- 3D slices: openEMS through gerber2ems with the z-grid patch, thick copper and dielectric loss. No solder mask (outer
  layers read about 8 ohm high), no conductor loss. A slice counts only if a finer mesh agrees (loss within 0.1 dB, impedance within 2 %; a skew
  number also has to agree within 0.3 ps). J1_RX1 and J1_TX2 meet the loss and impedance test; USA_HTX does not (its
  solve stopped at the step limit) and J1_TX2 skew does not.
- The crosstalk and census code was checked against the earlier r3 routing, where it finds the DS5 / DS8 side-by-side
  failure at -22.2 / -22.6 dB (`results/control_r3_xtalk.json`), the same figures as the earlier calculation.
- A thickness convention error was fixed in `../scripts/stackio.py`: inner prepreg rows are face-to-face distances and
  copper was being subtracted twice. The FR-4 comparison numbers one level up were computed with the old convention.

## Second round
- Roughness: results in `results/` use Rq 2.0 um (the value the stackup report assumes); `results/rq1/` holds 1.0 um. Both are assumptions.
  `bash scripts/run2d.sh board.json out` runs both.
- Outside-review geometry checks: [`OUTSIDE-REVIEW-CHECK.md`](OUTSIDE-REVIEW-CHECK.md).
- 3D queue: `scripts/queue3d.sh` (per-job mesh size and run length).
