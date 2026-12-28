# T1004625 electro-thermal simulation with OpenFOAM (`sim/openfoam/`)

Simulation and calculation only. Nothing was built or measured; the design files are not fab-ready. Export
classification (EAR 9A515 / ITAR) is unresolved and counsel is owed before any fabricator or vendor step.

Results on Rogers RO4003C + RO4450F (construction R1, WORKING, no fabricator has confirmed it):
`results-rogers/REQUIREMENTS.md` (THM-xx verdicts) and the csv tables beside it.
Isola 370HR FR-4 results are NONCOMPLIANT / comparison-only: `comparison-fr4-370hr/`.

## Method
The board is a layered solid: one row of cells per copper and dielectric layer (15), 0.5 mm in the plane and 0.25 mm
around the two hubs (1.7 million cells). Copper fraction per cell comes from the real zone fills, tracks, pads and via
rings; plated barrels add through-plane conductance. `electroThermalFoam` (OpenFOAM v2412, `solver/`) solves DC
conduction for each power net, turns it into Joule heat, adds component heat and solves steady conduction to the
mounting plate through 25 screw bosses and gap-pad pedestals, with grey-body radiation to the enclosure where a case
uses it. No vacuum case has a convection term; only `d_EARTHLAB_*` cases do. A custom application is used because the
stock solid solvers take one conductivity per region and their harmonic face rule is wrong for 18 um copper beside a
400 um dielectric cell. Closed-form checks: `comparison-fr4-370hr/verification/`.

## Case names
`a_` conditioned enclosure (vacuum, conduction + radiation), `c_vac_` conduction only, `a_usb900_5V_` 900 mA on every
port at 5 V, `p12_` 12 V input with an ASSUMED front end that is not on the board, `m_` mesh study. The number is the
plate temperature in C. `k1` = nominal conductivity; all other cases scale every conductivity by 0.5 (conservative).
`kd05` / `kd15` scale the dielectric conductivity only.

## Mesh
Hub temperature still rises as the hub cells shrink (`results-rogers/mesh_study.csv`), so verdicts add the difference
between the finest and the production-size mesh to the two hubs. An earlier study that capped via-barrel copper per cell
showed a much larger false trend; `scripts/etlib.py` spreads each barrel over the cells it covers.

## Modelling assumptions
| Item | Value | Class |
|---|---|---|
| Copper | 385 W/m.K, 1.72e-8 ohm.m at 20 C, 0.393 %/K | handbook |
| RO4003C / RO4450F | 0.71 / 0.65 W/m.K, in-plane taken equal to through-thickness | vendor / ASSUMED |
| Pressed bondply, finished copper | 0.086 / 0.099 mm; outer 43 um, inner 18 um | ASSUMED |
| Via plating | 20 um, unfilled | ASSUMED |
| Plate contact | 25 M3 bosses, 2e-4 m2K/W | ASSUMED |
| Gap-pad pedestals | 18 x 18 mm under hubs, 10 x 10 mm under regulators, 1.6 mm at 2.8 W/m.K; pad not selected | ASSUMED |
| Radiation | effective emissivity 0.099 | ASSUMED |
| 12 V front end | 2.92 W buck + 0.49 W protection beside J9; position and part placement | ASSUMED |
| Part temperature | hottest board cell under the part (below junction temperature) | method |

## Reproduce (image `opencfd/openfoam-default:2412`, 4 vCPU / 8 GiB; python3 numpy scipy pillow)
    T=Hardware/PCB/T1004625
    git show bbe288087c05197c31b8a8c768a96b4ca4c94fec:$T/T1004625-Orin-Camera-Connection.kicad_pcb > sim.kicad_pcb   # same for .kicad_pro
    python3 $T/stackup/apply_stackup.py --board sim.kicad_pcb --pro sim.kicad_pro --stackup STACKUP-ROGERS.json --geometry ''
    python3 $T/thermal-mech/pcbread.py sim.kicad_pcb board.json
    PYTHONPATH=$T/thermal-mech python3 scripts/loads_from_board.py $T/thermal-mech sim.kicad_pcb loads.json
    python3 scripts/make_cases_rogers.py cases.json /abs/path/STACKUP-ROGERS.json
    source /usr/lib/openfoam/openfoam2412/etc/bashrc; (cd solver/electroThermalFoam && wmake)
    PYTHONPATH=$T/thermal-mech python3 scripts/run_cases.py board.json loads.json cases.json work res E_design_70 a_design_70
    python3 scripts/verdicts_rogers.py board.json cases.json res res_mesh STACKUP-ROGERS.json bom.csv loads.json results-rogers
An `E_*` anchor takes about 30 minutes; a case reusing its Joule field 1 to 6 minutes.
