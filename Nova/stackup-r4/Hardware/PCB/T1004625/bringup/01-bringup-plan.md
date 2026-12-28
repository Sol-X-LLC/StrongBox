# T1004625 electrical bring-up plan (BU-nn)

Status: **plan only.** The board is preliminary and not fab-ready. Nothing has been built or measured. Baseline: branch `Xmas-Token-Maxxing`, commit `5a7036b`.
The captured design cannot be powered or tested as it stands (see "Design gaps that block this test"). This plan applies to the first article that implements the intended design of `power-thermal-environment.md` (PTE).

## 0. Sources and tags

| Tag | File (in `Hardware/PCB/T1004625/`) |
|---|---|
| PTE §n | `power-thermal-environment.md` |
| LB §n | `lane-b-datasheet-power-thermal.md` |
| LC §n | `lane-c-si-stackup-harness.md` |
| SIM | `lane-sims-impact.md` |
| NOTES, BOM, GEN, SCH, PCB, HJ | `Notes.md`, `bom.csv`, `generate_kicad.py`, `.kicad_sch`, `.kicad_pcb`, `harness.json` |

Every limit marked **A** is an ASSUMPTION chosen by this plan, to be approved before use. **UNM** = unmeasured or unverified.

Source conflicts that affect bring-up:

| Topic | Conflict | Handling here |
|---|---|---|
| Input voltage | LC §4.4: AUX feed designed at 15 V (XIMEA 12–20 V brick). PTE §3, BOM: 5 V at J9 | Use 5 V. **Never connect a 12–24 V XIMEA brick** |
| Downstream cable | LC §4 harness assumes A-to-C. PTE §0: locking C-to-C | C-to-C |
| J9 design limit | PTE §3.2, BOM: 6 A/circuit. HJ note and `generate_harness.py`: 5 A/circuit | Test at 6 A, the stricter thermal case |
| Camera VBUS floor | LB §2: camera 4.5–5.5 V. LC §5 item 3: 4.75 V floor | Pass at 4.75 V; below 4.5 V is a stop |
| Ref designators | PTE §0 / BOM: U3–U4 eFuses, U5–U10 port switches, U11–U14 bucks. GEN: U5/U6 are "Buck" blocks, no switches | Plan names functions, not refs, for switches and bucks |
| J10 | PTE §2: 20-pos. GEN: "SYNC-12P" | 20-pos (HJ) |

## 1. Expected values

| Item | Value | Source |
|---|---|---|
| Board input, typical / worst | 1.46 A / 1.65 A at 5 V (85 % buck efficiency assumed) | PTE §3.1, LB §4.1 |
| Per hub domain, typical / worst | 0.73 / 0.82 A | PTE §3.1 |
| Hub eFuse limit | 1.5 A nominal, ±8 % = 1.38–1.62 A | PTE §3.3 |
| Port switch limit | 0.35 A nominal; tolerance UNM | PTE §3.3 |
| Camera idle / typ / max | 0.188 / 0.192 / 0.196 A; inrush and enumeration current UNM | LB §2 |
| 3.3 V rail | 3.0–3.6 V; 92 mA typ (3 SS devices), 286 mA max | LB §1.3, §1.6 |
| 1.2 V rail | 1.14–1.26 V; 283 mA typ (3 SS devices), 526 mA max | LB §1.3, §1.6 |
| Ripple | ≤100 mVpp core/IO; ≤20 mVpp AVDD12/AVDD33 | LB §1.3 |
| Rail ramp | 0.2–50 V/ms, monotonic | LB §1.3 |
| Reset | No 1.2/3.3 V order required; RESETN low until both stable; RC time constant ≥5 ms (example 10 kΩ + 1.5 µF = 15 ms) | LB §1.3, §1.8 |

## 2. General stop criteria (apply to every step)

Remove J9 power, record the state, do not re-apply until the cause is found.

| ID | Stop condition |
|---|---|
| S1 | J9 voltage above 5.5 V or reverse polarity. 5.5 V is the camera maximum (LB §2) |
| S2 | Supply enters current limit unexpectedly, or input current exceeds the stage limit |
| S3 | 1.2 V or 3.3 V outside the §1 range, non-monotonic, or oscillating |
| S4 | Any camera-port VBUS above 5.5 V, or below 4.5 V while streaming (LB §2) |
| S5 | Any part, connector or conductor more than 20 °C above its neighbourhood within 60 s (A); any case above 70 °C at room ambient (A) |
| S6 | Camera housing above 55 °C (A; PTE §5.4 cutout; rating 65 °C, LB §2) |
| S7 | Smoke, smell, arcing, discoloration, or a latch or screw-lock found loose |
| S8 | Current on any unpowered rail or host VBUS from backfeed |

