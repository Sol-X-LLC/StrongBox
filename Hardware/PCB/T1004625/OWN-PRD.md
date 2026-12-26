# T1004625 OWN-PRD: camera-hub subsystem (our derivation, v0.1, 2026-12-26)

This is **not** Blaze's PRD. The referenced PRD repository is not accessible to us (404). These requirements come only from the original task prompt, the design files on the branch and lane results. Nothing here has been built or measured.

**Main board [ASSUMED]:** the 150x140 mm layout in this directory (commit `55e3753`): ERC 0, DRC 0, **35 unconnected items, so it cannot work yet**. `lane1-revb-qfn/` is an alternate (88-QFN hub, Grade 1 parts) that is far less complete (1693 DRC violations, 182 unconnected); use it as a part-selection reference. Earlier 60x45 mm and 120x90 mm studies are history.

**Tags:** **[PROMPT]** stated in the task prompt; **[DERIVED]** engineering consequence; **[ASSUMED]** our decision, replaceable; **[BLOCKED-EXTERNAL]** needs Blaze, a vendor or hardware.
**Status:** MET-ON-PAPER, NOT MET, UNVERIFIED, OPEN.

## 1. Mission and scope

| ID | Requirement | Tag | Status |
|---|---|---|---|
| M-1 | Lunar lander that survives a 100 mph (44.7 m/s) impact and navigates by computer vision | PROMPT | System level; see D4 |
| M-2 | Vehicle has 12 cameras and 2 Jetson AGX Orin | PROMPT | Context only |
| M-3 | Design ONE subsystem: 6 cameras, 1 Orin, 2 hubs, harness and PCB | PROMPT | In design |
| M-4 | The other half of the vehicle repeats this subsystem unchanged | ASSUMED | Not designed |

## 2. Requirements

### 2.1 Data path
| ID | Requirement | Tag | Status |
|---|---|---|---|
| D-1 | 6x Ximea MU051CG-SY (Sony IMX568, 5 MP, global shutter, USB-C) | PROMPT | Selected |
| D-2 | 2x CYUSB3314-BVXI hubs in parallel, 3 cameras each | PROMPT | Part at risk, see D5 |
| D-3 | Hubs connect to 2x Orin USB 3.2 Type-A ports | PROMPT | Captured |
| D-4 | 1.0 m cables | PROMPT | Modelled in `harness.json` |
| D-5 | Camera 5 MP at 60+ fps; reduced resolution at 200+ fps | PROMPT | **Full-res 60 fps NOT MET:** Ximea lists 48 fps for this camera. 200 fps UNVERIFIED |
| D-6 | Default mode: full resolution, 8-bit, 20 fps per camera, hardware triggered (D1) | ASSUMED | UNVERIFIED |
| D-7 | Fast mode: 2x2 decimated (1236x1032), 8-bit, 60 fps | ASSUMED | UNVERIFIED |
| D-8 | Burst mode: region of interest up to 816x624, 8-bit, 200 fps | ASSUMED | Camera support UNVERIFIED |
| D-9 | Each hub has its own upstream bandwidth on the Orin | ASSUMED | UNVERIFIED. NVIDIA forum replies indicate the devkit Type-A ports share one onboard hub of about 10 Gbps |
| D-10 | SuperSpeed (5 Gbps, 2.5 GHz fundamental) differential impedance 90 ohm, acceptance 81-99 ohm | PROMPT (2.5 GHz); DERIVED (90 ohm) | Geometry MET-ON-PAPER (0.14/0.11 mm, 89.3-90.5 ohm, three solvers). Routing completeness: see `unrouted-nets.md` |
| D-11 | Every downstream port works in both plug orientations (CC detect and SuperSpeed mux, TX AC coupling) | DERIVED | Captured (HD3SS3220 on all 8 ports) |

