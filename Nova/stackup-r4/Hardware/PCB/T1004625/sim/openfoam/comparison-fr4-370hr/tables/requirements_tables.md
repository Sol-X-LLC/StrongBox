### (a) Conditioned enclosure, vacuum (conduction + radiation), 5 V board as built, design load

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `a_design_0` | `a_design_25` | `a_design_70` | `a_design_70_k1` | `a_typical_70` | `a_INFO_design_m40` |
|---|---|---|---|---|---|---|---|
| HX3 hub | 85 | 20.2 (+64.8) PASS | 45.2 (+39.8) PASS | 90.2 (-5.2) **FAIL** | 81.4 (+3.6) PASS | 83.0 (+2.0) PASS | -19.8 (+104.8) PASS |
| USB mux | 85 | 13.5 (+71.5) PASS | 38.3 (+46.7) PASS | 82.8 (+2.2) PASS | 77.4 (+7.6) PASS | 74.9 (+10.1) PASS | -26.2 (+111.2) PASS |
| USB-C receptacle (Molex 105450-0101) | 85 | 11.1 (+73.9) PASS | 35.9 (+49.1) PASS | 80.3 (+4.7) PASS | 76.2 (+8.8) PASS | 75.0 (+10.0) PASS | -28.6 (+113.5) PASS |
| Micro-Fit header | 105 | 9.3 (+95.7) PASS | 34.1 (+70.9) PASS | 78.6 (+26.4) PASS | 75.3 (+29.7) PASS | 73.8 (+31.2) PASS | -30.4 (+135.3) PASS |
| buck Q1 | 125 | 7.3 (+117.7) PASS | 32.3 (+92.7) PASS | 77.2 (+47.8) PASS | 74.2 (+50.8) PASS | 74.6 (+50.4) PASS | -32.7 (+157.7) PASS |
| eFuse Q1 | 125 | 4.8 (+120.2) PASS | 29.8 (+95.2) PASS | 74.8 (+50.2) PASS | 72.9 (+52.1) PASS | 73.0 (+52.0) PASS | -35.1 (+160.1) PASS |
| port switch | 125 | 3.9 (+121.1) PASS | 28.9 (+96.1) PASS | 73.8 (+51.2) PASS | 73.0 (+52.0) PASS | 72.5 (+52.5) PASS | -36.0 (+161.0) PASS |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 3.6 (+121.4) PASS | 28.6 (+96.4) PASS | 73.6 (+51.4) PASS | 72.9 (+52.1) PASS | 72.3 (+52.7) PASS | -36.4 (+161.4) PASS |
| ESD array | 125 | 11.1 (+113.9) PASS | 35.9 (+89.1) PASS | 80.3 (+44.7) PASS | 76.2 (+48.8) PASS | 75.0 (+50.0) PASS | -28.6 (+153.6) PASS |
| logic | 125 | 4.4 (+120.6) PASS | 29.4 (+95.7) PASS | 74.2 (+50.8) PASS | 72.9 (+52.1) PASS | 73.0 (+52.0) PASS | -35.5 (+160.5) PASS |
| inductor | 125 | 5.9 (+119.1) PASS | 30.9 (+94.2) PASS | 75.8 (+49.2) PASS | 73.5 (+51.5) PASS | 73.7 (+51.3) PASS | -34.1 (+159.1) PASS |
| ferrite | 125 | 3.2 (+121.8) PASS | 28.2 (+96.8) PASS | 73.2 (+51.8) PASS | 72.5 (+52.5) PASS | 72.0 (+53.0) PASS | -36.7 (+161.7) PASS |
| TVS | 150 | 3.5 (+146.4) PASS | 28.5 (+121.5) PASS | 73.5 (+76.5) PASS | 72.3 (+77.7) PASS | 72.2 (+77.8) PASS | -36.4 (+186.4) PASS |
| chip resistor | 155 | 14.1 (+140.9) PASS | 38.9 (+116.1) PASS | 83.3 (+71.7) PASS | 77.7 (+77.3) PASS | 78.0 (+77.0) PASS | -25.5 (+180.5) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 10.6 (+114.4) PASS | 35.4 (+89.6) PASS | 79.8 (+45.2) PASS | 76.0 (+49.0) PASS | 74.5 (+50.5) PASS | -29.1 (+154.1) PASS |
| board maximum (laminate) | see Tg row | 20.22 | 45.21 | 90.18 | 81.43 | 82.99 | -19.77 |
| heat: parts + Joule, W |  | 3.22 + 0.000 | 3.22 + 0.000 | 3.23 + 0.000 | 3.23 + 0.000 | 1.95 + 0.000 | 3.21 + 0.000 |
| leaves by plate / radiation / gas, W |  | 3.14 / 0.082 / 0.000 | 3.12 / 0.104 / 0.000 | 3.08 / 0.152 / 0.000 | 3.13 / 0.101 / 0.000 | 1.87 / 0.076 / 0.000 | 3.16 / 0.052 / 0.000 |
| energy-balance closure |  | 1.6e-11 | 1.1e-12 | -2.4e-12 | -2.4e-11 | -2.0e-11 | 2.3e-11 |

### (b) Plate at the literal upper temperatures, powered, vacuum

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `b_design_85` | `b_design_105` | `b_design_125` | `b_design_125_k1` |
|---|---|---|---|---|---|
| HX3 hub | 85 | 105.2 (-20.2) **FAIL** | 125.2 (-40.2) **FAIL** | 145.2 (-60.2) **FAIL** | 136.4 (-51.4) **FAIL** |
| USB mux | 85 | 97.7 (-12.7) **FAIL** | 117.4 (-32.4) **FAIL** | 137.1 (-52.1) **FAIL** | 132.2 (-47.2) **FAIL** |
| USB-C receptacle (Molex 105450-0101) | 85 | 95.1 (-10.1) **FAIL** | 114.8 (-29.8) **FAIL** | 134.5 (-49.5) **FAIL** | 130.9 (-45.9) **FAIL** |
| Micro-Fit header | 105 | 93.4 (+11.6) PASS | 113.1 (-8.1) **FAIL** | 132.9 (-27.9) **FAIL** | 130.1 (-25.1) **FAIL** |
| buck Q1 | 125 | 92.2 (+32.8) PASS | 112.2 (+12.8) PASS | 132.2 (-7.2) **FAIL** | 129.1 (-4.1) **FAIL** |
| eFuse Q1 | 125 | 89.7 (+35.3) PASS | 109.7 (+15.3) PASS | 129.7 (-4.7) **FAIL** | 127.9 (-2.9) **FAIL** |
| port switch | 125 | 88.8 (+36.2) PASS | 108.8 (+16.2) PASS | 128.7 (-3.7) **FAIL** | 127.9 (-2.9) **FAIL** |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 88.6 (+36.4) PASS | 108.5 (+16.5) PASS | 128.5 (-3.5) **FAIL** | 127.8 (-2.8) **FAIL** |
| ESD array | 125 | 95.1 (+29.9) PASS | 114.8 (+10.2) PASS | 134.5 (-9.5) **FAIL** | 130.9 (-5.9) **FAIL** |
| logic | 125 | 89.2 (+35.8) PASS | 109.1 (+15.9) PASS | 129.0 (-4.0) **FAIL** | 127.8 (-2.8) **FAIL** |
| inductor | 125 | 90.8 (+34.2) PASS | 110.8 (+14.2) PASS | 130.8 (-5.8) **FAIL** | 128.5 (-3.5) **FAIL** |
| ferrite | 125 | 88.2 (+36.8) PASS | 108.1 (+16.9) PASS | 128.1 (-3.1) **FAIL** | 127.5 (-2.5) **FAIL** |
| TVS | 150 | 88.5 (+61.5) PASS | 108.4 (+41.6) PASS | 128.4 (+21.6) PASS | 127.3 (+22.7) PASS |
| chip resistor | 155 | 98.1 (+56.9) PASS | 117.9 (+37.1) PASS | 137.6 (+17.4) PASS | 132.4 (+22.6) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 94.7 (+30.3) PASS | 114.4 (+10.6) PASS | 134.1 (-9.1) **FAIL** | 130.7 (-5.7) **FAIL** |
| board maximum (laminate) | see Tg row | 105.18 | 125.16 | 145.15 | 136.41 |
| heat: parts + Joule, W |  | 3.24 + 0.000 | 3.24 + 0.000 | 3.24 + 0.000 | 3.24 + 0.000 |
| leaves by plate / radiation / gas, W |  | 3.07 / 0.170 / 0.000 | 3.04 / 0.195 / 0.000 | 3.02 / 0.223 / 0.000 | 3.09 / 0.152 / 0.000 |
| energy-balance closure |  | -1.5e-11 | -6.7e-12 | -1.7e-11 | -2.9e-11 |