## 3. Procedure

### BU-01 Design release check (paper, before ordering or powering)
- Confirm every item in "Design gaps" is closed: ERC and DRC clean, netlist matches PTE §3, land patterns checked against current datasheets.
- Confirm hub straps: MODE_SEL[1:0] = 1:1 for internal ROM; US_OVRCURR pulled high 10 kΩ; RESERVED1 pulled high 10 kΩ; RREF_SS 200 Ω 1 %; RREF_USB2 6.04 kΩ 1 %; 26 MHz ±150 ppm (LB §1.2, §1.4, §1.5, §1.8).
- Confirm PWREN polarity and OVRCURR polarity against the ordered TPS2553-Q1 variant (PTE §0). Pin-strap support on the BGA is unresolved: AN91378 says QFN88 only, the datasheet pin table shows straps on BGA balls (LB §1.4).
- Pass: signed checklist, no open item.

### BU-02 Unpowered inspection
- Visual and magnification check: orientation of hubs, eFuses, switches, bucks, buffers, polarised capacitors, ESD parts. X-ray the hub joints (BGA or QFN).
- Resistance to GND on: 5 V input, each eFuse output, each 3.3 V and 1.2 V rail, six port VBUS, J1 VBUS, J2 VBUS. Pass (A): no rail below 10 Ω; A and B domain readings within 20 % of each other.
- Isolation, pass >100 kΩ (A): J1 VBUS to J2 VBUS; J1/J2 VBUS to 5 V and to every port VBUS (PTE §3: upstream VBUS is detect only). Discharge resistors on J1/J2 VBUS go to GND, so measure between nets.
- CHASSIS to GND: matches the chosen RC termination (LB §1.8).
- Harness: continuity on all W01–W16 cores. **Verify M5 pin 1 = GPIO_GND, 3 = IN, 4 = OUT and pigtail colours on a sample before any camera is powered** (PTE §2, LC §4.5). Check W15 polarity end to end.
- Confirm the fitted camera GPIO variant. If it is the 24 V IEC input (ON ≥4 V), stop: the 3.3 V buffer design is wrong (PTE §2).

### BU-03 First power, no cameras, no host, no W09–W14
- Bench supply at 5.00 V through W15 (or an equivalent keyed lead), current limit 0.2 A (A), then 0.5 A (A) once inrush is understood. Scope on 5 V input and input current.
- Ramp once slowly, then apply by hot switch. Record inrush peak and duration (UNM).
- Check TVS part is not conducting at 5.25 V (A). Do not test its clamp with the board connected; no surge energy spec exists (BOM D-TVS).
- Pass: no stop condition; idle current recorded. Hub suspend power is 37.8 mW each (LB §1.6); buck, switch and buffer quiescent currents are UNM, so no idle limit is claimed.

### BU-04 eFuse and buck sequencing (per domain A, then B)
- Capture 5 V, eFuse output, 3.3 V, 1.2 V, RESETN on one trigger.
- Pass: §1 ramp, range and ripple (20 MHz bandwidth limit, short ground spring, A); RESETN stays low until both rails are in range and then for ≥5 ms (LB §1.8).
- eFuse soft start: three 150 µF port capacitors (PTE §3.3) are charged only when the port switches enable; 450 µF × 5 V = 2.25 mC, so charging all three together at 1.38 A takes at least 1.6 ms. dVdt and rail bulk values are not yet chosen (PTE §3.3).
- Power cycle 20 times (A), including off times of 10 ms, 100 ms, 1 s (A). Pass: every cycle reaches the same state; no latched eFuse.
- Brownout: ramp input 5.0 to 0 V and back at about 1 V/s (A). HX3 has no internal brownout detector (LB §1.8), so record RESETN and hub recovery.

### BU-05 Hub clock, straps and reset
- Read strap levels with rails up and RESETN held low.
- Crystal: verify 26 MHz through a low-capacitance active probe or a clock output; do not rely on a 10 pF passive probe (A). Start 20 times (A).
- Release RESETN, connect one host port at a time with no cameras. Pass: hub appears in `lsusb -t` at 5 Gbps and 480 Mbps. Failure in one plug orientation is expected, see BU-11.
- PWREN for DS1–DS3 asserts after enumeration; DS4 stays off (PTE §0).