### 2.2 Synchronisation
| ID | Requirement | Tag | Status |
|---|---|---|---|
| S-1 | GPIO sync/trigger to all 6 cameras | PROMPT | Captured in the schematic |
| S-2 | 18 conductors (trigger, strobe, ground per camera), buffered, on a locking connector | DERIVED | Captured; J10 and J11 are latching Micro-Fit |
| S-3 | Differential trigger skew from buffer and cable at most 10 ns | ASSUMED | UNMEASURED. Camera input delay (300-450 ns) dominates absolute latency |
| S-4 | Camera I/O variant accepts 3.3 V logic (needs the USB-C adapter variant, not a bare 1.8 V board) | ASSUMED | BLOCKED-EXTERNAL: confirm ordering code with Ximea |

### 2.3 Environment
| ID | Requirement | Tag | Status |
|---|---|---|---|
| E-1 | PCB and harness -40 to +125 C, Grade 1 or better, Grade 0 preferred | PROMPT | **NOT MET** with the fixed camera, hub and cables |
| E-2 | Hub is Grade 3 (-40 to +85 C); address with heatsinking | PROMPT | A heatsink cannot fix ambient above the rating (D3) |
| E-3 | -40 to +125 C is the survival range outside a conditioned enclosure | ASSUMED | Not achievable unpowered with these parts (D3) |
| E-4 | Inside the enclosure: hub -20 to +70 C, camera +5 to +40 C | ASSUMED | Targets; no thermal test |
| E-9 | Hub cold-plate sink between -38 and +15 C with a 24 V heater (-20 to +15 C without), through a 0.35 W/K strap | DERIVED from a model (`thermal-mech/DESIGN.md`) | Sink is undefined by any input |
| E-10 | Thermal vias under both hubs and pedestals under the regulators | DERIVED | Not on the branch board |
| E-5 | Heat leaves by conduction and radiation only (vacuum) | DERIVED | thetaJA still-air figures do not apply |
| E-6 | Heater power comes from a separate feed, outside the 7 A budget | ASSUMED | |
| E-7 | Radiation (TID/SEE) and vibration spectrum | BLOCKED-EXTERNAL | No requirement exists |
| E-8 | Outgassing screening of added materials | ASSUMED | Open |

### 2.4 Power
| ID | Requirement | Tag | Status |
|---|---|---|---|
| P-1 | Input "±4 VDC" | PROMPT | **OPEN, NOT MET if it means nominal ±4 V** (A-2) |
| P-2 | Current 7.0 ± 0.5 A | PROMPT | Interpreted in D2 |
| P-3 | Parts rated at least 1.4x nominal | PROMPT | MET-ON-PAPER for actual camera loads only |
| P-4 | External 5.0 V supply, 4.75-5.25 V at the board | ASSUMED | |
| P-5 | One eFuse per hub and one current-limited switch per camera port | DERIVED | Captured |
| P-6 | Supply 5.15-5.25 V at J9 with low source resistance (about 50 mohm or less), so ports stay at 4.75 V or more | DERIVED (simulation with assumed parasitics) | UNMEASURED |
| P-7 | Power parts: Grade 1 (TPS25940-Q1, TPS62813-Q1, TPS2553-Q1) in place of -40 to +85 C parts, per E-1 | DERIVED | See `design-decisions.md` for what the board carries |

