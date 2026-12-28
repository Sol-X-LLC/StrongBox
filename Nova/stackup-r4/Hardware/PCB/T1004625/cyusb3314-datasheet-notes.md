# CYUSB3314-BVXI (HX3, 100-ball BGA): verified ball map and hardware requirements

Research date 2026-12-25. Ball map: `cyusb3314_ballmap.json` (same directory).

Page numbers below are the printed page numbers. For Rev *U, PDF page = printed page + 1.
"DS" = Infineon datasheet 001-73643. "AN" = AN91378 (001-91378 Rev *B). "AN94" = AN94150 (001-94150 Rev *B).

## 0. Lifecycle: read first

- **The current datasheet, Rev *W (2026-08-13), removes CYUSB3314-BVXI and the whole 100-ball BGA.** Removed: Table 13 ordering entry, pinout columns, thermal data and package drawing (DS *W revision history, p.48-49). Table 13 of *W still lists CYUSB3314-88LTXI (88-QFN, -40..85 C). 2026-12-27: the board now fits CYUSB3314-88LTXS (-40..+105 C, Automotive-S, datasheet 002-11899 Rev *E, same 88-QFN land and pins); these notes read 001-73643 and stay as written.
- Infineon's part page (https://www.infineon.com/part/CYUSB3314-BVXI, fetched 2026-12-25) still says "active and preferred", PG-VFBGA-100.
- The two conflict. No PCN or end-of-life notice was found, but no PCN archive search was completed. **Get written status from Infineon or a distributor before committing to the BGA.**
- The pinout here is from Rev *U (2024-09-20), the newest revision obtained that contains it. Rev *V (2026-02-11) was not obtained.

## 1. Documents

| Doc | Rev | Current? | Source | File name |
|---|---|---|---|---|
| DS 001-73643 | *W 2026-08-13 | Yes (on infineon.com); no BGA | https://www.infineon.com/assets/row/public/documents/30/49/infineon-hx3-usb-3-0-hub-consumer-industrial-datasheet-en.pdf | HX3_001-73643_revW.pdf |
| DS 001-73643 | *U 2024-09-20 | No; used for pinout | web.archive.org capture 20250117012115 of the infineon.com "DataSheet-v21_00-EN.pdf" URL | HX3_001-73643_revU.pdf |
| DS 001-73643 | *T 2019-04-30 | No; cross-check | https://docs.rs-online.com/c093/0900766b8170a6a5.pdf | HX3_001-73643_revT.pdf |
| AN91378 | *B 2017-03-22 | Latest English found (JA/CN listings show 03_00, 2021; not compared) | https://www.infineon.com/assets/row/public/documents/30/42/infineon-an91378-hx3-hardware-design-guidelines-and-schematic-checklist-applicationnotes-en.pdf | AN91378_current_infineon.pdf |
| AN94150 | *B 2018-02-19 | Latest found | same folder on infineon.com, `...an94150-designing-a-superspeed-hub...` | AN94150.pdf |
| PG-VFBGA-100-800 outline and footprint | undated | Current web page | https://www.infineon.com/cms/en/product/packages/PG-VFBGA/PG-VFBGA-100-800/ | infineon_PG-VFBGA-100-800_{outline,footprint}.png |

## 2. Ball map verification

- 10 x 10 grid, rows A B C D E F G H J K (**I skipped**), columns 1-10, 100 balls, none depopulated (DS *U Fig.13 p.19).
- Script check: 100 entries, no duplicates, set equals A1..K10. All names match Fig.13 text in both *U and *T. The Table 4 entries (p.20-23) were read alongside and agree.
- The *U Fig.13 page was also rendered and inspected (`fig13_revU_p20.png`).
- The figures call ground "VSS"; Table 4 calls it "GND". Same net.
- `type` follows the datasheet column (PWR, I, O, I/O, A). RREF is `passive`. Unused balls keep their electrical type, with "No connect" in `required_connection`.
- VBUS_US and VBUS_DS are listed as PWR in the datasheet. In KiCad, VBUS_US (divider fed) may need `input` or a PWR_FLAG to pass ERC.

Power balls: DVDD12 x9, AVDD12 x6, AVDD33 x4, VDD_IO x3, VDD_EFUSE x1, GND x12, VBUS_US, VBUS_DS.