### BU-06 Hub eFuse limit and fault checks (domain without cameras)
| Test | Method | Pass |
|---|---|---|
| Limit | Electronic load on eFuse output, ramp from 1.0 A | Trips within 1.38–1.62 A (PTE §3.3) |
| Short | Low-inductance MOSFET short, ≤0.1 Ω (A) | Other domain 5 V stays ≥4.75 V (A) and its hub does not reset |
| Latch or retry | Hold the short 5 s (A) | Matches the ordered variant; latch-off preferred (PTE §3.3); recovery by documented means |
| Fault signal | Observe FLT | Asserts and reaches supervisor / Orin GPIO (net owed, PTE §3.3) |
| Reverse block | J9 off, feed eFuse output 5.0 V, limit 50 mA (A) | Input side does not rise; reverse current ≤1 mA (A) |

Known margin to check: 3 × 0.35 A + hub rails 0.235 A (1.0 W / 0.85 / 5 V) = 1.285 A, only 0.095 A below the eFuse minimum of 1.38 A. With the switch tolerance UNM, three simultaneous port overloads may trip the hub eFuse and take down the hub.

### BU-07 Per-port switch limits and fault injection (all six ports)
| Test | Method | Pass |
|---|---|---|
| Normal load | 0.196 A, then 0.274 A (1.4 × 0.196, PTE §3.3) | No fault for 10 min (A) |
| Limit point | Ramp load until limiting; record value | Above 0.274 A and within the datasheet band for the fitted RILM (RILM not chosen, UNM) |
| Hard short | Short at the far end of a 1 m C-to-C cable and at the receptacle | FAULT reaches HX3 OVRCURR; host logs over-current on that port only |
| Neighbours | Stream on the other five ports during the short | No disconnect, no frame errors attributable to the event, their VBUS ≥4.75 V |
| Sustained short | 10 min (A) | Temperature within S5; defined recovery |
| Two, then three ports shorted | Same domain | Record whether the hub eFuse trips (see BU-06 margin); other domain unaffected |
| Enable control | Disable port from host (`uhubctl` or sysfs, support UNM) | VBUS falls below 0.8 V within 500 ms (A) |
| Reverse | Switch off, apply 5.0 V to port VBUS, limit 50 mA (A) | No rail energised; current recorded (PTE §3.3 open item) |

### BU-08 VBUS droop: camera hot-plug and load
Budget at the camera connector with 5.00 V at J9 and a 4.75 V floor: 250 mV. Known terms: W15 14 mV at 1.65 A (PTE §3.2) and 1 m 22 AWG cable 21 mV at 0.196 A (PTE §1), leaving 215 mV for eFuse, port switch, PCB and connectors (all UNM). Cable gauge is a spec, not verified (PTE §1).

- Instrument: scope, ≥20 MHz bandwidth (A), ≥100 ms capture with peak detect. Probe camera-end VBUS with a USB-C breakout in line, plus 5 V input, domain 5 V and one neighbour port. Current probe on the plugged port.
- Cases, 10 repetitions each (A): (a) one camera hot-plug with the other five idle; (b) same with five streaming; (c) unplug under streaming; (d) all six enabled together at power-up; (e) streaming start on all six; (f) electronic load step 0 to 0.196 A, then to 0.35 A.
- Repeat at J9 = 4.75 V and 5.25 V (A) to find the input tolerance. The source tolerance is not specified in the branch.

| Measurement | Pass (all A unless cited) |
|---|---|
| Steady VBUS at camera, 0.196 A | ≥4.75 V (LC §5) |
| Transient on non-plugged ports | Dip ≤330 mV and never below 4.5 V (LB §2); no disconnect or reset |
| 1.2 V and 3.3 V during plug | Stay in §1 range |
| Plugged port | Reaches steady state, no FAULT latch, enumerates |
| Unplugged port | Discharges below 0.8 V within 500 ms |

If inrush trips 0.35 A, raise toward 0.5 A only with measured data (PTE §3.3), then repeat BU-06 and BU-07. Camera maximum is 48 fps (NOTES); load cases use the highest mode the link sustains.

### BU-09 Full load and input connector temperature rise
- Six cameras streaming for 1 h (A; LC §5 asks ≥1 h per port). Record input current against 1.46 A typ / 1.65 A worst. Above 1.81 A (1.65 + 10 %, A) is a stop.
- Per-rail current and buck efficiency (85 % is assumed, LB §4).
- J9 temperature rise at the imposed limit: drive 6 A per circuit on a J9/W15 coupon or with the board's downstream circuits isolated, **not through the eFuses**. Pass: rise ≤30 °C (A) after stabilising.
- Do not run 7 A through the as-drawn board: SIM gives 1.1–1.5 W in the 2 mm tracks at 7 A.
- The "7.0 ± 0.5 A" rail and meaning are unresolved (PTE §3.1). If it means 900 mA on all six ports (5.70 A, 7.98 A derated), this design fails it by construction and the 0.35 A switches must trip.

