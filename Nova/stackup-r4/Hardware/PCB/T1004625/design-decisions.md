# T1004625 part selection and design decisions (2026-12-25)

**Later decisions (2026-12-26): `parts-decisions.md` supersedes this file on the hub package, Grade 1 parts, port current limit, crystal and USB-C receptacle.**

"UNVERIFIED" marks anything not read from a primary document. Nothing here has been built or tested.

## 0. Sources
| Key | Document | URL |
|---|---|---|
| TC | USB Type-C Spec R2.0, Aug 2019 (current release is newer, not checked) | https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf |
| MUX | TI HD3SS3220, SLLSES1E, rev Jul 2025 | https://www.ti.com/lit/ds/symlink/hd3ss3220.pdf |
| SW | TI TPS2552/53, SLVS841G, rev per cover | https://www.ti.com/lit/ds/symlink/tps2553.pdf |
| EF | TI TPS25925x, SLVSCQ3B | https://www.ti.com/lit/ds/symlink/tps25925.pdf |
| BK | Diodes AP6320x, DS41326 Rev.3-2 | https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf |
| HX | HX3 datasheet 001-73643 Rev.*T (distributor copy; current revision UNVERIFIED) | https://media.ic-find.com/datasheets/713a0241346fddb7429a3bfef2109d73.pdf |
| AN | AN91378 Rev.*B | https://www.infineon.com/assets/row/public/documents/30/42/infineon-an91378-hx3-hardware-design-guidelines-and-schematic-checklist-applicationnotes-en.pdf |
| CAM | Ximea xiMU technical manual v260909 | https://www.ximea.com/Downloads/Documents-downloads/xiMU-Smallest-USB-industrial-cameras_Technical-manual-DWL_manual-pdf |
| ORIN | NVIDIA carrier spec SP-10900-001 v1.1 (copy) | https://cdck-file-uploads-global.s3.dualstack.us-west-2.amazonaws.com/nvidia/original/4X/b/0/e/b0ee896c81ad82fc4759d121710e723ecb459ad7.pdf |
| MF | Molex PS-43045 Micro-Fit dual row, 2021-06-03 (mirror) | https://static.chipdip.ru/lib/023/DOC030023688.pdf |

## a) CC: Rp / Rd
- **No discrete Rp or Rd.** HD3SS3220 has them: PORT high = DFP, presents Rp on both CC; PORT to GND = UFP, presents Rd (MUX 6.3.1, 6.3.2, p14-15). Adding external ones would break detection.
- TC Table 4-24 (p235): Default = 80 uA +-20% (or 56k +-20% to 4.75-5.5 V); 1.5 A = 180 uA; 3 A = 330 uA. MUX 5.5: 64/80/96 uA. Table 4-25 (p236): Rd = 5.1k +-10% (needed to read current level). MUX R(CC_D) = 4.6/5.1/5.6k.
- **Advertise Default USB Power** (CURRENT_MODE open; internal pull-down selects 900 mA for USB3, MUX Table 6-2). Reason: camera draws 0.196 A max; 1.5 A or 3 A would oblige more supply and switch current for no benefit.

