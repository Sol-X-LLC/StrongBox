# Lane R: lunar lander camera GNC, first-principles requirements (2026-12-26)

Scripts and their real output are in `R-sims/`: `reqs.py`, `thermal.py`, `impact.py`, `board.py`, each with a `.out` file. Run with `python3 X.py`; `board.py` needs `uv run --with numpy python board.py`.

## 0. Findings that shape the design

1. **A 100 mph impact is not a 40 g case.** At 44.7 m/s, holding 40 g needs 2.55 m of stopping distance (4.0 m for a half-sine pulse). With 100 mm of crush the box sees about 1020 g (1600 g half-sine). Treat 40 g as the hard-landing structural case, and 100 mph as a crash with no functional requirement.
2. **Noon at the equator does not close thermally** with a passive radiator. A polar site with an anti-sun vertical or zenith radiator does.
3. **Surviving the night is very expensive.** About 30 kg of battery per box for 354 h even with a heat switch. Baseline is day-only.
4. **Cross-strapping the cameras buys almost nothing**, because the compute string dominates failure probability.
5. **A 150 x 105 mm board on 4 mounting points fails the Steinberg screen badly** (margin about 0.1) at GEVS qualification levels.

## 1. Mission assumptions everything hangs on

| ID | Assumption | Value |
|---|---|---|
| A1 | Landing site | South polar, sun elevation a few degrees |
| A2 | Vision GNC span | 15 km to touchdown (orbit TRN optional); powered descent about 15 min |
| A3 | Surface life | Day only; camera GNC off after landing |
| A4 | Lander | Has its own IMU, altimeter or velocimeter, and a flight computer (FC) that arbitrates |
| A5 | Camera | Global-shutter mono, 1920x1200, 12 bit, 70 deg HFOV (f = 1371 px, IFOV 729 urad), about 1.5 W |
| A6 | Launcher | Falcon 9 class; box qualified to GEVS |

## 2. Requirements

### 2.1 Imaging, timing, data

| ID | Requirement | Tag and basis |
|---|---|---|
| R1 | 2 independent subsystems, each with 6 cameras and 1 Jetson AGX Orin (12 + 2) | [GIVEN] |
| R2 | Survive harsh thermal and impact environment | [GIVEN], quantified below |
| R3 | Capture at 10 Hz baseline, 20 Hz capability | [DERIVED] For 30 px or less of frame-to-frame flow: fps = v_h f/(30 h) = 5.2 Hz at 15 km and 1.7 km/s, 4.6 Hz at 10 m and 1 m/s. Rotation at 10 deg/s is 239 px/s, giving 8 Hz. At 20 deg/s it is 16 Hz |
| R4 | Resolution 1920x1200 or better | [DERIVED] GSD = h/1371: 10.9 m at 15 km, 7.3 cm at 100 m, 7 mm at 10 m. A 0.30 m rock at 3 px is detectable from 137 m or lower |
| R5 | Exposure 2 ms or less, adjustable; global shutter | [DERIVED] 0.5 px blur: 3.2 ms at 15 km, 2.1 ms at 10 deg/s, 1.0 ms at 20 deg/s. Low polar sun makes SNR at short exposure a test item |
| R6 | Stereo (baseline about 1.5 m) credited for hazard depth only below about 30-50 m; monocular or SfM plus altimeter above that | [DERIVED] sigma_z = z^2 (0.2 px)/(f B): 0.09 m at 30 m, 0.24 m at 50 m, 0.97 m at 100 m. B = 1.5 m is [ASSUMED] |
| R7 | Capture-to-measurement latency 100 ms or less (250 ms worst case); measurements time-tagged at mid-exposure and fused as delayed states with IMU propagation | [DERIVED] Unpropagated, 100 ms is 170 m at 1.7 km/s. Propagated, 3 m/s^2 of unmodelled acceleration gives 1.5 cm at 100 ms and 38 cm at 500 ms. The 100 ms figure is [ASSUMED] as achievable |
| R8 | Navigation measurement rate 5 Hz or more (10 Hz goal) | [ASSUMED] |
| R9 | All 6 cameras hardware-triggered, skew 10 us or less; camera-to-IMU and subsystem-to-FC time error 100 us or less | [DERIVED] 0.5 m at 1673 m/s is 299 us; 0.1 px at 10 deg/s is 418 us. 100 us gives 3x margin |
| R10 | Ingest per subsystem 1.7 Gb/s at 10 Hz, 3.3 Gb/s at 20 Hz (0.55 Gb/s per camera) | [DERIVED] 6 x 1920 x 1200 x 12 bit x fps. DRAM at 16 bit is 553 MB/s at 20 Hz. Fits AGX Orin's 16 CSI-2 lanes and 6 cameras ([tech brief](https://www.nvidia.com/content/dam/en-zz/Solutions/gtcf21/jetson-orin/nvidia-jetson-agx-orin-technical-brief.pdf)) |
| R11 | Raw logging optional: 190 GB (10 Hz) or 375 GB (20 Hz) per 15 min descent. Logging must never block navigation | [DERIVED] |
| R12 | Output to FC: state or bearing measurements, covariance, hazard map, health; well under 10 Mb/s | [ASSUMED] |