### BU-10 CC network verification (only after it is designed)
**Implemented today: nothing.** No Rp, no Rd, no CC controller. SCH has a single "CC" pin per connector on an unconnected net, numbered B8; in the standard USB Type-C pinout (external to the branch) B8 is SBU2 and CC1/CC2 are A5/B5.

Planned requirement (PTE §3.4, BOM R-CC): J1/J2 Rd 5.1 kΩ on CC1 and CC2 to GND; J3–J8 Rp 56 kΩ to 5 V on CC1 and CC2.
- Unpowered: measure each CC pin to GND on J1/J2 (pass 5.1 kΩ ±10 %, A) and to 5 V on J3–J8 (pass 56 kΩ ±10 %, A). CC1 and CC2 must be independent nodes.
- Powered, camera attached: exactly one CC pin per port shows the Rp/Rd divider, about 5 × 5.1 / (56 + 5.1) = 0.42 V; the camera-side Rd is UNM (PTE §3.4). Swaps to the other pin when the plug is flipped.
- Note: Rp alone does not gate VBUS. Port VBUS is controlled by HX3 PWREN, not by CC detection, so VBUS is present on an empty receptacle. This needs a USB-C compliance decision.

### BU-11 SuperSpeed orientation
**Implemented today: no orientation mux and no dual-lane routing.** Only TX1/RX1 (A2/A3, B10/B11) are captured. Expect SuperSpeed in one plug orientation per port; USB 2.0 is also absent downstream in SCH, so the other orientation may show nothing.
- With the current intent (no mux): for each of the eight ports, try both cable orientations at both ends, record link speed (`lsusb -t`), label the working orientation on cable and receptacle (PTE §1), and lock the screws. This is a characterisation step, **not** a pass of USB-C orientation.
- Pass once a mux exists (A): 8 ports × both orientations at both ends × 10 replugs (A), 5 Gbps every time, no new error counts over 10 min.
- SS signal integrity is separate: 90 Ω is not met as routed (108.8 Ω bare / 103.8 Ω masked, NOTES, SIM). Coupon TDR 90 Ω ±10 % comes first (LC §5).

### BU-12 GPIO sync and trigger path: levels and safety
- Before cameras: buffers disabled during power-up (OE held inactive until rails good, PTE §2). Pass: no output pulse on any TRIGn or J17 STROBEn over 20 power cycles (A).
- Static levels with a pattern generator at J17 (3.3 V): TRIGn high ≥2.0 V and ≤3.8 V, low ≤0.3 V at the cable far end (strictest of the two variants, PTE §2).
- Strobe input: drive J10 STROBEn low 0.8 V / high 3.3 V; check J17 output polarity and channel mapping 1–6 (IN/OUT swap is the classic error, LC §4.5).
- Power one domain only: toggle TRIG_IN and strobes. Pass: the unpowered domain draws no rail voltage above 0.3 V (A).
- ESD clamp and 100 Ω + 1 MΩ network present (PTE §2); W16 and J9 grounds bonded as designed, check for ground offset ≤100 mV between Orin and board (A).

### BU-13 Trigger skew through buffers and harness
Setup: scope ≥500 MHz, ≥2 GS/s (A), matched probes deskewed on one common edge (record residual), short ground springs. Source edge at J17 TRIG_IN, 10 Hz to 48 Hz (A). Use the six final 5 m untrimmed cables W09–W14.

| Point | Measure | Limit |
|---|---|---|
| P1 J17 TRIG_IN to buffer output (6 ch) | Delay per channel | ≤5.9 ns max tpd at 3.3 V (PTE §2) |
| P2 J10 TRIGn | Skew max − min across 6; A-buffer vs B-buffer separately | Record; ≤5 ns (A) |
| P3 camera-end M5 IN, terminated by the camera | Delay, skew, rise time, overshoot | Skew ≤10 ns buffer + cable (PTE §2 allocation); overshoot within −0.5 to 3.8 V |
| Same, both rising and falling edge | 1000 edges each (A), report mean, peak-to-peak | As above |
| Cable only | Swap two cables, confirm skew follows cable | Length term ≈±0.25 ns for ±50 mm (PTE §2) |

- Nominal cable delay ≈5 m × 5 ns/m = 25 ns, common to all six (PTE §2).
- Probe points P1 and P2 need test points that do not exist. P3 needs an inline M5 breakout, whose added length must be identical on each channel.
- Camera response: fire a fast LED visible to all six cameras and sweep the LED pulse delay, or capture each camera's strobe OUT at J10 and J17. Camera input delay is <300 ns rising / <450 ns falling and unit variation is UNM (PTE §2), so **electrical skew ≤10 ns does not prove exposure sync**. No exposure-skew limit exists without the PRD.
- Strobe return path: measure J10 to J17 channel skew; limit ≤10 ns (A).