## 3. Package and land pattern

From DS *U Fig.20 p.40 (spec 51-85209 *F, JEDEC MO-195C) and the Infineon PG-VFBGA-100-800 outline, which agree:

| Item | Value |
|---|---|
| Body D x E | 6.00 x 6.00 mm BSC |
| Height A | 1.00 mm max |
| Standoff A1 | 0.16 mm min |
| Pitch eD = eE | 0.50 mm |
| Ball diameter b | 0.25 / 0.30 / 0.35 mm |
| Matrix span D1 = E1 | 4.50 mm (D1/E1 are in Fig.20 only) |

**Recommended land (Infineon footprint drawing, not an IPC derivation):** 100 x 0.25 mm round copper pads, **non-solder-mask-defined**, stencil aperture 0.25 mm, 0.5 mm grid, span 4.5 mm.

- The solder mask opening is drawn but not dimensioned. A 0.05 mm per side expansion (0.35 mm opening) is my assumption; confirm with the fab.
- Courtyard is not given. Use body + 1.0 mm per side (IPC-7351 BGA nominal, from memory, UNVERIFIED).
- KiCad coordinates, top view, A1 top-left, origin at centre: `x = -2.25 + 0.5*(col-1)`, `y = -2.25 + 0.5*index`, with A=0 ... H=7, J=8, K=9.
- **No exposed or centre pad.**
- Escape: the diagonal gap between 0.25 mm pads at 0.5 mm pitch is about 0.46 mm. Inner balls will likely need filled and capped via-in-pad or HDI (engineering estimate; no Infineon guidance).

## 4. Thermal

- No balls are designated thermal. Tie all 12 GND balls to solid planes with vias.
- theta-JA 35 C/W, theta-JC 12 C/W (DS *U Table 14 p.38). Ambient -40..+85 C, junction -40..+125 C.
- "BGA Industrial Grade packages are limited to 1 W of active power" (DS *U Table 1 note 2, p.5).
- Typical power, 3 SS devices with one port disabled: 600 mW (Table 12 p.35).
- Supply sizing maxima: 526 mA at 1.2 V and 286 mA at 3.3 V (Table 10 p.34; 4 ports, per AN Table 2 p.2). Arithmetic on the maxima gives 1.57 W.

## 5. External components

### 5.1 Rails (DS *U Table 10 p.34)

- 1.2 V: 1.14-1.26 V. 3.3 V: 3.0-3.6 V.
- AVDD12 and AVDD33 noise 20 mVpp max; other rails 100 mVpp. Ramp 0.2-50 V/ms, monotonic.
- No sequencing requirement; hold RESETN low until both rails are stable (p.24).

### 5.2 Decoupling and ferrites

AN has **no BGA-specific scheme**. The table maps AN Fig.2 / Table 4 (88-QFN, p.4) to balls through the DS Table 4 pin/ball columns; AN94 Table 1 p.3 gives the ball grouping.

| Group | Balls | Per ball | Group bulk | Net |
|---|---|---|---|---|
| AVDD12 SS RX | C9 F9 H1 H10 J2 | 1 nF + 10 nF | 0.1 + 1 + 22 uF | +1V2 |
| AVDD12 crystal | A10 | 10 nF + 0.1 uF | 1 uF | +1V2 |
| DVDD12 SS TX | B10 E1 E10 K3 K9 | 1 nF + 10 nF | 0.1 + 1 + 22 uF | +1V2 |
| DVDD12 core + VDD_EFUSE | D4 D6 D8 F5, H3 | 10 nF + 0.1 uF | 1 + 10 uF | +1V2_CORE, via ferrite |
| AVDD33 SS PHY | F3 | 10 nF + 0.1 uF | 1 + 10 uF | +3V3_SSPHY, via ferrite |
| AVDD33 USB2 | A4 A7 B6 | 10 nF + 0.1 uF | 1 + 10 uF | +3V3 |
| VDD_IO | B4 E7 G6 | (AN lists none) | 10 uF + 0.1 uF + 10 nF | +3V3 |

- Ferrites: BLM21PG221SN1D, two per hub (+1V2 to core; +3V3 to F3). AN p.3-4 says omitting them may fail compliance.
- **Conflict:** AN94 Table 1 lists D8 as AVDD12 clock supply; DS Fig.13/Table 4 say D8 is DVDD12. Both are 1.2 V. The datasheet is followed.
- AN94 p.3-5 gives a much leaner reduced-BOM scheme. The fuller AN91378 scheme is recommended.
- Placement: opposite side, under the BGA (AN p.14).

