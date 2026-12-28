# Lane D — StrongBox census, CAD, and impact-simulation feasibility

Date: 2026-12-25 (America/Los_Angeles). Method: `gh` CLI as `barkleesanders`
(scopes include `repo`), GitHub REST git-trees API for both branches, raw
contents API for selected small files, and local inspection (zip listing /
`document.json` parse) of the three `.sc` files downloaded to `/tmp`.
No clone (repo is ~161 MB on GitHub, mostly media/PDFs; trees API was
sufficient and not truncated), nothing pushed, nothing modified upstream.

## 1. Repository identity and access

- Repo: https://github.com/Sol-X-LLC/StrongBox — **public**, description
  "Lets send a green house to a grey Moon!", homepage
  https://strongbox42.wordpress.com/
- Created 2024-01-20; last push 2026-12-23T14:18:29Z; default branch `main`
  @ `5cfb659fe03e2d505e6fce5bf9b0438b9f049ce7`.
- **Write access: NO.** `viewerPermission: "READ"`;
  API `permissions: {admin:false, maintain:false, pull:true, push:false,
  triage:false}`. Barklee cannot push branches or merge PRs; contribution
  path is fork + PR (or ask Sol-X-LLC for write access). Note he is still a
  historical contributor (5 commits; OpenSourceIronman/Blaze Sanders 155,
  SMI-SMSS-Blaze 7, TopeMidasTouch 2).
- License: **MIT**, `LICENSE` at root, Copyright (c) 2024 Blaze Sanders.
  Reuse/fork/modify is permitted with the copyright notice retained.
- Size: GitHub `diskUsage`/`size` 161,315 KB. Current `main` tree:
  141 entries (121 blobs, 44,939,960 bytes ≈ 42.9 MiB of blob content;
  the rest of disk usage is history). 9 stars/watchers, 1 fork.
- Branches (2, neither protected):
  - `main` @ `5cfb659` (2026-12-23, "Add StrongBox integrated concept image")
  - `Blaze-CAD` @ `71271ef734f5602ab152167f92f20b13b5b164eb`
    (2026-12-21, "340.5 mm change"). Diverged: 1 ahead / 3 behind `main`.
    Its only unique changes vs `main`: modified
    `Hardware/StrongBoxDesign.sc` (+`.bak`, +`.sc.lock`) and adds
    `Hardware/CDS+REV14_1+2022-02-09.pdf` (8,001,529 B). It lacks main's
    later HX3 schematic spread, README expansion, and concept image.
    **Which `.sc` is canonical is ambiguous** — main's is newer by commit
    date but Blaze-CAD's is the one named for CAD and carries the
    "340.5 mm" change. Resolve before simulating.
- Issues: 1 open — #2 "Add Lava Tube PDF to repo and do landing
  calculations." (OpenSourceIronman, 2026-12-13, label `documentation`).
  1 closed — #1 "Fix Camera.py and purchase 8 cameras" (2025-04-18).
- Pull requests: **none, open or closed** (empty list, `--state all`).

## 2. Structure (main)

Root: `.dockerignore`, `.gitignore`, `Dockerfile`, `LICENSE`, `README.md`
(10,178 B), `RadioCommunication.md` (34,452 B), and four directories:

| Dir | Blobs | Bytes | Contents |
|---|---|---|---|
| `Software/` | 75 | 28,952,483 | Python flight/CV code (36 `.py` repo-wide), `CraterAltitudeSim/`, `LunarLanderGame/` (incl. 12.6 MB `Thrust.wav`), `static/images`, stub `tests/` |
| `Documentation/` | 8 | 9,914,520 | Datasheets (Sparrow-Strike, Jetson AGX Orin, Haigh-Farr), `AstrolabNotes.txt` |
| `Hardware/` | 27 | 5,378,334 | See §3 |
| `OpenRocketSim/` | 5 | 647,180 | `.ork` designs, `.rkt`, one `.obj` mesh |

Languages (GitHub): Python 461,354 B, Racket 4,751 B, Dockerfile 457 B.
Extension census (main): `.py` 36, `.png` 11, `.pdf` 9, `.md` 9,
`.kicad_sch` 6, `.txt` 5, `.json` 5, `.webp` 5, `.kicad_mod` 4, `.csv` 3,
**`.sc` 3**, `.jpg` 2, `.ork` 2, `.mp4` 2, `.obj` 1, `.kicad_pro` 1,
`.kicad_sym` 1. **Zero** `.step/.stp/.stl/.iges/.igs/.fcstd/.f3d/.sldprt/
.sldasm/.scad/.dxf/.dwg/.3mf/.blend` files anywhere in either branch, and
**no `Notes.md`** anywhere (closest: `Documentation/AstrolabNotes.txt`,
163 B, 2024-03-27 power notes; plus `README.md`, `Software/README.md`,
`Software/CraterAltitudeSim/README.md`, `Software/tests/README.md`).

