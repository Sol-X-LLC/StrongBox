# CIB: 12 unconnected items (2026-12-26)

Before: ERC 0, DRC violations 0, unconnected 12, parity 0. After: 0 / 0 / 0 / 0 (KiCad 9.0.9, `run.sh check` flags).

## Root cause
Freerouting 1.9.0 (8 passes) left the connections open. Zones were filled; no part placement had to change.
- QFN/HVSSOP pins at 0.5 mm pitch: the escape channels were taken by neighbouring nets' fanout, including GND
  pin-to-via stubs running across the adjacent pin (e.g. U20 pin 45) and the RIN/CMLP traces. Closing them needed
  rip-up and re-route of those neighbours.
- VPOC1/3/5 routed without ripping anything: the autorouter had simply abandoned them.
- J2 pin 5 (GND): boxed in by CSIA_D0_N's via, the CSIA_CLK_P track and the CSIA_CLK_N length-matching jog;
  there was no room for a ground via.

## Fix
- `gen/repair.py`: 0.05 mm grid A* on F, In2, In5, B with rip-up (CSI, COAX, V12 never ripped); ripped GND pads get a
  new plane via. Rules used as minima: 0.127 mm track/clearance, 0.45/0.2 mm via; no via in pad.
- J2 pin 5: CSIA_D0_N layer change moved 0.194 mm (B.Cu -0.194, In2.Cu +0.194, length unchanged).
- `gen/strip_dangling.py`: removes stubs left by rip-up.
- 20 nets have changed length or via count (VPOC, VDD, strap, CML, CAM1_ON, PASS, DES1_RIN0, GND). `.kicad_pro`
  (design rules) is byte-identical; no nets or parts removed.

## Measured after
- CSI pair skew 0.00 mm, COAX copper unchanged.
- FPD (COAX + RIN+): 40.18 / 43.56 / 42.54 / 41.72 / 43.08 / 42.75 mm for cameras 1-6 (limit 50).

## Reproduce
`run.sh finish`, `run.sh check`, `run.sh repair`, `run.sh check` (each with `camera_interface_board`), then
`export.sh`. `repair.py` contains the J2 nudge coordinates, so a different Freerouting result needs review.
The `repair` step in `run.sh` was added afterwards and was not itself executed; the same two scripts were run directly.

## Open (not checked)
Long/narrow decoupling and VPOC paths (IR drop, inductance, heating); pre-existing 0.226/0.129 mm width on the RIN
legs other than DES1_RIN0P; `route_lengths.json` "narrowed_inner_segments" still refers to the pre-repair finish.
