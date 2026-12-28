# Contract check (TOOL: board geometry; nothing here is an impedance or signal-quality result)

Contract geometry (si-geometry.json, `8L Isola 370HR high-Tg FR-4 1.588 mm (1.6 nom +/-10 %), foil-laminated outer, single lamination`): outer F.Cu/B.Cu 0.14 / 0.11 mm, inner In2/In5 0.11 / 0.13 mm (width / gap). Sample step 0.05 mm; width +-0.001, gap +-0.011 mm.

## OLD board sha256 33113b48322189a1a17e70410711945f62bc3821534142179665d9f22c1f0b35

| Class | Layer | Pair copper mm | At contract geometry mm | % | Coupled, off geometry mm | No mate within 0.40 mm | Nearest plane GND mm | Nearest plane: no copper mm | Nearest plane: other net mm | Far plane not GND mm |
|---|---|---|---|---|---|---|---|---|---|---|
| SuperSpeed | F.Cu | 1723.4 | 1152.0 | 66.8 | 419.8 | 151.6 | 1671.8 | 51.6 | 0.0 | n/a (one plane) |
| SuperSpeed | In2.Cu | 889.5 | 652.2 | 73.3 | 124.2 | 113.1 | 856.0 | 33.6 | 0.0 | 33.6 |
| SuperSpeed | In5.Cu | 35.8 | 0.0 | 0.0 | 17.8 | 18.1 | 31.6 | 4.2 | 0.0 | 35.8 |
| SuperSpeed | B.Cu | 153.5 | 84.2 | 54.8 | 11.9 | 57.4 | 141.8 | 11.7 | 0.0 | n/a (one plane) |
| **SuperSpeed** | **all** | **2802.3** | **1888.4** | **67.4** | 573.7 | 340.2 | 2701.2 | 101.1 | 0.0 | |
| USB2 | F.Cu | 129.0 | 0.0 | 0.0 | 51.2 | 77.9 | 108.6 | 20.4 | 0.0 | n/a (one plane) |
| USB2 | In2.Cu | 851.0 | 257.1 | 30.2 | 161.6 | 432.3 | 834.5 | 16.5 | 0.0 | 16.5 |
| USB2 | In5.Cu | 196.8 | 0.0 | 0.0 | 0.0 | 196.8 | 191.5 | 5.3 | 0.0 | 196.8 |
| USB2 | B.Cu | 266.7 | 57.8 | 21.7 | 5.5 | 203.5 | 257.8 | 8.9 | 0.0 | n/a (one plane) |
| **USB2** | **all** | **1443.6** | **314.9** | **21.8** | 218.2 | 910.4 | 1392.4 | 51.1 | 0.0 | |
| **all pairs** | **all** | **4245.9** | **2203.3** | **51.9** | 792.0 | 1250.7 | 4093.6 | 152.3 | 0.0 | |

Pair copper whose nearest plane is not solid GND at the sample point: **152.3 mm of 4245.9 mm (3.59 %)**. Pair copper on layers other than the four signal layers: 0.0 mm. Track arcs in the board: 0 (arcs are not sampled).

Most common (width, gap) per layer, mm of pair copper:
- SuperSpeed F.Cu: w 0.140 gap 0.11: 1152.0; w 0.140 gap 0.36: 197.4; w 0.140 gap 0.26: 188.6; w 0.140 gap none: 134.5; w 0.100 gap none: 17.2
- SuperSpeed In2.Cu: w 0.110 gap 0.13: 652.2; w 0.110 gap 0.39: 115.5; w 0.110 gap none: 94.6; w 0.100 gap none: 18.5; w 0.100 gap 0.39: 5.8
- SuperSpeed In5.Cu: w 0.100 gap none: 18.1; w 0.100 gap 0.25: 6.9; w 0.100 gap 0.11: 6.3; w 0.100 gap 0.30: 4.2; w 0.100 gap 0.35: 0.3
- SuperSpeed B.Cu: w 0.140 gap 0.11: 84.2; w 0.140 gap none: 43.0; w 0.100 gap none: 14.4; w 0.140 gap 0.36: 10.4; w 0.140 gap 0.25: 1.5
- USB2 F.Cu: w 0.100 gap none: 59.1; w 0.140 gap 0.36: 20.7; w 0.100 gap 0.30: 19.4; w 0.140 gap none: 18.7; w 0.140 gap 0.26: 3.2
- USB2 In2.Cu: w 0.110 gap 0.13: 256.9; w 0.100 gap none: 214.2; w 0.110 gap none: 136.1; w 0.100 gap 0.10: 119.9; w 0.140 gap none: 75.5
- USB2 In5.Cu: w 0.100 gap none: 193.9; w 0.150 gap none: 2.9
- USB2 B.Cu: w 0.100 gap none: 117.9; w 0.140 gap none: 85.6; w 0.140 gap 0.11: 57.8; w 0.140 gap 0.36: 5.5

## NEW board sha256 2e2462a90752efbad97190b6aa7bc2139cb4c488c27bf5f369b841785b45bf8a