Mission per `README.md`: ~34.05 cm cube greenhouse lander, 304L stainless
HSS frame, air plants + lichen, 4× 2.5 lb CO2 bottles, 2× Jetson AGX Orin,
12× IMX568 cameras in Ultem 1010 enclosures, 2× AeroTech O6000W-P Class O
solid motors extending out as a crumple zone; objective 3 is a semi-hard
lunar landing at ~100 mph (44.69 m/s). README also links an OnShape model
labelled "Old DELETING JAN 1, 2027" and a SolidCraft model link that is
broken as written (`blob/main/StrongBoxDesign.sc`; actual path is
`Hardware/StrongBoxDesign.sc`).

## 3. Hardware/ in detail

```
Hardware/
  .~StrongBoxDesign.sc.lock          204 B  (SolidCraft lock: solidcraft.exe, app 0.62.0, user blazesanders)
  Design and Test of an Economical Cold Gas Propulsion System.pdf   158,827 B
  FrameMaterialAndWeldingSafety.md     8,290 B  (2026-12-19, see §5)
  PowerSourceSink.csv                    207 B
  StrongBoxDesign.pdf                183,811 B  (drawing: 34.05 / 30.40 / 40.40 dims, mass 13.90, material "Default", scale 1:5)
  StrongBoxDesign.sc                 446,899 B  (SolidCraft, frame)
  StrongBoxDesign.sc.bak              81,376 B
  StrongBoxIntegratedConcept.jpg     159,843 B
  ThrusterBlock.sc                   750,019 B  (SolidCraft)
  ThrusterBlockDesign.md              40,529 B  (2026-12-13, 12-thruster CO2 RCS design)
  ThrusterBlock_Session2.sc        1,179,900 B  (SolidCraft, later session)
  PCB/
    fp-lib-table, sym-lib-table
    generate_schematic.py             31,182 B
    hx3-12-camera-hub.kicad_pro        2,155 B
    hx3-12-camera-hub.kicad_sch       44,926 B  (+ .pdf 1,109,856 B)
    hx3-power.kicad_sch               73,894 B
    hx3-section-{a,b,c,d}.kicad_sch  ~261,1xx B each
    hx3hub.kicad_sym                  38,383 B
    hx3hub.pretty/*.kicad_mod         4 footprints (XSON7, QFN-88, VQFN-HR-10, USB-B 3.0)
```

PCB status: **schematics only — no `.kicad_pcb` board file exists** in
either branch. There is nothing to extract board outline/mounting/mass
from yet; any PCB-in-impact work needs the board designed first (other
lanes) or a placeholder mass/stiffness block.

## 4. CAD: yes, SolidCraft `.sc` — and what that means for FEA

All three CAD files are **SolidCraft** native designs. Evidence: README
("Solidcraft.io 3D Model"), the committed lock file
(`"process_exe": "solidcraft.exe"`, app 0.62.0), and file internals —
each `.sc` is a ZIP container (`document.json` parametric feature history
+ `container.json` + `cache/` with `model.json`, proprietary
`cache/bodies.bin`, preview/thumbnail). Inspected locally:

- `Hardware/StrongBoxDesign.sc` — internal name `StrongBoxDesignV2`,
  format `solidcraft/93`, units **mm**, 37 features (17 sketches,
  15 extrudes, 3 mirrors, 2 construction planes), no components.
  Parameters are legible in `document.json`: 304.8 mm (12 in) overall
  dims, repeated 100 mm members, 152.4 mm (6 in), 6.35 mm (0.25 in)
  offsets — i.e. a 100×100 mm-section frame in a 304.8 mm envelope with
  6.35 mm wall/offset features. **No embedded STEP blob** — geometry
  lives only in the proprietary `cache/bodies.bin` (2,189,653 B
  uncompressed). It cannot be meshed as-is.
- `Hardware/ThrusterBlock.sc` — name `ThrusterBlock`, format
  `solidcraft/75`, units **in**, 26 features, 4 components (Thruster ×3
  + thrusterblock). Contains one imported STEP blob
  (`blobs/2b4d1edb…d7b42.step`, 16,509 B, AP242, mm, header
  "SolidCraft model") — a single small imported body, not the assembly.
- `Hardware/ThrusterBlock_Session2.sc` — same format/units, 62 features,
  8 components, same embedded STEP blob; the more developed thruster
  design. `ThrusterBlockDesign.md` §10 lists "CAD changes required", so
  even this is not frozen.