### 5.3 Reference resistors (DS *U Table 4 p.23; AN p.9-10)

- E2 RREF_USB2: 6.04 k 1% to GND.
- H5 RREF_SS: 200 R 1% to GND.

### 5.4 Crystal (DS *U p.24 Fig.14; AN p.5-6)

- E5 XTL_IN, E6 XTL_OUT. 26 MHz +/-150 ppm, parallel resonant, fundamental. Drive level rating at least 200 uW.
- Load caps 10 pF + 10 pF, valid for a CL = 10 pF crystal with about 5 pF stray. Recalculate as CL = C1*C2/(C1+C2) + Cs.
- Reference part NX3225SA-26.000000MHZ-G4. No series resistor. Within 1 cm of the hub, solid ground beneath (AN p.18).

### 5.5 Reset (DS *U p.24 Fig.15; AN p.7)

F7 RESETN: 10 k to VDD_IO and 1.5 uF to GND (15 ms; minimum 5 ms). Capacitor close to the ball. There is no internal brown-out detector.

### 5.6 Mandatory and strap resistors

| Ball | Connection | Source |
|---|---|---|
| G4 RESERVED1 | 10 k to VDD_IO (mandatory) | DS Table 4 p.22 |
| H4 DS4_LED_SS | 10 k to VDD_IO when no LED (mandatory) | DS Table 4 p.22 |
| K6 US_OVRCURR | 10 k to VDD_IO (mandatory) | DS Table 4 p.20 |
| G5, F4 MODE_SEL[0], [1] | 10 k up each = `11`, internal ROM. `00` is reserved | DS Table 5 p.24; AN94 p.6 |
| B9 PIN_STRAP | 10 k up (enable straps) | DS Table 6 p.26 |
| D2 PORT_DISABLE[1] | 10 k down | Table 6: `01` = DS1-3 active |
| D3 PORT_DISABLE[0] | 10 k up | Table 6 |
| J5 PWR_SW_POL | 10 k down = active LOW | Table 6 |
| C3 PWR_EN_SEL | 10 k down = individual | Table 6 |
| C2 ACA_DOCK | 10 k down = disabled | Table 6 |
| E3, E4 NON_REMOVABLE[1:0] | 10 k down = `00`, all removable | Table 6 |
| B3, B8, H9 VID_SEL | float (default VID) | Table 6 note 13 |

- A floating strap is invalid and takes the default (DS p.25). A group with any floating pin is wholly ignored (AN p.11).
- If the cameras are hard-wired, the straps cannot mark exactly DS1-DS3 non-removable while DS4 is disabled in a simple way: Table 6 defines only "DS1..n removable" codes. `11` (only DS1 removable) still leaves DS1 removable. Use `00`, or an EEPROM.
- CDP side effect: DSx_PWREN balls double as CDP_EN straps. G7 (DS4) is left floating, so the CDP_EN group should be invalid and stay at its default (enabled). This follows AN p.11; bench-verify. If all four were pulled high with active-low polarity, CDP would be disabled (Table 6 and note 15).

## 6. Power switching and overcurrent

**Signals**

| Port | PWREN | OVRCURR |
|---|---|---|
| DS1 | J7 | J8 |
| DS2 | B2 | B1 |
| DS3 | A1 | B7 |
| DS4 (unused) | G7: no connect | F6: 10 k up (my choice; only CYUSB3312 is explicitly required to) |