### 2.2 FDIR and redundancy

| ID | Requirement | Tag and basis |
|---|---|---|
| R13 | Both subsystems powered and computing through descent (hot-hot). No cold spare | [DERIVED] Reboot after a fault is assumed 30-60 s, against a 15 min descent |
| R14 | No cross-strapping of camera video. Cross-strap only outputs (each subsystem to each FC bus), time sync, power feeds (each subsystem from a separately protected feed) and health | [DERIVED] With p_compute = 0.03 and p_camera = 0.005, needing 4 of 6 cameras ([ASSUMED]): P(loss) is 0.00090 isolated and 0.00090 with a perfect cross-strap, 0.0029 with a 0.2% switch failure, 0.0109 at 1% |
| R15 | Control common cause: separate power protection, harness routing and mounting; no shared clock that can stop both; consider dissimilar software or a degraded mode | [DERIVED] A beta factor of 0.1 adds 0.0030, which is 3x the independent-failure loss |
| R16 | Each subsystem meets its own field-of-view coverage alone; one dead camera degrades and does not kill | [ASSUMED] |
| R17 | The two units cannot out-vote each other. The FC arbitrates using self-reported covariance and integrity flags checked against IMU and altimeter; fail-silent on failed self-test | [DERIVED] 2 channels give detection only; a third reference is needed for isolation |
| R18 | Watchdog external to the Orin, per-rail latch-up current limit and power cycle, ECC on, boot from redundant images, per-camera frame counters and CRC, stuck or dust-obscured image detection | [ASSUMED] design practice |

### 2.3 Power (per subsystem)

| ID | Requirement | Tag and basis |
|---|---|---|
| R19 | P_in = (P_Orin + 6 x 1.5 W cameras + 8 W capture + 4 W storage + 3 W misc) / 0.85 + P_heater | [DERIVED] form; all coefficients [ASSUMED] |
| R20 | 15 / 30 / 60 W Orin modes give 46 / 64 / 99 W input. Budget 30 W mode: 64 W each, 128 W for the pair, 200 W peak for the pair at 60 W mode | [DERIVED] |
| R21 | Use the industrial module (AGX Orin Industrial): TTP -40 to 85 C, up to 75 W, 10 yr. The commercial part is -25 to 80 C | [DERIVED] from the [data sheet](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5380/Jetson_AGX_Orin_Series_Data_Sheet_DS-10662-001_v1.5.pdf). Design limit 70 C TTP |

### 2.4 Thermal