### BU-14 Exit record
- Record per board serial: every step result, scope captures, fitted part variants, ambient, instrument IDs, design commit.
- Bring-up passes only at room ambient. It gives no evidence for −40…+125 °C (NOT MET with frozen parts, PTE §5.1), vacuum, vibration or impact.

## 4. Re-check after the QFN88 replacement lands

Per dispatch brief, unverified on this branch: the design is moving to QFN88 CYUSB3314-88LTXS, 120 × 90 mm, ERC 0, routing in progress. Re-check:

| Area | What changes |
|---|---|
| BU-01, BU-05 | All ball names in LB §1.2 are BGA balls; redo pin numbers, straps (AN91378 strap guidance is for QFN88), exposed pad, decoupling |
| §1 | Temperature grade, θ values and power limit of the -88LTXS orderable (-40..+105 C ambient per 002-11899); the 1 W limit quoted is BGA-specific (LB §1.1) |
| BU-02 | Solder inspection method (exposed pad voiding), footprint, resistance baselines |
| BU-04–BU-13 | Ref designators, test point names, probe access, port mapping, CC and mux content of the new schematic |
| BU-09, SI | SIM geometry, thermal model and 2 mm track Joule heat are for the 60 × 45 mm layout; rerun |

## PRD-dependent unknowns
- Rail and meaning of "7.0 ± 0.5 A" (actual load or 900 mA per port).
- 5 V source tolerance, ripple, surge and hot-plug conditions; reverse-polarity requirement.
- Whether cameras are hot-plugged in service, and the allowed disturbance to other cameras.
- Trigger rate, exposure-sync tolerance, strobe use, Orin GPIO voltage and pins.
- Required frame rate, bit depth and ROI (sets the streaming load case).
- Plug orientation / USB-C compliance requirement, and redundancy expectation (one J9, one board, one sync header: NOTES).
- Fault policy: latch-off or auto-retry, and fault reporting to the Orin.
- Environment for acceptance (operating or survival temperature, vacuum, vibration).

## Design gaps that block this test

From reading GEN, SCH and PCB at `5a7036b`; confirm against the replacement design.

| # | Gap | Blocks |
|---|---|---|
| G1 | No power path: J9 pins are on `J9_*` nets, not `VBUS_5V`/`GND`; eFuse and buck outputs (`U3_VOUT`…`U6_VOUT`) do not reach `VDD12_*`/`VDD33_*` | BU-03 onward |
| G2 | No per-port VBUS switches; `VBUS_DS*` nets are unconnected; 150 µF port capacitors sit on `VBUS_5V` (GEN) | BU-06–BU-08 |
| G3 | eFuse and buck symbols are generic 5-pin blocks: no limit resistor, dVdt, FLT, feedback or inductor | BU-04, BU-06 |
| G4 | Hub has no PWREN, OVRCURR, MODE_SEL, strap, RREF pins; RESETN net has no RC or supervisor; crystal is one pin, no load caps | BU-05, BU-07 |
| G5 | Hub `VBUS_IN` is on `VBUS_5V`; J1 and J2 VBUS are tied together on `VBUS_US_SENSE` and do not reach the hub, contrary to PTE §3 | BU-02, BU-05 |
| G6 | Downstream D+/D− absent from hub symbol and copper | BU-05, BU-11 |
| G7 | No CC network; CC pin mis-numbered; no CC2; single VBUS and GND pin per receptacle | BU-10 |
| G8 | No SuperSpeed orientation mux or second lane pair; no AC-coupling capacitors (NOTES) | BU-11 |
| G9 | J10 is a placeholder power-type block; no J17, no SN74LVC244A buffers, no series/pull/ESD parts | BU-12, BU-13 |
| G10 | No test points anywhere; no rail isolation links or current shunts for staged power-up and current measurement | BU-03–BU-09, BU-13 |
| G11 | No vias, unconnected copper, overlapping/touching power tracks, BGA land pattern not verified (NOTES) | All |
| G12 | No TVS, input bulk, supervisor or thermal interlocks (PTE §5.4, §6) | BU-03, BU-04 |

Requested for the next layout (A): test points on 5 V in, both eFuse outputs, four rails, RESETN ×2, six port VBUS, EN and FAULT per port, J17 and buffer outputs, with a ground point beside each group; 0 Ω links or shunts in each domain and rail.
