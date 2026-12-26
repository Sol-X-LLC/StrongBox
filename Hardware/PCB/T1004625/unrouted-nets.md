# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: 0 violations, 141 unconnected items on 114 of 331 nets. Every one is listed here. The board cannot work until they are routed.

## SuperSpeed pairs not routed (32 of 64): 64 items

Reason: the scripted coupled-pair router (two outer layers, vias only at pair ends) found no path that keeps the two legs clear of each other and of earlier pairs. They were withheld from Freerouting so that none runs as an uncontrolled single trace. They need interactive routing or placement changes.

`DS4_HTX`, `DS7_HTX`, `DS5_HRX`, `DS8_HRX`, `DS5_HTX`, `DS8_HTX`, `DS3_HTX`, `DS6_HTX`, `J1_TX2`, `J2_TX2`, `J4_TX2`, `J5_TX2`, `J3_TX2`, `J6_TX2`, `J7_TX2`, `J8_TX2`, `J3_RX1`, `J4_RX1`, `J5_RX1`, `J6_RX1`, `J7_RX1`, `J8_RX1`, `J1_RX1`, `J2_RX1`, `J6_RX2`, `J7_RX2`, `J8_RX2`, `J2_RX2`, `J3_RX2`, `J4_RX2`, `J5_RX2`, `J1_RX2`

## SuperSpeed pairs routed (32)

Intra-pair budget 0.12 mm (AN91378 p.16). Pairs over budget need tuning.

| Pair | Layer | Length P/N (mm) | Skew (mm) | Within budget |
|---|---|---|---|---|
| USA_HRX | F.Cu | 51.11 / 51.11 | 0.0 | yes |
| USB_HRX | F.Cu | 51.11 / 51.11 | 0.0 | yes |
| DS3_HRX | F.Cu | 67.53 / 67.53 | 0.0 | yes |
| DS6_HRX | F.Cu | 67.53 / 67.53 | 0.0 | yes |
| USA_HTX | B.Cu | 48.873 / 48.873 | 0.0 | yes |
| USB_HTX | B.Cu | 48.873 / 48.873 | 0.0 | yes |
| DS4_HRX | B.Cu | 59.08 / 59.08 | 0.0 | yes |
| DS7_HRX | B.Cu | 59.08 / 59.08 | 0.0 | yes |
| J1_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J2_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J3_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J4_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J5_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J6_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J7_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J8_TX1_M | B.Cu | 6.743 / 7.054 | 0.311 | NO |
| J2_TX2_M | B.Cu | 15.029 / 12.831 | 2.198 | NO |
| J1_TX2_M | B.Cu | 15.029 / 12.831 | 2.198 | NO |
| J6_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J7_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J8_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J4_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J5_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J3_TX2_M | F.Cu | 2.737 / 2.737 | 0.0 | yes |
| J1_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J2_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J3_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J4_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J5_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J6_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J7_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |
| J8_TX1 | B.Cu | 13.355 / 14.435 | 1.081 | NO |

## USB 2.0 D+/D-: 8 nets, 9 items

Freerouting could not complete them; no 90 ohm check was made on the routed USB 2.0 traces.

`DS3_DM` (1), `DS4_DM` (1), `DS4_DP` (2), `DS5_DP` (1), `DS6_DM` (1), `DS7_DP` (1), `DS8_DM` (1), `USB_DP` (1)

## Power rails: 9 nets, 33 items

Freerouting left gaps (pads with no escape via next to the BGA, mux or switch).

`+1V2C_A` (4), `+1V2C_B` (4), `+3V3SS_A` (1), `+3V3SS_B` (1), `+5V_A` (10), `+5V_B` (9), `VBUS_DS_A` (1), `VBUS_DS_B` (1), `VBUS_J7` (2)

## Control, strap, CC, crystal, sync and other signals: 33 nets, 35 items

Freerouting stopped at its 35 minute limit with these open.

`CAM1_STROBE` (1), `DS3_OVRCURR_N` (2), `DS3_PWREN_N` (1), `DS4_PWREN_N` (1), `DS6_OVRCURR_N` (1), `DS7_ILIM` (1), `DS7_PWREN_N` (1), `DS8_ILIM` (1), `DS8_OVRCURR_N` (1), `J1_CC1` (1), `J1_VBUSDET` (1), `J8_ID_N` (2), `RESET_A_N` (1), `RESET_B_N` (1), `RREF_SS_A` (1), `RREF_SS_B` (1), `RREF_USB2_A` (1), `RREF_USB2_B` (1), `STRAP_A_B9` (1), `STRAP_A_C3` (1), `STRAP_A_D3` (1), `STRAP_A_E3` (1), `STRAP_A_G4` (1), `STRAP_A_G5` (1), `STRAP_A_J5` (1), `STRAP_B_C3` (1), `STRAP_B_D2` (1), `STRAP_B_D3` (1), `STRAP_B_E3` (1), `STRAP_B_G4` (1), `STRAP_B_G5` (1), `STRAP_B_J5` (1), `STRAP_B_K6` (1)
