## Deliverable 2: electro-thermal (vacuum, conduction to sink)

### Method actually run
- Primary solver: own 3D cell-centred finite-volume conduction code (`thermal_fv.py`, scipy sparse + pyamg CG). No convection. All 15 stackup layers are explicit; dx = 0.5 mm, 2 cells per dielectric (234,784 unknowns).
- Second solver: **CalculiX ccx 2.20** (C3D8 hexahedra, `*HEAT TRANSFER, STEADY STATE`), same geometry, loads and boundary conditions.
- Where: Daytona sandbox (`python:3.12-bookworm`, x86_64, 2 vCPU / 4 GiB), deleted afterwards. Python 3.12.16, numpy 2.5.5, scipy 1.18.1, pyamg 5.4.1, ccx Debian 2.20-1.
- Not run: OpenFOAM, Elmer, FEniCSx (not attempted, because CalculiX installed first time). A venv on the Oracle host failed (`python3 -m venv`: "ensurepip is not available"), so no host run.

### Model assumptions
- k (W/mK): Cu 385, RO4003C 0.71, RO4450F 0.65 (typical datasheet values, not re-verified here).
- Assumed copper coverage: GND planes 0.90, 5 V plane 0.85, F.Cu and inner signal layers 0.10, B.Cu 0.05. Planes pulled back 1 mm from the edge.
- Homogenised board equivalent: **k in-plane 18.2, through-plane 0.78 W/mK** (reported only; the solver uses the layers).
- Heat sources: hubs at (24,12) and (24,33), flux on the top face over 3x3 mm (the EP in the `.kicad_pcb`) or 8x8 mm (brief's package outline). Buck loss at 85 % efficiency (P x 0.1765 each) at U5 (32,42) and U6 (40,6), 3x3 mm.
- Vias: **the as-routed board has zero vias.** The "vias" case is a proposed change, not the design: a 3x3 mm array under each hub with 6 % Cu area (about 25 x 0.3 mm drill, 25 um plating).
- Sinks, all on the B face: `holes` = 1.6-3.2 mm radius annulus at the four mounting holes (92 mm2); `edge` = 2 mm perimeter strip (395 mm2); `backside` = whole face through TIM (2666 mm2).
- R_sink is an interface resistance spread uniformly over the contact area. Any lumped plate-to-coolant resistance adds Q x R to the sink temperature on top of this.
- T_case = hottest board top-face temperature under the hub. TJ = T_case + P x 12 C/W. The brief prescribes this. The datasheet's thetaJC is probably junction to case top, and thetaJB and ball resistance are unknown.

### Validation and convergence
| Check | Result |
|---|---|
| (a1) multilayer 1D slab with film | relative error 6e-15 |
| (a2) slab with volumetric source | errors 0.282, 0.070, 0.0176, 0.0044 K; order 2.00 |
| (a3) 3D orthotropic cosine mode | errors 0.112, 0.028, 0.0071, 0.0018 K on 21 K; order 2.00 |
| (c) energy balance, conduction runs | imbalance below 1e-11 on refinement cases; below 1e-6 asserted on sweep solves |

(b) Mesh refinement, hub max rise (K), 0.72 W/hub, holes, R = 1, no buck loss:

| Case | dx 1.0 | 0.5 (used) | 0.25 | Richardson | used vs Richardson |
|---|---|---|---|---|---|
| 3x3, no vias | 57.16 | 57.79 | 57.92 | 57.96 | -0.29 % |
| 3x3, vias | 36.77 | 35.37 | 35.35 | 35.34 | +0.06 % |
| 8x8, no vias | 37.62 | 35.85 | 35.82 | 35.81 | +0.10 % |

The observed orders on the real board (2.2 to 6.0) are not clean asymptotic rates, because source and hole edges are area-sampled on the 1 mm grid. Read the Richardson values as indicative.

CalculiX cross-check (hub max, ccx relative to FV): no vias -1.8 %, vias -2.2 %, 8x8 with edge sink -2.1 %. Hub means differ by -2.3 to -3.1 %. At dx = 1 mm the max differs by -8.4 %, so the gap closes with refinement.

### Key numbers: 0.72 W/hub plus buck loss (1.69 W total), 3x3 source, R_sink = 1 K/W, k x1
| Configuration | Hub rise over sink (K) | TJ at sink 25 / 60 / 85 / 125 C | Margin to TJ 125 (K) | Board local temp (rating 85 C) |
|---|---|---|---|---|
| 4 holes, no vias (as routed) | 62.0 | 96 / 131 / 156 / 196 | +29 / -6 / -31 / -71 | 87 / 122 / 147 / 187 |
| 4 holes, vias | 39.5 | 73 / 108 / 133 / 173 | +52 / +17 / -8 / -48 | 65 / 100 / 125 / 165 |
| edge strip, vias | 20.7 | 54 / 89 / 114 / 154 | +71 / +36 / +11 / -29 | 46 / 81 / 106 / 146 |
| backside plate, vias | 12.2 | 46 / 81 / 106 / 146 | +79 / +44 / +19 / -21 | 37 / 72 / 97 / 137 |

Power sensitivity, hub rise with 4 holes and R = 1: 0.644 W gives 55.4 K (no vias) and 35.4 K (vias); 1.0 W gives 86.0 K and 54.9 K. Buck loss adds about 4 K.

Footprint: with an 8x8 source and no vias the 4-hole rise is 40.0 K instead of 62.0 K. With vias the footprint matters little (37.5 vs 39.5 K).

k_eff sensitivity (all conductivities x0.5 / x1 / x2), 4 holes, 3x3: no vias 121 / 62 / 32 K; vias 76 / 40 / 21 K. **This is the largest uncertainty.**

Sink resistance, 4 holes, 3x3:

| R_sink (K/W) | 0.01 | 1 | 3 | 10 | 30 | 100 |
|---|---|---|---|---|---|---|
| rise, no vias (K) | 58.7 | 62.0 | 66.6 | 80.4 | 116 | 236 |
| rise, vias (K) | 36.2 | 39.5 | 44.2 | 58.0 | 93.6 | 213 |

### Required sink temperature and maximum R_sink (buck loss included, 3x3, k x1)
"-" means infeasible even at R = 0.01 K/W. **A 125 C sink is infeasible in every case**, since TJ = 125 + rise + 12P is above 125 C.

Max sink temperature in C at R = 1 K/W (TJ <= 125 / TJ <= 110 / board <= 85):

| Config | 0.644 W | 0.720 W | 1.0 W |
|---|---|---|---|
| holes, no vias | 62 / 47 / 30 | 54 / 39 / 23 | 27 / 12 / -1 |
| holes, vias | 82 / 67 / 50 | 77 / 62 / 45 | 58 / 43 / 30 |
| edge, no vias | 79 / 64 / 46 | 73 / 58 / 42 | 53 / 38 / 25 |
| edge, vias | 99 / 84 / 67 | 96 / 81 / 64 | 84 / 69 / 56 |
| backside, no vias | 85 / 70 / 53 | 81 / 66 / 49 | 63 / 48 / 35 |
| backside, vias | 106 / 91 / 74 | 104 / 89 / 73 | 96 / 81 / 68 |

Max R_sink in K/W for **TJ <= 125** at sink 25 / 60 / 85 C:

| Config | 0.644 W | 0.720 W | 1.0 W |
|---|---|---|---|
| holes, no vias | 22.6 / 1.8 / - | 16.0 / - / - | 1.6 / - / - |
| holes, vias | 35.5 / 13.3 / - | 28.7 / 9.1 / - | 12.9 / 0.5 / - |
| edge, vias | 48.2 / 25.3 / 9.1 | 41.3 / 20.8 / 6.5 | 24.9 / 10.3 / 0.8 |
| backside, vias | 53.0 / 30.1 / 13.7 | 46.1 / 25.6 / 11.0 | 29.7 / 14.9 / 4.7 |

Max R_sink in K/W for **TJ <= 110** at sink 25 / 60 / 85 C:

| Config | 0.644 W | 0.720 W | 1.0 W |
|---|---|---|---|
| holes, no vias | 13.2 / - / - | 7.9 / - / - | - / - / - |
| holes, vias | 25.9 / 4.5 / - | 20.1 / 1.7 / - | 7.1 / - / - |
| edge, vias | 38.4 / 15.5 / 0.5 | 32.5 / 12.1 / - | 18.6 / 4.3 / - |
| backside, vias | 43.2 / 20.2 / 4.3 | 37.3 / 16.7 / 2.8 | 23.3 / 8.7 / 0.3 |

All combinations, including 8x8, k scaling and R limits for board <= 85 C, are in `sink_limits.csv`.

### Radiation sensitivity (0.72 W, 3x3, holes; environment temperature = sink temperature; dx = 1 mm)
- With a 1 K/W sink, emissivity 0.8 on both faces lowers the hub by about 9 K (25 C) to 12 K (85 C). Emissivity 0.1 gives about 1.5 to 2.5 K.
- With **no conductive sink**, radiation only, environment 25 C: hub 109 C (no vias) or 89 C (vias) at emissivity 0.8; above 240 C at 0.1.
- View factor 1 to a uniform environment is optimistic for an enclosed board. No solar or lunar-surface IR load is modelled. See `radiation.csv`.

### thetaJA comparison: **thetaJA = 35 C/W is INVALID in lunar vacuum**
It is a still-air convective figure. It predicts a 25 K junction rise at 0.72 W. The conduction model's junction-to-sink rise at R = 1 is 71 K (holes, no vias; about 98 K/W per hub with both hubs powered), 48 K (holes, vias) and 21 K (backside, vias). The earlier "TJ about 110 C at TA 85 C" result has no basis in vacuum. See `thetaJA_comparison.csv`.

### Electrical: 5 V distribution Joule heat (`electro.py`, `electro_ir.json`)
2D sheet-resistance FV of the 5 V plane and three GND planes, plus a hand calculation for the drawn 2 mm, 35 um B.Cu tracks. Via, connector, eFuse and cable resistance are excluded.

| Path | 1.46 A, 20 / 125 C | 7 A, 20 / 125 C |
|---|---|---|
| Planes: heat | 5 / 8 mW | 0.12 / 0.17 W |
| Planes: drop, 5 V + GND | 3.9 / 5.5 mV | 18.6 / 26.2 mV |
| 2 mm track pair, 45 mm, full current: heat | 47 / 66 mW | 1.08 / 1.53 W |
| 2 mm track pair: round-trip drop | 32 / 45 mV | 155 / 219 mV |

- At the calculated 1.46 A load, Joule heat is at most 0.07 W (under 4 % of 1.69 W), so it is left out of the thermal model.
- At 7 A through the drawn tracks it is **not negligible** and could nearly double board heat. IPC-2221 (external, in air) gives about 37 K track rise for 7 A on this track; vacuum is worse.
- The plane case assumes stitching vias that do not exist. As routed, 5 V is not connected to the plane.

### Limits
- Steady state only. No transient, thermal-cycling or CFD analysis. Constant k.
- Copper coverage, vias, sink contact and R_sink are assumptions. Nothing is measured and no cold plate is designed.
- Connectors, cables and component bodies are ignored as heat paths. Cables could also carry heat into the board from a hot environment.
- Camera and connector temperature ratings are not addressed by this model.
- The `backside` case needs an insulating TIM and a clear B face.

### Verdict
- **As routed (no vias, four mounting holes), the thermal design is not adequate.** The hub rise is about 62 K at 0.72 W, so TJ <= 125 C needs a sink at or below about 54 C (R = 1), and keeping the local board at or below 85 C needs a sink at or below about 23 C.
- Thermal vias plus an edge or backside cold plate help substantially. With a backside plate at R = 1, a sink up to about 73 C keeps the board at or below 85 C at 0.72 W.
- **A 125 C environment or sink cannot be met by any layout or sink change.** The part's 85 C ambient rating is exceeded and TJ is over 125 C. That needs a colder local enclosure or different parts.
- These are design estimates, not a thermal qualification.

### Rerun
In a directory containing these scripts (`apt-get install calculix-ccx`; `pip install numpy scipy pyamg matplotlib`):

    export OMP_NUM_THREADS=1
    python validate.py        # validation.json (about 3.5 min)
    python electro.py         # electro_ir.json
    python ccx_crosscheck.py  # ccx_crosscheck.json
    python study.py           # sweep.csv, sink_limits.csv, radiation.csv, thetaJA_comparison.csv,
                              # model_properties.json, board_temperature.png (about 4 min)