### (c) Vacuum / lunar variants at plate +70 C: no convection in any of them

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `c_design_70_condonly` | `c_design_70_condonly_k1` | `c_design_70_rad_black` | `c_design_70_noped` | `c_design_70_grips` |
|---|---|---|---|---|---|---|
| HX3 hub | 85 | 90.3 (-5.3) **FAIL** | 81.5 (+3.5) PASS | 89.9 (-4.9) **FAIL** | 123.2 (-38.2) **FAIL** | 90.1 (-5.1) **FAIL** |
| USB mux | 85 | 84.6 (+0.4) PASS | 78.0 (+7.0) PASS | 78.3 (+6.7) PASS | 91.4 (-6.4) **FAIL** | 80.3 (+4.7) PASS |
| USB-C receptacle (Molex 105450-0101) | 85 | 82.3 (+2.7) PASS | 76.8 (+8.2) PASS | 75.2 (+9.8) PASS | 88.6 (-3.6) **FAIL** | 76.9 (+8.1) PASS |
| Micro-Fit header | 105 | 80.5 (+24.5) PASS | 75.9 (+29.1) PASS | 74.8 (+30.2) PASS | 89.9 (+15.1) PASS | 75.6 (+29.4) PASS |
| buck Q1 | 125 | 77.3 (+47.7) PASS | 74.2 (+50.8) PASS | 76.8 (+48.2) PASS | 94.4 (+30.6) PASS | 77.2 (+47.8) PASS |
| eFuse Q1 | 125 | 75.0 (+50.0) PASS | 73.0 (+52.0) PASS | 73.9 (+51.1) PASS | 88.6 (+36.4) PASS | 74.6 (+50.4) PASS |
| port switch | 125 | 74.1 (+50.9) PASS | 73.1 (+51.9) PASS | 73.2 (+51.8) PASS | 101.7 (+23.3) PASS | 73.6 (+51.4) PASS |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 73.7 (+51.3) PASS | 72.9 (+52.1) PASS | 73.2 (+51.8) PASS | 102.1 (+22.9) PASS | 73.5 (+51.5) PASS |
| ESD array | 125 | 82.3 (+42.7) PASS | 76.8 (+48.2) PASS | 75.2 (+49.8) PASS | 88.6 (+36.4) PASS | 76.9 (+48.1) PASS |
| logic | 125 | 74.7 (+50.3) PASS | 73.1 (+51.9) PASS | 73.3 (+51.7) PASS | 102.4 (+22.6) PASS | 73.6 (+51.4) PASS |
| inductor | 125 | 75.9 (+49.1) PASS | 73.6 (+51.4) PASS | 75.4 (+49.6) PASS | 94.4 (+30.6) PASS | 75.8 (+49.2) PASS |
| ferrite | 125 | 73.3 (+51.7) PASS | 72.6 (+52.4) PASS | 72.7 (+52.3) PASS | 100.6 (+24.4) PASS | 73.0 (+52.0) PASS |
| TVS | 150 | 73.7 (+76.3) PASS | 72.4 (+77.6) PASS | 72.7 (+77.3) PASS | 88.2 (+61.8) PASS | 73.1 (+76.9) PASS |
| chip resistor | 155 | 85.3 (+69.7) PASS | 78.3 (+76.7) PASS | 78.4 (+76.6) PASS | 102.1 (+52.9) PASS | 80.2 (+74.8) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 81.8 (+43.2) PASS | 76.6 (+48.4) PASS | 74.9 (+50.1) PASS | 88.2 (+36.8) PASS | 76.7 (+48.3) PASS |
| board maximum (laminate) | see Tg row | 90.27 | 81.48 | 89.87 | 123.23 | 90.13 |
| heat: parts + Joule, W |  | 3.23 + 0.000 | 3.23 + 0.000 | 3.23 + 0.000 | 3.23 + 0.000 | 3.23 + 0.000 |
| leaves by plate / radiation / gas, W |  | 3.23 / 0.000 / 0.000 | 3.23 / 0.000 / 0.000 | 2.58 / 0.649 / 0.000 | 2.59 / 0.644 / 0.000 | 3.11 / 0.121 / 0.000 |
| energy-balance closure |  | -2.2e-11 | -2.4e-11 | -1.2e-11 | -1.2e-11 | -6.0e-12 |

