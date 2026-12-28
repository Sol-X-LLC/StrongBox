# Crosstalk, every same-layer couple of 1 mm or more

Board `266763e3...`. Same method and solver as `sim/openems/rogers-R4/scripts/nets_r4.py` with the minimum run length lowered from
3.0 mm to 1.0 mm (2D, CALCULATED, both pairs at target geometry). 47 couples, 0 fail against -34 dB. The -34 dB limit is a
working limit without a sourced value. `listed` = already in the committed 3 mm table. Identical on board 49fd5eef.

| Pair A | Pair B | Layer | Parallel mm | Min gap mm | Judged dB | Listed |
|---|---|---|---|---|---|---|
| DS8_HRX | DS8_HTX | F.Cu | 19.1 | 0.33 | -37.3 | yes |
| DS5_HRX | DS5_HTX | F.Cu | 42.7 | 0.326 | -38.0 | yes |
| DS3 | DS3_HRX | In2.Cu | 32.3 | 0.273 | -39.0 | yes |
| DS4 | DS5 | In2.Cu | 48.7 | 0.102 | -40.0 | yes |
| DS6_HTX | DS7 | In2.Cu | 1.5 | 0.097 | -41.5 | no |
| J1_RX2 | J1_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J2_RX2 | J2_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J3_RX2 | J3_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J4_RX2 | J4_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J5_RX2 | J5_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J6_RX2 | J6_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J7_RX2 | J7_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J8_RX2 | J8_TX1_M | F.Cu | 1.8 | 0.15 | -42.3 | no |
| J4_RX2 | J4_TX2 | F.Cu | 2.9 | 0.2 | -43.7 | no |
| DS4 | DS4_HRX | In2.Cu | 29.6 | 0.222 | -43.8 | yes |
| J1_RX2 | J1_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J2_RX2 | J2_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J3_RX2 | J3_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J4_RX2 | J4_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J5_RX2 | J5_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J6_RX2 | J6_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J7_RX2 | J7_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| J8_RX2 | J8_TX2_M | F.Cu | 1.6 | 0.15 | -43.9 | no |
| DS7_HRX | DS8_HTX | F.Cu | 9.4 | 0.644 | -44.0 | yes |
| J2_RX2 | J2_TX2 | F.Cu | 2.6 | 0.2 | -45.0 | no |
| J1_RX2 | J1_TX2 | F.Cu | 3.2 | 0.253 | -45.1 | yes |
| J7_RX2 | J7_TX2 | F.Cu | 2.9 | 0.265 | -46.0 | no |
| J8_RX2 | J8_TX2 | F.Cu | 2.6 | 0.265 | -46.6 | no |
| J5_RX2 | J5_TX2 | F.Cu | 2.7 | 0.265 | -47.2 | no |
| J6_RX2 | J6_TX2 | F.Cu | 1.9 | 0.265 | -47.5 | no |
| J3_RX2 | J3_TX2 | F.Cu | 1.7 | 0.265 | -48.9 | no |
| J1_RX2 | J1_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J2_RX2 | J2_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J3_RX2 | J3_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J4_RX2 | J4_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J5_RX2 | J5_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J6_RX2 | J6_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J7_RX2 | J7_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| J8_RX2 | J8_TX1 | F.Cu | 1.2 | 0.31 | -50.7 | no |
| DS7 | DS8 | In2.Cu | 2.1 | 0.191 | -57.6 | no |
| J5_RX1 | J5_TX1 | F.Cu | 1.5 | 0.625 | -58.2 | no |
| USA_HRX | USA_HTX | F.Cu | 1.5 | 0.66 | -59.0 | no |
| DS6_HRX | DS6_HTX | F.Cu | 1.4 | 0.66 | -59.8 | no |
| USB_HRX | USB_HTX | F.Cu | 1.1 | 0.66 | -61.7 | no |
| DS7_HRX | DS7_HTX | F.Cu | 1.1 | 0.66 | -62.5 | no |
| DS4_HTX | DS5_HTX | F.Cu | 1.3 | 0.43 | -66.7 | no |
| DS7 | DS7_HTX | In2.Cu | 1.3 | 0.242 | -76.6 | no |
