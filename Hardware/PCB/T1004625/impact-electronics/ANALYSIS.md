# T1004625 electronics: 40 g static, modal and 100 mph impact screen

Status: **preliminary simulation. Nothing is measured, tested or qualified.** Run 2026-12-26 in a Daytona sandbox (CalculiX 2.20, Python 3.12, CadQuery); sandbox deleted afterwards.
**Current board: section 12 (commit 658ba76, 25 M3 screws + 15 edge grips).** Section 11 (d72f88a, 14 mounts) is the previous pattern. Sections 9 and 10 are earlier routed revisions; sections 1 to 6 cover the 60x45 / 120x90 assumptions.
Tags: **[S]** sourced, **[C]** computed here, **[A]** assumed.

## 0. What can be claimed

| Claim | Supported? |
|---|---|
| Board itself takes a quasi-static 40 g out-of-plane load | Partly. Deflection and under-BGA strain are low on 60x45. Strain at connector footprints next to mounting holes is high (section 3). 120x90 on 4 holes is marginal or fails the deflection screen. |
| Electronics survive a 100 mph (44.7 m/s) impact | **No.** Not shown, and not achievable at 40 g with any stroke up to 300 mm. |
| Box sees 40 g or less at 44.7 m/s | Only with **2.55 m total CG stopping distance** (ideal constant force) [C]. |
| Locking connectors "rated 40 g" hold | **Not shown.** Only required loads are computed; no g or pull rating was verified for the chosen parts. |

## 1. Model and inputs