### (c) 900 mA per port and the inferred 12 V front end (NOT on the board), vacuum, plate +70 C

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `c_usb900_5V_70` | `c_usb900_5V_70_k1` | `c_usb900_12V_70` | `c_usb900_12V_70_ped` | `c_design_12V_70` | `c_design_12V_70_ped` |
|---|---|---|---|---|---|---|---|
| HX3 hub | 85 | 91.6 (-6.6) **FAIL** | 82.7 (+2.3) PASS | 93.6 (-8.6) **FAIL** | 92.3 (-7.3) **FAIL** | 90.5 (-5.5) **FAIL** | 90.2 (-5.2) **FAIL** |
| USB mux | 85 | 92.7 (-7.7) **FAIL** | 83.4 (+1.6) PASS | 92.9 (-7.9) **FAIL** | 92.8 (-7.8) **FAIL** | 82.9 (+2.1) PASS | 82.9 (+2.1) PASS |
| USB-C receptacle (Molex 105450-0101) | 85 | 91.5 (-6.5) **FAIL** | 82.9 (+2.1) PASS | 91.7 (-6.7) **FAIL** | 91.6 (-6.6) **FAIL** | 80.4 (+4.6) PASS | 80.4 (+4.6) PASS |
| Micro-Fit header | 105 | 117.5 (-12.5) **FAIL** | 95.5 (+9.5) PASS | 151.5 (-46.5) **FAIL** | 117.2 (-12.2) **FAIL** | 94.6 (+10.4) PASS | 83.7 (+21.3) PASS |
| buck Q1 | 125 | 84.7 (+40.3) PASS | 79.1 (+45.9) PASS | 114.2 (+10.8) PASS | 98.1 (+26.9) PASS | 84.1 (+40.9) PASS | 79.3 (+45.7) PASS |
| eFuse Q1 | 125 | 103.7 (+21.3) PASS | 88.5 (+36.5) PASS | 121.2 (+3.8) PASS | 107.3 (+17.7) PASS | 81.7 (+43.3) PASS | 77.3 (+47.7) PASS |
| port switch | 125 | 86.8 (+38.2) PASS | 80.1 (+44.9) PASS | 95.2 (+29.8) PASS | 90.7 (+34.3) PASS | 76.3 (+48.7) PASS | 74.6 (+50.4) PASS |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 75.8 (+49.2) PASS | 74.6 (+50.4) PASS | 84.5 (+40.5) PASS | 79.5 (+45.5) PASS | 75.9 (+49.1) PASS | 74.4 (+50.6) PASS |
| ESD array | 125 | 91.1 (+33.9) PASS | 82.7 (+42.3) PASS | 91.4 (+33.6) PASS | 91.2 (+33.8) PASS | 80.4 (+44.6) PASS | 80.4 (+44.6) PASS |
| logic | 125 | 79.5 (+45.5) PASS | 76.3 (+48.7) PASS | 82.5 (+42.5) PASS | 79.5 (+45.5) PASS | 74.8 (+50.2) PASS | 74.2 (+50.8) PASS |
| inductor | 125 | 82.6 (+42.4) PASS | 78.0 (+47.0) PASS | 133.6 (-8.6) **FAIL** | 114.2 (+10.8) PASS | 87.5 (+37.5) PASS | 81.6 (+43.4) PASS |
| ferrite | 125 | 76.1 (+48.9) PASS | 74.7 (+50.3) PASS | 91.1 (+33.9) PASS | 83.1 (+41.9) PASS | 77.3 (+47.7) PASS | 74.8 (+50.2) PASS |
| TVS | 150 | 92.3 (+57.7) PASS | 82.9 (+67.1) PASS | 201.1 (-51.1) **FAIL** | 157.2 (-7.2) **FAIL** | 111.8 (+38.2) PASS | 97.8 (+52.2) PASS |
| chip resistor | 155 | 96.5 (+58.5) PASS | 85.0 (+70.0) PASS | 114.8 (+40.2) PASS | 100.5 (+54.5) PASS | 83.4 (+71.6) PASS | 83.4 (+71.6) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 90.7 (+34.3) PASS | 82.4 (+42.6) PASS | 91.0 (+34.0) PASS | 90.8 (+34.2) PASS | 80.0 (+45.0) PASS | 79.9 (+45.1) PASS |
| board maximum (laminate) | see Tg row | 117.45 | 95.46 | 210.47 | 166.16 | 115.09 | 101.06 |
| heat: parts + Joule, W |  | 6.18 + 0.000 | 6.18 + 0.000 | 9.17 + 0.000 | 9.17 + 0.000 | 4.22 + 0.000 | 4.22 + 0.000 |
| leaves by plate / radiation / gas, W |  | 5.80 / 0.377 / 0.000 | 5.94 / 0.238 / 0.000 | 8.59 / 0.578 / 0.000 | 8.73 / 0.444 / 0.000 | 4.01 / 0.209 / 0.000 | 4.04 / 0.175 / 0.000 |
| energy-balance closure |  | 2.1e-12 | -9.0e-12 | -2.3e-11 | -2.4e-11 | -1.0e-11 | -1.2e-11 |

### (d) EARTH-LAB ONLY: still-air film 5 W/m2/K (ASSUMED) + radiation. Not valid for the Moon.

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `d_EARTHLAB_design_25_air` | `d_EARTHLAB_design_25_air_k1` | `d_EARTHLAB_design_70_air` |
|---|---|---|---|---|
| HX3 hub | 85 | 44.9 (+40.1) PASS | 36.2 (+48.8) PASS | 89.9 (-4.9) **FAIL** |
| USB mux | 85 | 33.8 (+51.2) PASS | 30.6 (+54.4) PASS | 78.7 (+6.3) PASS |
| USB-C receptacle (Molex 105450-0101) | 85 | 30.8 (+54.2) PASS | 29.2 (+55.8) PASS | 75.6 (+9.4) PASS |
| Micro-Fit header | 105 | 29.9 (+75.1) PASS | 28.4 (+76.6) PASS | 74.9 (+30.1) PASS |
| buck Q1 | 125 | 31.9 (+93.1) PASS | 29.0 (+96.0) PASS | 76.9 (+48.1) PASS |
| eFuse Q1 | 125 | 29.0 (+96.0) PASS | 27.5 (+97.5) PASS | 74.0 (+51.0) PASS |
| port switch | 125 | 28.2 (+96.8) PASS | 27.6 (+97.4) PASS | 73.2 (+51.8) PASS |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 28.2 (+96.8) PASS | 27.6 (+97.4) PASS | 73.2 (+51.8) PASS |
| ESD array | 125 | 30.8 (+94.2) PASS | 29.2 (+95.8) PASS | 75.6 (+49.4) PASS |
| logic | 125 | 28.3 (+96.7) PASS | 27.6 (+97.4) PASS | 73.3 (+51.7) PASS |
| inductor | 125 | 30.4 (+94.6) PASS | 28.3 (+96.7) PASS | 75.4 (+49.6) PASS |
| ferrite | 125 | 27.7 (+97.3) PASS | 27.3 (+97.7) PASS | 72.7 (+52.3) PASS |
| TVS | 150 | 27.8 (+122.2) PASS | 27.0 (+123.0) PASS | 72.8 (+77.2) PASS |
| chip resistor | 155 | 33.9 (+121.1) PASS | 30.7 (+124.3) PASS | 78.7 (+76.3) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 30.4 (+94.6) PASS | 29.0 (+96.0) PASS | 75.3 (+49.7) PASS |
| board maximum (laminate) | see Tg row | 44.92 | 36.25 | 89.91 |
| heat: parts + Joule, W |  | 3.22 + 0.000 | 3.22 + 0.000 | 3.23 + 0.000 |
| leaves by plate / radiation / gas, W |  | 2.64 / 0.063 / 0.517 | 2.77 / 0.049 / 0.405 | 2.63 / 0.093 / 0.508 |
| energy-balance closure |  | -1.2e-11 | -2.1e-11 | -1.0e-11 |

### Previous stackup (Rogers RO4003C / RO4450F) on the same copper, vacuum, plate +70 C

Cell = hottest board temperature under any part of that family, C (margin to the rated maximum, K) verdict. Board temperature under the part is compared with the part's rated operating maximum, the same convention as the prior lane and gate G7. k x0.5 unless the case name ends in `_k1`.

