# T1004625 thermal-vacuum (TVAC) test plan

Status: plan only. Board is PRELIMINARY, not fab-ready; nothing has been built, powered or measured. Branch commit 5a7036b.

**External -40..+125 C is NOT MET with the frozen parts, operating or unpowered** (PTE 5.1). Camera is 0..50 C operating, -25..+70 C storage; hub is -40..+105 C ambient (CYUSB3314-88LTXS; the limits in the tables below were set for the earlier +85 C part and are not yet re-derived); cables are narrower than -40..+125 C. This plan cannot and does not try to demonstrate that range. No step puts a rated part outside its rating.

Source tags: PTE = `power-thermal-environment.md`; SIM = `sims/thermal/NOTES.md`; SL = `sims/thermal/sink_limits.csv`; MP = `sims/thermal/model_properties.json`; RAD = `sims/thermal/radiation.csv`; TVM = `thermal_vacuum_model.py` / `thermal-vacuum-results.txt`; LB = `lane-b-datasheet-power-thermal.md`; LC = `lane-c-si-stackup-harness.md`; BOM = `bom.csv`.

Per dispatch brief, unverified on branch: another lane is replacing the design with QFN88 CYUSB3314-88LTXS on 120x90 mm (ERC 0, routing in progress). Every number below that depends on package or geometry is for the 60x45 mm BGA board and must be redone (see "Re-check when QFN88 design lands").

## 1. Ratings envelope and limits

Operating limit, inhibit and abort values chosen here are ASSUMPTION unless tagged.

| Item | Rating (source) | Test control limit | ABORT (heaters and DUT power off, sink to 20 C) |
|---|---|---|---|
| Hub local temperature (board top beside package) | ambient -40..+85, TJ <= 125 (LB 1.7) | -20..+70 (PTE 5.2) | > 80 (PTE 5.4 cutout) or < -30 (PTE 5.4 inhibit) |
| Hub junction, calculated T_local + P x 12 C/W | 125 (LB 1.7) | <= 100 | > 110 |
| Camera housing | ambient 0..50, housing <= 65 (BOM CAM1-6) | +5..+40 (PTE 5.2) | > 55 (PTE 5.4 cutout); powered and < +2 (PTE 5.4) |
| Camera unpowered | -25..+70 (LB 2) | -15..+60 | < -20 or > 65 |
| A-to-C cable W01/W02 | -30..+80 (BOM) | -20..+70 | < -25 or > 75 |
| M5 sync cable W09-W14 | -25..+80 (BOM) | -15..+70 | < -20 or > 75 |
| C-to-C cable W03-W08 | **UNVERIFIED** (BOM) | Gate: no temperature exposure until vendor rating is on file (TV-02); room ambient only | outside vendor rating less 5 K |
| USB-C receptacles J1-J8 | -30..+85 class, exact P/N TBD (LC 3.2; BOM) | -20..+70 (PTE 5.2) | < -25 or > 80; confirm once P/N fixed |
| J9 Mega-Fit, tin | -40..+105 (BOM) | <= 85 | > 95 |
| Buffers, eFuses, switches, bucks | -40..+125 (BOM) | not limiting | follow hub local limit |
| Heater film, TIM, MLI, sensors | SPEC-TBD (BOM) | no use until P/N, rating and outgassing data on file | per datasheet |

An independent hardware over-temperature trip (not the DUT, not the chamber PC) cuts heater and DUT supplies; thermocouple open or data-logger loss also trips it (ASSUMPTION).

## 2. What the models assume, and where they disagree

SIM sink model: B-face contact only; `holes` = 1.6-3.2 mm annuli at 4 mounting holes (92 mm2), `edge` = 2 mm perimeter strip (395 mm2), `backside` = whole face via TIM (2666 mm2); R_sink is the interface only (plate-to-coolant adds Q x R). Vias case = 3x3 mm array per hub, 6 % Cu; **as-routed board has zero vias**. Heat: hubs at (24,12), (24,33) mm, bucks at (32,42), (40,6), 85 % efficiency. k (W/mK): Cu 385, RO4003C 0.71, RO4450F 0.65; homogenised 18.2 in-plane, 0.78 through (MP). Copper coverage assumed: planes 0.85-0.90, F.Cu/signal 0.10, B.Cu 0.05.