## b) Orientation: HD3SS3220IRNHR on all 8 ports (recommended)
- One IC does CC attach detect, orientation, 2:1 SS mux, VCONN (225-375 mA limit) and the ID output. Alternative (port controller + separate HD3SS3212 mux) is two ICs per port; rejected.
- At 2.5 GHz: insertion loss -1.07 dB, return loss -9 dB, crosstalk -34 dB; BW 8 GHz; RON 8 ohm (MUX 5.5 p7-8). The -1.07 dB must be added to the channel budget on every link.
- Package RNH0030A WQFN-30, 2.5 x 4.5, 0.4 mm. Stock footprint exists; **no stock symbol**. Pinout: MUX Table p3-4 (design.py).
- Temperature: use the **I** suffix, -40..+85 C (MUX 5.3). The non-I part is 0..70 C.
- **ID pin (verified, MUX 6.3.1 p14-15):** open drain, low when a sink is attached in DFP mode, and only after VBUS is at vSafe0V. So VBUS_DET (900k nominal, 880-910k allowed: use 887k 0.5%) must go to the connector VBUS, and VBUS must actually discharge (see c). ID only signals; an external switch does the VBUS enabling.
- UFP ports J1/J2: VDD5 from local +5 V, VBUS_DET via 887k to connector VBUS. Keep upstream VBUS capacitance <= 10 uF (TC inrush, 10 uF). The board draws no VBUS power. Hub VBUS_US connection stays per AN Fig. 9.
- Wiring (MUX Fig. 7-2, p28): hub TX -> TXp/n direct; 100 nF caps between TX1/TX2 and the connector; connector RX -> RX1/RX2 -> RXp/n -> hub RX direct. CC1 = A5 with TX1 (A2/A3) and RX1 (B11/B10); CC2 = B5 with TX2/RX2. D+/D- bypass the mux.
- GPIO mode (ADDR open), ENn_CC and ENn_MUX to GND, DIR pulled 200k to 3.3 V. Sequencing (MUX 6.3.12): VDD5 must be >= 2 ms ahead of VCC33. Here 3.3 V comes from a buck fed by VDD5; its soft start should cover this but **the margin is UNVERIFIED: scope it**.
- VCONN bulk 10-200 uF on VDD5 per DFP port (22 uF 10 V; check DC-bias derating keeps >= 10 uF).

## c) Downstream VBUS: TPS2552DBVR + SN74LVC1G32 per port
**Enable logic.** VBUS on only when the hub asks AND a sink is attached. HX3 default PWREN and OVRCURR are both **active low** (HX EEPROM map p29-30: PWR_EN_POLARITY=0, OC_POLARITY=0). TPS2552 EN# is active low. EN# = PWREN# OR ID#, one OR gate. PWREN is tri-state when disabled, so 10k pull-up (AN p7). 100k from EN# to +5 V keeps the switch off if 3.3 V is absent. FAULT# (open drain, active low) -> DSx_OVRCURR with 10k to 3.3 V.

**Limit resistor** (SW 8.5.1, p16-17): IOSmin = 25230/R^1.016, IOSnom = 23950/R^0.977, IOSmax = 22980/R^0.94 (mA, kohm).
R = 24.9k 1%: about **962 / 1035 / 1119 mA**.
- Camera 196 mA x 1.4 = 274 mA = 29 % of the minimum limit.
- The minimum stays above the 900 mA that the Default advertisement promises. A lower limit (49.9k, ~475 mA min) would protect the budget better but is not USB compliant; that is the requirement owner's call.
- Device rating 1.2 A continuous to TJ 125 C.

**Reverse blocking** (SW 6.5 p6-7): when enabled, opens if OUT-IN > 135 mV typ (95-190) for 3-7 ms and asserts FAULT; disabled, reverse leakage 0.01 uA typ / 1 uA (25 C). FAULT deglitch 5-10 ms.

