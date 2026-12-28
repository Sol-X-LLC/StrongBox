# T1004625 R4 test coupon (SIMULATION-ONLY, not released to any vendor)

Nothing here has been ordered, built or measured. Any fabrication or vendor step needs written approval first.

Purpose: let a later measurement tie the calculated impedance, loss and delay of construction R4 to real copper.

## Files
| File | What it is |
|---|---|
| `make_r4_coupon.py` | scripted generator (KiCad 10 `pcbnew`); copies the stackup block of the product board |
| `T1004625-r4-coupon.kicad_pcb`, `.kicad_pro` | 120 x 84 mm, 8 copper layers |
| `coupon-drawing.pdf` | drawing with structure labels and notes |
| `coupon-structures.json` | structure list |
| `coupon-drc.json` | KiCad 10.0.9 DRC: 0 violations, 0 unconnected. There is no schematic, so ERC and parity do not apply |

Stackup: `stackup/rogers-R4/STACKUP-ROGERS-R4.json` (RO4003C cores, RO4450F bondply, 1.617 mm, working construction, pressed thickness assumed).

## Structures
| ID | Layer | Width / gap mm | Length mm | Purpose | References |
|---|---|---|---|---|---|
| FL30, FL90 | F.Cu | 0.30 / 0.17 pair | 30, 90 | outer pair, length pair for de-embedding | In1 |
| BL30, BL90 | B.Cu | 0.30 / 0.17 pair | 30, 90 | other outer side | In6 |
| I2L30, I2L90 | In2.Cu | 0.16 / 0.125 pair | 30, 90 | inner stripline pair | In1, In3 |
| UF | F.Cu | 0.10 single x2, 1.0 mm pitch | 60 | single-ended reference for the uncoupled breakout copper | In1 |
| VS | F.Cu - In2 - F.Cu | 0.30/0.17 and 0.16/0.125 | 60 | two vias per leg, unused barrel 1.052 mm (what the product board has today) | |
| VB | F.Cu - B.Cu - F.Cu | 0.30/0.17 | 60 | same length, no unused barrel (reference for VS) | |

## Launch
GSSG surface probe at both ends of every structure: 0.6 mm round lands, signals at +/-0.5 mm, grounds at +/-2.0 mm, each ground with a 0.2 mm via. Probe pitch must be confirmed against the probe actually used.

## De-embedding
Measure the 30 mm and 90 mm line of one layer with the same probes. Loss per mm = (IL90 - IL30) / 60 mm; delay per mm the same way. The launch and lead-in cancel.

## Calculated values to correlate against (not measured)
| Structure | 2D Zdiff ohm | 3D Zdiff ohm (TDR median) | 2D delay ps/mm | Note |
|---|---|---|---|---|
| F.Cu 0.30/0.17, no mask | - | 89.2 | - | 3D, PEC copper, open boundaries |
| F.Cu 0.30/0.17, masked | 89.1 | 87.2 | 5.30 | mask lowers Z by about 2.0 ohm in 3D |
| In2 0.16/0.125 | 89.6 | 85.6 | 6.27 | 3D reads about 4 % below 2D; see `../sim/openems/rogers-R4/3d/README.md` |
| UF, F.Cu 0.10 single-ended | 86.3 (single-ended, isolated) | - | - | 2D only |

Window: 90 ohm +/-10 % (81 to 99). The all-worst tolerance corners of the 2D model exceed it (outer 76.6 to 108.8, In2 79.3 to 103.4).

The VS and VB structures were not simulated as drawn. The 3D via result quoted in the 3D README is from a cut of the product board's own F.Cu to In2 transition.

## Tolerance note (assumed, fabricator figures unmeasured)
Width +/-0.014 mm outer, +/-0.011 mm In2. Pressed ply +/-0.036 mm outer. Dk +/-0.10. Ask for cross-section data with any coupon so measured geometry, not nominal, goes into the correlation.

## Reproduce
`python3 make_r4_coupon.py <product board .kicad_pcb>` with KiCad 10 `pcbnew`, then `kicad-cli pcb drc`.