**The two thermal models DISAGREE** (recorded, not resolved; SIM is used for setpoints because it is the more conservative and models board spreading):

| # | PTE 5.3 / TVM | sims/thermal | Effect |
|---|---|---|---|
| D1 | TJ = T_plate + P(12 + R_if 2..10); at 70 C plate TJ 79-92 C, "junction is not the constraint" | 4 holes, no vias, R 1, 0.72 W: rise 62.0 K (SIM), so at 70 C sink TJ = 70+62.0+8.6 = 140.6 C | PTE omits board conduction; junction and local ambient ARE constraints |
| D2 | Junction-to-plate rise 9.0-22 K (0.644 x 14 to 1.0 x 22) | 71 K holes/no vias, 48 K holes/vias, 21 K backside/vias (SIM) | Only backside+vias approaches PTE |
| D3 | Hub zone plate at 70 C is acceptable | Local <= 85 C at 70 C plate needs rise <= 15 K; only backside+vias (12.2 K) of SIM's listed cases | Plate 70 C is unsafe for hole or edge mounting |
| D4 | G_plate >= 0.086 W/K (11.6 K/W) suffices for 20 C sink | At R 10 K/W, holes/no vias rise 80.4 K, so board 100 C at 20 C sink | PTE conductance budget insufficient |
| D5 | R_if is per hub, junction to plate | R_sink is whole-board contact to plate | Not the same quantity; do not substitute |
| D6 | Board heat 1.54 W typ / 2.37 W limit (includes 0.02 W switches) | adds 0.72 W/hub case, 1.69 W; no switch loss | Minor, consistent |
| D7 | Vias + gap pad + plate under board (PTE 5.4) | That is `backside`+vias, not the as-routed board; needs insulating TIM and clear B face (SIM) | PTE describes an unimplemented design |

Also: SIM applies theta_JC 12 C/W (BGA junction-to-case) to board temperature; theta_JB is unknown (SIM). SIM's footprints (3x3, 8x8 mm) do not equal the 6x6 mm BGA body (LB 1). Neither model covers cameras, connectors or cables as heat paths. SIM sink limits by TJ alone (54 C for holes/no vias, TJ 125) are **not safe setpoints**: the 85 C local rating binds first (23 C).

**Headline risk:** 4-hole mounting, no vias, R 1: board = 25 + 62.0 = 87 C at a room-temperature sink, above the hub's 85 C ambient rating (SIM).

## 3. Test articles and configurations

| Article | Content | Purpose |
|---|---|---|
| A0 thermal surrogate, no vias | Same outline, stackup and copper coverage; film/chip resistors at the 4 SIM heat locations | Correlate SIM without needing a working board |
| A1 thermal surrogate, vias | A0 plus 3x3 mm via arrays (about 25 x 0.3 mm drill, 25 um plate; SIM) | Validate via benefit |
| B functional board | Powered hubs, real enumeration | Blocked until a routed, assembled board exists |
| C zone assemblies | Board enclosure and one camera enclosure with plate, MLI, heaters, mass simulators | G_par, heater sizing, control |

Surrogate power: 0.720 W per hub site + 0.127 W per buck site = 1.694 W (0.72 x (1/0.85 - 1) = 0.127; SIM). Measure V and I four-wire at the board.

