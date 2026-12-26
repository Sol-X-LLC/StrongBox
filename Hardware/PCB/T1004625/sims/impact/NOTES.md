## Deliverable 4 - static 40 g and 100 mph stopping analysis

**Run (Daytona):** own 3D Timoshenko beam-frame FEA (`impact/frame_fea.py`, numpy/scipy), CalculiX 2.20 solid cross-check (`impact/solid_ccx.py`, gmsh 5.0.0 C3D10), hand calculations (`impact/impact.py`). **No explicit dynamics, contact, plasticity or weld model was run.** OpenCourant/OpenRadioss was not attempted: it is outside this brief's solver list, and the inputs (mass, geometry, soil) are unfrozen.

### Method and validation
304L: E 193 GPa, nu 0.29, yield 215 MPa, 7900 kg/m3. Total mass (13.9/27/50 kg) is smeared uniformly along member centrelines (where it is below the frame's own mass it is only a load case, flagged `mass_case_below_frame_mass`). Face support: face nodes restrained normally plus face corners pinned. Corner support: 4 face corners pinned, or for the diagonal one corner fully fixed. Supports are bilateral (no lift-off).
- Cantilever tip load, cantilever uniform load and axial bar match analytic to <1e-12 (`validation.json`).
- Subdivision: corner cases are identical for n>=2; the face case settles within 0.4% from n=8 to 32 (`convergence.json`).
- Reaction balance asserted for every run. 432 cases in `static_40g.csv` (3 envelopes, 2 sections, 3 walls, 3 masses, 4 directions, 2 supports).

### Beam results at 50 kg, 101.6 mm section (load 19.6 kN)
| Envelope | Load / support | wall | max reaction kN | max defl mm | max VM MPa | util. |
|---|---|---|---|---|---|---|
| 340.5x340.5x340.5 | +X face | 3.175 | 3.5 | 0.0041 | 2.6 | 1.2% |
| 340.5x340.5x340.5 | +X corner | 3.175 | 4.9 | 0.0041 | 3.4 | 1.6% |
| 340.5x340.5x340.5 | +Z face | 3.175 | 3.5 | 0.0041 | 2.6 | 1.2% |
| 340.5x340.5x340.5 | +Z corner | 3.175 | 4.9 | 0.0041 | 3.4 | 1.6% |
| 340.5x340.5x340.5 | diag face | 3.175 | 9.6 | 0.0373 | 13.0 | 6.0% |
| 340.5x340.5x340.5 | diag corner | 3.175 | 19.6 | 0.0473 | 19.9 | 9.3% |
| 340.5x340.5x340.5 | +X face | 6.350 | 3.5 | 0.0021 | 1.4 | 0.6% |
| 340.5x340.5x340.5 | +X corner | 6.350 | 4.9 | 0.0021 | 1.8 | 0.8% |
| 340.5x340.5x340.5 | +Z face | 6.350 | 3.5 | 0.0021 | 1.4 | 0.6% |
| 340.5x340.5x340.5 | +Z corner | 6.350 | 4.9 | 0.0021 | 1.8 | 0.8% |
| 340.5x340.5x340.5 | diag face | 6.350 | 9.6 | 0.0197 | 7.0 | 3.3% |
| 340.5x340.5x340.5 | diag corner | 6.350 | 19.6 | 0.0249 | 10.8 | 5.0% |
| 504.8x504.8x609.6 | +X face | 3.175 | 3.5 | 0.0112 | 3.3 | 1.6% |
| 504.8x504.8x609.6 | +X corner | 3.175 | 4.9 | 0.0108 | 4.7 | 2.2% |
| 504.8x504.8x609.6 | +Z face | 3.175 | 3.7 | 0.0089 | 3.0 | 1.4% |
| 504.8x504.8x609.6 | +Z corner | 3.175 | 4.9 | 0.0087 | 4.3 | 2.0% |
| 504.8x504.8x609.6 | diag face | 3.175 | 10.3 | 0.0987 | 19.5 | 9.1% |
| 504.8x504.8x609.6 | diag corner | 3.175 | 19.6 | 0.2220 | 45.9 | 21.3% |
| 504.8x504.8x609.6 | +X face | 6.350 | 3.5 | 0.0059 | 1.8 | 0.8% |
| 504.8x504.8x609.6 | +X corner | 6.350 | 4.9 | 0.0057 | 2.5 | 1.2% |
| 504.8x504.8x609.6 | +Z face | 6.350 | 3.7 | 0.0046 | 1.6 | 0.7% |
| 504.8x504.8x609.6 | +Z corner | 6.350 | 4.9 | 0.0045 | 2.3 | 1.1% |
| 504.8x504.8x609.6 | diag face | 6.350 | 10.4 | 0.0528 | 10.6 | 4.9% |
| 504.8x504.8x609.6 | diag corner | 6.350 | 19.6 | 0.1201 | 25.0 | 11.6% |

(+Y equals +X by symmetry for square footprints.) Worst beam case overall: 47 MPa (22%), 504.8 envelope, 3.175 wall, diagonal on one corner.

### Solid cross-check (340.5 cube, 101.6 section, 50 kg)
| Load | wall | mesh h mm (nodes) | max defl mm | VM p99 / p99.9 MPa | peak MPa (singular) |
|---|---|---|---|---|---|
| Z_face | 3.175 | 14 (78597) | 0.0138 | 3.1 / 3.8 | 6 |
| Z_face | 3.175 | 10 (153536) | 0.0146 | 3.2 / 3.8 | 7 |
| Z_face | 3.175 | 8 (231489) | 0.0150 | 3.2 / 3.8 | 7 |
| diag_corner | 3.175 | 14 (78597) | 0.8427 | 40.8 / 115.3 | 325 |
| diag_corner | 3.175 | 10 (153536) | 0.9795 | 41.2 / 115.1 | 455 |
| diag_corner | 3.175 | 8 (231489) | 0.9468 | 40.5 / 114.3 | 382 |
| Z_face | 6.35 | 14 (79644) | 0.0032 | 1.5 / 1.9 | 3 |
| Z_face | 6.35 | 10 (146540) | 0.0032 | 1.5 / 1.9 | 4 |
| Z_face | 6.35 | 8 (228579) | 0.0032 | 1.5 / 1.9 | 4 |
| diag_corner | 6.35 | 14 (79644) | 0.4500 | 18.7 / 58.1 | 183 |
| diag_corner | 6.35 | 10 (146540) | 0.4162 | 18.7 / 56.9 | 204 |
| diag_corner | 6.35 | 8 (228579) | 0.4139 | 18.0 / 56.4 | 174 |

- Mesh 10 -> 8 mm changes deflection by <=3.4% and p99 stress by <=4%. Peak stress does not converge (re-entrant corners and point-like support) and is not a result.
- **The beam model understates local effects.** Face load: deflection 0.015 vs 0.004 mm. Corner (diagonal) load: 0.95 vs 0.047 mm (about 20x) and p99.9 114 vs 20 MPa, from thin-wall crumpling at the loaded corner. Use the solid numbers for corner cases. The corner patch (15 mm radius) is an assumption, and its singular peaks (up to ~450 MPa at 3.175 mm) mean local yield at a sharp corner contact cannot be ruled out even at 40 g.
- The solid model is an ideally bonded body; welds are not represented.

### Buckling and capacity (340.5 cube, 101.6 section)
| wall mm | squash 1 / 4 columns kN | Euler K=1 kN | local plate buckling MPa | mean progressive crush, 1 column kN |
|---|---|---|---|---|
| 3.175 | 269 / 1075 | 33193 | 770 | 109 |
| 4.775 | 398 / 1590 | 47591 | 1865 | 213 |
| 6.350 | 520 / 2081 | 60371 | 3537 | 341 |

Both buckling stresses exceed yield, so yield governs under static axial load.

| wall mm | plastic work at 3 / 10 mm: 4 columns axial (upper bound) kJ | bending, 4 members kJ | bending, 8 members kJ |
|---|---|---|---|
| 3.175 | 3.2 / 10.7 | 6.9 / 23.1 | 13.9 / 46.3 |
| 4.775 | 4.8 / 15.9 | 10.1 / 33.7 | 20.2 / 67.4 |
| 6.350 | 6.2 / 20.8 | 13.0 / 43.4 | 26.0 / 86.7 |

Bending work uses a three-hinge mechanism, W = 8 Mp delta / span. It and the squash work assume ideal simultaneous participation, so they are optimistic. KE at 44.704 m/s: 13.9 kg 13.9 kJ, 27 kg 27.0 kJ, 50 kg 50.0 kJ, 47 kg frame alone 47.0 kJ. At 10 mm, only a perfectly flat, simultaneous 8-member or heavy-wall mechanism reaches these energies on paper.

### Stopping distance (symmetric pulses; v = 44.704 m/s; duration = 2s/v)
| stroke m | duration ms | avg = constant peak g | half-sine peak g | triangular peak g | avg force 27 kg kN |
|---|---|---|---|---|---|
| 0.003 | 0.13 | 33953 | 53333 | 67905 | 8993 |
| 0.01 | 0.45 | 10186 | 16000 | 20372 | 2698 |
| 0.03 | 1.34 | 3395 | 5333 | 6791 | 899 |
| 0.05 | 2.24 | 2037 | 3200 | 4074 | 540 |
| 0.1 | 4.47 | 1019 | 1600 | 2037 | 270 |
| 0.2 | 8.95 | 509 | 800 | 1019 | 135 |
| 0.3048 | 13.64 | 334 | 525 | 668 | 89 |
| 0.3405 | 15.23 | 299 | 470 | 598 | 79 |
| 0.61 | 27.29 | 167 | 262 | 334 | 44 |
| 1.0 | 44.74 | 102 | 160 | 204 | 27 |
| 2.55 | 114.08 | 40 | 63 | 80 | 11 |

All masses including CAD frame masses, peak forces and KE: `stopping_table.csv`.

**Stroke needed for 40 g:** 2.55 m as an average (114 ms); 4.00 m for a 40 g half-sine peak; 5.09 m triangular peak.

**If the frame may only move 3-10 mm**, the average force to stop 27 kg is 9.0-2.7 MN (10,000-34,000 g) against 1.07-2.08 MN four-column squash. The frame cannot do the stopping; the ground or a crush structure must.

### Regolith penetration needed (27 kg)
Bearing pressure q is an **assumed sensitivity range, not lunar soil data**, held constant with depth.

| q kPa | full face 0.34 m: depth m / avg g | 4 tube ends: depth m / avg g |
|---|---|---|
| 30 | 7.76 / 13 | 21.8 / 5 |
| 100 | 2.33 / 44 | 6.5 / 16 |
| 300 | 0.78 / 131 | 2.2 / 47 |
| 1000 | 0.23 / 438 | 0.65 / 156 |

The frame's permanent 3-10 mm is negligible beside these depths. All masses: `regolith.csv`.

### PCB / mounts
Board estimate about 51 g (11 g bare with 100% copper on 8 layers, 40 g component allowance; cables excluded). Total / per mount of 4: 20 N / 5 N at 40 g; 151 / 38 N at 299 g; 1.0 kN / 257 N at 2,037 g. Crude strip model: 0.26 mm deflection at 40 g, first mode about 220 Hz. With short pulses the dynamic response can amplify these; no shock-response analysis was done.

### Verdict: what 40 g can and cannot mean
- **Can:** a quasi-static design load. The frame passes it comfortably in the bulk (beam <=22% of yield), with local corner-contact yield unresolved.
- **Cannot:** the 100 mph impact. 40 g requires 2.55 m or more of stroke, 4 to 7 times the vehicle size. No isolation or crush system providing it is designed.
- "Survives with 3-10 mm bend" is **not demonstrated**. It depends on soil stopping the vehicle gently enough while the frame stays near elastic, and at any soil pressure that stops it within 0.23 m the deceleration is over 400 g average, which electronics, bottles and welds have not been assessed for.