### 2.5 Mechanical and fabrication
| ID | Requirement | Tag | Status |
|---|---|---|---|
| F-1 | 8-layer, 1.6 mm, Rogers RO4003C + RO4450F | PROMPT | Stackup captured; fab confirmation BLOCKED-EXTERNAL |
| F-2 | Outline and I/O positions ±0.05 mm | PROMPT | BLOCKED-EXTERNAL: tighter than usual routed-outline capability; needs fab quote |
| F-3 | Trace tolerance ±0.005 mm | PROMPT | BLOCKED-EXTERNAL: much tighter than usual etch capability; needs fab quote. Impedance coupon acceptance (D-10) is our working control |
| F-4 | Locking connectors rated 40 g | PROMPT | **NOT MET:** the fitted USB-C receptacle (Molex 105450-0101) has no screw lock. No g rating found for any connector |
| F-6 | Screw-lock USB-C receptacle (candidate Molex 2057141001, needs its drawing); port centres at least 20.4 mm apart; cables clamped near each plug | DERIVED | Spacing 20.6 mm on J3-J8; receptacle owed |
| F-7 | 11 mounting holes on the 150x140 board at (4,4), (126,4), (4,136), (146,136), (75,4), (4,70), (75,70), (125,65), (83,136), (133,46), (131,104) mm | DERIVED from simulation | Board carries 11 holes, but its three right-hand holes sit further inboard than listed here: 40 g screen gives 0.16 mm clamped, 0.31 mm point support (303/214 Hz). Passes the board-width limit; fails the hole-spacing limit (0.184 mm) with point support |
| F-5 | Board starts at 30x30 mm and grows as parts require | ASSUMED | Board is 150x140 mm (D5) |

## 3. Decisions

### D1. Frame rate and bit depth
Three 2472x2064 cameras share one 5 Gbps upstream. After 8b/10b coding the ceiling is 4.0 Gbps; we plan on 3.2 Gbps sustained [ASSUMED].

| Bits (packed) | Gbit/frame | Max fps/camera at 4.0 Gbps | at 3.2 Gbps |
|---|---|---|---|
| 8 | 0.0408 | 32.7 | 26.1 |
| 10 | 0.0510 | 26.1 | 20.9 |
| 12 | 0.0612 | 21.8 | 17.4 |

| Mode | Total for 3 cameras | Share of 4.0 / 3.2 Gbps |
|---|---|---|
| 2472x2064, 8-bit, 20 fps (default) | 2.45 Gbps | 61 % / 77 % |
| 2472x2064, 8-bit, 24 fps | 2.94 Gbps | 73 % / 92 % |
| 1236x1032, 8-bit, 60 fps | 1.84 Gbps | 46 % / 57 % |
| 816x624, 8-bit, 200 fps | 2.44 Gbps | 61 % / 76 % |