| Config | Sink contact | Vias (article) | SIM rise K at k x1 / x0.5 (R 1, 0.72 W; SL) | Max sink for board <= 70 C, k x1 / k x0.5 (= 70 - rise) |
|---|---|---|---|---|
| S1 | 4 holes | no (A0) | 62.0 / 121.1 | 8 / -51 |
| S2 | 4 holes | yes (A1) | 39.5 / 76.3 | 30 / -6 |
| S3 | edge strip | no (A0) | 43.1 / 83.8 | 27 / -14 |
| S4 | edge strip | yes (A1) | 20.7 / 38.9 | 49 / 31 |
| S5 | backside + TIM | no (A0) | 35.7 / 68.8 | 34 / 1 |
| S6 | backside + TIM | yes (A1) | 12.2 / 21.0 | 58 / 49 |

Rises with no sim printout are 85 minus SL `Tsink_max_Tboard85_R1`.

## 4. Instrumentation

Thermocouples: type T, 36 AWG (ASSUMPTION; lead leak about 1 mW at 60 K for 0.3 m, from kA/L = 385 x 1.27e-8/0.3 = 1.6e-5 W/K), thermally staked with low-outgassing epoxy (SPEC). Co-calibrate all channels isothermally to +-0.2 K (ASSUMPTION). Coordinates are SIM/`.kicad_pcb` mm.

| TC | Location | Measures |
|---|---|---|
| T1, T2 | Top face at hub heater edge, (24,12), (24,33); on B also package top | Hub rise, TJ estimate |
| T3, T4 | Bottom face under each hub (in a relief groove in the plate for backside) | Through-board rise, via effect |
| T5, T6 | (32,42), (40,6) | Buck sites |
| T7, T8 | (12,22.5), (48,22.5) | In-plane gradient, k_eff |
| T9-T12 | Board at mounting annuli / edge strip nearest (3,3), (57,3), (3,42), (57,42) | Board side of interface |
| T13-T16 | Plate directly opposite T9-T12 | Plate side; R_sink |
| T17, T18 | Plate coolant inlet/outlet | Plate-to-coolant R |
| T19, T20 | Shroud | Radiation environment |
| T21-T26 | Each camera housing (hottest face) | 55 C abort, camera zone |
| T27-T32 | Cable jackets at coldest/hottest point; J9 body; J3, J6 shells | Cable and connector ratings |
| T33, T34 | Enclosure inner wall, outer MLI | G_par |

## 5. Correlation points: validate or falsify each assumption

Pass/falsify bands are ASSUMPTION. Steady state = all TCs change < 0.5 K in 30 min (ASSUMPTION). Predictions include radiation where stated: shroud = sink temperature (as RAD), and board emissivity 0.8 lowers the hub by about 9 K (25 C) to 12 K (85 C) (SIM). Solder-mask emissivity must be measured on a coupon; comparing bare conduction numbers against a radiating board would falsely "validate" a low k.

