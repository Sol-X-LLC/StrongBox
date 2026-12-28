# CIB stackup: 8 layers, 2.40 mm, Isola 370HR (Tg 180 C, Td 340 C, FR-4 class)

Solver: `fieldsolver.py` + `stackup_loop.py` (output `stackup_loop.out`; first iteration and validation `stackup.py`/`stackup.out`).

| Layer | Use | Copper (um) | Dielectric below (um) |
|---|---|---|---|
| L1 | signal (coax launch, FPD traces, CSI-2), parts | 43 finished (18 + plating) | 200 prepreg |
| L2 | GND (solid) | 35 (1 oz) | 250 core |
| L3 | signal (stripline) | 35 | 250 prepreg |
| L4 | GND | 35 | 664 core |
| L5 | power | 35 | 250 prepreg |
| L6 | signal (stripline) | 35 | 250 core |
| L7 | GND | 35 | 200 prepreg |
| L8 | signal / parts | 43 finished | - |

Total 2.40 mm including 2 x 20 um soldermask. Er used 4.0 (window 3.9-4.1; get the fab's per-glass-style value). L6 mirrors L3 only if its L5 reference is a continuous plane under the trace (no splits).

## Trace geometry (drawn widths, um)

| Net class | Layer | Width | Gap | Z (solver) | eps_eff | Delay ps/mm |
|---|---|---|---|---|---|---|
| 50 ohm SE (FPD-Link coax/trace) | L1 / L8 microstrip | **349** | - | 50.0 | 3.05 | 5.82 |
| 50 ohm SE | L3 / L6 stripline | **203** | - | 50.0 | 4.00 | 6.67 |
| 100 ohm diff (CSI-2) | L1 / L8 microstrip | **226** | **200** | 100.0 | 2.71 | 5.49 |
| 100 ohm diff (CSI-2) | L3 / L6 stripline | **129** | **200** | 100.0 | 4.00 | 6.67 |

Keep >= 3x dielectric height (0.6 mm) pair-to-pair and SE-to-anything, ground via stitching at coax launches and layer changes. Head board (if 2.4 mm not required there) needs its own calculation.

Fab note: controlled impedance +-10 %, coupons, etch +-15 um, dielectric +-8 %.

## Verification
- Solver against exact conformal-map stripline (zero thickness, b=465 um, w=100/200/400): error -0.4 to -0.9 % at 2 um mesh, -0.2 % after Richardson. Halving the mesh on the final geometry moves Z by < 0.1 ohm.
- Cross-checks (first-iteration geometry, `stackup.out`; no soldermask for microstrip since formulas omit it): microstrip Hammerstad +2.1 %, IPC-2141 -4.5 % vs solver; diff microstrip Hammerstad+IPC coupling +1.1 %; stripline IPC -0.9 % SE, +4.8 % diff. All within 5 %.
- Soldermask lowers microstrip Z by about 1.4 ohm SE / 5 ohm diff: included in the widths.

## Debug loop (tolerance)
1. Iteration 1 (L3 dielectrics 200/230, etch +-20 um, h +-10 %, Er 3.8-4.2, all worst at once): FAIL, -12.4 / +13.5 % (narrow 115 um diff stripline most sensitive).
2. Root cause: narrow stripline traces and a loose assumed fab class. Changed L3/L6 dielectrics to 250/250 um (diff width 115 to 129 um) and specified the controlled-impedance class above.
3. Re-run: worst case SE 8.0 / 8.9 %, diff 7.6 / 8.7 %, RSS 5-6 %. **PASS** vs +-10 %. This pass depends on the fab holding that class.

## Not modelled
Dispersion, conductor/dielectric loss (see SIMS.md), glass-weave skew (route CSI-2 at a slight angle or use spread glass), etch trapezoid, adjacent-pair crosstalk. Outgassing: 370HR must be confirmed against ASTM E595 / outgassing.nasa.gov data (TML < 1 %, CVCM < 0.1 %); NOT verified here. Rogers RO4350B is the alternative if RF loss or outgassing data require it (widths would change).