| part family | rated max C | `r_rogers_design_70` | `r_rogers_design_70_k1` | `r_rogers_usb900_12V_70` | `a_design_70` | `a_design_70_k1` |
|---|---|---|---|---|---|---|
| HX3 hub | 85 | 89.4 (-4.4) **FAIL** | 81.0 (+4.0) PASS | 92.2 (-7.2) **FAIL** | 90.2 (-5.2) **FAIL** | 81.4 (+3.6) PASS |
| USB mux | 85 | 80.7 (+4.3) PASS | 76.2 (+8.8) PASS | 89.7 (-4.7) **FAIL** | 82.8 (+2.2) PASS | 77.4 (+7.6) PASS |
| USB-C receptacle (Molex 105450-0101) | 85 | 79.2 (+5.8) PASS | 75.5 (+9.5) PASS | 89.3 (-4.3) **FAIL** | 80.3 (+4.7) PASS | 76.2 (+8.8) PASS |
| Micro-Fit header | 105 | 77.6 (+27.4) PASS | 74.7 (+30.3) PASS | 142.5 (-37.5) **FAIL** | 78.6 (+26.4) PASS | 75.3 (+29.7) PASS |
| buck Q1 | 125 | 76.0 (+49.0) PASS | 73.5 (+51.5) PASS | 106.6 (+18.4) PASS | 77.2 (+47.8) PASS | 74.2 (+50.8) PASS |
| eFuse Q1 | 125 | 73.6 (+51.4) PASS | 72.2 (+52.8) PASS | 112.6 (+12.4) PASS | 74.8 (+50.2) PASS | 72.9 (+52.1) PASS |
| port switch | 125 | 73.2 (+51.8) PASS | 72.6 (+52.4) PASS | 89.5 (+35.5) PASS | 73.8 (+51.2) PASS | 73.0 (+52.0) PASS |
| crystal Q200 (XRCGE26M000FXA2AR0 per bom.csv) | 125 | 73.2 (+51.8) PASS | 72.6 (+52.4) PASS | 82.6 (+42.4) PASS | 73.6 (+51.4) PASS | 72.9 (+52.1) PASS |
| ESD array | 125 | 79.2 (+45.8) PASS | 75.5 (+49.5) PASS | 88.9 (+36.1) PASS | 80.3 (+44.7) PASS | 76.2 (+48.8) PASS |
| logic | 125 | 73.4 (+51.6) PASS | 72.5 (+52.5) PASS | 80.8 (+44.2) PASS | 74.2 (+50.8) PASS | 72.9 (+52.1) PASS |
| inductor | 125 | 74.3 (+50.7) PASS | 72.7 (+52.3) PASS | 122.1 (+2.9) PASS | 75.8 (+49.2) PASS | 73.5 (+51.5) PASS |
| ferrite | 125 | 72.7 (+52.3) PASS | 72.3 (+52.7) PASS | 88.7 (+36.3) PASS | 73.2 (+51.8) PASS | 72.5 (+52.5) PASS |
| TVS | 150 | 72.9 (+77.1) PASS | 71.9 (+78.1) PASS | 185.4 (-35.4) **FAIL** | 73.5 (+76.5) PASS | 72.3 (+77.7) PASS |
| chip resistor | 155 | 81.0 (+74.0) PASS | 76.3 (+78.7) PASS | 109.1 (+45.9) PASS | 83.3 (+71.7) PASS | 77.7 (+77.3) PASS |
| polymer cap (KEMET T598D157M010ATE045 per bom.csv) | 125 | 78.8 (+46.2) PASS | 75.2 (+49.8) PASS | 88.5 (+36.5) PASS | 79.8 (+45.2) PASS | 76.0 (+49.0) PASS |
| board maximum (laminate) | see Tg row | 89.4 | 81.0 | 189.78 | 90.18 | 81.43 |
| heat: parts + Joule, W |  | 3.23 + 0.000 | 3.23 + 0.000 | 9.17 + 0.000 | 3.23 + 0.000 | 3.23 + 0.000 |
| leaves by plate / radiation / gas, W |  | 3.11 / 0.124 / 0.000 | 3.15 / 0.083 / 0.000 | 8.70 / 0.470 / 0.000 | 3.08 / 0.152 / 0.000 | 3.13 / 0.101 / 0.000 |
| energy-balance closure |  | 1.1e-11 | -1.1e-11 | 1.1e-11 | -2.4e-12 | -2.4e-11 |

### Hub rise over the plate and junction estimate

| case | plate C | k scale | hub rise max K | hub rise mean K | EPAD copper C | TJ at theta-JC 1.62, C | TJ at theta-JC 18.9, C | TJ <= 125 C (worse theta) |
|---|---|---|---|---|---|---|---|---|
| `a_design_0` | 0 | 0.5 | 20.22 | 18.89 | 20.22 | 21.8 | 39.1 | PASS |
| `a_design_25` | 25 | 0.5 | 20.21 | 18.88 | 45.21 | 46.8 | 64.1 | PASS |
| `a_design_70` | 70 | 0.5 | 20.18 | 18.85 | 90.18 | 91.8 | 109.1 | PASS |
| `a_design_70_k1` | 70 | 1.0 | 11.43 | 10.75 | 81.43 | 83.1 | 100.3 | PASS |
| `a_typical_70` | 70 | 0.5 | 12.99 | 12.13 | 82.99 | 84.0 | 95.2 | PASS |
| `a_INFO_design_m40` | -40 | 0.5 | 20.23 | 18.9 | -19.77 | -18.1 | -0.9 | PASS |
| `b_design_85` | 85 | 0.5 | 20.18 | 18.85 | 105.18 | 106.8 | 124.1 | PASS |
| `b_design_105` | 105 | 0.5 | 20.16 | 18.83 | 125.16 | 126.8 | 144.1 | **FAIL** |
| `b_design_125` | 125 | 0.5 | 20.15 | 18.82 | 145.15 | 146.8 | 164.1 | **FAIL** |
| `b_design_125_k1` | 125 | 1.0 | 11.41 | 10.73 | 136.41 | 138.0 | 155.3 | **FAIL** |
| `c_design_70_condonly` | 70 | 0.5 | 20.27 | 18.94 | 90.27 | 91.9 | 109.2 | PASS |
| `c_design_70_condonly_k1` | 70 | 1.0 | 11.48 | 10.8 | 81.48 | 83.1 | 100.4 | PASS |
| `c_design_70_rad_black` | 70 | 0.5 | 19.87 | 18.54 | 89.87 | 91.5 | 108.8 | PASS |
| `c_design_70_noped` | 70 | 0.5 | 53.23 | 51.71 | 123.23 | 124.9 | 142.1 | **FAIL** |
| `c_design_70_grips` | 70 | 0.5 | 20.13 | 18.79 | 90.13 | 91.8 | 109.0 | PASS |
| `c_usb900_5V_70` | 70 | 0.5 | 21.64 | 20.35 | 91.64 | 93.3 | 110.5 | PASS |
| `c_usb900_5V_70_k1` | 70 | 1.0 | 12.74 | 12.08 | 82.74 | 84.4 | 101.6 | PASS |
| `c_usb900_12V_70` | 70 | 0.5 | 23.61 | 22.27 | 93.61 | 95.2 | 112.5 | PASS |
| `c_usb900_12V_70_ped` | 70 | 0.5 | 22.3 | 20.96 | 92.3 | 93.9 | 111.2 | PASS |
| `c_design_12V_70` | 70 | 0.5 | 20.5 | 19.1 | 90.5 | 92.1 | 109.4 | PASS |
| `c_design_12V_70_ped` | 70 | 0.5 | 20.19 | 18.86 | 90.19 | 91.8 | 109.1 | PASS |
| `d_EARTHLAB_design_25_air` | 25 | 0.5 | 19.92 | 18.58 | 44.92 | 46.5 | 63.8 | PASS |
| `d_EARTHLAB_design_25_air_k1` | 25 | 1.0 | 11.25 | 10.56 | 36.25 | 37.9 | 55.1 | PASS |
| `d_EARTHLAB_design_70_air` | 70 | 0.5 | 19.91 | 18.57 | 89.91 | 91.5 | 108.8 | PASS |
| `r_rogers_design_70` | 70 | 0.5 | 19.4 | 17.83 | 89.4 | 91.0 | 108.3 | PASS |
| `r_rogers_design_70_k1` | 70 | 1.0 | 11.0 | 10.19 | 81.0 | 82.6 | 99.9 | PASS |
| `r_rogers_usb900_12V_70` | 70 | 0.5 | 22.19 | 20.63 | 92.19 | 93.8 | 111.1 | PASS |