- **Defaults:** power enable active LOW, overcurrent active LOW, individual switching (DS Table 8 bytes 15, 16, 19, p.29-30). These are the documented EEPROM-map defaults; I infer internal ROM uses the same.
- So PWREN/OVRCURR need no straps for this design. The straps in 5.6 make it explicit and are needed only to disable DS4. Without any straps the hub reports 4 ports.
- Each used PWREN: 10 k pull-up to VDD_IO, to the switch active-low EN#. The pin is tristate when the port is disabled (DS Table 4), so the pull-up keeps power off.
- Each used OVRCURR: 10 k pull-up to VDD_IO, from the switch open-drain FAULT# (AN p.7-8 Fig.5).
- Levels: VIH >= 0.7 x VDD_IO (2.31 V at 3.3 V), VIL <= 0.3 x VDD_IO; VOL <= 0.4 V and VOH >= 2.4 V at 4 mA (DS Table 10). No 5 V tolerance is documented; pull up to 3.3 V only.
- Overcurrent filter default is `b'1000` ms, i.e. 8 ms (Table 8 byte 19).
- Reference switch: TPS2560 dual with 26.7 k ILIM (AN Fig.5; AN94 Fig.18). For 3 ports use a dual plus a single (e.g. TPS2556). Set ILIM from TI's datasheet for your load (not checked here).
- Per port: 150 uF at the connector (USB minimum 120 uF), fast discharge via switch or BSN20 + 100 R, ferrite BLM21PG221SN1D in VBUS (AN p.7-8). AN94 uses 200 R for discharge (minor conflict).

**Conflicts**

1. AN p.10 says pin-strap is "applicable to 88-pin QFN only", and AN Table 1 / p.7 ignore the BGA. DS Table 1 p.5 lists CYUSB3314 (88-QFN and BGA) with pin-strap and individual + ganged; DS Fig.13 and AN94 p.7 support this. The datasheet is followed. **Bench-verify straps on the BGA.**
2. DS Table 6 numbers straps by 88-QFN pin only; ball assignments come from Table 4.
3. AN94 p.7 calls PWREN and OVRCURR "open-drain". DS calls PWREN I/O (tristate when disabled) and OVRCURR input. The pull-ups are the same either way.
4. AN p.22 item 13: MODE_SEL must not be pulled low when straps are used. `11` satisfies this.

## 7. SuperSpeed AC coupling, VBUS, shields

- 0.1 uF in series on **every HX3 TX line** (AN p.21 Fig.31; AN94 Fig.21-22): upstream TX near the hub; downstream TX near the DS connector. Upstream plus 3 DS ports = 8 capacitors per hub.
- No capacitors on HX3 RX lines; the far-end transmitter supplies them (USB 3.0 convention; the app notes show none). If an upstream or downstream link is chip-to-chip on your boards, make sure exactly one set exists per direction.
- Cut out the two nearest planes under the AC caps; place them symmetrically (AN p.21).
- **VBUS_US (H2):** upstream connector VBUS - 10 k - H2 - 10 k - GND, plus 1 uF on connector VBUS (AN p.9 Fig.9; AN94 p.8 Fig.19). Disconnect is detected below 2.1 V at the pin (AN94 p.8), i.e. about 4.2 V VBUS by calculation. DS Table 4 only says "connect to VBUS from US port" and shows no divider. Do not tie to local 5 V.
- **VBUS_DS (G2):** local 5 V for normal operation; GND for BC1.2 compliance testing (DS Table 4 p.23; AN p.9 Fig.8). Fit a 0 R option.
- Connector shields: 1 M || 0.1 uF || 0.01 uF to GND (AN p.8 Fig.6).
- ESD: 2.2 kV HBM built in (DS p.33). Add low-capacitance arrays at external connectors if the product needs more.

## 8. Routing

| Rule | Value | Source |
|---|---|---|
| Differential impedance (SS and HS) | 90 ohm +/-10% | AN p.15 |
| SS intra-pair match | within 0.12 mm (5 mil) | AN p.16 |
| HS D+/D- match | within 1.25 mm (50 mil) | AN p.16 |
| SS trace length | under 11 in (279 mm) | AN p.16 |
| Inter-pair (TX to RX, port to port) match | none stated | - |
| SS vias | avoid; if used, common antipad, ground vias about 40 mil | AN p.17-18, p.22 |
| Reference plane | solid ground under SS; no splits | AN p.16 |
| Isolation | stitched ground guards, at least 2W gap | AN p.17 |
| Layers | 4 minimum | AN p.31 |

- **SS P/N polarity inversion is supported** and auto-detected in link training (AN p.20). This does not allow swapping TX with RX.
- **USB 2.0 DP/DM cannot be swapped in internal ROM mode.** It needs PORT_POLARITY via EEPROM/eFuse (DS Table 8 byte 16).
- AN's example stackup (W 5.75 mil, S 12 mil, p.15) is for its own 62 mil board. Solve yours separately.

