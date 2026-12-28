# T1004625 SI correlation coupon (spec + KiCad 10 design), lane openems-si, 2026-12-27

**Design only. Nothing has been ordered, built or measured, and no fabricator has been contacted.**
Ordering it is a fab step: export classification (EAR 9A515 / ITAR, unresolved, counsel owed) and owner
approval come first. This coupon extends, and does not replace, `si/coupon/` (the 170 x 50 mm TDR impedance
coupon from the finish2 run): that one answers "is the line 90 ohm"; this one lets a test house check the
simulation in `sim/openems/` line by line.

> **Material banner (owner correction, Dec 26 2026):** the flight-intended board must be Rogers RO4003C + RO4450F. The coupon
> board file here was generated on the Isola 370HR FR-4 stackup, a **NONCOMPLIANT stackup / comparison-only**. The structure
> list, port plan and acceptance method carry over unchanged; the board file must be regenerated with `make_si_coupon.py`
> from a board that carries the buildable Rogers construction before anything is quoted or ordered (the generator copies the
> stackup block, and line widths must be re-solved if the Rogers solve changes them).

**Valid for the r3 routing** (PR head 6174776, coordinator decision D5): r3 keeps the same trace geometries (0.14/0.11 outer,
0.11/0.13 inner, 0.10 mm breakout singles) and the same full-height 0.4/0.2 mm vias, so no structure changes. On the final
370HR stackup the stub below In2 is 1.197 mm (it was 1.11 mm on the Rogers stackup; `results/geometry_r3.json`); the coupon
copies the stackup block, so its VS structure has the right stub by construction. r3 no longer routes pairs on In5; the
In5 lines stay as a characterisation of that layer. The r3 counterparts of the via-stub slice are `results/slices_r3/USA_HTX.*`.

## Files
| File | What |
|---|---|
| `make_si_coupon.py` | generator (pcbnew 10). Copies the `(stackup ...)` block from the product board, so re-run it whenever the stackup changes |
| `T1004625-si-coupon.kicad_pcb` / `.kicad_pro` | 120 x 112 mm, 8 layers, generated on the 370HR comparison stackup (8L Isola 370HR 1.588 mm, NONCOMPLIANT / comparison-only, board sha256 33113b48...). KiCad 10.0.9 DRC: 0 violations, 0 unconnected (`coupon-drc.json`) |
| `coupon-structures.json` | machine-readable structure list |
| `coupon.svg` | picture of the copper |

In1, In3, In4 and In6 are solid ground on the coupon (nothing is split). It must be built on the same panel,
same lamination lot and same stackup as the boards; it is not placed on the product board.

## Structures
| ID | Layers | Geometry w / gap (mm) | Length (mm) | What it correlates | Simulated value to compare (stackup: final 370HR / RO4003C as-routed) |
|---|---|---|---|---|---|
| FL30, FL90 | F.Cu | 0.14 / 0.11 | 30, 90 | outer pair: Zdiff, loss and delay per mm (L-2L: the 60 mm difference removes both launches) | see `results/lines_final.json`, `results/lines_rogers.json` |
| BL30, BL90 | B.Cu | 0.14 / 0.11 | 30, 90 | bottom pair, same | same rows, B.Cu |
| I2L30, I2L90 | In2.Cu | 0.11 / 0.13 | 30, 90 | inner stripline pair (launch through one via per leg at each end; L-2L removes it) | In2.Cu row |
| I5L30, I5L90 | In5.Cu | 0.11 / 0.13 | 30, 90 | inner stripline pair, In5 | In5.Cu row |
| UF | F.Cu | 0.10 single x 2, 1.0 mm apart | 60 | the uncoupled breakout copper (single-ended Z, "differential" Z of two uncoupled legs) | `z_single_ohm`, `zdiff_if_uncoupled_ohm` |
| UI5 | In5.Cu | 0.10 single x 2 | 60 | same on In5 | same |
| VS | F - In2 - F | 0.14 / 0.11 outer, 20 mm on In2 | 60 | two through vias per leg, each leaving the stub below In2 (1.197 mm on 370HR; the USA_HTX / DS3_HRX transition on r3) | via-stub slices `results/*J3_RX1*`; stub resonance estimate ~36 GHz |
| VB | F - B - F | 0.14 / 0.11, 20 mm on B | 60 | same vias with no stub (signal uses the whole barrel): VS minus VB isolates the stub | - |
| XA / XB | F.Cu | two 0.14 / 0.11 pairs, **0.105 mm between the pairs** for 21.5 mm | 21.5 coupled + 12 mm fan-out each end | pair-to-pair crosstalk as routed for DS5_HTX / DS5_HRX | `results/xtalk_*.json`: differential NEXT, FEXT |

Launch at every end: two 0.6 mm signal lands 1.0 mm apart, ground lands 2.0 mm either side with their own
vias (GSSG, 1.0 mm signal pitch). It suits a hand-held differential TDR probe or a 1.0 mm GSSG microprobe.
The launch is not a calibrated connector: every S-parameter result must be taken through L-2L or 2x-thru
de-embedding (IEEE 370 style) using the 30 mm line as the fixture reference, which is why each layer has
two lengths with identical launches.

## Measurements to request (when ordering is approved)
1. **TDR, differential, 35 to 50 ps (20-80 %) edge** on FL90, BL90, I2L90, I5L90, UF, UI5: read Zdiff over the
   30-70 % window of the line. Accept 90 ohm +/- 10 % (81 to 99) on the four pair lines; record UF/UI5.
2. **4-port VNA, 10 MHz to 10 GHz (20 GHz if available)** on every structure, touchstone `.s4p`, port order
   P-near, N-near, P-far, N-far, 50 ohm. From L30/L90: loss per 100 mm at 1.25 / 2.5 / 5 GHz, phase delay
   per mm (gives eps_eff per layer, the layer-velocity difference behind the USB2 skew lead), SCD21.
3. **VS and VB**: SDD21 and SDD11 to the highest available frequency; report the first notch (stub
   resonance) and the difference VS - VB at 2.5 and 5 GHz.
4. **XA/XB, 8 ports or 4-port pairs with the others terminated**: differential NEXT (XA-near to XB-near) and
   FEXT, 10 MHz to 10 GHz.
5. **Cross-section** of one coupon per lot through FL90 and I2L90: trace width top and bottom, copper
   thickness, all dielectric heights, mask thickness over the trace. The 2D solve says etch and pressed
   thickness use the whole +/- 10 % window, so the cross-section is what explains any miss.
6. Record board temperature for every measurement (FR-4 Dk and loss move with temperature; the operating
   target is 0 to +125 C).

## Correlation criteria (simulation is accepted for a quantity only if)
| Quantity | Agreement wanted between coupon and simulation |
|---|---|
| Zdiff (TDR) | within 5 ohm per layer |
| Loss per 100 mm at 2.5 GHz | within 0.3 dB (the 2D model assumes 1.0 um RMS roughness and datasheet Df: expect to re-fit both) |
| Delay per mm | within 2 % per layer |
| NEXT of XA/XB at 2.5 GHz | within 3 dB |
| Stub notch frequency (VS) | within 15 % (only if the VNA reaches it) |

Until such a measurement exists every number in `sim/openems/` is SIMULATED or CALCULATED, never measured.