| Assumption | Test point | Prediction | Falsified if | Action |
|---|---|---|---|---|
| C1 k_eff x1 | S1 (A0), sink 0 C | rise 62.0 K conduction only; about 53 K at emissivity 0.8 (RAD 25 C: 61.6 -> 52.8) | radiation-corrected rise differs > 15 % | Fit k scale between SL x0.5/x1/x2, re-run sweep |
| C2 vias benefit | S2 vs S1, same sink and power | 62.0 -> 39.5 K | reduction < 15 K | Re-derive via area/plating; cross-section a coupon |
| C3 edge contact | S3, S4 | 43.1, 20.7 K | error > 15 % | Re-model real clamp geometry |
| C4 backside contact | S5, S6 | 35.7, 12.2 K | error > 15 % or > 3 K | Check TIM voids, flatness |
| C5 R_sink = 1 K/W | All S: R = (mean T9-T12 - mean T13-T16) / Q | <= 1 K/W | > 1 K/W; > 3 K/W invalidates the config's setpoints (rise 66.6 K at R 3, S1, SIM) | Record torque/TIM; use measured R with SL interpolation |
| C6 R_sink sensitivity | S1 with deliberately loosened torque or thin shim | slope per SIM table: 62.0 (R1), 80.4 (R10) K | trend differs > 15 % | Fix contact model |
| C7 linearity in power | S1 at 0.5x, 0.644, 0.72, 1.0 W/hub | 55.4 / 62.0 / 86.0 K at 0.644/0.72/1.0 (SIM) | non-linear > 5 % after radiation correction | Look for leaks or temperature-dependent contact |
| C8 radiation term | S1 at two shroud temperatures, sink fixed; repeat with low-emissivity cover | emissivity 0.1 about 1.5-2.5 K, 0.8 about 9-12 K (SIM) | outside band by > 3 K | Fit effective emissivity and view factor |
| C9 buck loss | S1 with buck resistors off/on | about +4 K (SIM) | outside 2-6 K | Use measured efficiency |
| C10 source footprint | Calculate from C1 with measured pad size | 3x3 62.0 K vs 8x8 40.0 K (SIM) | actual package footprint outside those | Re-run with real exposed pad |
| C11 TJ path theta_JC 12 | B only: package-top TC vs T1 | theta_JB unknown (SIM) | cannot be closed without a die sensor | Keep TJ limit margin |
| C12 G_par (PTE 5.3) | C, shroud stepped within cable/part ratings, heater power at fixed internal T | G_par 0.02-0.10 W/K (TVM, assumed) | > 0.10 W/K | Rework MLI/mounts; resize heaters |
| C13 heaters (TVM) | C, shroud -20 C, internal +10 C | Q = G_par x 30 - Q_int (scaled from TVM formula) | duty differs > 25 % from fitted G_par | Re-budget separate thermal feed |

R_sink resolution: at Q 1.69 W and R 1 K/W the drop is 1.7 K; use differential pairs to +-0.1 K (ASSUMPTION), about +-8 % (sqrt(2) x 0.1 / 1.7).

## 6. Procedure

| Step | Action | Exit criterion (ASSUMPTION unless tagged) |
|---|---|---|
| TV-01 Readiness review | Freeze article revision; confirm geometry matches the model; list deviations | Signed list |
| TV-02 Ratings and materials gate | Vendor temperature ratings for C-to-C cable, receptacles; vacuum compatibility of camera (UNVERIFIED, no source); outgassing (TML/CVCM) for every added material (PTE 5.3; LC has RO4003C/RO4450F only) | Unrated or unscreened items excluded from chamber; without a C-to-C rating, TV-11, TV-13 and TV-14 are blocked |
| TV-03 GSE and feedthroughs | Qualify power, sync and USB 3 feedthroughs at room pressure with the full cable path; no source shows 5 Gbps works through a chamber wall (UNVERIFIED) | 30 min stream, zero link resets, cameras outside temperature stress |
| TV-04 Safety trips | Calibrate TCs; force each trip (over-temp, open TC, logger loss, pressure rise) | All trips cut power |
| TV-05 Ambient baseline | Room pressure, plate 20 C, 50 % power then full; record V, I, temperatures. Not a vacuum result | Below control limits |
| TV-06 Pump-down | Unpowered, plate and shroud 20 C; <= 1e-4 Pa before any thermal point | Pressure held; no trip above 1e-2 Pa |
| TV-07 First power, each config | Sink = -20 C, **50 % power** (rise halves: S1 k x0.5 gives -20 + 60.5 = 41 C); extrapolate to full power before raising. If predicted full-power board > 70 C, stay derated | Extrapolation recorded |
| TV-08 Correlation, S1-S6 (A0/A1) | Full power (only where TV-07 predicts board <= 70 C, else derated) at sinks -20, 0 C, and the S-row maximum from section 3 recomputed with measured rise: T_sink = 70 - rise_meas | C1-C10 data, each at steady state |
| TV-09 Model update | Fit k scale, R_sink, emissivity; re-run `study.py`; publish revised setpoints | Residual <= 10 % on held-out point |
| TV-10 Zone balance (C) | C12, C13; shroud -20, 20, 60 C only while every exposed cable and part stays inside section 1 limits | G_par, heater duty |
| TV-11 Camera zone | Camera powered streaming (0.96 W, LB 2), housing held +5, +25, +40 C | Frames continuous, no drops logged; housing < 55 C |
| TV-12 Interlock verification | Camera VBUS inhibit outside +2..+48 C, hub inhibit below -30 C, cutouts 55/80 C (PTE 5.4) using simulated sensor inputs, not by overheating parts | Each trip point within +-2 K |
| TV-13 Cold start | Board soak unpowered -20 C, power on; cameras soak +5 C (never below rating), power on | 10/10 enumerations of hubs and cameras |
| TV-14 Functional hot/cold plateaus (B) | Hub zone local -20 and +70 C, camera zone +5 and +40 C; 6-camera stream plus sync; 1 h dwell; record link errors, ripple (<= 20 mV p-p gate, LB), sync skew | Against acceptance criteria doc |
| TV-15 Unpowered soak (storage) | Whole assembly -15 and +60 C, 2 h each (inside camera -25..+70); C-to-C only if TV-02 rated it. Then repeat TV-05 | No functional change |
| TV-16 J9/power path | At the imposed 6 A/circuit (PTE 3.2) using a load on a J9 test coupon, not through the present board tracks (2 mm B.Cu pair: 1.08-1.53 W at 7 A, SIM) | J9 < 85 C; rise recorded |
| TV-17 Return and inspection | 20 C, dry-gas repressurise, inspect, torque witness marks, rerun baseline | Delta recorded; deviations closed |

