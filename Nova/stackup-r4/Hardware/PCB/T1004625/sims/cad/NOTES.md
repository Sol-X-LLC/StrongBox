## Deliverable 3 - SolidCraft CAD -> parametric model + STEP

**Run:** Daytona sandbox (python:3.12-bookworm), CadQuery 2.8.0 / cadquery-ocp 7.9.3.1.1. Scripts: `cad/sc_census.py`, `cad/sc_mesh.py`, `cad/frame_model.py`.

### Census
All branches of the fork plus upstream `main` and `Blaze-CAD`: **0** STEP/STP/STL/IGES files (`cad/census.json`). The thruster `.sc` files embed one STEP blob (16,509 B, AP242): a single 4.0 x 4.0 x 5.5 mm, ~49 mm3, 8-face body. It is a tiny thruster part, **not the frame** (saved as `cad/embedded_thruster_part_NOT_FRAME.step`).

### Correction to the brief: what the `.sc` files actually describe
`cache/preview.bin` holds a triangle mesh per body; `sc_mesh.py` decodes it (undocumented format, layout inferred, checked by exact record length; `cad/sc_main_bodies.json`).

| Source | Envelope X x Y x Z, mm | How obtained |
|---|---|---|
| main `StrongBoxDesign.sc` | **504.8 x 504.8 x 609.6** | decoded mesh |
| upstream `Blaze-CAD` `.sc` | 504.8 x 504.8 x 350.5 | params only (column extrude 340.5 + 10 mm); no mesh cache, so inferred |
| `StrongBoxDesign.pdf` | 404.0 x 404.0 x 340.5 | drawing dimensions 40.40 / 34.05 cm, tube 10 cm with 8 cm inner (10 mm wall) |
| README / brief "34.05 cube" | 340.5 cube | text |

**304.8 mm in the `.sc` is the inner gap between corner columns, not the envelope** (100 + 304.8 + 100 = 504.8). Three CAD/drawing sources disagree with each other and with the README cube. None was silently picked.

As modelled in main `.sc`: the 12 outer members are a mix of ~6.35 mm and 10 mm wall and weigh about **106 kg** at 7900 kg/m3; all 26 bodies sum to 139 kg, but that double counts overlaps.

### Parametric model
Joint convention: 4 full-height Z columns, 8 horizontals butted between them (as in the `.sc`), no overlap. Not modelled: welds, holes, notches, mid-face cross members, motor tube. The tables' "overlapping solids" column shows the mass if all 12 members ran full length (+~66% for the 340.5 case), which is wrong for a cut list.

**Baseline = 340.5 mm cube** (drawing height and README figure). It is *not* `.sc`-faithful. `sc_main` (504.8 x 504.8 x 609.6) is the `.sc`-faithful envelope. `cube304p8` is the brief's requested case, kept for comparison, and matches no source envelope.

| Case (101.6 mm section) | wall mm | mass kg | Ixx kg m2 | Izz kg m2 |
|---|---|---|---|---|
| cube304p8 | 3.175 | 20.1 | 0.384 | 0.390 |
| cube304p8 | 4.775 | 29.7 | 0.567 | 0.575 |
| cube304p8 | 6.35 | 38.8 | 0.739 | 0.749 |
| cube340p5 | 3.175 | 24.3 | 0.611 | 0.617 |
| cube340p5 | 4.775 | 35.9 | 0.901 | 0.909 |
| cube340p5 | 6.35 | 47.0 | 1.176 | 1.186 |
| sc_main | 3.175 | 47.9 | 3.933 | 3.223 |
| sc_main | 4.775 | 70.9 | 5.814 | 4.763 |
| sc_main | 6.35 | 92.7 | 7.600 | 6.224 |
| sc_blazecad | 3.175 | 37.7 | 1.728 | 2.358 |
| sc_blazecad | 4.775 | 55.7 | 2.553 | 3.484 |
| sc_blazecad | 6.35 | 72.9 | 3.335 | 4.553 |
| drawing | 3.175 | 29.3 | 0.932 | 1.100 |
| drawing | 4.775 | 43.4 | 1.376 | 1.624 |
| drawing | 6.35 | 56.7 | 1.797 | 2.121 |

100 mm section and volumes, envelopes, COM (geometric centre by symmetry), payload remainders: `cad/frame_cases.csv`. STEP (CadQuery default schema, AP214) + STL exported for five cases; each STEP re-imported as 12 valid solids with relative volume error < 1e-6.

### Mass reconciliation (frame tubes only)
| Claimed mass | 340.5 cube, 101.6 x 3.175 (24.3 kg) | x 4.775 (35.9) | x 6.35 (47.0) | sc_main x 6.35 (92.7) |
|---|---|---|---|---|
| 13.9 kg (drawing) | **impossible** | impossible | impossible | impossible |
| 27 kg (frame doc vehicle) | 2.7 kg payload left | impossible | impossible | impossible |
| 50 kg (thruster doc) | 25.7 kg | 14.1 kg | 3.0 kg | impossible |

The drawing's 13.90 kg cannot be a 304L build of the geometry drawn on the same sheet (about 85 kg at its 10 mm wall, 57 kg even at 6.35 mm). The sheet says both material "Default" and 304L. 27 kg also has to hold 4 x 2.5 lb (4.5 kg) of CO2 alone, plus bottles, motors and electronics, so it does not close with any of these frames. **Mass and envelope must be frozen by the owner before any impact result is decision-grade.**

### Rerun
`pip install cadquery numpy` (needs libgl1); from the repo root `python -I sc_census.py <outdir>`; `python frame_model.py <outdir>`; `python sc_mesh.py Hardware/StrongBoxDesign.sc sc_main_bodies.json`.