### IR drop per port

| case | port | I A | inlet copper mV | efuse mV | rail copper mV | switch mV | vbus copper mV | ground mV | contacts mV | copper total mV openfoam | total mV openfoam | V receptacle from 5.15V | V receptacle from 5.31V | copper total mV network solver 100C superseded board | total mV network solver 100C superseded board | V receptacle network from 5.15V | V receptacle network from 5.31V |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E_usb900_70 | J3 | 0.9 | 11.0 | 127.1 | 26.9 | 121.5 | 167.3 | 4.3 | 27.0 | 209.5 | 485.2 | 4.665 | 4.825 | 256.5 | 532.1 | 4.618 | 4.778 |
| E_usb900_70 | J4 | 0.9 | 11.0 | 127.1 | 13.7 | 121.5 | 122.9 | 4.2 | 27.0 | 151.8 | 427.5 | 4.723 | 4.883 | 234.5 | 510.1 | 4.64 | 4.8 |
| E_usb900_70 | J5 | 0.9 | 11.0 | 127.1 | 33.4 | 121.5 | 103.9 | 4.3 | 27.0 | 152.6 | 428.3 | 4.722 | 4.882 | 205.9 | 481.5 | 4.669 | 4.829 |
| E_usb900_70 | J6 | 0.9 | 36.5 | 127.1 | 24.1 | 121.5 | 156.3 | 4.4 | 27.0 | 221.3 | 496.9 | 4.653 | 4.813 | 264.6 | 540.2 | 4.61 | 4.77 |
| E_usb900_70 | J7 | 0.9 | 36.5 | 127.1 | 24.4 | 121.5 | 122.2 | 4.4 | 27.0 | 187.5 | 463.1 | 4.687 | 4.847 | 247.9 | 523.5 | 4.627 | 4.786 |
| E_usb900_70 | J8 | 0.9 | 36.5 | 127.1 | 45.1 | 121.5 | 145.4 | 4.5 | 27.0 | 231.6 | 507.2 | 4.643 | 4.803 | 256.9 | 532.5 | 4.618 | 4.777 |
| E_usb900_70_coarse | J3 | 0.9 | 10.4 | 127.1 | 22.1 | 121.5 | 168.0 | 4.6 | 27.0 | 205.1 | 480.8 | 4.669 | 4.829 | 256.5 | 532.1 | 4.618 | 4.778 |
| E_usb900_70_coarse | J4 | 0.9 | 10.4 | 127.1 | 12.8 | 121.5 | 121.4 | 4.5 | 27.0 | 149.0 | 424.7 | 4.725 | 4.885 | 234.5 | 510.1 | 4.64 | 4.8 |
| E_usb900_70_coarse | J5 | 0.9 | 10.4 | 127.1 | 30.4 | 121.5 | 99.5 | 4.5 | 27.0 | 144.8 | 420.4 | 4.73 | 4.89 | 205.9 | 481.5 | 4.669 | 4.829 |
| E_usb900_70_coarse | J6 | 0.9 | 35.9 | 127.1 | 19.4 | 121.5 | 150.8 | 4.7 | 27.0 | 210.8 | 486.4 | 4.664 | 4.824 | 264.6 | 540.2 | 4.61 | 4.77 |
| E_usb900_70_coarse | J7 | 0.9 | 35.9 | 127.1 | 23.5 | 121.5 | 112.0 | 4.7 | 27.0 | 176.1 | 451.7 | 4.698 | 4.858 | 247.9 | 523.5 | 4.627 | 4.786 |
| E_usb900_70_coarse | J8 | 0.9 | 35.9 | 127.1 | 44.2 | 121.5 | 141.7 | 4.6 | 27.0 | 226.3 | 502.0 | 4.648 | 4.808 | 256.9 | 532.5 | 4.618 | 4.777 |
| E_design_70 | J3 | 0.196 | 3.1 | 38.4 | 6.3 | 26.5 | 35.6 | 1.1 | 5.9 | 46.1 | 116.9 | 5.033 | 5.193 | 65.3 | 136.1 | 5.014 | 5.174 |
| E_design_70 | J4 | 0.196 | 3.1 | 38.4 | 3.2 | 26.5 | 26.2 | 1.1 | 5.9 | 33.7 | 104.5 | 5.045 | 5.205 | 60.5 | 131.3 | 5.019 | 5.179 |
| E_design_70 | J5 | 0.196 | 3.1 | 38.4 | 8.5 | 26.5 | 22.1 | 1.1 | 5.9 | 34.9 | 105.6 | 5.044 | 5.204 | 54.2 | 125.0 | 5.025 | 5.185 |
| E_design_70 | J6 | 0.196 | 10.7 | 38.4 | 5.5 | 26.5 | 33.2 | 1.2 | 5.9 | 50.5 | 121.3 | 5.029 | 5.189 | 62.6 | 133.4 | 5.017 | 5.177 |
| E_design_70 | J7 | 0.196 | 10.7 | 38.4 | 5.7 | 26.5 | 26.0 | 1.2 | 5.9 | 43.6 | 114.3 | 5.036 | 5.196 | 59.0 | 129.8 | 5.02 | 5.18 |
| E_design_70 | J8 | 0.196 | 10.7 | 38.4 | 10.2 | 26.5 | 30.7 | 1.2 | 5.9 | 52.9 | 123.6 | 5.026 | 5.186 | 61.0 | 131.8 | 5.018 | 5.178 |
| E_design_70_coarse | J3 | 0.196 | 3.0 | 38.4 | 5.2 | 26.5 | 35.9 | 1.2 | 5.9 | 45.2 | 116.0 | 5.034 | 5.194 | 65.3 | 136.1 | 5.014 | 5.174 |
| E_design_70_coarse | J4 | 0.196 | 3.0 | 38.4 | 3.0 | 26.5 | 26.0 | 1.2 | 5.9 | 33.1 | 103.9 | 5.046 | 5.206 | 60.5 | 131.3 | 5.019 | 5.179 |
| E_design_70_coarse | J5 | 0.196 | 3.0 | 38.4 | 7.4 | 26.5 | 21.2 | 1.2 | 5.9 | 32.8 | 103.5 | 5.046 | 5.206 | 54.2 | 125.0 | 5.025 | 5.185 |
| E_design_70_coarse | J6 | 0.196 | 10.6 | 38.4 | 4.4 | 26.5 | 32.1 | 1.2 | 5.9 | 48.4 | 119.1 | 5.031 | 5.191 | 62.6 | 133.4 | 5.017 | 5.177 |
| E_design_70_coarse | J7 | 0.196 | 10.6 | 38.4 | 5.4 | 26.5 | 23.9 | 1.2 | 5.9 | 41.2 | 112.0 | 5.038 | 5.198 | 59.0 | 129.8 | 5.02 | 5.18 |
| E_design_70_coarse | J8 | 0.196 | 10.6 | 38.4 | 10.0 | 26.5 | 30.0 | 1.2 | 5.9 | 51.8 | 122.6 | 5.027 | 5.187 | 61.0 | 131.8 | 5.018 | 5.178 |