**Capacitance.** USB requires >= 120 uF low-ESR per hub downstream port (AN p8; SW p1 says per hub; USB 2.0 s7.2.4.1, not fetched). Keep **150 uF per port**: at -20 % it is exactly 120 uF. KEMET T520D157M010ATE055 (150 uF 10 V, 55 mohm polymer, 7343-31; https://content.kemet.com/datasheets/KEM_T2076_T52X-530.pdf). Inrush is handled by the switch's soft start and current limit.
- TC's 10 uF "VBUS capacitance when not in Attached.SNK" limit is a sink-side rule, not applied to these source ports (reading UNVERIFIED; check TC s4.4 before compliance testing).

**Discharge.** TPS2552 has no output discharge. TC Table 4-29: tVBUSOFF <= 650 ms. Bleed 1.5k 1%: t = 1515 x 180 uF x ln(5.25/0.8) = 0.51 s (vSafe0V 0.8 V, value from USB PD, not fetched). Load 3.5 mA, 18 mW (0805).

## d) Sync
**Camera electrical** (CAM s2.10.5-2.10.7, p49-55), valid for the Type-C adapter ADPT-MU-17x17-CX3-TC-V (ASSUMPTION: that is the adapter fitted; a bare MU051 has only 1.8 V, 2 V max I/O on a DF40 connector and would be damaged by 3.3 V):
- Non-isolated, common ground. M5: 1 GND (brown), 3 INOUT (blue), 4 OUT (black). Shield to camera housing.
- INOUT as input: max 24 V, low < 0.3 V, high > 1.3 V, >= 15k input impedance, delay < 300 ns rise / < 450 ns fall at 2 V, reverse protected.
- OUT: TTL, low < 0.8 V, high > 4.5 V (100k load), sink 20 mA, delay < 20 ns.

**Orin** (ORIN s3.3, p32-33): 40-pin J30 signals are 3.3 V, mostly via TXB0108 with very weak drive (+-20 uA). A custom carrier may differ.

**Circuit.** US1 (SN74LVC244A at 3.3 V): one TRIG to six buffers, 68 ohm series each. US2 (same part): six camera OUT (5 V, inputs are 5 V tolerant) to 3.3 V, 100k pull-down on inputs, 1k series toward Orin (limits back-feed when Orin is off). 100k pull-down on TRIG. Cameras must be configured with INOUT as input. Both buffers run from hub A 3.3 V: **single point of failure** for sync.
J30: TRIG = pin 15 (GPIO27). Returns cam1..6 = pins 16, 22, 29, 32, 37, 36. Pins 29/37 (CAN inputs) need pinmux to GPIO; pin 36 is an input-only buffered UART1_CTS. GPIO use of these pins is UNVERIFIED on the target JetPack.

**Skew / jitter budget** (camera to camera, trigger):
| Term | Value |
|---|---|
| Buffer output skew tsk(o), 3.3 V | <= 1.5 ns |
| Buffer tpd 1.5-5.9 ns (common to all, one die) | covered by tsk(o) |
| 5 m cable at 5 ns/m = 25 ns; equal untrimmed lengths, +-5 cm | +-0.25 ns |
| Camera input delay | < 300 ns rising (spread not specified, take 0..300) |
| **Bound, rising edge** | **about 302 ns** (450 ns falling: trigger on rising) |
302 ns is 0.0015 % of a 20.8 ms frame (48 fps). Source (Orin software) jitter is common to all cameras and not included; use a hardware PWM for a periodic trigger. Strobe return latency: about 20 ns camera + 25 ns cable + 6 ns buffer. Unmeasured.

**Connectors.** 6 cameras x 3 wires = 18 conductors + 2 shield drains = 20: **J10 Molex Micro-Fit 2x10 (43045-2012)**, latching. Orin side 1 TRIG + 6 returns + 7 grounds = 14: **J11 Micro-Fit 2x7 (43045-1412)**. The 12-pin header in the old harness cannot carry this. Different sizes prevent cross-mating with J9. Camera wire 0.14 mm2 is about 26 AWG: pick the 43030 terminal for 26 AWG. 40-pin end: 2x20 2.54 mm housing (Harwin M20-1072000, UNVERIFIED PN); that header has no lock, so strain-relieve it. J10 is about 30 mm long, one reason the board outline grew to 150x140 mm.

## e) J9 power input
Load at 5 V, 85 % buck efficiency (assumed, unmeasured):
| Term | Typical | Maximum |
|---|---|---|
| 6 cameras (0.96 / 0.98 W) | 1.15 A | 1.18 A |
| 2 hubs (0.644 W; 286 mA@3.3 + 526 mA@1.2 = 1.58 W) | 0.30 A | 0.74 A |
| VCONN allowance (20 mA x 6, ASSUMPTION) | 0.05 | 0.12 |
| Bleeds, muxes, buffers, LEDs | 0.05 | 0.07 |
| **Total** | **1.55 A** | **2.11 A** |
| x 1.4 | 2.2 A | **2.95 A** |
(1.58 W/hub exceeds the HX3 BGA 1 W active limit; used only as an electrical bound.)
Port-guarantee case: 6 x 0.9 + 0.74 + 0.2 = 6.34 A; x1.4 = 8.9 A.
**The "7.0 +-0.5 A" claim is not substantiated** by any load calculation here: actual load is ~2 A, and guaranteeing 900 mA per port needs ~8.9 A derated. Ask the owner what it means.

**Connector:** Molex 43045-0412 (2x2, latching), mate 43025-0400, **18 AWG**, 2 x +5 V, 2 x GND. MF 4.3, wire-to-board, 18 AWG: 8.5 A (2 ckt), 6.5 A (6 ckt); 4 ckt is not tabulated, use 6.5 A per contact (conservative), 30 C rise.
- Pair = 13 A; /1.4 = 9.3 A, above 8.9 A (4.45 A per contact vs 4.64 A derated). Passes both cases. 20 AWG (5.5 A) fails the port-guarantee case.
- Temperature: -40..+105 C (tin) including the 30 C rise (MF 4.5). At 85 C ambient allowed rise 20 C -> 6.5 x sqrt(20/30) = 5.3 A per contact. At the real load (1.5 A per contact) rise is ~2 C.
- MF vibration and shock (50 g) tests are in s6.3; they are not your vibration spectrum.
- Supply at J9: set **5.15-5.25 V** so ports stay >= 4.75 V after eFuse, switch and cable drops.
- D9 SMBJ6.0A TVS (VWM 6.0 V, VBR 6.67-7.37, VC 10.3 V). Reverse polarity: keyed connector only; a reversed source would forward-bias D9 and needs an upstream fuse or current limit.

## f) Upstream power, crystal, receptacle
**eFuse U3/U4: TPS259251DRCR** (auto-retry). 4.5-5.5 V, 30 mohm, OV clamp 6.1 V (5.5-6.75), TA -40..+85. RILIM 100k: 3.4 / 3.75 / 4.05 A (EF 7.5). Per hub load ~1.05 A, x1.4 = 1.5 A; even three ports at 0.9 A + hub 0.4 = 3.1 A stays under the 3.4 A minimum. dVdt 1 nF -> ~5 ms ramp; with ~560 uF downstream, inrush ~0.56 A; COUT limit 1000 uF. EN: 1M to VIN (EF p16, default 4.3 V UVLO). Caveat: the 6.75 V worst-case clamp exceeds the 6 V abs max of HD3SS3220 VDD5; it only matters if the external supply faults high.
The eFuse does not block reverse current; the port switches do.

**Regulators U5/U6: two AP63201WU-7 per hub** (FPWM for low ripple; 2 A vs 526 / 295 mA loads; VIN 3.8-32 V, so tolerant of eFuse clamp). Values from BK Table 1 (p13): 1.2 V: 30.9k/62k, 2.2 uH; 3.3 V: 196k/62k, 6.8 uH; CIN 10 uF, COUT 2 x 22 uF, CBST 100 nF, CFF 100 pF. TA -40..+85. Inductors Coilcraft XAL4020-222ME (5.6 A class) and XAL4030-682ME (-40..+125 C ambient). Check measured ripple against HX3's 20 mVpp on AVDD12/33; keep AN's ferrite + decoupling at the hub.

**Crystal Y1/Y2: NDK NX3225GA-26.000M-STD-CRG-2.** 26 MHz, 3225, +-20 ppm, +-30 ppm over -40..+85 C (total well inside +-150), ESR <= 50 ohm, **CL 8 pF, max drive 200 uW** (https://static.chipdip.ru/lib/055/DOC008055794.pdf). HX3 requires >= 200 uW (AN p9; HX crystal section). Load caps 2 x (8 - 5 pF stray) = **6 pF**. AN's kit part NX3225SA-G4 (10 pF) was rejected: distributor data give only -20..+70 C. Many common 26 MHz parts are rated 100 uW and must not be substituted. Have NDK or a bench measurement confirm oscillation margin.

**USB-C receptacle J1-J8: Molex 105450-0101** (24-pin, right angle, top-mount SMT, PTH shell tabs, 10k cycles; contact ratings 0.25/1.25/5 A; **-30..+85 C**, no screw lock; https://www.farnell.com/datasheets/3669346.pdf). Stock footprint and symbol. **For vibration the screw-hole Molex 2057141001 is the better part** (USB 3.2 Gen 2, -30..+85 C, 1.6 mm PCB) but it has no stock footprint and I could not fetch its sales drawing (molex.com timed out), so no land pattern is given. Get SD-2057141001, draw the footprint, and check the screw geometry against the cable before layout. Neither meets -40 C.
Shield: 1M || 100 nF || 10 nF to GND (AN Fig. 6, p8). AN also puts a BLM21PG221SN1D ferrite in DS VBUS; optional, not listed.

## Temperature summary
| Part | Rating |
|---|---|
| HD3SS3220I, TPS259251, AP63201, NX3225GA | -40..+85 C ambient |
| TPS2552, 1G32, LVC244A | -40..+125 C (TJ / TA / TA) |
| Micro-Fit | -40..+105 C |
| XAL inductors | -40..+125 C |
| T520 polymer | per datasheet; not re-checked here (UNVERIFIED) |
| USB-C receptacle | -30..+85 C (misses -40) |

## Open items / not covered
- ESD arrays on SS/CC/VBUS at the receptacles are not selected; HD3SS3220 is only 2 kV HBM. Recommended before field use.
- HX3 pins not selected here (strapping, DS4 disable, decoupling, RREF, reset): see lane-b and AN.
- KiCad footprint pad counts for the QFN exposed pad, and footprint-vs-datasheet land dimensions, were matched by name/package code, not dimension by dimension. Verify at layout.
- Stock footprint names were checked in the kicad/kicad:10.0 image.

## g) Where the board differs from the Lane 2 paper selections

(Update 2026-12-26: `bom.csv` is now the single BOM, generated from the schematic by `generate_bom.py`; `bom-board.csv` no longer exists. The table below is history.)

`bom.csv`, `power-thermal-environment.md`, `bringup/` and `fab-rfq/` were written against the Lane 2 selections. The schematic, PCB, `harness.json` and `bom-board.csv` follow the column "Board". **The owner has to pick one set**; the two have not been merged.

| Item | Board (this file) | Lane 2 (`bom.csv`) | Trade |
|---|---|---|---|
| J9 power | Molex Micro-Fit 43045-0412 | Mega-Fit 76829-0004 | Mega-Fit has more current margin and covers the 7 A figure; Micro-Fit covers the calculated 2.95 A with margin |
| J10 / Orin sync | Micro-Fit 43045-2012 and J11 43045-1412 | Datamate J-Tek 20-pos and J17 10-pos (P/N TBD) | Datamate is -55..+125 C with jackscrews; Micro-Fit is -40..+105 C, latching, with stock footprints |
| Input eFuse | TPS259251 (-40..+85 C) | TPS25940-Q1 (Grade 1), 1.5 A | Lane 2 has the wider temperature rating |
| Port switch | TPS2552, ~1.0 A limit | TPS2553-Q1 (Grade 1), 0.35 A | 0.35 A protects the budget but is below the 900 mA that the advertised Default USB current allows |
| Bucks | AP63201 (-40..+85 C) | TPS62813-Q1 (Grade 1) | Lane 2 has the wider temperature rating |
| CC / orientation | HD3SS3220 on all 8 ports | discrete Rp/Rd, mux owed | Board implements the mux; do not add external Rp/Rd |
| Board outline | 150 x 140 mm | 60 x 45 mm assumed | 441 placed parts and the connectors do not fit 60 x 45 mm in this design |

## h) Regenerating

- Byte-identical rebuild of the committed files: run `python3 generate_kicad.py` with KiCad 10.0.9's Python. `routes.json` holds the copper; UUIDs are uuid5 / seeded KIID.
- Re-routing from scratch (hours of CPU are not needed, about 40 minutes on one core; needs g++, numpy, KiCad 10): `python3 route.py`, then `tools/finalize_routes.py`, `tools/complete_nets.py` (shields, crystal and other single-ended leftovers), `tools/finalize_routes.py`, `tools/tune_skew.py` (length matching, return and thermal vias), `tools/finalize_routes.py`, `generate_kicad.py`. The committed copper is the best of several such runs, so a re-route will differ in detail. `finalize_routes.py` only removes copper that DRC rejects.
- Netlist, ball map, placement rules and pad-to-pad skew: `python3 tools/verify_netlist.py $PWD`.
- DRC rules are in the generated `.kicad_pro`: clearance and track 0.09 mm, via 0.4 / 0.2 mm (unchanged). The fabricator must confirm them.

## i) Layout decisions (2026-12-26 route pass)

| Item | Decision | Basis / limit |
|---|---|---|
| Router | own negotiated-congestion grid router (`route.py`, `router_core.cpp`) on F.Cu, In2, In5, B.Cu; Freerouting dropped | replaces a flow that left 141 connections open |
| SuperSpeed on In2 | 0.11 mm trace / 0.13 mm gap, offset stripline (0.305 mm core to In1, about 0.084 mm RO4450F to In3), 90.4 ohm | own 2D finite-difference solver only (mesh-extrapolated); **no full-wave cross-check for this layer**. Sensitivity: width -0.02 mm gives 97.8, +0.02 mm with gap -0.02 gives 81.5 ohm, so a controlled-impedance coupon is required |
| Inner hub balls | the two legs of a pair leave the BGA as single traces and couple on In2 outside the via field | uncoupled length is a few mm; no channel simulation |
| Port pitch | J3-J8 at 20.6 mm | the locking plug overmold is 19.4 mm wide |
| Mounting | 25 x M3 in 3.4 mm clearance holes plus 15 enclosure edge grips (and 10 bonded support posts, `thermal-mech/GRIPS.md`) | counted on board ffd338fc 2026-12-27; 40 g and random screen is simulation only (`thermal-mech/GRIPS.md`), nothing tested |
| Hub pedestal | 18 x 18 mm on the back under each hub (outline on B.Fab): only the 43 0201 decoupling capacitors (0.33 mm) inside, nothing above 0.5 mm, no test pads | the gap pad must conform over the capacitors |
| Thermal vias | ground vias within 6 x 6 mm / 18 x 18 mm of centre: U1 8 / 40, U2 10 / 42 (`tools/verify_netlist.py`) | fewer than the 6 % copper fraction over 3 x 3 mm assumed by `thermal-mech/`; thermal result not recomputed; vias in pads must be filled and capped |
| AC capacitors | 100 nF 0201 (was 0402) | smaller pads, room for the pair between them; MPN not selected |
| Parts swap to Grade 1 (TPS25940-Q1, TPS62813-Q1, TPS2553-Q1) | **not done** in this pass | routing came first |
| Crystals | **not acceptable as placed**: load capacitors 8-18 mm from Y1/Y2, about 26-47 mm of trace with vias per crystal net | the hub keep-out used by the placer pushed the capacitors away; move them next to the crystal and re-route before any build |

## j) Temperature baseline (2026-12-27, replaces -40..+125 C)

Floor 0 C (the board never goes below it); as many parts as possible to +125 C; heatsinks for the rest
(Blaze, relayed 2026-12-26). Verdict and per-part table: `thermal-mech/TEMPERATURE.md`; unpowered:
`thermal-mech/SURVIVAL.md`. With surroundings at +125 C no heatsink saves a part rated below its surroundings.
The "Temperature summary" table above describes the earlier part choices.
