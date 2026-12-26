# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: **0 violations, 6 unconnected items** on 6 nets. ERC: 0 violations. Schematic parity issues: 0. The board cannot work until these are routed.

Cause for every item below: the scripted router (route.py + tools/complete_nets.py) found no path that KiCad DRC accepts within its time bound; the two ends are given so they can be closed by hand.

| Net | Items | Open between |
|---|---|---|
| `+5V_A` | 1 | Pad 1 [+5V_A] of R4004 at (124.55, 33.46) to Track [+5V_A] at (78.80, 34.30) |
| `DS5_DP` | 1 | Pad A6 [DS5_DP] of J5 at (141.85, 57.95) to Track [DS5_DP] at (140.25, 58.08) |
| `DS8_DP` | 1 | Track [DS8_DP] at (140.28, 123.95) to Pad A6 [DS8_DP] of J8 at (141.85, 124.25) |
| `USB_DM` | 1 | Track [USB_DM] at (9.88, 92.55) to Pad 72 [USB_DM] of U2 at (72.20, 88.08) |
| `USB_DP` | 1 | Pad 71 [USB_DP] of U2 at (72.60, 88.08) to Track [USB_DP] at (9.88, 92.05) |
| `XTL_OUT_A` | 1 | Pad 3 [XTL_OUT_A] of Y1 at (74.70, 28.45) to Track [XTL_OUT_A] at (76.10, 29.70) |
