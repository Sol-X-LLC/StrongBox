# T1004625 bench equipment list

Needs only; no part is quoted, priced or confirmed as available. Performance figures are ASSUMPTIONS unless a step or source is given. Check the laboratory's inventory before buying anything.

| ID | Item | Minimum capability | Used by |
|---|---|---|---|
| EQ-01 | Bench supply, programmable | 5 V, ≥8 A, adjustable current limit, 4.75-5.25 V sweep | BU-03..09, USB, TV |
| EQ-02 | Oscilloscope, 4+ channels | ≥500 MHz, ≥2 GS/s (BU-13); more channels or repeat runs for six trigger outputs | BU-03..08, BU-12, BU-13 |
| EQ-03 | Probes | Matched passive set, low-capacitance active probe (26 MHz crystal), current probe, short ground springs | BU-04, 05, 08, 13 |
| EQ-04 | DMM, 4½ digit or better | Resistance and isolation; four-wire for surrogate heater power | BU-02, BU-10, TV |
| EQ-05 | Electronic load | ≥3 A at 5 V, programmable step | BU-06..08 |
| EQ-06 | Short-circuit fixture | MOSFET short, ≤0.1 Ω | BU-06, BU-07 |
| EQ-07 | Pattern / pulse generator | 3.3 V, 10-48 Hz trigger, adjustable delay | BU-12, BU-13 |
| EQ-08 | Fast LED fixture | Visible to all six cameras | BU-13 |
| EQ-09 | Breakouts | Inline USB-C (VBUS sense), inline M5 3-pole (equal length on all channels), J9 coupon | BU-08, BU-13, TV-16 |
| EQ-10 | Visual and X-ray inspection | Microscope; X-ray for BGA or QFN pad | BU-02 |
| EQ-11 | Host | Jetson AGX Orin, XIMEA API, `lsusb`/`usbmon` | USB-01..24 |
| EQ-12 | Device set | 6× MU051CG-SY with adapters, W01-W16, spare cables, 2 m C-to-C for margin | USB, BU-13 |
| EQ-13 | TDR or VNA with time-domain option | Differential, resolves the board's short traces | USB-20 |
| EQ-14 | USB 3.2 Gen 1 compliance setup | High-bandwidth scope and Type-C fixtures (may be an outside lab) | USB-22 |
| EQ-15 | Thermal-vacuum chamber | ≤1e-4 Pa (TV-06), controlled plate and shroud, -20..+60 °C setpoints | TV-05..17 |
| EQ-16 | Feedthroughs | Power, sync and USB 3 (5 Gbps through the wall is UNVERIFIED) | TV-03 |
| EQ-17 | Thermocouples and logger | Type T, 36 AWG, ≥34 channels (TV section 4) | TV-05..17 |
| EQ-18 | Independent over-temperature trip | Cuts heater and device supplies; trips on open sensor | TV-04 onward |
| EQ-19 | Thermal articles | Surrogates A0/A1, heater resistors, cold plate, TIM, MLI, heaters (all SPEC-TBD) | TV-08..10 |
| EQ-20 | ESD-safe station and torque driver | Torque per cable vendor; witness-mark compound | All |

Vibration and shock equipment is not listed: no spectrum or load definition exists (AC-12, AC-13).
