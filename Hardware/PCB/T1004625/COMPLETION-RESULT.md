# T1004625 completion result (2026-12-26, ~09:00Z)

**Bottom line:** we wrote our own PRD and finished most of the engineering that does not need Blaze. **The board is not finished or fab-ready: 35 connections are still unrouted.** Everything numeric is simulation or calculation; nothing was built or measured.

PR: https://github.com/Sol-X-LLC/StrongBox/pull/4 (fork branch `Xmas-Token-Maxxing`). Files are under `Hardware/PCB/T1004625/`.

## Item by item
| Item | State | Evidence / what is left |
|---|---|---|
| Own PRD | **Done (v0.1)** | `OWN-PRD.md`, tagged requirements, five decisions, assumptions log |
| KiCad 10 ERC/DRC | **ERC clean; DRC 0 violations; 35 unconnected** | Re-run independently on 55e3753 with KiCad 10.0.9. Was: schematic did not load, 511 violations |
| BGA ball map | Done for Rev *U | **Rev *W removes the BGA part**: needs Infineon supply answer or QFN |
| Vias, routing, 0 mm short | **Partial** | Short gone. 10 SuperSpeed pairs, 7 USB 2.0, 4 power/GND, 4 control items open; 4 SS + 2 USB2 pairs over skew; crystal placement unacceptable |
| CC, mux, AC coupling | Captured | Routing incomplete as above |
| 90 ohm SI | Done on outer layers (89.3-90.5 ohm, three solvers) | Inner-layer 90.4 ohm from one 2D solver. Antmicro wrapper disagreed/was not run on final geometry; direct openEMS used as the labelled equivalent. No S-parameter or coupon result |
| Electro-thermal and ngspice power | Done (models) | 3-D finite volume + CalculiX (OpenFOAM not used: vacuum conduction). ngspice: port voltage falls below 4.75 V on multi-port load steps at assumed source parasitics |
| Harness | Done except app import | Schema-valid, follows board connectors. **harness.design import blocked**: needs an account and uploads the file |
| Cold plate / heater / enclosure | Design and STEP done | For the bc3d4b9 placement; **not refitted to 55e3753** |
| Impact / CAD | Done (simulation) | Frame 40 g static; electronics box and board 40 g. **No 100 mph survival claim** |
| BOM Grade 0/1 + stock | Partial | Sourced in `fab-rfq/`; `bom.csv` (paper set) and `bom-board.csv` (board) differ. **Grade 1 swap not applied to the main board**; no Grade 0 part selected |
| Fab stackup | Captured | Fab confirmation and tolerance quote needed (±0.005 mm trace is unusual) |
| Notes.md under 4 paragraphs | Done | 3 paragraphs |

## Requirements the design does not meet
- -40 to +125 C (operating or unpowered survival).
- Locking connectors rated 40 g: the fitted USB-C receptacle has no screw lock.
- 60+ fps at 5 MP: Ximea lists 48 fps, and three cameras sharing a hub allow about 26-33 fps at 8-bit.
- "±4 VDC" input, if it means nominal ±4 V: the design is 5 V.
- 30x30 mm board: it is 150x140 mm.

## Blocked outside this run
PRD reconcile (watcher stays on), fabrication, bench/thermal-vacuum/vibration tests, vendor RFQ (drafted, not sent), temperature part freeze, export classification.

## Owed and technically doable without the PRD (owner: next layout lane)
Finish the 35 connections and skew; move the crystals; Grade 1 swap; screw-lock footprint (needs the vendor drawing); ESD arrays and test points; move the right-hand mounts outward and re-screen; refit enclosure and thermal to the final placement.
