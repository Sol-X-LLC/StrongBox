# Differential impedance of the SuperSpeed pairs (board geometry: w 0.14 mm, gap 0.11 mm)

Outer microstrip on one ply RO4450F (0.102 mm, Dk 3.52) over a solid plane, 35 um copper, LPI mask assumed Dk 3.5 / 20 um. 2.5 GHz. Simulated, not measured.

| Solver | Zdiff (ohm) | Mesh |
|---|---|---|
| fd2d.py (own 2D finite difference; within 0.3 % of the exact coupled-stripline solution on its validation cases) | 89.89 extrapolated | 2 / 1 / 0.5 um |
| openems_b.py (openEMS v0.37.0, commit 974294b, full-wave) | 91.7 / 91.0 / 90.5 | 16 / 10 / 6 um |
| atlc 4.6.1 (apt) | 90.2 / 89.3 | 2 / 1 um |

Sensitivity (2D, ohm): w 0.12/gap 0.13 -> 99.2; w 0.16/gap 0.09 -> 80.8; h 0.087 -> 85.1; h 0.117 -> 93.5; Dk 3.45/3.59 -> 90.4/89.2; mask 10/35 um -> 93.3/86.0; no mask -> 98.6.
Etch +-0.02 mm uses the whole +-10 % window, so the fabricator must control the impedance and supply a coupon.

Run: `python3 fd2d` functions via `microstrip(0.14, 0.11, 0.001)`; `python3 openems_b.py ms 6` (needs openEMS Python bindings).

Antmicro wrapper: gerber2ems (github.com/antmicro/gerber2ems, commit 61136c9) ran on an 8 mm coupon at 0.26/0.127 on 0.203 mm and gave 106.0 / 104.5 / 103.4 ohm at 20 / 10 / 5 um. It models zero-thickness copper and no mask (my 2D solver with t ~ 0 gives 108.1-108.6), so it is a trend check and was not used for the final number. See also ../sims/si/NOTES.md (Lane 3).
