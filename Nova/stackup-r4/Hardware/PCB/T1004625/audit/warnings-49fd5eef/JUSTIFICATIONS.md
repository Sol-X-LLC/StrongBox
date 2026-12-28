# The 24 all-check-types-on warnings of board 49fd5eef: what was done

Board before: `49fd5eef...` (24 DRC warnings, ERC 0). Board after: `266763e3...` (0 DRC, 0 ERC). KiCad 10.0.9, checked on a copy
of the design with nine check types switched on by name. Rule checks only; nothing was built or measured.

No warning is kept as a deliberate design choice, so there is no justification row. No check was switched off and no
exclusion was added.

| # | Type | Net or reference | Position, mm | Fix |
|---|---|---|---|---|
| 1 | track not centred on via | GND, F.Cu | via (132.2, 101.9) | short segment added from the joint to the via centre, joint (132.0, 101.9), 0.2 mm off |
| 2 | track not centred on via | GND, F.Cu | via (132.2, 101.9) | short segment added from the joint to the via centre, joint (132.0, 101.9), 0.2 mm off |
| 3 | track not centred on via | +3V3_A, F.Cu | via (73.0, 30.9) | short segment added from the joint to the via centre, joint (73.1, 30.8), 0.141 mm off; short segment added from the joint to the via centre, joint (73.1, 30.9), 0.1 mm off |
| 4 | track not centred on via | +3V3_A, F.Cu | via (73.0, 30.9) | short segment added from the joint to the via centre, joint (73.1, 30.8), 0.141 mm off; short segment added from the joint to the via centre, joint (73.1, 30.9), 0.1 mm off |
| 5 | track not centred on via | +3V3_A, F.Cu | via (75.7, 32.1) | segment split at the via centre (same copper), joint (75.7, 32.3), 0.2 mm off |
| 6 | track not centred on via | +3V3_A, F.Cu | via (75.7, 32.1) | segment split at the via centre (same copper), joint (75.7, 32.3), 0.2 mm off |
| 7 | track not centred on via | +3V3_A, B.Cu | via (67.3, 51.1) | short segment added from the joint to the via centre, joint (67.3, 50.9), 0.2 mm off |
| 8 | track not centred on via | +3V3_A, B.Cu | via (67.3, 51.1) | short segment added from the joint to the via centre, joint (67.3, 50.9), 0.2 mm off |
| 9 | track not centred on via | +1V2_A, B.Cu | via (75.0, 31.3) | short segment added from the joint to the via centre, joint (74.9, 31.2), 0.141 mm off |
| 10 | track not centred on via | +1V2_A, B.Cu | via (75.0, 31.3) | short segment added from the joint to the via centre, joint (74.9, 31.2), 0.141 mm off |
| 11 | track not centred on via | USB_HTX_P, F.Cu | via (20.4, 92.8) | end rounded onto the via centre (1 nm), joint (20.399999, 92.8), 1e-06 mm off |
| 12 | track not centred on via | +3V3_B, F.Cu | via (71.8, 103.2) | segment split at the via centre (same copper), joint (71.9, 103.2), 0.1 mm off |
| 13 | track not centred on via | +3V3_B, F.Cu | via (71.8, 103.2) | segment split at the via centre (same copper), joint (71.9, 103.2), 0.1 mm off |
| 14 | track not centred on via | +3V3_B, In2.Cu | via (79.1, 98.4) | short segment added from the joint to the via centre, joint (79.1, 98.3), 0.1 mm off |
| 15 | track not centred on via | +3V3_B, In2.Cu | via (60.3, 87.5) | segment split at the via centre (same copper), joint (60.1, 87.5), 0.2 mm off |
| 16 | track not centred on via | +3V3_B, In2.Cu | via (79.1, 98.4) | short segment added from the joint to the via centre, joint (79.1, 98.3), 0.1 mm off |
| 17 | track not centred on via | +3V3_B, In2.Cu | via (65.1, 87.5) | segment split at the via centre (same copper), joint (65.2, 87.5), 0.1 mm off |
| 18 | track not centred on via | +3V3_B, In2.Cu | via (60.3, 87.5) | segment split at the via centre (same copper), joint (60.1, 87.5), 0.2 mm off |
| 19 | track not centred on via | +3V3_B, In2.Cu | via (65.1, 87.5) | segment split at the via centre (same copper), joint (65.2, 87.5), 0.1 mm off |
| 20 | track not centred on via | +3V3_B, In5.Cu | via (74.6, 98.1) | segment split at the via centre (same copper), joint (74.5, 98.0), 0.141 mm off |
| 21 | track not centred on via | +3V3_B, In5.Cu | via (74.6, 98.1) | segment split at the via centre (same copper), joint (74.5, 98.0), 0.141 mm off |
| 22 | track not centred on via | USA_HTX_P, F.Cu | via (20.8, 36.8) | end rounded onto the via centre (1 nm), joint (20.799999, 36.8), 1e-06 mm off |
| 23 | footprint type mismatch | U1 | (70.0, 37.0) | 36 thermal holes under pad 89 marked `heatsink`; footprint stays SMD (pick-and-place unchanged) |
| 24 | footprint type mismatch | U2 | (70.0, 93.0) | 36 thermal holes under pad 89 marked `heatsink`; footprint stays SMD (pick-and-place unchanged) |

The footprint check was cleared in the board and in `T1004625.pretty`. Script and input: `tools/r4_warnfix.py`, `tools/r4_warnfix.json`.

Note on method: switching on only the severities already written as `ignore` in the project file is not enough. Types that
are ignored by default are not written there, so that method reports 0 on a board that has these 24.
