# Upstream ports on USB 3 Standard-A, no multiplexer (PROVISIONAL, reversible)

> **SUPERSEDED.** The upstream ports are to become USB 3 Standard-B (later decision; work on another branch). This
> Standard-A option is kept as a record only: off by default, never composed into the board.

Calculation and file checks only. Nothing built or measured. Not ready for fabrication. **The board file is not changed.**

## Read first: cable compatibility
USB 3.1 Legacy Cable and Connector r1.0, table 5-9 (p.44): the standard A-to-A cable leaves **VBUS, D- and D+ not
connected** and is defined for debugging and host-to-host use. Section 3 of the same document: upstream and downstream
connectors are not mechanically interchangeable. So a hub upstream port on a Standard-A receptacle is not a compliant
USB arrangement. With the standard cable the hub gets no VBUS (its sense divider R121/R122, R221/R222 stays low) and
no USB 2.0 pair. It needs a purpose-made A-to-A cable with VBUS, D- and D+ wired, or a change to a Standard-B or
Micro-B receptacle (ordinary cable).

## Working part
Molex 48393-0003: right angle, through hole (9 signal pins, 4 shell tabs), 5 Gbit/s, nickel shell, 15 micro-inch gold,
Nylon 9T housing, -20 to +85 C, 5000 cycles, no screw lock. Outgassing data for this part: none found (UNMEASURED).
Footprint: `T1004625.pretty/USB3_A_Molex_48393-001.kicad_mod`, copied from the KiCad library (CC-BY-SA 4.0 with the
KiCad library exception); it cites maker drawing SD-48393-001, which was **not** re-read here (UNMEASURED).

## Script
`tools/r4_usba_swap.py <board in> <board out> tools/r4_usba_swap.json` (schematic option `T1004625_USBA=1,2`; off by
default, and the default schematic is byte identical). It removes UM1, UM2, D102, D202, the multiplexer passives and
the second-lane capacitors, places the receptacles and re-nets pads. It does **not** route.

Trial on a scratch copy, KiCad 10.0.9, project settings and again with the nine default-off check types on:
ERC 0; DRC 175; unconnected 58; schematic parity 2 (missing MPN field on J1/J2). Not gate clean. Work left:
1. Move D101, D103, D201, D203, D104, D204, C102, C202, C1001 to C1004, C2001 to C2004 clear of the body and pins.
2. Move the ground vias under the shell tabs.
3. Route one SuperSpeed pair each way and D+/D- per port (SuperSpeed on the side opposite the body, legacy spec 5.6.1.2).
4. Rebuild BOM and package.

## Return loss (2D cascade, -10 dB working limit, 0.1 to 2.5 GHz; present copper, not re-routed)
Board 88f9d731 (all six downstream ports converted). 28 channels after the change: 4 upstream + 24 downstream.
Counts are channels over the limit, hub side (SDD11) / far side (SDD22). See `cascade.json`.

| case | upstream 4: SDD11 over, worst dB | all 28: SDD11 / SDD22 over |
|---|---|---|
| USB-C with HD3SS3220 (today, connector not modelled) | 0, -10.65 | 1 / 0 |
| USB-C, no multiplexer | 2, -9.47 | 3 / 1 |
| USB-A, no multiplexer, 0.3 pF per through-hole pin | 2, -7.97 | 3 / 3 |
| USB-A, no multiplexer, 0.6 pF per through-hole pin | 3, -6.41 | 4 / 4 |

The pin capacitance is assumed. A mated-connector element at 80 or 100 ohm (edges of the legacy spec's 90 +/- 10 ohm;
delay assumed) is also in the file (with 0.3 pF: 4 / 4 and 2 / 1). No maker S-parameter file was found.