### Joule heat and worst copper drop per net

| case | net | current A | joule mW openfoam | max drop mV openfoam | joule mW network solver copper 100C superseded board | max drop mV network solver copper 100C superseded board |
|---|---|---|---|---|---|---|
| E_usb900_70 | VBUS_J5 | 0.9 | 90.6 | 103.945 | 101.91 | 117.07 |
| E_usb900_70 | VBUS_J6 | 0.9 | 137.615 | 156.295 | 142.8 | 162.76 |
| E_usb900_70 | VBUS_J8 | 0.9 | 126.885 | 145.448 | 136.01 | 155.04 |
| E_usb900_70 | VBUS_J4 | 0.9 | 107.145 | 122.928 | 127.01 | 145.66 |
| E_usb900_70 | VBUS_J3 | 0.9 | 147.833 | 167.341 | 147.32 | 167.63 |
| E_usb900_70 | VBUS_J7 | 0.9 | 106.707 | 122.159 | 128.48 | 146.11 |
| E_usb900_70 | +3V3_A | 0.1816 | 0.556 | 3.371 | 1.0 | 5.89 |
| E_usb900_70 | +1V2_A | 0.334 | 0.272 | 1.031 | 0.42 | 1.57 |
| E_usb900_70 | +1V2C_A | 0.1169 | 0.296 | 3.936 | 0.44 | 5.81 |
| E_usb900_70 | +3V3_B | 0.1816 | 0.756 | 4.651 | 1.08 | 6.69 |
| E_usb900_70 | +1V2_B | 0.334 | 0.236 | 1.04 | 0.38 | 1.7 |
| E_usb900_70 | +1V2C_B | 0.1169 | 0.3 | 3.958 | 0.44 | 5.81 |
| E_usb900_70 | +5V_A | 3.0273 | 69.47 | 33.378 | 79.94 | 36.16 |
| E_usb900_70 | +5V_B | 3.0273 | 85.736 | 45.109 | 96.46 | 49.11 |
| E_usb900_70 | +5V_IN | 6.0546 | 141.161 | 36.506 | 190.68 | 46.21 |
| E_usb900_70 | GND | 6.0546 | 24.856 | 4.526 | 34.63 | 6.5 |
| E_usb900_70_coarse | VBUS_J5 | 0.9 | 88.965 | 99.461 | 101.91 | 117.07 |
| E_usb900_70_coarse | VBUS_J6 | 0.9 | 135.165 | 150.792 | 142.8 | 162.76 |
| E_usb900_70_coarse | VBUS_J8 | 0.9 | 126.955 | 141.655 | 136.01 | 155.04 |
| E_usb900_70_coarse | VBUS_J4 | 0.9 | 104.898 | 121.381 | 127.01 | 145.66 |
| E_usb900_70_coarse | VBUS_J3 | 0.9 | 149.852 | 168.032 | 147.32 | 167.63 |
| E_usb900_70_coarse | VBUS_J7 | 0.9 | 98.639 | 111.981 | 128.48 | 146.11 |
| E_usb900_70_coarse | +3V3_A | 0.1816 | 0.221 | 1.351 | 1.0 | 5.89 |
| E_usb900_70_coarse | +1V2_A | 0.334 | 0.25 | 0.956 | 0.42 | 1.57 |
| E_usb900_70_coarse | +1V2C_A | 0.1169 | 0.232 | 3.295 | 0.44 | 5.81 |
| E_usb900_70_coarse | +3V3_B | 0.1816 | 0.194 | 1.655 | 1.08 | 6.69 |
| E_usb900_70_coarse | +1V2_B | 0.334 | 0.212 | 0.877 | 0.38 | 1.7 |
| E_usb900_70_coarse | +1V2C_B | 0.1169 | 0.231 | 3.262 | 0.44 | 5.81 |
| E_usb900_70_coarse | +5V_A | 3.0273 | 60.692 | 30.356 | 79.94 | 36.16 |
| E_usb900_70_coarse | +5V_B | 3.0273 | 79.677 | 44.161 | 96.46 | 49.11 |
| E_usb900_70_coarse | +5V_IN | 6.0546 | 138.521 | 35.932 | 190.68 | 46.21 |
| E_usb900_70_coarse | GND | 6.0546 | 26.089 | 4.653 | 34.63 | 6.5 |
| E_design_70 | VBUS_J5 | 0.196 | 4.197 | 22.104 | 4.83 | 25.49 |
| E_design_70 | VBUS_J6 | 0.196 | 6.359 | 33.158 | 6.77 | 35.44 |
| E_design_70 | VBUS_J8 | 0.196 | 5.832 | 30.689 | 6.45 | 33.76 |
| E_design_70 | VBUS_J4 | 0.196 | 4.983 | 26.243 | 6.02 | 31.72 |
| E_design_70 | VBUS_J3 | 0.196 | 6.854 | 35.623 | 6.99 | 36.51 |
| E_design_70 | VBUS_J7 | 0.196 | 4.943 | 25.974 | 6.09 | 31.82 |
| E_design_70 | +3V3_A | 0.1816 | 0.551 | 3.342 | 1.0 | 5.89 |
| E_design_70 | +1V2_A | 0.334 | 0.268 | 1.017 | 0.42 | 1.57 |
| E_design_70 | +1V2C_A | 0.1169 | 0.294 | 3.913 | 0.44 | 5.81 |
| E_design_70 | +3V3_B | 0.1816 | 0.75 | 4.618 | 1.08 | 6.69 |
| E_design_70 | +1V2_B | 0.334 | 0.233 | 1.031 | 0.38 | 1.7 |
| E_design_70 | +1V2C_B | 0.1169 | 0.298 | 3.935 | 0.44 | 5.81 |
| E_design_70 | +5V_A | 0.9153 | 4.637 | 10.287 | 5.69 | 13.01 |
| E_design_70 | +5V_B | 0.9153 | 4.776 | 10.243 | 5.73 | 11.46 |
| E_design_70 | +5V_IN | 1.8306 | 12.452 | 10.731 | 17.43 | 13.97 |
| E_design_70 | GND | 1.8306 | 1.866 | 1.197 | 2.75 | 1.78 |
| E_design_70_coarse | VBUS_J5 | 0.196 | 4.138 | 21.243 | 4.83 | 25.49 |
| E_design_70_coarse | VBUS_J6 | 0.196 | 6.271 | 32.126 | 6.77 | 35.44 |
| E_design_70_coarse | VBUS_J8 | 0.196 | 5.858 | 30.013 | 6.45 | 33.76 |
| E_design_70_coarse | VBUS_J4 | 0.196 | 4.893 | 25.988 | 6.02 | 31.72 |
| E_design_70_coarse | VBUS_J3 | 0.196 | 6.972 | 35.895 | 6.99 | 36.51 |
| E_design_70_coarse | VBUS_J7 | 0.196 | 4.591 | 23.926 | 6.09 | 31.82 |
| E_design_70_coarse | +3V3_A | 0.1816 | 0.22 | 1.34 | 1.0 | 5.89 |
| E_design_70_coarse | +1V2_A | 0.334 | 0.246 | 0.944 | 0.42 | 1.57 |
| E_design_70_coarse | +1V2C_A | 0.1169 | 0.23 | 3.277 | 0.44 | 5.81 |
| E_design_70_coarse | +3V3_B | 0.1816 | 0.193 | 1.646 | 1.08 | 6.69 |
| E_design_70_coarse | +1V2_B | 0.334 | 0.21 | 0.87 | 0.38 | 1.7 |
| E_design_70_coarse | +1V2C_B | 0.1169 | 0.229 | 3.244 | 0.44 | 5.81 |
| E_design_70_coarse | +5V_A | 0.9153 | 3.816 | 7.361 | 5.69 | 13.01 |
| E_design_70_coarse | +5V_B | 0.9153 | 4.408 | 9.996 | 5.73 | 11.46 |
| E_design_70_coarse | +5V_IN | 1.8306 | 12.244 | 10.581 | 17.43 | 13.97 |
| E_design_70_coarse | GND | 1.8306 | 1.954 | 1.232 | 2.75 | 1.78 |
| old_E_usb900_70_coarse | VBUS_J6 | 0.9 | 140.104 | 156.273 | 142.8 | 162.76 |
| old_E_usb900_70_coarse | VBUS_J7 | 0.9 | 113.485 | 127.137 | 128.48 | 146.11 |
| old_E_usb900_70_coarse | VBUS_J8 | 0.9 | 131.71 | 147.675 | 136.01 | 155.04 |
| old_E_usb900_70_coarse | VBUS_J5 | 0.9 | 85.896 | 96.349 | 101.91 | 117.07 |
| old_E_usb900_70_coarse | VBUS_J3 | 0.9 | 139.807 | 156.157 | 147.32 | 167.63 |
| old_E_usb900_70_coarse | VBUS_J4 | 0.9 | 117.428 | 133.399 | 127.01 | 145.66 |
| old_E_usb900_70_coarse | +3V3_A | 0.1816 | 0.268 | 1.645 | 1.0 | 5.89 |
| old_E_usb900_70_coarse | +1V2_A | 0.334 | 0.273 | 1.046 | 0.42 | 1.57 |
| old_E_usb900_70_coarse | +1V2C_A | 0.1169 | 0.283 | 3.98 | 0.44 | 5.81 |
| old_E_usb900_70_coarse | +3V3_B | 0.1816 | 0.207 | 1.338 | 1.08 | 6.69 |
| old_E_usb900_70_coarse | +1V2_B | 0.334 | 0.23 | 0.938 | 0.38 | 1.7 |
| old_E_usb900_70_coarse | +1V2C_B | 0.1169 | 0.296 | 4.059 | 0.44 | 5.81 |
| old_E_usb900_70_coarse | +5V_B | 3.0273 | 79.485 | 43.919 | 96.46 | 49.11 |
| old_E_usb900_70_coarse | +5V_A | 3.0273 | 61.271 | 30.286 | 79.94 | 36.16 |
| old_E_usb900_70_coarse | +5V_IN | 6.0546 | 138.967 | 36.07 | 190.68 | 46.21 |
| old_E_usb900_70_coarse | GND | 6.0546 | 25.121 | 4.696 | 34.63 | 6.5 |
| old_E_design_70_coarse | VBUS_J6 | 0.196 | 6.522 | 33.406 | 6.77 | 35.44 |
| old_E_design_70_coarse | VBUS_J7 | 0.196 | 5.287 | 27.195 | 6.09 | 31.82 |
| old_E_design_70_coarse | VBUS_J8 | 0.196 | 6.095 | 31.379 | 6.45 | 33.76 |
| old_E_design_70_coarse | VBUS_J5 | 0.196 | 4.011 | 20.658 | 4.83 | 25.49 |
| old_E_design_70_coarse | VBUS_J3 | 0.196 | 6.533 | 33.506 | 6.99 | 36.51 |
| old_E_design_70_coarse | VBUS_J4 | 0.196 | 5.484 | 28.602 | 6.02 | 31.72 |
| old_E_design_70_coarse | +3V3_A | 0.1816 | 0.266 | 1.634 | 1.0 | 5.89 |
| old_E_design_70_coarse | +1V2_A | 0.334 | 0.27 | 1.035 | 0.42 | 1.57 |
| old_E_design_70_coarse | +1V2C_A | 0.1169 | 0.282 | 3.962 | 0.44 | 5.81 |
| old_E_design_70_coarse | +3V3_B | 0.1816 | 0.206 | 1.331 | 1.08 | 6.69 |
| old_E_design_70_coarse | +1V2_B | 0.334 | 0.228 | 0.932 | 0.38 | 1.7 |
| old_E_design_70_coarse | +1V2C_B | 0.1169 | 0.295 | 4.039 | 0.44 | 5.81 |
| old_E_design_70_coarse | +5V_B | 0.9153 | 4.422 | 9.963 | 5.73 | 11.46 |
| old_E_design_70_coarse | +5V_A | 0.9153 | 3.864 | 7.323 | 5.69 | 13.01 |
| old_E_design_70_coarse | +5V_IN | 1.8306 | 12.314 | 10.645 | 17.43 | 13.97 |
| old_E_design_70_coarse | GND | 1.8306 | 1.906 | 1.246 | 2.75 | 1.78 |

