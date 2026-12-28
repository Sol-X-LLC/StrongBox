# Contract check (TOOL: board geometry; nothing here is an impedance or signal-quality result)

Contract geometry (si-geometry.json, `8L Rogers RO4003C core + RO4450F bondply, construction R4B, 1.655 mm, two press cycles, top-to-In2 blind vias; WORKING, plating and pressed thickness ASSUMED`): outer F.Cu/B.Cu 0.28 / 0.19 mm, inner In2/In5 0.135 / 0.15 mm (width / gap). Sample step 0.05 mm; width +-0.001, gap +-0.011 mm.

B.Cu is not named by the contract of this construction; its pair copper is judged against 0.30 / 0.17 mm, the geometry it keeps.

## NEW board sha256 e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec

| Class | Layer | Pair copper mm | At contract geometry mm | % | Coupled, off geometry mm | No mate within 0.40 mm | Nearest plane GND mm | Nearest plane: no copper mm | Nearest plane: other net mm | Far plane not GND mm |
|---|---|---|---|---|---|---|---|---|---|---|
| SuperSpeed | F.Cu | 2061.1 | 1012.1 | 49.1 | 751.9 | 297.1 | 2053.3 | 7.8 | 0.0 | n/a (one plane) |
| SuperSpeed | In2.Cu | 476.2 | 406.9 | 85.4 | 50.2 | 19.1 | 471.4 | 4.8 | 0.0 | 0.0 |
| SuperSpeed | B.Cu | 173.7 | 140.5 | 80.9 | 21.0 | 12.2 | 171.2 | 2.4 | 0.0 | n/a (one plane) |
| **SuperSpeed** | **all** | **2711.0** | **1559.5** | **57.5** | 823.1 | 328.3 | 2695.9 | 15.1 | 0.0 | |
| USB2 | F.Cu | 93.0 | 0.0 | 0.0 | 61.3 | 31.7 | 74.4 | 18.6 | 0.0 | n/a (one plane) |
| USB2 | In2.Cu | 980.1 | 737.4 | 75.2 | 131.6 | 111.2 | 968.8 | 11.3 | 0.0 | 11.3 |
| USB2 | B.Cu | 338.9 | 194.9 | 57.5 | 70.1 | 73.9 | 321.6 | 17.3 | 0.0 | n/a (one plane) |
| **USB2** | **all** | **1412.1** | **932.3** | **66.0** | 263.1 | 216.7 | 1364.8 | 47.2 | 0.0 | |
| **all pairs** | **all** | **4123.0** | **2491.8** | **60.4** | 1086.2 | 545.1 | 4060.7 | 62.3 | 0.0 | |

Pair copper whose nearest plane is not solid GND at the sample point: **62.3 mm of 4123.0 mm (1.51 %)**. Pair copper on layers other than the four signal layers: 0.0 mm. Track arcs in the board: 0 (arcs are not sampled).

Most common (width, gap) per layer, mm of pair copper:
- SuperSpeed F.Cu: w 0.280 gap 0.19: 1012.1; w 0.150 gap 0.10: 360.7; w 0.140 gap none: 147.3; w 0.150 gap none: 70.7; w 0.300 gap 0.20: 60.6
- SuperSpeed In2.Cu: w 0.135 gap 0.15: 406.9; w 0.115 gap 0.13: 14.2; w 0.110 gap 0.39: 9.4; w 0.200 gap none: 9.3; w 0.115 gap 0.12: 7.1
- SuperSpeed B.Cu: w 0.300 gap 0.17: 140.5; w 0.210 gap 0.11: 21.0; w 0.210 gap none: 8.1; w 0.300 gap none: 4.0
- USB2 F.Cu: w 0.100 gap none: 26.4; w 0.300 gap 0.20: 25.7; w 0.140 gap 0.26: 12.1; w 0.300 gap 0.30: 9.1; w 0.100 gap 0.30: 9.1
- USB2 In2.Cu: w 0.135 gap 0.15: 737.3; w 0.110 gap none: 81.2; w 0.115 gap 0.12: 35.9; w 0.200 gap 0.30: 27.9; w 0.115 gap 0.13: 26.9
- USB2 B.Cu: w 0.300 gap 0.17: 194.9; w 0.150 gap 0.10: 41.9; w 0.100 gap none: 36.8; w 0.140 gap none: 19.7; w 0.210 gap 0.11: 13.7


## Do the three statements of the pair geometry agree?

- si-geometry.json outer: width 0.28, gap 0.19
- si-geometry.json inner: width 0.135, gap 0.15
- .kicad_pro net class USB3_SS_90R (one value for all layers): width 0.3, gap 0.17
- .kicad_pro net class USB2_HS_90R (one value for all layers): width 0.3, gap 0.17
- stackup/STACKUP.json geometry_90ohm outer: width 0.28, gap 0.19
- stackup/STACKUP.json geometry_90ohm inner: width 0.135, gap 0.15