| ID | Requirement | Tag and basis |
|---|---|---|
| R22 | Environment: surface 18 K (permanently shadowed) to 394 K (equator noon); night about 95 K | [DERIVED] [NASA Lunar Surface Data Book](https://ntrs.nasa.gov/api/citations/20250002845/downloads/M2M-30044%20Lunar%20Surface%20Data%20Book%20Baseline_Final.pdf); Diviner 387-397 K day, about 95 K pre-dawn ([Williams 2017](https://www.sciencedirect.com/science/article/pii/S0019103516304869)) |
| R23 | Radiator 0.16 m^2 per box for 30 W continuous (0.09 at 15 W, 0.39 at 60 W), anti-sun vertical, polar, surface 200 K, TTP 70 C or less | [DERIVED] `thermal.py` section 1 |
| R24 | Box-to-radiator conductance 4 W/K or more (heat pipe or thick strap) | [DERIVED] At 30 W: 1 / 2 / 4 / 8 W/K give 0.25 / 0.16 / 0.13 / 0.12 m^2. At 60 W: 1.00 / 0.39 / 0.27 / 0.23 m^2 |
| R25 | For descent only, thermal mass is enough: no-radiator peak TTP from 20 C over 15 min is 34 / 42 / 59 C (15 / 30 / 60 W). A radiator is needed for any long powered phase (10 h at 30 W with 0.10 m^2 reaches 94 C) | [DERIVED] section 3; assumes 3.2 kg of box thermal mass |
| R26 | Survival heater about 10 W per box with a heat switch or LHP, 23 W without (hold -35 C, 95 K sink) | [DERIVED] section 4 |
| R27 | Night: not required. It would cost 3.5 kWh (about 30 kg battery) per box for 354 h with heat switch, 8.2 kWh (69 kg) without; 150 h darkness costs 12.5 kg with heat switch | [DERIVED] 150 Wh/kg at 80% DoD [ASSUMED]; 150 h maximum continuous darkness is the Data Book default |
| R28 | Camera heads: MLI, sun shade, isolating mount of about 0.05 W/K; electronics rated -40 to +105 C | [DERIVED]/[ASSUMED] Equilibria: sun on lens at equator noon 96 C, polar shaded -3 C, shadow powered -95 C, off at night -153 C. Holding -35 C in the dark takes 2.7 / 6.2 / 24 W per camera at 0.02 / 0.05 / 0.2 W/K (16 / 37 / 144 W per six). The time constant is about 1 h (180 J/K over 0.05 W/K), so preheat rather than hold continuously |

### 2.5 Mechanical

| ID | Requirement | Tag and basis |
|---|---|---|
| R29 | Random vibration, box level: GEVS qualification 14.1 grms (0.16 g^2/Hz, 50-800 Hz), acceptance 10.0 grms | [DERIVED] [GSFC-STD-7000B](https://standards.nasa.gov/sites/default/files/standards/GSFC/B/0/gsfc-std-7000b_signature_cycle_04_28_2021_fixed_links.pdf) Table 2.4-3 (22.7 kg or less). Falcon 9 predicted level at the adapter is only 5.13 grms |
| R30 | Separation shock: SRS 30 g at 100 Hz, 1000 g at 1-10 kHz (envelope at spacecraft interface) | [DERIVED] [Falcon User's Guide 2025](https://spacex.com/assets/media/falcon-users-guide-2025-05-09.pdf) section 5. At 1 kHz this is 1.56 m/s pseudo-velocity, above the 1.27 m/s screening limit, so test it and keep attenuating joints |
| R31 | Hard landing: 40 g quasi-static on any axis, box and camera mounts, functional afterwards | [ASSUMED] It is generous: Apollo LM design touchdown was 3.05 m/s vertical maximum and 1.2 m/s horizontal ([NASA TN](https://ntrs.nasa.gov/api/citations/19720018253/downloads/19720018253.pdf)), which needs only 12-19 mm of stroke at 40 g. 6 m/s needs 46-72 mm |
| R32 | 100 mph: no functional requirement. If data recovery is wanted, harden only a small memory module | [DERIVED] see section 4 |
| R33 | Carrier board first mode 300 Hz or more, with 9-12 or more mounting points or a stiffening frame, thickness 2.4 mm | [DERIVED] `board.py`, section 5 |

### 2.6 Radiation and life

| ID | Requirement | Tag and basis |
|---|---|---|
| R34 | GCR background: 13.2 uGy/h(Si), which is 0.032 rad/day, 0.44 rad per 14 days, 12 rad/yr | [DERIVED] [Chang'E-4 LND](https://www.science.org/doi/10.1126/sciadv.aaz1334). Cross-check: [LRO](https://scholars.unh.edu/cgi/viewcontent.cgi?article=1188&context=physics_facpub) measured 12.2 rad in 333 days behind 130 mil Al in a quiet period |
| R35 | TID design level 2 krad(Si): 1 krad solar particle event allowance times a margin of 2 | [ASSUMED] No shielded event transport run was done. Published Orin NX data show survival past 36 krad(Si) ([SCC 2024](https://doi.org/10.1109/scc61854.2024.00019)). Cameras, deserializers and storage need their own lot test |
| R36 | SEE: non-destructive upsets and hangs tolerated by R13 and R18; latch-up screened by proton test of the flight configuration | [ASSUMED] An AGX Orin proton test exists ([IEEE REDW 2023](https://ieeexplore.ieee.org/document/10265818)); I did not read its results, so **SEFI rate is the biggest unquantified risk** |
| R37 | Operating life: under 200 powered hours (ground test excluded); mission transit plus one lunar day (30 days or less) | [ASSUMED] |

## 3. Sensitivity

| Assumption | If wrong by | What changes |
|---|---|---|
| Polar site (A1) | Equatorial noon | 30 W mode needs 41 m^2 at alpha 0.3 (in effect fails); 0.43 m^2 at alpha 0.2. Needs different landing time, louvers or PCM. A vertical radiator fails outright |
| Radiator anti-sun | Sun on it | alpha 0.3 fails; alpha 0.2 needs 0.58 m^2; alpha 0.1 needs 0.25 m^2 |
| Local surface 200 K | 300 / 350 K | 0.16 m^2 becomes 0.27 / 0.93 m^2 |
| TTP limit 70 C (equator case, alpha 0.2) | 60 / 80 C | 0.43 m^2 becomes 0.69 / 0.30 m^2 |
| Orin 30 W | 60 W | Radiator 0.16 to 0.39 m^2; pair power 128 to 200 W |
| Day only (A3) | One night required | +30 kg battery per box with heat switch (69 kg without) plus a heat switch or LHP |
| 40 g landing | 100 g local peak | Board static deflection x2.5; stroke for 3 m/s falls to 5 mm; recheck mounts and connectors, module is rated 50 g operating |
| Body rate 10 deg/s | 20 deg/s | 20 Hz and 1 ms exposure; data 3.3 Gb/s; lighting margin halves |
| HFOV 70 deg | 40 deg (narrow TRN pair) | f goes to 2640 px: GSD 1.9x better, hazard ceiling 260 m, blur and fps limits 1.9x tighter, less coverage |
| Stereo B = 1.5 m | 0.75 m | Depth error doubles; stereo useful only below about 20-35 m |
| TID 1 krad SPE | 10x (10 krad) | Orin data still shows margin; COTS cameras, flash and regulators may not. Add spot shielding and lot tests |
| p_compute 0.03 | 0.10 | Loss rises from 0.0009 to about 0.01; cross-strap still does not help (compute pairs dominate) |
| Fast reboot unnecessary (hot-hot) | Both units hit by one SPE | Common-mode reset during descent; needs IMU coast through about 60 s |
| Thermal mass 3.2 kg | 1.6 kg | Descent temperature rise roughly doubles (30 W: about 22 K to 40 K), still under 70 C from 20 C start, not from 40 C |

## 4. Impact physics (`impact.py`)

Constant pulse: s = v^2/(2 a). Half-sine to rest: a_peak = pi v^2/(4 s), so it needs pi/2 more stroke for the same peak.

| v (m/s) | 40 g const / half-sine | 140 g const | 1000 g const |
|---|---|---|---|
| 3.05 | 12 / 19 mm | 3.4 mm | 0.5 mm |
| 6 | 46 / 72 mm | 13 mm | 1.8 mm |
| 15 | 0.29 / 0.45 m | 82 mm | 11 mm |
| 44.7 | 2.55 / 4.0 m | 0.73 m | 102 mm |

- 44.7 m/s equals a 617 m free fall on the Moon. A 4 kg box carries 4.0 kJ.
- The module's ratings are 50 g / 6 ms operating, and 140 g / 2 ms and 50 g / 6 ms non-operating. These are qualification levels, not failure levels.
- A plausible box design target is 40 g quasi-static operating with margin, plus separation-shock qualification. Surviving several hundred g with a COTS module on a board-to-board connector should not be claimed without test.
- Staying at 140 g from 44.7 m/s would need about 1 m of crush material (70% usable). That is not packageable, and the lander would be destroyed anyway.
- Bolts: at 40 g the load is 1.6 kN on 4 kg; 4 x M4 give about 3.2 kN of friction capacity ([ASSUMED] 4 kN preload, mu = 0.2). At 1000 g the load is 39 kN.

## 5. Board dynamics (`board.py`)

Rayleigh-Ritz plate on point supports; validated on the corner-supported square (lambda 7.11 against 7.12 in the literature). Steinberg limit Z = 0.00022 B/(C h r sqrt(L)), inch units, with C = 1.75, L = 35 mm, component at centre ([reference](https://www.vibrationdata.com/tutorials2/shock_severity_electronics.pdf)). Response uses Miles' equation at GEVS qualification.

Board 2.4 mm thick, 0.28 kg:

| Points | f1 (Hz) | 40 g static (mm) | 3-sigma Z (mm), Q=10 to sqrt(f) | Margin (allow 0.170 mm / Z) |
|---|---|---|---|---|
| 4 | 90 | 1.58 | 1.37 | 0.12 |
| 5 | 217 | 0.13 | 0.37-0.45 | 0.38-0.46 |
| 6 | 201 | 0.32 | 0.42-0.49 | 0.34-0.41 |
| 8 | 292 | 0.18 | 0.24-0.31 | 0.55-0.72 |
| 9 | 381 | 0.04 | 0.16-0.22 | 0.77-1.07 |
| 12 | 815 | 0.013 | 0.05-0.08 | 2.0-3.4 |

- At 1.6 mm, only 12 points pass (margin 1.5-2.2).
- At 0.5 kg board mass, 9 points give 0.53-0.69.
- Limits of the model: rigid chassis (no chassis amplification), smeared mass, idealised point supports. Steinberg is an empirical screen.
- The 100 x 87 mm Orin module should be bolted to the chassis or cold wall through its own thermal plate, not hung from the carrier. That also restricts where carrier mounting points can go.

## 6. Open items

1. SEFI and latch-up rates for the flight module and camera chain (read the AGX Orin test, then test).
2. Landing site, landing time and descent attitude profile from the lander team. These drive thermal and frame rate.
3. Imaging SNR at 1-2 ms under grazing sun and in shadow. An illuminator or longer exposure near touchdown may be needed.
4. Plume dust obscuration below about 30 m: navigation must coast on IMU and altimeter.
5. Chassis-level FEA and a vibration and shock test. Thermal-vacuum correlation of the node model (every conductance in it is assumed).