| Class | Layer | Pair copper mm | At contract geometry mm | % | Coupled, off geometry mm | No mate within 0.40 mm | Nearest plane GND mm | Nearest plane: no copper mm | Nearest plane: other net mm | Far plane not GND mm |
|---|---|---|---|---|---|---|---|---|---|---|
| SuperSpeed | F.Cu | 2032.3 | 1676.5 | 82.5 | 201.5 | 154.4 | 2024.3 | 8.0 | 0.0 | n/a (one plane) |
| SuperSpeed | In2.Cu | 655.7 | 586.1 | 89.4 | 44.5 | 25.2 | 648.5 | 7.3 | 0.0 | 7.3 |
| **SuperSpeed** | **all** | **2688.0** | **2262.6** | **84.2** | 245.9 | 179.5 | 2672.7 | 15.3 | 0.0 | |
| USB2 | F.Cu | 91.4 | 0.0 | 0.0 | 61.3 | 30.1 | 74.1 | 17.4 | 0.0 | n/a (one plane) |
| USB2 | In2.Cu | 979.1 | 854.5 | 87.3 | 36.5 | 88.0 | 971.8 | 7.2 | 0.0 | 7.2 |
| USB2 | B.Cu | 332.9 | 262.5 | 78.9 | 13.4 | 57.0 | 320.7 | 12.1 | 0.0 | n/a (one plane) |
| **USB2** | **all** | **1403.3** | **1117.0** | **79.6** | 111.3 | 175.1 | 1366.6 | 36.7 | 0.0 | |
| **all pairs** | **all** | **4091.3** | **3379.6** | **82.6** | 357.2 | 354.6 | 4039.4 | 52.0 | 0.0 | |

Pair copper whose nearest plane is not solid GND at the sample point: **52.0 mm of 4091.3 mm (1.27 %)**. Pair copper on layers other than the four signal layers: 0.0 mm. Track arcs in the board: 0 (arcs are not sampled).

Most common (width, gap) per layer, mm of pair copper:
- SuperSpeed F.Cu: w 0.140 gap 0.11: 1676.5; w 0.140 gap none: 154.4; w 0.140 gap 0.26: 122.1; w 0.140 gap 0.36: 73.0; w 0.140 gap 0.09: 4.8
- SuperSpeed In2.Cu: w 0.110 gap 0.13: 586.1; w 0.110 gap 0.39: 43.5; w 0.110 gap none: 25.2; w 0.110 gap 0.29: 0.6; w 0.110 gap 0.24: 0.3
- USB2 F.Cu: w 0.100 gap 0.40: 36.2; w 0.100 gap none: 28.8; w 0.140 gap 0.26: 12.1; w 0.140 gap 0.36: 10.4; w 0.100 gap 0.35: 2.6
- USB2 In2.Cu: w 0.110 gap 0.13: 854.5; w 0.110 gap none: 88.0; w 0.110 gap 0.39: 35.3; w 0.110 gap 0.24: 1.2
- USB2 B.Cu: w 0.140 gap 0.11: 262.5; w 0.100 gap none: 36.8; w 0.140 gap none: 20.2; w 0.140 gap 0.36: 13.4

## Connector positions and mounting holes, old against new

| Ref | Footprint (new) | Old x, y, rot | New x, y, rot | Moved mm |
|---|---|---|---|---|
| J1 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 4.935, 37.050, -90 | 4.335, 37.050, -90 | 0.600 |
| J2 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 4.935, 93.050, -90 | 4.335, 93.050, -90 | 0.600 |
| J3 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 16.250, 90 | 145.665, 16.250, 90 | 0.600 |
| J4 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 36.850, 90 | 145.665, 36.850, 90 | 0.600 |
| J5 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 57.450, 90 | 145.665, 57.450, 90 | 0.600 |
| J6 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 82.550, 90 | 145.665, 82.550, 90 | 0.600 |
| J7 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 103.150, 90 | 145.665, 103.150, 90 | 0.600 |
| J8 | Connector_USB:USB_C_Receptacle_Molex_105450-0101 | 145.065, 123.750, 90 | 145.665, 123.750, 90 | 0.600 |
| J9 | Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical | 40.000, 6.500, 0 | 40.000, 6.500, 0 | 0.000 |
| J10 | Connector_Molex:Molex_Micro-Fit_3.0_43045-2012_2x10_P3.00mm_Vertical | 22.000, 133.000, 0 | 22.000, 133.000, 0 | 0.000 |
| J11 | Connector_Molex:Molex_Micro-Fit_3.0_43045-1412_2x07_P3.00mm_Vertical | 105.000, 133.000, 0 | 105.000, 133.000, 0 | 0.000 |

Mounting holes old: {('MountingHole:MountingHole_3.2mm_M3', (3.2,)): 25}; new: {('T1004625:MountingHole_3.4mm_M3', (3.4,)): 25}; holes whose centre moved: 0.
Other parts moved or rotated: 65 of 544 (C1003, C1004, C1005, C1006, C179, C2003, C2004, C2005, C2006, C3002, C3003, C3004, C3005, C3006, C3008, C3009, C3012, C4002, C4003, C4004, C4005, C4006, C4007, C5003, C5004, C5005, C5006, C5007, C6002, C6003, C6004, C6005, C6006, C7002, C7003, C7004, C7005, C7006, C7007, C8003 ...).
Parts only in old: []; only in new: [].

## Do the three statements of the pair geometry agree?

- si-geometry.json outer: width 0.14, gap 0.11
- si-geometry.json inner: width 0.11, gap 0.13
- .kicad_pro net class USB3_SS_90R (one value for all layers): width 0.14, gap 0.11
- .kicad_pro net class USB2_HS_90R (one value for all layers): width 0.14, gap 0.11
- stackup/STACKUP.json mentions 0.14/0.11 and 0.11/0.13: width True, gap True