- **Choice:** 20 fps full-res by default. Raise to 24 only if a bench test sustains at least 3.5 Gbps.
- **GNC implication:** at 44.7 m/s the vehicle moves 2.24 m between full-res frames, 0.75 m at 60 fps and 0.22 m at 200 fps. Guidance must propagate state with an IMU between frames, and terminal descent should use the fast or burst mode. Exposure time, not frame rate, sets motion blur.
- **Alternatives:** 12-bit at 16 fps (more dynamic range for lunar shadows, slower); one camera per upstream (needs four more host ports); 10 Gbps hubs (still limited by the camera's 5 Gbps link, but removes the 3:1 sharing; new hub design).
- **Reversal cost:** low for mode changes (software). High for a hub change (board respin).
- **Orin load:** 6 cameras x 20 fps x 5.1 MP = 612 MP/s of raw data to debayer and process; headroom is UNMEASURED.

### D2. Meaning of 7.0 ± 0.5 A
- **Choice [ASSUMED]:** 7 A at 5 V is the rating of the subsystem input (supply, connector, wiring and fault budget). It is not a per-hub figure and not a delivered load.
- **Actual load:** about 1.55 A typical and 2.11 A maximum at 5 V (calculated for the captured parts), 2.95 A with 1.4x. **The board does not draw or deliver 7 A, and no delivery is claimed.**
- **Tree:** 5 V, Micro-Fit J9 (43045-0412, 2x +5 V, 2x GND, 6.5 A per contact, which covers 1.4x of 7 A across the pair; Mega-Fit is the higher-margin alternative), one eFuse per hub, per-port switch per camera, bucks for 3.3 V and 1.2 V.
- **Port limit:** 0.35 A with a Grade 1 switch (TPS2553-Q1), because each camera draws 0.196 A at most. Six ports faulting at this limit total 2.1 A.
- **Conflict to resolve:** the first layout used TPS2552 at about 1.0 A minimum, which honours the 900 mA USB default advertisement. Six such ports can draw 6.7 A at maximum limit, close to the whole budget, and the per-hub eFuse would trip first. The requirement owner decides compliance versus protection; changing it is one resistor (and possibly the switch part).
- **Alternatives:** 900 mA guaranteed per port (5.70 A, 7.98 A derated: fails the budget); 7 A per hub (14 A input: no load justifies it); 7 A at 12 V with a 5 V buck (see A-2).
- **Reversal cost:** low for limits; medium for a different input voltage.

### D3. Temperature
- **Choice [ASSUMED]:** -40 to +125 C is the external survival environment. Parts operate inside a conditioned zone (cold plate, MLI, heaters on a separate feed, hardware cutouts) that keeps the hub at or below 85 C ambient and the camera within 0 to 50 C.
- **Frozen-part gap:** the camera's storage rating is -25 to +70 C, and the cables and sync connectors also stop short. **Passive insulation only delays the soak**, so arbitrary-duration unpowered survival at -40/+125 C is not achievable with these parts. A heatsink cannot bring a part below the temperature of what it is attached to, and there is no air in vacuum.
- **Alternatives:** substitute Grade 1 parts (CYUSB3314 automotive QFN reaches +105 C, still short; no qualifying camera identified); redefine survival as time-limited or keep-alive powered; relocate electronics to a temperature-controlled bay.
- **Reversal cost:** high (enclosure, camera or both).
- **Modelled design** (`thermal-mech/`, not built; section 8 of its `DESIGN.md` covers the 150x140 board, where the hottest allowed sink falls to 3.5 C at 1 W per hub with pessimistic conductivity, 26 C nominal): 6061 enclosure with pedestals and gap pads; 47 ohm heater on a separate feed (up to 12.9 W needed at -40 C); two thermostats and two sensors. With design-case board conductivity the worst operating sink band is -20 to +15 C unheated and -38 to +15 C heated at 24 V. At a -40 C sink it is 0.6 W short at 24 V; 28 V covers it.
- **Survival while unpowered fails** on camera, cables, sync connectors, USB-C receptacles and J9. Insulation only delays soak (8-16 min time constant for the hub box). With the strap connected the plate stays at or below 80 C only if the sink is at or below about 69 C.
- **Open inputs:** sink temperature and conductance, survival duration, heater feed voltage and energy budget.

### D4. 40 g versus a 100 mph impact
- **Choice [ASSUMED]:** 40 g is a quasi-static design load and connector requirement. The 100 mph event is a separate energy-absorption problem belonging to the vehicle.
- **Numbers:** stopping 44.7 m/s at a constant 40 g takes 2.55 m (114 ms). A half-sine pulse peaking at 40 g takes 4.0 m. Stopping within 100 mm means about 1,000 g.
- **Supported:** the frame passes 40 g static in the preliminary beam model (`lane-sims-impact.md`), with local corner yield unresolved.
- **Electronics box** (`impact-electronics/ANALYSIS.md` section 9, simulation with assumed masses): the 150x140 board on its original four holes deflects 1.3-2.1 mm at 40 g against a 0.575 mm screen and **fails**. Eleven mounts give 0.09-0.17 mm (first mode 278-395 Hz). Stopping distances of 25 / 100 / 300 mm give at best 4076 / 1019 / 340 g. A short-stroke isolator can be worse than rigid mounting.
- **New requirements [DERIVED]:** clamp every cable close to its plug (about 5 N per connector at 40 g, against 24 N with 1 m loose); keep connector footprints at least 5 mm clear of mounting holes; fit the F-7 mount pattern; support any heatsink or strap from the chassis, not the hub package.
- **Not supported:** survival of a 100 mph impact by this subsystem, its connectors or the vehicle.
- **Alternatives:** long-stroke crush structure or ground-side absorption; a powered or retro-braked terminal descent; local isolators (help only shock pulses, not the velocity change).
- **Reversal cost:** high; affects vehicle layout.

### D5. Board, hub lifecycle, redundancy
- **Size:** 30x30 mm cannot hold eight USB-C connectors and two hubs. The first 60x45 mm board could not be assembled; the captured parts need 150x140 mm. Owner to confirm that outline.
- **Hub lifecycle:** datasheet 001-73643 Rev *W (2026-08-13) removes the CYUSB3314-BVXI BGA from the ordering table, while the product page still says active. **[ASSUMED]** the current layout keeps the prompt's BVXI BGA (ball map verified against Rev *U); move to the 88-pin QFN CYUSB3314-88LTXI if Infineon will not confirm supply. Keeping the BGA follows the prompt but risks last-time-buy; choosing QFN departs from the named part. BLOCKED-EXTERNAL: written supply status, and owner approval of any substitution. Distributor stock was zero at DigiKey with other distributors holding some (2026-12-26). Reversal cost: high (footprint and layout).
- **Redundancy:** two hubs give only partial fault tolerance. **Single points of failure:** one PCB, one 5 V input (J9), one sync connector, the sync buffers if fed from one hub rail, and the one Orin. Losing a hub loses three cameras.

## 4. Assumptions log

| ID | Assumption | Basis | Sensitivity | What Blaze's PRD could change | Action when access is granted |
|---|---|---|---|---|---|
| A-1 | 20 fps full-res 8-bit | D1 arithmetic | High: GNC design | Required fps, bit depth, ROI | Re-run D1; reconsider hub topology |
| A-2 | 5 V nominal input; "±4 VDC" not implemented | Cameras need 4.5-5.5 V; board parts are 5 V class | **High:** a wider or higher input needs a front-end converter and new eFuse | Nominal voltage and meaning of ±4 V | If the range exceeds 4.75-5.25 V, add a buck or buck-boost and re-budget |
| A-3 | 7 A is the input rating at 5 V | Load is under 2 A | High | Rail, scope, continuous or peak | Re-size connector, fuses, copper |
| A-4 | Port limit 0.35 A | Camera 0.196 A | Medium: inrush unmeasured | USB compliance demand | Raise limit, re-check budget |
| A-5 | -40/+125 C is survival, external | Part ratings | **High** | Operating at +125 C on the part | Part substitution or relocation |
| A-6 | 40 g is quasi-static | Physics in D4 | High | A shock spectrum | Re-run structural and isolator analysis |
| A-7 | 3.2 Gbps sustained per upstream, independent | USB 3 practice | High for fps | Host carrier and topology | Measure; move one hub to Type-C if shared |
| A-8 | 3.3 V camera trigger (USB-C adapter variant) | Ximea manual | Medium: wrong variant can damage I/O | Camera ordering code | Confirm before powering |
| A-9 | 90 ohm ±10 % | USB 3 practice | Medium | Tighter tolerance | Change stackup or coupon limits |
| A-10 | Vacuum, conduction only | Lunar use | High for thermal | Sink data | Re-run thermal model |
| A-12 | Heater feed 24 V, separate from the 7 A input | Thermal design | Medium | Available bus voltage and power | Re-size heater |
| A-11 | BVXI BGA can still be bought | Infineon product page | High | Accept the QFN part | Re-capture and re-route the hubs |

## 5. Needs Blaze, a vendor or hardware

1. PRD reconciliation against sections 2-4.
2. Vendor: hub lifecycle, camera variant and price, cable temperature ratings, fab tolerance and stackup quote.
3. Fabrication, assembly, bring-up, USB streaming, TDR, thermal-vacuum, vibration and shock tests (`bringup/`).
4. Export classification before sharing outside the US.
