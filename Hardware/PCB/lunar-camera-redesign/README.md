# Lunar camera subsystem: redesign without the T1004625 part constraints

**Status: preliminary paper design. NOT fabrication-ready. Nothing built or measured.**

This is an independent second design for the same mission need (lunar lander computer-vision GNC: redundant subsystems, 6 cameras + 1 Jetson AGX Orin each, harsh thermal and impact environment). It is free to choose different parts, size, cables and power. It does **not** replace, delete or rename T1004625 (`Hardware/PCB/T1004625/`, PR #4).

Start with [COMPARISON.md](COMPARISON.md).

## Architecture
6 camera heads (DS90UB953A serializer) -> one locking coax each (video, control, trigger, power) -> camera interface board (3 x DS90UB954) -> 3 CSI-2 ports -> AGX Orin Industrial. Details: [ARCHITECTURE.md](ARCHITECTURE.md).

| Folder | Content |
|---|---|
| `research/` | interface options, parts, derived requirements and sensitivity (tagged [DERIVED]/[ASSUMED]), physics scripts |
| `kicad/` | camera interface board and camera head projects, gerbers, ERC/DRC reports, residual list |
| `sims/` | impedance field solver, signal integrity, power transients (ngspice), thermal vacuum, vibration |

## Measured check results (KiCad 9.0.9)
| Board | ERC | DRC violations | Unconnected | Schematic parity |
|---|---|---|---|---|
| Camera interface board, 190 x 140 mm, 8 layers | 0 | 0 | 0 | 0 |
| Camera head, 56 x 62 mm, 4 layers | 0 | 0 | 0 | 0 |

A clean DRC does not make these fab-ready: see the open items below and the residual list in `kicad/README.md`.

## Biggest open items
1. Camera sensor not selected (AR0234 is end-of-life; the temperature-grade candidate misses the resolution requirement).
2. No Jetson driver, device tree or SerDes register configuration.
3. Layout: see the residual list in `kicad/README.md`.
4. Coax short transient unsolved; TVS without voltage margin.
5. Vibration fails with chassis amplification or a lost mount; camera head fails thermally at equator noon.
6. No radiation or outgassing data.
