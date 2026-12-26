# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: **0 violations, 15 unconnected items** on 15 nets. ERC: 0 violations. Schematic parity issues: 0. The board cannot work until these are routed.

Cause for every item below: the scripted router (route.py + tools/complete_nets.py) found no path that KiCad DRC accepts within its time bound; the two ends are given so they can be closed by hand.

| Net | Items | Open between |
|---|---|---|
| `+5V_A` | 1 | Track [+5V_A] at (78.80, 34.30) to Pad 1 [+5V_A] of R4004 at (124.55, 33.46) |
| `DS3_DM` | 1 | Pad 73 [DS3_DM] of U1 at (71.80, 32.08) to Track [DS3_DM] at (139.47, 17.25) |
| `DS3_DP` | 1 | Track [DS3_DP] at (139.47, 16.75) to Pad 74 [DS3_DP] of U1 at (71.40, 32.08) |
| `DS6_DM` | 1 | Track [DS6_DM] at (141.60, 82.62) to Pad A7 [DS6_DM] of J6 at (141.85, 82.05) |
| `DS8_DP` | 1 | Pad A6 [DS8_DP] of J8 at (141.85, 124.25) to Track [DS8_DP] at (140.68, 123.95) |
| `J1_RX2_N` | 1 | Track [J1_RX2_N] at (10.07, 38.70) to Pad 18 [J1_RX2_N] of UM1 at (16.75, 36.00) |
| `J1_RX2_P` | 1 | Track [J1_RX2_P] at (10.07, 39.20) to Pad 19 [J1_RX2_P] of UM1 at (16.75, 36.40) |
| `J2_RX2_N` | 1 | Track [J2_RX2_N] at (10.07, 94.70) to Pad 18 [J2_RX2_N] of UM2 at (16.75, 92.00) |
| `J2_RX2_P` | 1 | Track [J2_RX2_P] at (10.07, 95.20) to Pad 19 [J2_RX2_P] of UM2 at (16.75, 92.40) |
| `J3_RX2_N` | 1 | Track [J3_RX2_N] at (140.12, 14.60) to Pad 18 [J3_RX2_N] of UM3 at (133.25, 17.20) |
| `J3_RX2_P` | 1 | Track [J3_RX2_P] at (140.12, 14.10) to Pad 19 [J3_RX2_P] of UM3 at (133.25, 16.80) |
| `J4_RX2_N` | 1 | Track [J4_RX2_N] at (139.93, 35.20) to Pad 18 [J4_RX2_N] of UM4 at (133.25, 37.80) |
| `J4_RX2_P` | 1 | Track [J4_RX2_P] at (139.93, 34.70) to Pad 19 [J4_RX2_P] of UM4 at (133.25, 37.40) |
| `J5_RX2_N` | 1 | Track [J5_RX2_N] at (140.12, 55.80) to Pad 18 [J5_RX2_N] of UM5 at (133.25, 58.40) |
| `J5_RX2_P` | 1 | Track [J5_RX2_P] at (140.12, 55.30) to Pad 19 [J5_RX2_P] of UM5 at (133.25, 58.00) |
