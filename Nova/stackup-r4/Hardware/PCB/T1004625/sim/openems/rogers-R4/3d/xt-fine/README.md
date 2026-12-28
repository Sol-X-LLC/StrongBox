# Crosstalk window (USB 2.0 pairs DS4 / DS5), coarse and fine 3D meshes, board 49fd5eef (SIMULATED)

Simulation only. Nothing was built or measured. This board's geometry precheck FAILS (PASS 154, FAIL 108, UNMEASURED 65),
so these numbers describe a board that fails its own geometry gates.

**Result: the window is not mesh-converged, so it gives no 3D crosstalk verdict.**

Board sha256 `49fd5eef1ddced6e050883526c8bb141023b36e6884852bee164ffb441f20cd8`, stackup rows `bf458058...`.

## What the window covers

- Nets: DS4_DP, DS4_DM (driven), DS5_DP, DS5_DM (victim), and ground. Other nets are omitted.
- Region: x 84.3 to 126.7 mm, y 37.9 to 43.6 mm, all copper layers F.Cu to B.Cu. The pairs run on In2.Cu; DS4_DP and
  DS5_DP each hop to B.Cu for 0.8 mm through two vias.
- Faces: PML_8 (absorbing) on all six, read from the XML that was solved.
- A change to the multiplexer or any other part outside this region does not change the inputs. Use `scripts/recheck.sh`.

## Verdicts

| Row | Before | After | Note |
|---|---|---|---|
| SI-10 mesh convergence, this window | UNMEASURED | **FAIL** (not converged) | through loss at 2.5 GHz differs 0.129 dB (limit 0.1 dB), DS4 impedance differs 7.04 % (limit 2 %). Table rule; no crosstalk-specific rule exists |
| SI-09b USB 2.0 crosstalk, 3D | UNMEASURED (one coarse mesh on the earlier board) | **UNMEASURED** | numbers from an unconverged window are not a verdict |
| SI-09b USB 2.0 crosstalk, 2D table | PASS, working limit, -40.0 dB | unchanged, not recomputed here | limit -34 dB is a working limit with no sourced value |

## Numbers (diagnostic only, not converged)

| Quantity | Coarse, 7.71 M cells | Fine, 18.83 M cells | Difference |
|---|---|---|---|
| Near-end crosstalk, worst to 0.48 GHz | -43.24 dB | -43.53 dB | 0.29 dB |
| Near-end crosstalk, worst to 2.5 GHz | -31.33 dB | -31.68 dB | 0.35 dB |
| Far-end crosstalk, worst to 0.48 GHz | -60.82 dB | -59.59 dB | 1.23 dB |
| Far-end crosstalk, worst to 2.5 GHz | -42.36 dB | -41.89 dB | 0.47 dB |
| DS4 through loss at 2.5 GHz | -0.584 dB | -0.455 dB | 0.129 dB |
| DS4 differential impedance (TDR median) | 83.2 ohm | 89.5 ohm | 7.04 % |
| Figure from | CPU and GPU agree | GPU only | |

## Solver agreement

- Coarse mesh: CPU (openEMS v0.37.0) and GPU agree on the full S columns, 3.7e-5 and 2.5e-5 below 2.5 GHz (tolerance
  1e-3). The comparison is `scripts/cmp.py`; `verify_offhost.py` takes a gerber2ems slice, which this window is not.
- Fine mesh: the CPU runs did not finish. Over the 1.8 ns they reached, port voltages differ from the GPU by up to 1.4 %
  of peak on the driven pair during the pulse (coarse control: 0.02 %). Splicing the CPU samples onto the GPU record
  gives an estimated S difference of 6.7e-3 (port 1 driven) and 6.7e-4 (port 3 driven). The first is over tolerance, so
  the fine-mesh values have no figure of record. The cause of the difference is not known.

## Gates run before the solves

`scripts/pecgate.py` reads the metal openEMS meshes (PEC dump): each leg joins its two ports, legs are separate from each
other and from ground, port references sit on ground. 4 of 4 inputs pass; a planted open and a planted short both fail
(`results/gate/`). The through-loss gate (`scripts/gate.py`) needs a solve: it passes on both meshes.

## Does this still apply to another board?

    bash scripts/recheck.sh <board.kicad_pcb>      # KiCad 10 python; prints IDENTICAL or DIFFERENT

It compares the solver inputs for both meshes with `scripts/xt-window.fingerprint`. The stackup is fixed at
`scripts/stack.json`, so a stackup change is not detected. Run against other branches on 2026-12-28 (`out/recheck-branches.txt`):
identical for the warnings, multiplexer and return-loss branches as they stood; different for the impedance and both stub
branches. `out/xt-input.sha256` holds the hash of each XML with display colours removed.

## Still open

- A third, finer mesh, solved on CPU or shown to agree with CPU. At 4 vCPU the 18.83 M-cell mesh needs about 2.7 h per port.
- The GPU / CPU difference on the fine mesh.