### Mesh study (thermal only, design load, plate +70 C, k x0.5)

| case | mesh | grid | cells | hub rise max K | hub rise mean K | T board max C | energy closure | solver s |
|---|---|---|---|---|---|---|---|---|
| m_design_70_coarse | coarse | [166, 172, 15] | 428280 | 18.94 | 16.88 | 88.94 | 2.6e-12 | 4.2 |
| m_design_70_base | base | [332, 344, 15] | 1713120 | 20.24 | 18.91 | 90.24 | -2.2e-11 | 28.3 |
| m_design_70_fine | fine | [396, 472, 15] | 2803680 | 26.73 | 25.49 | 96.73 | 2.1e-11 | 351.7 |
| m_design_70_base_nz2 | base_nz2 | [332, 344, 22] | 2512576 | 20.22 | 18.89 | 90.22 | -2.5e-11 | 31.7 |
| m_design_70_xfine | xfine | [412, 504, 15] | 3114720 | 39.81 | 38.92 | 109.81 | 6.2e-12 | 401.9 |

### Cross-check against the repo finite-volume model (superseded board 23ebad30, Rogers stackup, conduction only)

| load | k scale | openfoam case | openfoam hub rise max K | openfoam hub rise mean K | openfoam heat W | repo fv hub rise max K | repo fv hub rise mean K | repo fv heat W | mean rise difference pct | max rise difference pct |
|---|---|---|---|---|---|---|---|---|---|---|
| design | 0.5 | old_X_design_70_base_k05 | 19.85 | 18.44 | 3.173 | 22.46 | 21.36 | 3.246 | -13.7 | -11.6 |
| design | 1.0 | old_X_design_70_base_k1 | 11.21 | 10.48 | 3.173 | 12.61 | 12.04 | 3.246 | -13.0 | -11.1 |
| typical | 0.5 | old_X_typical_70_base_k05 | 12.76 | 11.85 | 1.891 | 14.45 | 13.75 | 1.951 | -13.8 | -11.7 |