Chamber profile: ramp <= 1 K/min; dwell to steady state; order pump-down, cold (-20), ambient (0/20), hot (sink per row), zone tests, functional plateaus, unpowered soak, baseline. No bake-out above 50 C with cameras or cables installed. One cycle for correlation; qualification cycle count is a PRD unknown.

No step uses -40 or +125 C on powered or rated hardware. A shroud at those temperatures would only be legitimate for a heater/mass-simulator enclosure with no rated part inside, and would prove nothing about the harness (PTE 5.2).

## 7. Re-check when QFN88 design lands

- SIM geometry: 120x90 outline, heat locations, hole and edge contacts, exposed pad and via array, copper coverage, vias actually routed; re-run sweep and replace sections 3 and 5 numbers.
- Package: theta_JC/JB for CYUSB3314-88LTXS (LB 1.7 has conflicting QFN values 18.9 vs 1.62 C/W, UNVERIFIED); ambient/TJ rating and power limit of the exact ordering code.
- Pin/ball names, refdes (U1/U2, U5/U6), test points, TC coordinates, feedthrough pinout.
- PTE zone layout, abort table rows for any new part, board mass and time constants.

## PRD-dependent unknowns

- Meaning of -40..+125 C (operating, survival, external or local), duration, cycle count and dwell.
- Sink temperature, conductance, radiator view, solar/lunar IR; vacuum level.
- Whether the programme accepts conditioned zones, substitute parts, or a changed requirement (PTE 5.1); heater power budget and feed.
- Required frame rate/bit depth/ROI (sets dissipation), vibration/outgassing limits, qualification vs engineering test levels.
- 7 A meaning and rail (PTE 3.1).

## Design gaps that block this test

1. No routed, functional board: zero vias and 5 V not connected to the plane (SIM); new QFN88 routing not on this branch.
2. No thermal vias, cold plate, mounting design or TIM; B face has not been verified clear for `backside`.
3. No test points, temperature sensors or die-temperature access found in the schematic/PCB; no supervisor, heaters, cutouts or interlocks implemented (PTE 6), so TV-12 has nothing to test yet.
4. eFuses, per-port switches, buffers and CC network are paper only (PTE 6); no CC means cable orientation must be labelled.
5. No enclosure or camera mount design; camera dissipation path, mass and vacuum compatibility unknown.
6. C-to-C cable temperature rating UNVERIFIED; receptacle, heater, sensor, TIM, MLI P/Ns SPEC-TBD (BOM).
7. No USB 3 vacuum feedthrough or in-chamber host solution identified.
