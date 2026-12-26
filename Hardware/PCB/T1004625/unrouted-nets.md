# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)

DRC: 0 violations, **35 unconnected items** on 35 of 331 nets (bc3d4b9: 141 on 114). Every one is listed here. The board cannot work until they are routed.

| Class | Nets | Items |
|---|---|---|
| Control, strap, CC, crystal, shield, sync | 4 | 4 |
| Power and ground | 4 | 4 |
| SuperSpeed | 20 | 20 |
| USB 2.0 D+/D- | 7 | 7 |

## Control, strap, CC, crystal, shield, sync

`STRAP_A_D3` (1), `STRAP_A_F4` (1), `STRAP_B_E4` (1), `STRAP_B_F4` (1)

## Power and ground

`+3V3SS_A` (1), `+5V_A` (1), `GND` (1), `VBUS_DS_B` (1)

## SuperSpeed

`DS5_HTX_N` (1), `DS5_HTX_P` (1), `DS7_HTX_N` (1), `DS7_HTX_P` (1), `DS8_HTX_N` (1), `DS8_HTX_P` (1), `J1_RX2_N` (1), `J2_RX2_N` (1), `J3_RX2_N` (1), `J4_RX2_N` (1), `J4_RX2_P` (1), `J5_RX2_N` (1), `J6_RX2_N` (1), `J6_RX2_P` (1), `J7_RX2_N` (1), `J7_RX2_P` (1), `J8_RX2_N` (1), `J8_RX2_P` (1), `USB_HTX_N` (1), `USB_HTX_P` (1)

## USB 2.0 D+/D-

`DS4_DM` (1), `DS4_DP` (1), `DS5_DP` (1), `DS8_DM` (1), `DS8_DP` (1), `USB_DM` (1), `USB_DP` (1)

Reason: the scripted router found no legal path without overlapping other copper; most are in or next to the two 0.5 mm BGA via fields (10 x 10 balls, 0.4 mm through vias, all layers blocked at every via) and in the receptacle-to-mux strips. They need interactive routing, a finer (HDI) via rule agreed with a fabricator, or placement changes.

## Vias added for return current and heat

Ground return vias beside SuperSpeed signal vias: 0 added, 19 with no room.

## Intra-pair length skew (budget 0.12 mm, AN91378 p.16)

SuperSpeed: 52 of 64 connected, 4 over 0.12 mm; USB2: 4 of 8 connected, 2 over 0.12 mm (`tools/verify_netlist.py`, pad to pad, shortest copper path). Serpentines were added to the shorter leg where there was room; open pairs are not listed here.

| Pair | Skew (mm) |
|---|---|
| DS6_HRX | 1.498 |
| DS3_HTX | 1.059 |
| DS6_USB2 | 0.873 |
| DS3_USB2 | 0.793 |
| J7_TX2 | 0.745 |
| J4_TX2 | 0.683 |