### Superseded routing against the board of record (coarse mesh, coupled)

| case | old board(23ebad30,Rogers) | board of record(r3+370HR) | hub rise old K | hub rise new K | joule old W | joule new W | Tmax old C | Tmax new C | worst vbus copper drop old mV | worst vbus copper drop new mV | vbus drop change pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E_design_70_coarse | 23ebad302b6b | 20a020b4e39c | 18.85 | 18.97 | 0.058 | 0.0565 | 88.85 | 88.97 | 33.506 | 35.895 | 7.1 |
| E_usb900_70_coarse | 23ebad302b6b | 20a020b4e39c | 20.09 | 20.4 | 1.0348 | 1.0108 | 105.76 | 113.52 | 156.273 | 168.032 | 7.5 |

### Plate and sink balance (strap 0.35 W/K, parasitic 0.0841 W/K from thermal-mech)

| case | board heat W | hub rise max K | plate limited by | plate max C | sink max C at external 125C | plate rise over sink K at external 125C | plate rise over sink K board heat only |
|---|---|---|---|---|---|---|---|
| a_typical_70 | 1.95 | 12.99 | HX3 hub U2 rise 13.0 K rated 85 C | 62.0 | 41.3 | 20.7 | 5.6 |
| a_design_70 | 3.232 | 20.18 | HX3 hub U2 rise 20.2 K rated 85 C | 54.8 | 28.7 | 26.1 | 9.2 |
| a_design_70_k1 | 3.232 | 11.43 | HX3 hub U2 rise 11.4 K rated 85 C | 63.6 | 39.6 | 24.0 | 9.2 |
| c_design_70_condonly | 3.232 | 20.27 | HX3 hub U2 rise 20.3 K rated 85 C | 54.7 | 28.6 | 26.1 | 9.2 |
| c_usb900_5V_70 | 6.177 | 21.64 | Micro-Fit header J9 rise 47.5 K rated 105 C | 47.5 | 11.3 | 36.3 | 17.6 |
| c_usb900_12V_70 | 9.172 | 23.61 | TVS D9 rise 131.1 K rated 150 C | 8.9 | -45.2 | 54.1 | 26.2 |
| c_usb900_12V_70_ped | 9.172 | 22.3 | Micro-Fit header J9 rise 47.2 K rated 105 C | 47.8 | 3.1 | 44.7 | 26.2 |
| c_design_12V_70 | 4.217 | 20.5 | HX3 hub U1 rise 20.5 K rated 85 C | 54.5 | 25.5 | 29.0 | 12.0 |
| c_design_12V_70_ped | 4.217 | 20.19 | HX3 hub U2 rise 20.2 K rated 85 C | 54.8 | 25.9 | 28.9 | 12.0 |
| r_rogers_design_70 | 3.232 | 19.4 | HX3 hub U2 rise 19.4 K rated 85 C | 55.6 | 29.7 | 25.9 | 9.2 |
| r_rogers_design_70_k1 | 3.232 | 11.0 | HX3 hub U2 rise 11.0 K rated 85 C | 64.0 | 40.1 | 23.9 | 9.2 |

### Heat-sink view: parts rated below +125 C

| part family | qty | refs | rated min C | rated max C | P W design | rise over plate K vacuum k0.5 | rise over plate K vacuum k1.0 | rise over plate K EARTHLAB air k0.5 | rise over plate K vacuum 900mA 12V k0.5 | max plate C vacuum zero margin | max plate C vacuum 10K margin | max plate C EARTHLAB zero margin | effective part to plate resistance as modelled | resistance needed for plate 85C | resistance needed for plate 105C | resistance needed for plate 125C |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| USB mux | 8 | UM1 UM2 UM3 UM4 UM5 UM6 UM7 UM8 | -40 | 85 | 0.065 | 12.8 | 7.4 | 8.7 | 22.9 | 72.2 | 62.2 | 76.3 | n/a (heated mainly by neighbours and copper) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) |
| USB-C receptacle (Molex 105450-0101) | 8 | J1 J2 J3 J4 J5 J6 J7 J8 | -30 | 85 | 0.001 | 10.3 | 6.2 | 5.6 | 21.7 | 74.7 | 64.7 | 79.4 | n/a (heated mainly by neighbours and copper) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) |
| HX3 hub | 2 | U1 U2 | -40 | 85 | 1.0 | 20.2 | 11.4 | 19.9 | 23.6 | 64.8 | 54.8 | 65.1 | 20.2 K/W | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) |
| Micro-Fit header | 3 | J10 J11 J9 | -40 | 105 | 0.05 | 8.6 | 5.3 | 4.9 | 81.5 | 96.4 | 86.4 | 100.1 | n/a (heated mainly by neighbours and copper) | self-heating negligible; needs neighbours' heat kept away | IMPOSSIBLE (plate at or above the rating: no heat sink can help) | IMPOSSIBLE (plate at or above the rating: no heat sink can help) |

### Hand network bracket for one hub (K/W, nominal conductivity)

```
{
 "thermal_holes": 16,
 "drill_mm": [
  0.3
 ],
 "G_barrels_W_K": 0.07,
 "R_upper_K_W_no_spreading_EPAD_column": 40.4,
 "R_lower_K_W_full_spreading_to_18mm_pedestal": 8.89,
 "openfoam_K_W_k1": 10.8,
 "note": "openfoam figure includes ~1.2 W of neighbouring heat, so it is an upper estimate of the single-hub resistance",
 "inside_bracket": true
}
{
 "note": "5 mm 6061 floor, k 167 W/m/K: radial spreading resistance from an 18 mm pedestal to ~80 mm, ln(b/a)/(2 pi k t)",
 "R_K_W": 0.393
}
```
