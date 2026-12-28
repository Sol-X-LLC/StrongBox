# What transfers from the wrapper decompile to the Rogers board

Simulation and calculation only. Nothing was built or measured. No fabricator has confirmed construction R1.
Export classification (EAR 9A515 / ITAR) is unresolved and counsel is owed before any outside party, including an
upstream project given board data, sees files.

## Carries over unchanged

| item | where |
|---|---|
| Decompile of kicad-si-simulation-wrapper and gerber2ems | `DECOMPILE.md` |
| Pinned install: si-wrapper f224b2eb, gerber2ems 61136c92, openEMS v0.37.0, `kicad/kicad:10.0` (10.0.9) | `install.sh` |
| Four patches (z rounding, loss model, KiCad 10 pad crash, copper thickness) | `patches/` |
| Patch / fork decision: carry patch files on pinned commits, no fork, upstream only with owner approval | `DECOMPILE.md` section 9 |
| Plane check, mixed-mode post-processing, coupon and board-section scripts | `coupon/`, `mixed_mode.py`, `run_*.sh` |

## Verdicts

The Rogers coupons use the older stackup stored in the board at the time (outer dielectric 0.102 mm, stripline
0.305 / 0.101 mm), **not R1** (rows_sha256 37776ac2...). Its layer rows, hashed by the R1 definition, give
e62268828d450049f5601fd24ff938cdb5d2a7b3ef2b790b4ffa415033c47738 (file `results/stackup-used-ro4003.json`, sha256
67aa0a907050b0b6e8d524e4cb4add122c2cf56b5262d8501de7154b2c1aace9). Coupons are generated boards, so **no product
board hash applies** to WRP-03 to WRP-08. The 3 % limit is this flow's own tool-validation gate (the predecessor
lane's rule), not a product impedance requirement.

| ID | requirement | verdict | number | limit and source | evidence |
|---|---|---|---|---|---|
| WRP-01 | Pinned install runs from a clean container | PASS | INSTALL_RC 0 on clean-room passes 2 and 3 (pass 1 exited 141, fixed) | exit 0, `README.md` | predecessor lane clean-room log `clean3.log` |
| WRP-02 | Planes and copper faces on the mesh, Rogers thick runs | PASS | 4 of 4 cases, 16 of 16 rows ok | 0 rows off grid, `coupon/check_planes.py` | `PLANE_CHECK=OK` in each run log; `results/convergence.csv` |
| WRP-03 | Energy decay, Rogers thick runs | PASS | -60.0 to -64.6 dB | -60 dB or lower, `README.md` | `results/convergence.csv` |
| WRP-04 | 3D vs 2D impedance, Rogers outer pair, no mask, 25 um | **FAIL** | 101.2 to 101.7 vs 98.45 ohm: +2.7 to +3.3 % | 3 % tool gate | `results/coupon_results.csv`, `results/ref2d-ro4003.json` |
| WRP-05 | 3D vs 2D impedance, Rogers stripline, 25 um | **FAIL** | 97.9 to 98.6 vs 95.13 ohm: +2.9 to +3.7 % | 3 % tool gate | same |
| WRP-06 | 3D vs 2D effective permittivity, both Rogers lines | PASS | ms 2.215 vs 2.191 (+1.1 %); sl 3.532 vs 3.531 (0.0 %) | 3 % tool gate | same |
| WRP-07 | Mesh convergence on Rogers | UNMEASURED | 25 um only | none set | FR-4 study in `RESULTS.md` section 3 |
| WRP-08 | 3D loss on Rogers | UNMEASURED | no loss variant run | none set | closed form only in `results/ref2d-ro4003.json` |
| WRP-09 | Outer pair impedance with solder mask | UNMEASURED | 3D cannot model mask; 2D on the stored stackup: 89.79 ohm with mask, 98.45 without | tool limit | `results/ref2d-ro4003.json` |
| WRP-10 | Coupons solved on construction R1 | UNMEASURED | generator accepts R1 `STACKUP.json` (file sha256 134137d1..., rows 37776ac2...); not meshed or solved | none set | this file |
| WRP-11 | Real-board section on R1 copper (PR #4 head bbe28808) | UNMEASURED | not run | none set | only the FR-4 section exists, comparison-only |

## For whoever solves R1

1. Run `install.sh`, then use `g2e`, never plain `gerber2ems`; require `PLANE_CHECK=OK` on every case.
2. Compare each 3D line with a 2D solve of the **same** cross-section (no mask). Expect 3D to read high: +0 to +4 % seen.
3. Take outer-pair impedance with mask from the 2D solver. Mask was worth 8.7 ohm on the stored Rogers stackup.
4. Do not use an outer-layer 3D permittivity for skew: mask is missing.
5. Extract impedance at 1 to 2.5 GHz; the single-line formula breaks near half-wave frequencies.