- Only true mesh in repo: `OpenRocketSim/Strong Box Open Rocket Sim.obj`
  (638,624 B, vertex coords ~298 × 609.6 — a rocket/body tube for
  OpenRocket, not the box frame). Not usable as the impact structure.

Geometry extraction paths, in order of preference:

1. **Ask Blaze / open in SolidCraft and export STEP AP242** (SolidCraft
   exports STEP/IGES/STL/3MF/OBJ/glTF per docs.solidcraft.io/guide/
   files.html; also `solidcraft-cli` exists for scripted re-export).
   One export of `StrongBoxDesign.sc` (after resolving main vs
   Blaze-CAD) unblocks all downstream FEA. Also enable "also save as
   STEP" so exports stay in sync. This needs whoever has SolidCraft +
   write access — Barklee has neither push access nor (on this VM) the
   app.
2. Rebuild parametrically in FreeCAD/CadQuery from `document.json`
   (sketches/extrudes/mirrors and named params are plain JSON) — feasible
   for this frame (boxes/tubes), a few hours, and arguably better for
   FEA because wall thickness/section become sweep parameters
   (0.125/0.188/0.25 in) instead of frozen geometry. Risk: silent
   divergence from Blaze's intent; validate against
   `StrongBoxDesign.pdf` dims (34.05 cm) and the concept image.
3. Reverse `cache/bodies.bin` — proprietary kernel cache; not worth it.

Note the dimensional disagreement to resolve first: README says both
~30 cm and 34.05 cm cube with 6×6×0.25 in HSS; `StrongBoxDesign.sc`
params say 304.8 mm envelope / 100 mm members; drawing says 34.05
(presumably cm) and mass 13.90; `FrameMaterialAndWeldingSafety.md`
targets 4×4 in (101.6 mm) tube, 6×6 fallback, wall **not yet selected**;
`ThrusterBlockDesign.md` assumes a 0.61 m, 50 kg spacecraft. There is
currently no single frozen mass/geometry baseline to simulate.

## 5. Impact case: what the repo already says, and the 40 G problem

`Hardware/FrameMaterialAndWeldingSafety.md` §5 (2026-12-19) already does
the first-order math for a **27 kg** vehicle at 44.7 m/s: KE ≈ 27.0 kJ;
average deceleration 2,037 g / 1,018 g / 509 g / 339 g for stopping
distances 0.05 / 0.10 / 0.20 / 0.30 m; axial squash loads for 4×4 in 304
tube 269–754 kN by wall. Survival criterion (Blaze): frame bends only
slightly (~3–10 mm permanent), doesn't leak much CO2 (3–5 psi, dry-ice
self-sealing hoped for). Its stated next step: "hand-calc + FEA
(explicit dynamics) per candidate wall (0.125 / 0.188 / 0.25 in),
including welds and joints, before buying material." Open items include
impact attitude cases (face/edge/corner) and soil model. No "40 G"
figure exists in the repo (code search: the only `40G` hit is
`Software/pagekite.py`, unrelated).

**A 40 G static load case is not equivalent to a 100 mph impact.**
100 mph = 44.704 m/s. Stopping at a constant 40 g (392.3 m/s²) needs
s = v²/2a = **2.55 m** of crush/stopping distance over 0.114 s — 7.5×
the whole 34 cm vehicle. Conversely, stopping within the vehicle
envelope implies average decelerations of ~299 g (0.3405 m), ~509 g
(0.20 m), ~1,018 g (0.10 m), with peaks above the average. The only way
40 g average is physical is if regolith penetration + motor crumple
zone + any crushable structure genuinely provide ~2.5 m of stroke,
which no current document claims (the 333 ft Earth drop test in the
README does reproduce ~99.8 mph impact velocity, but into Earth soil at
Earth gravity — stopping distance there is whatever the soil gives).
Static force at 40 g is also small next to the frame's squash capacity:
10.6 kN (27 kg) or 19.6 kN (50 kg) vs 269–798 kN squash — a static 40 g
run will pass trivially and prove almost nothing about impact survival,
leak-tightness, or electronics shock. It is still useful as (a) a
launch/quasi-static load case, (b) a mesh/material sanity check before
explicit runs, and (c) a PCB mounting-load estimate *if* 40 g is a
deliberate electronics design limit that something else (isolation,
crushables) is supposed to enforce — that enforcement mechanism is
currently undesigned, and that gap should be stated wherever 40 G is
quoted.

## 6. Feasibility with open tools, by tier

This VM has none of the solvers installed (checked: no FreeCAD, Gmsh,
CalculiX/`ccx`, Elmer, Code_Aster, Salome, OpenRadioss, Blender,
OpenSCAD; Python 3.12 + NumPy/SciPy only), so every tier below starts
with an install (apt/conda/AppImage) or a Daytona/other lane. Nothing
here needs a commercial license.

