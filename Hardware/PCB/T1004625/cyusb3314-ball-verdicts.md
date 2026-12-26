# CYUSB3314-BVXI ball-by-ball verdicts

Source: Infineon 001-73643 Rev *U (2024-09-20), Figure 13 (p.19) and Table 4 (p.20-23); package Figure 20 (p.40). Details and URLs: cyusb3314-datasheet-notes.md.

**Procurement risk:** the current Rev *W (2026-08-13) removes CYUSB3314-BVXI and the 100-ball BGA (revision history p.48-49). Get written status before buying.

Net names use the board connector number: hub A serves J3-J5 (nets DS3..DS5), hub B J6-J8 (DS6..DS8).

Old generator (commit e056898): 24 numbered pins plus a non-existent 3x3 mm centre pad, 0.35 mm pads on a 0.55 x 1.6 mm grid. No ball designator matched, so every ball's previous verdict is MISMATCH; the columns below are the corrected state (U1; U2 is identical).

| Ball | Datasheet name | Type | Power domain | Net on U1 | Required handling | Verdict |
|---|---|---|---|---|---|---|
| A1 | DS3_PWREN/DS3_CDP_EN | bidirectional | VDD_IO | DS5_PWREN_N | 10k pull-up to VDD_IO; to DS3 power-switch EN# (active LOW). Tristate when port disabled | fixed |
| A2 | DS4_DM | bidirectional | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| A3 | DS4_DP | bidirectional | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| A4 | AVDD33 | power_in | AVDD33 USB2 PHY | +3V3_A | +3V3. Per ball 10nF + 0.1uF; group 1uF + 10uF | fixed |
| A5 | DS2_DM | bidirectional | USB2 | DS4_DM | DS2 D- | fixed |
| A6 | DS2_DP | bidirectional | USB2 | DS4_DP | DS2 D+ | fixed |
| A7 | AVDD33 | power_in | AVDD33 USB2 PHY | +3V3_A | +3V3. Per ball 10nF + 0.1uF; group 1uF + 10uF | fixed |
| A8 | US_DM | bidirectional | USB2 | USA_DM | Upstream D- (direct) | fixed |
| A9 | US_DP | bidirectional | USB2 | USA_DP | Upstream D+ (direct, no series parts) | fixed |
| A10 | AVDD12 | power_in | AVDD12 XTAL | +1V2_A | +1V2 (unfiltered side of core ferrite). Ball cap 10nF + 0.1uF; group 1uF | fixed |
| B1 | DS2_OVRCURR | input | VDD_IO | DS4_OVRCURR_N | 10k pull-up to VDD_IO; to DS2 power-switch open-drain FAULT# (active LOW) | fixed |
| B2 | DS2_PWREN/DS2_CDP_EN | bidirectional | VDD_IO | DS4_PWREN_N | 10k pull-up to VDD_IO; to DS2 power-switch EN# (active LOW). Tristate when port disabled | fixed |
| B3 | DS3_AMBER/VID_SEL[2] | bidirectional | VDD_IO | no connect | No connect (floating VID group = invalid, default Cypress VID kept) | fixed |
| B4 | VDD_IO | power_in | VDD_IO | +3V3_A | +3V3. 10uF + 0.1uF + 10nF for group; recommend 0.1uF per ball | fixed |
| B5 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| B6 | AVDD33 | power_in | AVDD33 USB2 PHY | +3V3_A | +3V3. Per ball 10nF + 0.1uF; group 1uF + 10uF | fixed |
| B7 | DS3_OVRCURR | input | VDD_IO | DS5_OVRCURR_N | 10k pull-up to VDD_IO; to DS3 power-switch open-drain FAULT# (active LOW) | fixed |
| B8 | DS3_GREEN/VID_SEL[1] | bidirectional | VDD_IO | no connect | No connect (floating VID group = invalid, default Cypress VID kept) | fixed |
| B9 | DS3_LED_SS/PIN_STRAP | bidirectional | VDD_IO | STRAP_A_B9 | 10k pull-up to VDD_IO (enables pin-strap mode) | fixed |
| B10 | DVDD12 | power_in | DVDD12 SS TX | +1V2_A | +1V2. Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| C1 | US_TXM | output | SS 5Gbps | USA_HTX_N | 0.1uF series cap near hub, then to host/connector SSRX- | fixed |
| C2 | DS1_AMBER/ACA_DOCK | bidirectional | VDD_IO | STRAP_A_C2 | Strap 0: 10k to GND (ACA-Dock disabled) | fixed |
| C3 | DS2_LED_SS/PWR_EN_SEL | bidirectional | VDD_IO | STRAP_A_C3 | Strap 0: 10k to GND (individual power switching) | fixed |
| C4 | DS3_DP | bidirectional | USB2 | DS5_DP | DS3 D+ | fixed |
| C5 | DS3_DM | bidirectional | USB2 | DS5_DM | DS3 D- | fixed |
| C6 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| C7 | DS1_DP | bidirectional | USB2 | DS3_DP | DS1 D+ | fixed |
| C8 | DS1_DM | bidirectional | USB2 | DS3_DM | DS1 D- | fixed |
| C9 | AVDD12 | power_in | AVDD12 SS RX | +1V2_A | +1V2 (unfiltered side of core ferrite). Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| C10 | DS1_RXM | input | SS 5Gbps | DS3_HRX_N | DS1 SSRX- (direct) | fixed |
| D1 | US_TXP | output | SS 5Gbps | USA_HTX_P | 0.1uF series cap near hub, then to host/connector SSRX+ | fixed |
| D2 | DS1_LED_SS/PORT_DISABLE[1] | bidirectional | VDD_IO | STRAP_A_D2 | Strap 0: 10k to GND | fixed |
| D3 | DS1_GREEN/PORT_DISABLE[0] | bidirectional | VDD_IO | STRAP_A_D3 | Strap 1: 10k to VDD_IO (PORT_DISABLE[1:0]=01: DS1-DS3 active) | fixed |
| D4 | DVDD12 | power_in | DVDD12 core | +1V2C_A | +1V2_CORE (+1V2 through BLM21PG221SN1D). Per ball 10nF + 0.1uF; group (with H3) 1uF + 10uF | fixed |
| D5 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| D6 | DVDD12 | power_in | DVDD12 core | +1V2C_A | +1V2_CORE (+1V2 through BLM21PG221SN1D). Per ball 10nF + 0.1uF; group (with H3) 1uF + 10uF | fixed |
| D7 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| D8 | DVDD12 | power_in | DVDD12 core | +1V2C_A | +1V2_CORE (+1V2 through BLM21PG221SN1D). Per ball 10nF + 0.1uF; group (with H3) 1uF + 10uF | fixed |
| D9 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| D10 | DS1_RXP | input | SS 5Gbps | DS3_HRX_P | DS1 SSRX+ from device/connector (direct; far transmitter carries AC cap) | fixed |
| E1 | DVDD12 | power_in | DVDD12 SS TX | +1V2_A | +1V2. Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| E2 | RREF_USB2 | passive | analog | RREF_USB2_A | 6.04k 1% to GND, short path | fixed |
| E3 | DS2_GREEN/NON_REMOVABLE[1] | bidirectional | VDD_IO | STRAP_A_E3 | Strap 0: 10k to GND (00 = all ports removable; see REPORT if cameras are hard-wired) | fixed |
| E4 | DS2_AMBER/NON_REMOVABLE[0] | bidirectional | VDD_IO | STRAP_A_E4 | Strap 0: 10k to GND (00 = all ports removable; see REPORT if cameras are hard-wired) | fixed |
| E5 | XTL_IN | input | AVDD12 | XTL_IN_A | 26MHz crystal terminal; 10pF to GND (retune to crystal CL) | fixed |
| E6 | XTL_OUT | output | AVDD12 | XTL_OUT_A | 26MHz crystal terminal; 10pF to GND; no series resistor | fixed |
| E7 | VDD_IO | power_in | VDD_IO | +3V3_A | +3V3. 10uF + 0.1uF + 10nF for group; recommend 0.1uF per ball | fixed |
| E8 | DS1_TXM | output | SS 5Gbps | DS3_HTX_N | 0.1uF series cap near DS1 connector, then SSTX- | fixed |
| E9 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| E10 | DVDD12 | power_in | DVDD12 SS TX | +1V2_A | +1V2. Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| F1 | US_RXM | input | SS 5Gbps | USA_HRX_N | Upstream SS RX- from host TX- | fixed |
| F2 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| F3 | AVDD33 | power_in | AVDD33 SS PHY | +3V3SS_A | +3V3_SSPHY (+3V3 through BLM21PG221SN1D). 10nF + 0.1uF + 1uF + 10uF | fixed |
| F4 | MODE_SEL[1] | input | VDD_IO | STRAP_A_F4 | 10k pull-up to VDD_IO (internal ROM mode 11) | fixed |
| F5 | DVDD12 | power_in | DVDD12 core | +1V2C_A | +1V2_CORE (+1V2 through BLM21PG221SN1D). Per ball 10nF + 0.1uF; group (with H3) 1uF + 10uF | fixed |
| F6 | DS4_OVRCURR | input | VDD_IO | STRAP_A_F6 | 10k pull-up to VDD_IO (unused port; inactive level) | fixed |
| F7 | RESETN | input | VDD_IO | RESET_A_N | 10k to VDD_IO + 1.5uF to GND (15ms) | fixed |
| F8 | DS1_TXP | output | SS 5Gbps | DS3_HTX_P | 0.1uF series cap near DS1 connector, then SSTX+ | fixed |
| F9 | AVDD12 | power_in | AVDD12 SS RX | +1V2_A | +1V2 (unfiltered side of core ferrite). Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| F10 | DS2_RXP | input | SS 5Gbps | DS4_HRX_P | DS2 SSRX+ from device/connector (direct; far transmitter carries AC cap) | fixed |
| G1 | US_RXP | input | SS 5Gbps | USA_HRX_P | Upstream SS RX+ from host TX+ (AC cap is at the far transmitter) | fixed |
| G2 | VBUS_DS | power_in | 5V | VBUS_DS_A | Local +5V through 0R link (Apple charging enabled); fit alternate 0R to GND (not both) for BC1.2 compliance test | fixed |
| G3 | SUSPEND | bidirectional | VDD_IO | no connect | No connect (optional LED: series 330R to LED to GND) | fixed |
| G4 | RESERVED1 | input | VDD_IO | STRAP_A_G4 | 10k pull-up to VDD_IO (mandatory) | fixed |
| G5 | MODE_SEL[0] | input | VDD_IO | STRAP_A_G5 | 10k pull-up to VDD_IO (internal ROM mode 11) | fixed |
| G6 | VDD_IO | power_in | VDD_IO | +3V3_A | +3V3. 10uF + 0.1uF + 10nF for group; recommend 0.1uF per ball | fixed |
| G7 | DS4_PWREN/DS4_CDP_EN | bidirectional | VDD_IO | no connect | No connect (tristate on disabled port; floating leaves the CDP_EN strap group invalid = default) | fixed |
| G8 | I2C_DATA | bidirectional | VDD_IO | no connect | No connect in internal ROM mode (optional DNP pull-up/test point) | fixed |
| G9 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| G10 | DS2_RXM | input | SS 5Gbps | DS4_HRX_N | DS2 SSRX- (direct) | fixed |
| H1 | AVDD12 | power_in | AVDD12 SS RX | +1V2_A | +1V2 (unfiltered side of core ferrite). Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| H2 | VBUS_US | power_in | VBUS sense | VBUS_US_SNS_A | Midpoint of 10k (to upstream connector VBUS) / 10k (to GND) divider; 1uF on connector VBUS. Never tie to local 5V on CYUSB3314 | fixed |
| H3 | VDD_EFUSE | power_in | VDD_EFUSE | +1V2C_A | +1V2_CORE (1.2V normal operation; 2.5V only for factory eFuse programming) | fixed |
| H4 | DS4_LED_SS | bidirectional | VDD_IO | STRAP_A_H4 | 10k pull-up to VDD_IO (mandatory when LED not used) | fixed |
| H5 | RREF_SS | passive | analog | RREF_SS_A | 200R 1% to GND, short path | fixed |
| H6 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| H7 | DS2_TXM | output | SS 5Gbps | DS4_HTX_N | 0.1uF series cap near DS2 connector, then SSTX- | fixed |
| H8 | DS2_TXP | output | SS 5Gbps | DS4_HTX_P | 0.1uF series cap near DS2 connector, then SSTX+ | fixed |
| H9 | DS4_GREEN/VID_SEL[0] | bidirectional | VDD_IO | no connect | No connect (floating VID group = invalid, default Cypress VID kept) | fixed |
| H10 | AVDD12 | power_in | AVDD12 SS RX | +1V2_A | +1V2 (unfiltered side of core ferrite). Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| J1 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| J2 | AVDD12 | power_in | AVDD12 SS RX | +1V2_A | +1V2 (unfiltered side of core ferrite). Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| J3 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| J4 | DS4_AMBER/I2C_DEV_ID | bidirectional | VDD_IO | no connect | No connect (only used in I2C slave mode) | fixed |
| J5 | US_PWREN/PWR_SW_POL | bidirectional | VDD_IO | STRAP_A_J5 | Strap PWR_SW_POL=0: 10k to GND (power enable and overcurrent active LOW) | fixed |
| J6 | I2C_CLK | bidirectional | VDD_IO | no connect | No connect in internal ROM mode (optional DNP pull-up/test point) | fixed |
| J7 | DS1_PWREN/DS1_CDP_EN | bidirectional | VDD_IO | DS3_PWREN_N | 10k pull-up to VDD_IO; to DS1 power-switch EN# (active LOW). Tristate when port disabled | fixed |
| J8 | DS1_OVRCURR | input | VDD_IO | DS3_OVRCURR_N | 10k pull-up to VDD_IO; to DS1 power-switch open-drain FAULT# (active LOW) | fixed |
| J9 | GND | power_in | GND | GND | Ground plane (named VSS in pinout figures, GND in pin table) | fixed |
| J10 | DS3_RXM | input | SS 5Gbps | DS5_HRX_N | DS3 SSRX- (direct) | fixed |
| K1 | DS4_TXP | output | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| K2 | DS4_TXM | output | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| K3 | DVDD12 | power_in | DVDD12 SS TX | +1V2_A | +1V2. Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| K4 | DS4_RXP | input | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| K5 | DS4_RXM | input | DS4 (unused) | no connect | No connect (DS4 disabled by PORT_DISABLE strap) | fixed |
| K6 | US_OVRCURR | input | VDD_IO | STRAP_A_K6 | 10k pull-up to VDD_IO (mandatory) | fixed |
| K7 | DS3_TXP | output | SS 5Gbps | DS5_HTX_P | 0.1uF series cap near DS3 connector, then SSTX+ | fixed |
| K8 | DS3_TXM | output | SS 5Gbps | DS5_HTX_N | 0.1uF series cap near DS3 connector, then SSTX- | fixed |
| K9 | DVDD12 | power_in | DVDD12 SS TX | +1V2_A | +1V2. Per ball 1nF + 10nF; group 0.1uF + 1uF + 22uF | fixed |
| K10 | DS3_RXP | input | SS 5Gbps | DS5_HRX_P | DS3 SSRX+ from device/connector (direct; far transmitter carries AC cap) | fixed |