- Board: 60x45x1.6 mm (as in the PCB file [S]) and 120x90x1.6 mm [A, growth case]. Holes 3.2 mm, 3 mm inset [S].
- Laminate: E = 19.5 GPa (RO4003C tensile modulus 19.65/19.45 GPa; density 1.79 g/cc [S: Rogers RO4000 data sheet, Eurocircuits-hosted copy](https://www.eurocircuits.com/content/uploads/2025/02/RO4000-Laminates-Data-sheet.pdf)). RO4450F taken equal [A]. nu 0.2 [A]. Smeared density with copper 2.30 g/cc [A]. Isotropic, copper stiffness ignored [A].
- Component positions from the PCB file [S]; envelopes and masses [A] (`params.py`, `masses.csv`). For 120x90 the edge connectors keep their edge offset and the rest scales [A].
- Each mating plug plus cable stub is added as mass on its connector footprint (100 g total [A]). Mass adds no stiffness. The offset moment of the plug CG is **not** in the FEA (section 4).
- Mounts: `washer` = 6 mm disc fully clamped [A] (stiff bound). `point` = one through-thickness node line per hole (soft bound).
- Mesh: structured C3D20R, 1 element through thickness (3-element check: f1 -0.2 to -0.5 %, deflection within 1 %).

| Mass [C from A] | 60x45 | 120x90 |
|---|---|---|
| bare board | 9.9 g | 39.7 g |
| board + components | 44.1 g | 73.9 g |
| with mated plugs/stubs (FEA mass) | 144 g | 174 g |

## 2. Verification, convergence, hand check

- Code check, 100x100x1.6 plate, nu 0.3: simply supported edges f1 439.4 vs 442.9 Hz analytic; corner-point supported 158.4 vs 159.8 Hz (lambda^2 = 7.12). Both -0.8 % [C].
- Convergence, washer, f1 Hz / max deflection mm at 40 g [C]:

| 60x45 h (mm) | 3 | 2 | 1.5 | 1 | 0.75 |
|---|---|---|---|---|---|
| f1 | 547.9 | 556.4 | 557.1 | 562.8 | 573.2 |
| defl | .0556 | .0525 | .0530 | .0522 | .0502 |

| 120x90 h (mm) | 5 | 3 | 2 | 1.5 | 1 |
|---|---|---|---|---|---|
| f1 | 184.0 | 181.9 | 185.8 | 185.7 | 185.9 |
| defl | .447 | .458 | .437 | .437 | .437 |

  120x90 is converged (under 0.2 % over the last three). 60x45 is **not fully converged** (last step +1.8 % f1, -4 % deflection; the clamped node set changes with mesh). Point-support results keep drifting (singular support): f1 down about 1 to 2 % at the last step.
- Hand check, bare board (no components). Corner-point plate f = lambda^2/(2 pi a^2) sqrt(D/m), lambda^2 = 7.12 (a square-plate value applied to a rectangle):

| | hand, a = long span | hand, a = sqrt(long x short span) | FEA point | FEA washer |
|---|---|---|---|---|
| 60x45 | 533 Hz | about 738 Hz | 953 Hz | 1481 Hz |
| 120x90 | 120 Hz | about 162 Hz | 209 Hz | 274 Hz |

  The hand formula is only an order-of-magnitude check here: FEA point is 29 % above the better estimate (rectangle, 3 mm overhang, nu, finite support). Populated-board FEA is far above the smeared-mass hand value (563 vs 140 Hz) because the mass sits next to the supports.
- Reactions: point BC sums to the applied load within 0.3 %. Washer BC reads about 6 % low on 60x45 because load on restrained nodes is not in the RF sum.

## 3. Results at 40 g (z) and first natural frequency

| Case [C] | f1 Hz | max defl mm | BGA top strain ue | max screw N/hole |
|---|---|---|---|---|
| 60x45, 4 holes, washer | 563 | 0.052 | 115 | 19 |
| 60x45, point | 333 | 0.146 | 243 (h=1) | 20 |
| 60x45, no plugs | 843 | 0.022 | 60 | 5 |
| 60x45, +10 g heatsink per hub | 453 | 0.076 | 236 | 20 |
| 60x45, 5 / 6 / 9 mounts | 768 / 708 / 1849 | .023 / .027 / .004 | 77 / 105 / 34 | 15 / 15 / 12 |
| 120x90, 4 holes, washer | 186 | 0.437 | 197 | 23 |
| 120x90, point | 135 | 0.823 (h=1) | 293 | 23 |
| 120x90, +10 g heatsink | 156 | 0.592 | 372 | 24 |
| 120x90, 5 / 6 / 9 mounts | 238 / 227 / 769 | .262 / .289 / .026 | 110 / 95 / 32 | 18 / 18 / 15 |

- In-plane x or y at 40 g: deflection under 0.002 mm.
- Sensitivity (washer): E 14 to 24 GPa moves f1 477 to 624 Hz (60x45) and 157 to 206 Hz (120x90). Density 1.9 to 2.6 moves f1 by under 4 %. Support condition is the largest uncertainty.
- Board von Mises p99: about 10 MPa (60x45), 20 MPa (120x90), against 276 MPa laminate flexural strength [S]. The laminate is not the limit; joints and parts are.
- **Connector footprints:** peak surface strain at J3/J9 is 1000 to 1600 ue (60x45 washer) and higher with point support (3000+ ue, mesh-dependent). These footprints overlap the mounting-hole washer zones, so treat this as a layout defect, not an accurate strain value.

**Steinberg allowable deflection** Z = 0.00022 B/(c h r sqrt(L)), inch units, r = 1 (conservative). Constants c = 1.75 BGA, 1.0 other [A, recalled from Steinberg; it is a vibration-fatigue rule, used here as a screen]:

| | Z allow (BGA) | 40 g defl washer / point | GEVS-type 3-sigma random [A: 0.16 g^2/Hz, Q = 10, Miles] |
|---|---|---|---|
| 60x45 | 0.246 mm | .052 / .146 mm: pass | 113 g, 0.147 mm: pass |
| 120x90 | 0.493 mm | .437 (13 % margin) / .823 mm: **fail** | 65 g, 0.708 mm: **fail** |

No random or vibration spec was given; the random column is a sensitivity only.

**Strain screen 500 ue** [A: typical board-strain guideline, not a CYUSB3314 limit]. Linear scaling gives the under-BGA limit: 60x45 about 174 g (washer) / 82 g (point); 120x90 about 102 g / 68 g; 120x90 with 9 mounts about 620 g [C].

**BGA inertial load** (100 balls, 6x6 mm, 0.12 g [A]): 0.47 mN per ball at 40 g, 48 mN at 4077 g. Negligible without a heatsink. With a 10 g heatsink, CG 5 mm [A], in-plane: about 0.4 N per corner-row ball at 40 g and 10 N at 1019 g. **Support any heatsink or cold strap from the chassis, not the package.** No solder-joint strength or fatigue was analysed.

## 4. Connector retention (hand loads, `connectors.csv`)

Force = mass x g. Couple on solder rows = F x lever/spacing (USB-C 12/7 mm, Mega-Fit 8/7, Datamate 5/5) [all A].

| Item (mass [A]) | 40 g | 340 g | 1019 g | 4077 g |
|---|---|---|---|---|
| USB-C plug+body+50 mm cable, 13 g | 5.1 N (couple 8.7) | 43 N (74) | 130 N (223) | 520 N (891) |
| same with 1 m cable unclamped, 60.5 g | 24 N | 202 N | 605 N | 2419 N |
| Mega-Fit J9 mated, 14 g | 5.5 N | 47 N | 140 N | 560 N |
| Datamate J10 mated, 10.5 g | 4.1 N | 35 N | 105 N | 420 N |

- Clamp every cable to structure close to the plug: it keeps the 40 g load near 5 N instead of 24 N.
- Screwlocks only hold plug to receptacle. Receptacle-to-board strength (through-hole shell tabs or screwed flange) must come from the chosen part and a pull test. Mega-Fit latch force was not verified.

## 5. Impact at 44.7 m/s

**Ideal stopping (total travel of the box CG relative to ground = vehicle crush + ground penetration + isolator):**

| total stroke | constant-force g | half-sine peak g | linear-spring peak g | pulse (constant) |
|---|---|---|---|---|
| 25 mm | 4076 | 6402 | 8151 | 1.1 ms |
| 100 mm | 1019 | 1601 | 2038 | 4.5 ms |
| 300 mm | 340 | 534 | 679 | 13.4 ms |
| 2547 mm | 40 | 63 | 80 | 114 ms |

At 40 g the largest stoppable speed is 4.4 / 8.9 / 15.3 m/s for 25 / 100 / 300 mm [C]. Lunar gravity is neglected.

**2-DOF screen** (vehicle stops at constant deceleration over 10 mm or 230 mm; box on a linear spring-damper with a stiff 1 kHz end stop [A]; best spring picked from 1 to 1000 Hz; damping 0.3; `isolator.csv`):

| isolator travel (one way) | vehicle stops in 10 mm (10 189 g rigid) | vehicle stops in 230 mm (443 g rigid) |
|---|---|---|
| 25 mm | 4462 g at 188 Hz | 643 g (**worse than rigid**) |
| 100 mm | 1174 g at 50 Hz | 638 g (**worse than rigid**) |
| 300 mm | 393 g at 17 Hz | 353 g at 16 Hz |

Time step halving changes a check case by 0.6 %. A real isolator needs a crushable (flat force) element to approach the ideal column.

**Energy and crush force** (box mass [A]; honeycomb crush stress 1 MPa [A]; `energy.csv`):

| box | KE | force at 25 / 100 / 300 / 2547 mm | area at 100 mm |
|---|---|---|---|
| 0.5 kg | 500 J | 20.0 / 5.0 / 1.67 / 0.196 kN | 50 cm^2 |
| 1 kg | 999 J | 40.0 / 10.0 / 3.33 / 0.392 kN | 100 cm^2 |
| 2 kg | 1998 J | 79.9 / 20.0 / 6.66 / 0.785 kN | 200 cm^2 |

Crushables work once.

**Board response to those pulses** (half-sine, SDOF at FEA f1, Q = 10, linear scaling of 40 g FEA):

| stroke | 60x45: equivalent g / defl / BGA ue | 120x90 |
|---|---|---|
| 100 mm | 1658 g / 2.2 mm / 4750 | 2636 g / 29 mm / 12 950 |
| 300 mm | 547 g / 0.71 mm / 1570 | 557 g / 6.1 mm / 2740 |
| 2547 mm | 63 g / 0.08 mm / 180 | 63 g / 0.69 mm / 310 |

Rows with deflection above 0.8 mm (and all 120x90 rows at 100 and 300 mm) are outside linear validity: read them only as "far past limits". At 300 mm and 100 mm the BGA strain screen is exceeded by 3x or more.

**Plain statement:** the design does not support a "survives 100 mph" claim for the electronics. The defensible wording is "board screened in simulation to a 40 g quasi-static load". A 100 mph claim needs a defined vehicle crush and soil pulse, about 2.5 m of total stopping travel for 40 g (or a much higher agreed g level with parts and joints qualified to it), and a drop or sled test.

## 6. Layout findings from the envelope model (`cad_results.json`)

- As drawn, 60x45: J7/J8 centres are **4 mm** apart and J3 to J8 sit on a 4 to 9 mm pitch. USB-C receptacles are about 9 mm wide, so this cannot be assembled. There are 20 envelope overlaps in total [C from A envelopes; the 4 mm pitch is from the PCB file].
- J3, J7, J8 and J9 overlap the 6 mm washer zones.
- 120x90 (scaled placement): 1 overlap (J7/J8, 8 mm pitch) and J8, J9 still in washer zones. Re-place these.
- Recommended: fix the placement; move footprints at least 5 mm clear of holes; on 120x90 use 9 mounts (f1 769 Hz, deflection 0.026 mm); use a centre mount on 60x45 if space permits.

## 7. Not done

Explicit/nonlinear impact, contact, plasticity, solder-joint model, component lead compliance, anisotropic copper layup, enclosure or bracket stiffness, mount-screw pull-through, harness dynamics, thermal preload, vibration or shock test. STEP files are envelope models only, not manufacturer CAD.

## 8. Files and rerun

`params.py`, `fea.py`, `run_fea.py`, `run_bare.py`, `impact.py`, `cad.py`; `fea_results.json`, `bare_results.json`, `impact_results.json`, `cad_results.json`, `impact.log`; `masses.csv`, `connectors.csv`, `energy.csv`, `isolator.csv`, `srs.csv`; `T1004625_{60x45,120x90}_envelopes_ASSUMED.step`.
Rerun (needs `calculix-ccx`, `libgl1`, numpy, scipy, cadquery), from this directory: `PYTHONPATH=. python run_fea.py && PYTHONPATH=. python run_bare.py && python impact.py && python cad.py`.

## 9. Routed 150x140 mm board (commit bc3d4b9)

Read only from the `.kicad_pcb` [S]: outline 150x140, 4 M3 holes at (4,4), (126,4), (4,136), (146,136); 441 other footprints (86 on the back). Same FEA method, laminate values and mount models as section 1. Masses by footprint family [A] (`run_150x140.py`); FEA mass 216 g with mated plugs, 105 g without.

### 9.1 As drawn, 4 holes, 40 g [C]

| | washer (clamped disc) | point |
|---|---|---|
| f1 | 104 Hz | 80 Hz |
| max deflection | 1.28 mm | 2.12 mm |
| under-BGA strain U1 / U2 | 218 / 258 ue | 365 / 343 ue |
| max screw reaction | 27 N | 28 N |

- **Fails the Steinberg screen:** allowable 0.575 mm (BGA, B = 140 mm). Over by 2.2x to 3.7x. Random sensitivity (section 3 assumptions) 1.55 / 2.26 mm also fails.
- Peak footprint strain at 40 g is 800 to 880 ue at J5/J6, above the 500 ue screen [A].
- Convergence: washer f1 101, 103, 105, 104, 104 Hz at h = 4, 3, 2, 1.5, 1.25 mm (converged within 1 %). Point drifts 84 to 79 Hz. Two elements through thickness: 105 Hz, 1.27 mm.
- Sensitivity (washer): E 14 to 24 GPa gives 89 to 116 Hz, 1.78 to 1.04 mm. +10 g heatsink per hub: 100 Hz, 1.35 mm, BGA 407 ue. No plugs: 142 Hz, 0.71 mm, still over allowable.

### 9.2 Clearance from real positions (`clearance_150x140.json`, `post_150x140.json`)

- Existing holes are clear: nearest footprint courtyard is 8.4 mm or more from any hole centre (keep-out used 3.45 mm).
- All connectors are at least 16 mm from a hole and none overhangs the outline.
- No same-side courtyard bounding-box overlaps (the 124 raw overlaps are all front-to-back). This is not a DRC. The 60x45 placement clashes of section 6 do not apply to this board.

### 9.3 Mount layouts

New holes were placed only where the centre is at least 3.7 mm from every footprint courtyard (both sides), 3.45 mm from vias and outer tracks, and 1.9 mm from inner tracks. Copper zones and planes were **not** checked. Span B = median nearest-mount spacing (stricter than board B for many mounts).

| mounts | f1 washer / point | defl washer / point | 40 g vs 0.575 (board B) | 40 g vs span B |
|---|---|---|---|---|
| 4 as drawn | 104 / 80 Hz | 1.28 / 2.12 mm | fail | fail |
| 6 | 109 / 85 | 1.21 / 1.98 | fail | fail |
| 9 | 252 / 188 | 0.223 / 0.385 | pass | washer pass, point fail (0.259) |
| 10 | 279 / 214 | 0.197 / 0.326 | pass | washer pass, point fail |
| **11 (recommended)** | **395 / 278** | **0.090 / 0.173** | pass | pass (0.206) |
| 12 to 15 | 395 to 427 / 281 to 305 Hz | 0.088 to 0.090 / 0.149 to 0.169 mm | pass | 12 passes; 13 and up fail in part only because B shrinks |

A regular 12-hole grid was no better than 9 (same 0.223 mm); the unsupported part is the right-hand connector edge.

**Recommended 11 holes, mm (x, y):** existing (4,4), (126,4), (4,136), (146,136); add (75,4), (4,70), (75,70), (125,65), (83,136), (133,46), (131,104). Listed clearances are in `post_150x140.json`. The last three sit close to copper (vias 4.1 mm or more from centre), so re-run DRC with real keep-outs, open the planes around each hole, and match the enclosure bosses.

At 11 mounts: GEVS-type 3-sigma deflection 0.21 / 0.34 mm, which passes board-B 0.575 mm and slightly or clearly exceeds span-B 0.206 mm. Under-BGA strain is about 75 ue or less (10 to 14 mount sets). The layout was found by a greedy search, not optimised.

### 9.4 Impact and connectors

| half-sine pulse (FEA f1, Q = 10, linear) | 4 holes: equivalent g / defl / BGA ue | 11 mounts |
|---|---|---|
| 100 mm stroke | 2248 g / 72 mm / 14 500 (far outside linear range) | 2087 g / 4.7 mm / 2820 (outside linear range) |
| 300 mm stroke | 780 g / 25 mm / 5040 (outside linear range) | 559 g / 1.25 mm / 755 (marginal linearity) |

The section 5 conclusion is unchanged: **no 100 mph survival claim**, with any mount layout.

- **The connectors fitted do not lock:** J1 to J8 are Molex 105450-0101, with no screw lock (`design-decisions.md` [S]). The "locking connectors rated 40 g" requirement is not met by this board. Micro-Fit J9 to J11 latch, but no g rating was verified.
- Inertial load at 40 g [A masses]: USB-C with plug and cable stub 11.5 g, 4.5 N; J10 mated 18 g, 7.1 N; 1 m loose cable about 24 N (section 4). Clamp every cable near its plug.

Files: `parse_150x140.py` -> `board_150x140.json`; `run_150x140.py`, `greedy_150x140.py`, `post_150x140.py`; `fea_results_150x140.json`, `greedy_150x140.json`, `clearance_150x140.json`, `post_150x140.json`, `steinberg_150x140.csv`, `run_150x140.log`. No new STEP for this board.

## 10. Final board (commit 55e3753): 40 g, modal, Steinberg

Real outline 150x140 mm, 11 M3 holes and footprint positions from the `.kicad_pcb`, read only. Method, materials and masses as in section 9 (FEA mass 216 g, mated plugs included). Simulation only.
Holes [S]: (4,4), (75,4), (126,4), (121.5,46.8), (4,70), (75,70), (127,70), (121.5,113.2), (4,136), (83,136), (146,136).

| 40 g z, h = 1.5 mm [C] | washer (clamped disc) | point |
|---|---|---|
| f1 | 303 Hz | 214 Hz |
| max deflection (at J4, right edge) | 0.163 mm | 0.311 mm |
| under-BGA strain U1 / U2 | 50 / 50 ue | 47 / 40 ue |
| peak footprint strain (C5013, next to hole (127,70)) | 438 ue | 476 ue |
| max screw reaction | 12 N | 16 N |
| 3-sigma random deflection (assumed spectrum, section 3) | 0.34 mm | 0.54 mm |

- **Steinberg (BGA):** 0.575 mm allowable with B = 140 mm: passes at 40 g and random, both supports. With B = median mount spacing 44.7 mm (0.184 mm): 40 g passes clamped (0.163) and **fails point support** (0.311); random fails both. The truth depends on the real boss and screw stiffness.
- Strain is under the 500 ue screen [A], by a small margin at C5013.
- Convergence, f1 at h = 3 / 2 / 1.5 / 1.25 mm: washer 296 / 301 / 303 / 305 Hz; point 219 / 215 / 214 / 213 Hz. Deflection changes 5 % or less (washer), 7 % or less (point).
- Sensitivity (washer): E 14 to 24 GPa gives 257 to 336 Hz and 0.228 to 0.133 mm. +10 g heatsink per hub: 303 Hz, BGA up to 141 ue.
- Clearance: every hole centre is 6.7 mm or more from footprint courtyards and 3.45 mm or more from track and via edges (zones not checked). No same-side courtyard bounding-box overlaps. Connectors are 6.9 mm or more from a hole.
- Compared with the section 9.3 suggestion (395 / 278 Hz, 0.090 / 0.173 mm), the three right-hand holes sit further inboard, leaving the connector edge less supported. Moving support toward x = 131 to 133 near y = 37 and 93 to 104 would likely cut deflection; not rerun for this board.
- Unchanged: J1 to J8 (Molex 105450-0101) have no screw lock, and there is no 100 mph survival claim. Impact pulses were not rerun.

Files: `parse_final.py` -> `board_final.json`; `run_final.py`; `fea_results_final.json`, `clearance_final.json`, `run_final.log`.

## 11. Final board (commit d72f88a): 40 g on the 14 mounts, pulses rerun

Positions, outline and holes read from the `.kicad_pcb` (SHA-256 39d696cd...) by `refit40g.py`; rerun with `thermal-mech/run_refit.sh`. FEA mass 218 g with mated plugs. Masses ASSUMED by footprint family. Simulation only.
Holes [S], mm: (4,4), (75,4), (132,4), (132,26.6), (132,47.2), (4,70), (75,70), (132,70), (132,92.8), (132,113.4), (4,136), (60,136), (83,136), (146,136).

| 40 g z, h = 1.5 mm [C] | washer (clamped disc) | point |
|---|---|---|
| f1 | 443 Hz | 327 Hz |
| max deflection | 0.057 mm (J1) | 0.101 mm (C167) |
| under-hub strain U1 / U2 | 59 / 44 ue | 67 / 54 ue |
| peak footprint strain (J1) | 245 ue | 287 ue |
| max screw reaction | 10 N | 10 N |
| 3-sigma random deflection (assumed spectrum, section 3) | 0.14 mm | 0.22 mm |

- **Steinberg screen:** with B = 140 mm (allowable 0.616 mm) 40 g and random pass on both supports. With B = median mount spacing 23.0 mm (0.094 mm): 40 g passes clamped (0.057) and fails point support by 7 % (0.101); random fails both. Strain is under the 500 ue screen [A], including E = 14 GPa (342 ue).
- The hole at (60,136) moved f1 from 338/262 to 443/327 Hz and 40 g deflection from 0.118/0.184 to 0.057/0.101 mm (7d549ee to d72f88a).
- Convergence: f1 within 2 % (washer) and 5 % (point) from h = 3 to 1.25 mm; deflection within 7 %.
- Clearance: no hole has a footprint, track or via within the 3.2 mm boss radius. The new hole is 6.9 mm from the nearest footprint (J10).
- Half-sine pulses at 44.7 m/s on f1 (linear, Q = 10): 100 mm total stroke about 1900-2300 g (far outside linear range), 300 mm about 550 g with 820-930 ue under the hubs (over the 500 ue screen), 2.5 m about 63 g with about 100 ue under the hubs. **No 100 mph survival claim.**
- J1-J8 still have no screw lock. The enclosure was not analysed structurally or modally.

## 12. Mount redesign (commit 658ba76; as of 2026-12-26; simulation only)

**Change.** 25 M3 screws and 15 enclosure edge grips (5 mm long, 1.2 mm engagement), positions in `generate_kicad.py` (`HOLES`, `GUIDES`). No part moved and no copper changed. Smallest courtyard-to-hole-edge gap 5.09 mm (rule 5 mm; was 3.86 mm). Smallest courtyard-to-grip gap 0.195 mm (C8011). No outer-layer track or via under a grip.

**Why grips.** The camera-port edge has no legal screw position between most ports (10 mm between receptacle courtyards; a screw needs 13.2 mm). Without grips the 25 screws alone give f1 132 Hz, 1.04 mm at 40 g and 1.42 mm random: fails by 17x. **The pass depends entirely on the grips being engaged.**

**Model assumptions.** As section 11 (masses by footprint family including mated plugs and stubs, E = 19.5 GPa, 40 g z, 0.16 g^2/Hz, Q = 10, Miles). Screws: point, or 3 mm radius clamped disc ("washer"). Grips: rigid point support in both directions, 0.6 mm in from the edge, in both cases. Grip and bracket compliance, rattle gap and lid or wall flexibility are NOT modelled.

**Screen.** Z = 0.00022 B/(c h r sqrt(L)), B = median nearest-neighbour support spacing 19.9 mm (was 23.0), c = 1.75, L = 6 mm, r = 1: allowable 0.082 mm (was 0.094; denser supports make the allowable stricter).

| h = 1.5 mm | 14 mounts, point | new, point | new, washer |
|---|---|---|---|
| f1 | 327 Hz | 807 Hz | 910 Hz |
| 40 g static max deflection | 0.101 mm | 0.022 mm | 0.018 mm |
| 3-sigma random deflection | 0.217 mm | 0.074 mm | 0.058 mm |
| random / allowable | 2.3 (FAIL) | **0.91 (pass)** | 0.71 (pass) |
| peak footprint strain at 40 g | 287 ue | 175 ue | 171 ue |
| max support reaction | 10.4 N | 5.4 N | 5.2 N |

40 g static passes every case and every allowable choice below. Random, point supports: 0.91 at h = 1.5, 0.89 at h = 1.25, 0.85 at h = 3 (converged within 7 %).

**Where the random screen does NOT pass (random / allowable, point | washer):**

| Sensitivity | point | washer |
|---|---|---|
| E = 14 GPa | 1.18 | 1.03 |
| +10 g heatsink on each hub | 1.16 | 0.97 |
| L = 10 mm (88-QFN body), c = 1.75 | 1.17 | 0.91 |
| L = 10 mm, c = 2.25 (leadless-part constant) | 1.51 | 1.17 |

The margin at nominal is 9 %. The constants c and L are recalled from Steinberg, not checked against the text. J10 (bottom-edge 20-pin power header, 18 g with plug and wires, assumed) is the worst point; clamping its wires to the chassis would add margin but is not credited here. Shock: the 44.7 m/s pulses in `refit40g.json` still far exceed the 500 ue screen at 100 mm stroke; no 100 mph claim.

**Owed:** a vibration test; grip design detail (bracket screws, insulating pad, engagement tolerance); measured masses and board modulus. Rerun: `thermal-mech/run_refit.sh`.

### Rerun on the current board (SHA-256 2f537728..., after the USB2 reroute; simulation only)
40 g quasi-static, 25 screws + 15 grips modelled as rigid points: first mode 807 / 910 Hz (point / clamped), deflection
0.022 / 0.018 mm against a 0.082 mm screen at the 20 mm support spacing (8 mm part). The **random** screen is above the
allowable in several sensitivity cases (ratio up to 1.95: softer board, 10 g hub heatsinks, 10 mm parts). Screws alone:
1.04 mm, fails. The result therefore depends on grips that are not designed.

## 13. Compliant edge grips and 10 support posts (board SHA-256 23ebad30...; simulation only)

Supersedes the "rigid grips" assumption of section 12. Method as section 12, with grips as z springs (10,000 N/mm,
swept 1,000 to 35,000) and posts as z springs (3,000 N/mm). Grip design, tables and limits: `../thermal-mech/GRIPS.md`;
runs: `grips_study.json` from `grips_study.py` and `grips_study_spec.json`.

- Compliant grips alone make the screen worse: nominal random/allowable 1.03 (rigid: 0.91).
- With 10 posts: every stiffness, mass, length and constant case is at or below 1.00 (worst 0.98, E = 14 GPa with +10 g per
  hub, L = 10, C = 2.25; E = 14 alone 0.96, h = 1.25 mesh 1.00).
- Fails: posts 1,000 N/mm 1.013; posts debonded 1.71; grip preload lost 3.07.
- C and the formula were checked against Irvine's reproduction of Steinberg (secondary source). In the source B is the
  board edge length, not the support spacing used here; C = 2.25 is for ceramic LCCC, used here as a proxy for the QFN.