- **Tier 0 — analytic / SDOF (hours, do first).** Energy, crush-distance
  vs g table (extend §5), tube squash/buckling, weld throat checks,
  regolith bearing-pressure estimate, PCB shock response spectrum from
  an assumed half-sine pulse. Pure Python; settles whether 40 g is a
  requirement, a hope, or a typo before any meshing.
- **Tier 1 — static linear/nonlinear FEA at 40 g (feasible, ~half day
  after STEP export).** FreeCAD FEM + CalculiX (or PrePoMax + CalculiX
  on Windows): import STEP, shell-mesh the HSS walls (thin-wall solids
  mesh poorly), 304L elastic-plastic, tied welds, 40 g body force in
  ±X/±Y/±Z + corner-load cases, lumped masses for Jetsons/bottles/PCB.
  Answers: stress/deflection under quasi-static 40 g, mount loads.
  Does **not** answer impact survival. CalculiX also covers nonlinear
  statics/contact if a crush-to-3–10 mm permanent-set check is wanted.
- **Tier 2 — explicit transient impact, frame-only (feasible, days;
  this is the real question).** OpenCourant (AGPL-3.0 community
  continuation of OpenRadioss after Siemens discontinued it
  2026-10-01; github.com/OpenCourant/OpenCourant, Linux x86-64/arm64 +
  Windows packages) is the current open crash/impact solver; the proven
  OSS workflow is FreeCAD/PrePoMax → CalculiX `.inp` → `inp2rad` →
  OpenRadioss/OpenCourant → ParaView (demonstrated on an EV-platform
  35 km/h full-width crash, ~1 h solve on 8 cores). Model: shell frame,
  Johnson-Cook or piecewise-linear plasticity for 304L (strain-rate
  matters at 44.7 m/s), welds as tied/beam connections with failure
  strain, initial velocity 44.7 m/s, face/edge/corner attitudes,
  ground as rigid wall (bounding, harsh) and as crushable-foam /
  Mohr-Coulomb regolith surrogate (sensitivity sweep, since lunar soil
  parameters at this scale are uncertain), lumped internal masses.
  Outputs that map to the survival criterion: permanent set vs 3–10 mm,
  peak g at PCB/Jetson mounts, weld plastic strain, intrusion.
  Main risks are input data (mass baseline, wall thickness, joint
  design, soil), not solver capability. CalculiX explicit dynamics is
  a fallback but weaker for contact/failure than OpenCourant.
- **Tier 3 — full assembly + DEM regolith (not credibly feasible now).**
  Coupled DEM (LIGGGHTS/MercuryDPM) + explicit FEA with Jetsons, CO2
  bottles (pressure vessels), motors, cameras, plants, and a PCB that
  has no board file yet: weeks of work, uncalibrated soil/plant/bottle
  failure models, results would be illustrative, not decision-grade.
  Defer until Tier 2 + a drop test exist to calibrate against. The
  planned 333 ft drop test is the calibration anchor — instrument it
  (accelerometers at mounts, high-speed video, soil characterization)
  and Tier 2 becomes trustworthy.

## 7. Blockers / asks before simulating

1. Write access or fork+PR workflow (currently READ-only for Barklee).
2. Canonical CAD: `main` vs `Blaze-CAD` `StrongBoxDesign.sc`; STEP AP242
   export committed next to the `.sc` (and thruster blocks).
3. Frozen baseline: envelope (30.48 vs 34.05 vs 61 cm), mass (13.90
   drawing / 27 kg frame doc / 50 kg thruster doc), section (4×4 vs
   6×6 in), wall thickness candidates, joint/weld design, internal
   mass layout. Without this, FEA output is decoration.
4. Definition of "40 G": quasi-static design load, electronics shock
   limit, or claimed impact average? If the last, the 2.55 m stopping
   distance must be shown, not assumed.
5. Survival criteria quantified: permanent set (3–10 mm stated), CO2
   leak rate (open in repo), peak g / SRS limits for Jetson, cameras,
   and the HX3 PCB.
6. Solver install lane (VM apt/conda vs Daytona vs Mini) — none present
   on this VM today.

## Sources

Repo data via `gh` (repo view, REST trees/compare/commits/contributors,
raw contents) 2026-12-25; `.sc` internals inspected from copies in
`/tmp/strongbox-census/` (not committed anywhere). SolidCraft export
formats: https://docs.solidcraft.io/guide/files.html. OpenCourant:
https://github.com/OpenCourant/OpenCourant and
https://opencourant.org/news/announcing-opencourant/. OSS crash workflow
example: https://forum.freecad.org/t/freecad-talk-at-automotive-cae-grand-challenge-conference-2025/85919.
