# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: 0 violations, **69 unconnected items** on 54 of 331 nets (previous commit: 141 on 114). Every one is listed here. The board cannot work until they are routed.

| Class | Nets | Items |
|---|---|---|
| Control, strap, CC, crystal, shield, sync | 16 | 31 |
| Power and ground | 4 | 4 |
| SuperSpeed | 26 | 26 |
| USB 2.0 D+/D- | 8 | 8 |

## Control, strap, CC, crystal, shield, sync

`J1_SHIELD` (3), `J2_SHIELD` (3), `J3_SHIELD` (3), `J4_SHIELD` (3), `J5_SHIELD` (3), `J6_SHIELD` (3), `J7_SHIELD` (3), `J8_SHIELD` (2), `RREF_USB2_B` (1), `STRAP_A_D2` (1), `STRAP_A_F4` (1), `STRAP_B_D3` (1), `STRAP_B_F4` (1), `XTL_IN_A` (1), `XTL_IN_B` (1), `XTL_OUT_B` (1)

## Power and ground

`+5V_A` (1), `GND` (1), `VBUS_DS_B` (1), `VBUS_US_SNS_A` (1)

## SuperSpeed

`DS3_HTX_N` (1), `DS3_HTX_P` (1), `DS4_HTX_N` (1), `DS4_HTX_P` (1), `DS5_HTX_N` (1), `DS5_HTX_P` (1), `DS6_HRX_N` (1), `DS6_HRX_P` (1), `DS8_HTX_N` (1), `DS8_HTX_P` (1), `J1_RX2_N` (1), `J1_RX2_P` (1), `J2_RX2_N` (1), `J2_RX2_P` (1), `J3_RX2_N` (1), `J3_RX2_P` (1), `J4_RX2_N` (1), `J4_RX2_P` (1), `J5_RX2_N` (1), `J5_RX2_P` (1), `J6_RX2_N` (1), `J6_RX2_P` (1), `J7_RX2_N` (1), `J7_RX2_P` (1), `J8_RX2_N` (1), `J8_RX2_P` (1)

## USB 2.0 D+/D-

`DS4_DM` (1), `DS4_DP` (1), `DS5_DM` (1), `DS5_DP` (1), `DS8_DM` (1), `DS8_DP` (1), `USB_DM` (1), `USB_DP` (1)

Reason: the scripted router found no legal path without overlapping other copper; most are in or next to the two 0.5 mm BGA via fields (10 x 10 balls, 0.4 mm through vias, all layers blocked at every via) and in the receptacle-to-mux strips. They need interactive routing, a finer (HDI) via rule agreed with a fabricator, or placement changes.

## Intra-pair length skew (budget 0.12 mm, AN91378 p.16)

SuperSpeed: 51 of 64 connected, 29 over 0.12 mm; USB2: 4 of 8 connected, 4 over 0.12 mm (`tools/verify_netlist.py`, pad to pad, shortest copper path). Skew tuning is not finished.

| Pair | Skew (mm) |
|---|---|
| DS7_HTX | 1.714 |
| USA_HTX | 1.615 |
| DS3_USB2 | 1.316 |
| J3_TX2 | 1.046 |
| J5_TX2 | 1.046 |
| J1_TX2 | 0.828 |
| J2_TX2 | 0.828 |
| J4_TX2 | 0.828 |
| J7_TX2 | 0.712 |
| J6_TX2 | 0.57 |
| J8_TX2 | 0.528 |
| DS6_HTX | 0.456 |
| J1_RX1 | 0.439 |
| J2_RX1 | 0.439 |
| J7_RX1 | 0.439 |
| J8_RX1 | 0.439 |
| USA_USB2 | 0.423 |
| DS7_USB2 | 0.414 |
| J5_RX1 | 0.373 |
| J6_RX1 | 0.373 |
| J3_RX1 | 0.356 |
| J4_RX1 | 0.356 |
| J1_TX1 | 0.249 |
| J2_TX1 | 0.249 |
| DS6_USB2 | 0.242 |
| J1_TX2_M | 0.124 |
| J2_TX2_M | 0.124 |
| J3_TX2_M | 0.124 |
| J4_TX2_M | 0.124 |
| J5_TX2_M | 0.124 |
| J6_TX2_M | 0.124 |
| J7_TX2_M | 0.124 |
| J8_TX2_M | 0.124 |
