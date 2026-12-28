# Pair geometry rungs on construction R4 (rows bf458058...)
CALCULATED: 2D quasi-static field solve (stackup/solver/xs2d.py), nominal rows only. Nothing built or measured.
Tolerance corners are solved only for the target geometries (stackup/rogers-R4); for every other rung they are UNMEASURED.

| Layer | Width / gap mm | Zdiff ohm | Copper envelope mm | Use |
|---|---|---|---|---|
| F.Cu, B.Cu | 0.30 / 0.17 | 89.06 | 0.770 | target |
| F.Cu, B.Cu | 0.21 / 0.11 | 89.53 | 0.530 | compact, where the target does not fit |
| F.Cu, B.Cu | 0.15 / 0.10 | 95.39 | 0.400 | tight |
| F.Cu, B.Cu | 0.145 / 0.10 | 96.25 | 0.390 | same envelope as the earlier routed pair |
| F.Cu, B.Cu | 0.14 / 0.11 | 100.68 | 0.390 | earlier routed pair, kept only where nothing else can be drawn (neck) |
| In2.Cu | 0.16 / 0.125 | 89.38 | 0.445 | target |
| In2.Cu | 0.14 / 0.10 | 88.85 | 0.380 | compact |
| In2.Cu | 0.125 / 0.10 | 92.36 | 0.350 | same envelope as the earlier routed pair |
| In2.Cu | 0.11 / 0.13 | 103.27 | 0.350 | earlier routed pair (neck) |

Replay: `cd stackup/solver && PYTHONPATH=. python3 ../../tools/r4_rungs.py ../rogers-R4/STACKUP-ROGERS-R4.json out.json outer 0.30/0.17 ...`
