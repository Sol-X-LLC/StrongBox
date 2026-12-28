# Fab-note text: controlled impedance and thickness (simulation-stage requirement)

Status: proposed note text derived from calculation only. Nothing has been built or measured. No board maker has confirmed any figure here. Maker capability figures are ASSUMED. Construction R4, stackup rows sha256 `bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6`.

1. Differential impedance of the pairs of class USB3_SS_90R and USB2_HS_90R: **90 ohm +/- 10 % (81 to 99 ohm)**, held by the board maker and verified on the test coupon (see `coupon/` on the stackup branch), one coupon per panel, outer layer and In2.
2. Nominal design geometry: outer layers 0.30 mm width / 0.17 mm gap; In2 0.16 / 0.125 mm. Compact stretches use narrower pairs listed in `rows.json`.
3. The maker may adjust finished widths within **+/- 0.02 mm** of design (pitch unchanged) to meet item 1, and reports the adjustment.
4. The maker states the pressed bondply thickness it will hold for both signal openings (design: 0.200 mm outer, 0.187 mm between In2 and In3) before manufacture.
5. Finished board thickness **1.44 to 1.76 mm** (nominal 1.617 mm), measured; boards outside this range are rejected.

## What this note does and does not fix
| Check | Outer pair | In2 pair | Limit | Verdict |
|---|---|---|---|---|
| Nominal | 89.4 ohm | 89.9 ohm | 81 to 99 | PASS (calculated) |
| Root-sum-square, published tolerances (design verdict) | 83.5 to 96.9 | 84.7 to 95.2 | 81 to 99 | PASS (calculated) |
| All tolerances at worst, published | 76.6 to 108.8 | 79.3 to 103.3 | 81 to 99 | **FAIL** (kept visible) |
| All at worst, tighter box of +/-0.015 mm press | 81.2 to 100.2 | 82.6 to 100.9 | 81 to 99 | **FAIL** |
| All at worst, box of +/-0.012 mm press | 83.1 to 98.4 | 83.5 to 99.8 | 81 to 99 | outer PASS, In2 FAIL by 0.8 ohm |
| Board thickness, all at worst | 1.312 to 1.872 mm | | 1.44 to 1.76 | **FAIL** (item 5 screens it out) |

The coupon acceptance in item 1 is the control. Calculation alone does not close the all-worst corner.
