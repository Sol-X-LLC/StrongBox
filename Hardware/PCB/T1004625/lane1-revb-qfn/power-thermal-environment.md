# T1004625 harness / power / BOM / thermal-environment design (Lane 2)

> **Rev B errata (2026-12-25):** SN74LVC244A-Q1 tpd max is **7.2 ns over −40…125 °C** (5.9 ns is the −40…85 °C figure). J10 is **Harwin M80-5102042** (M80-5001442 is a 14-pos right-angle part); J17 is M80-5101042. An HD3SS3220 CC controller + SS orientation mux per USB-C port now exists (the "until a mux is added" text is historical). The hub is the 88-QFN CYUSB3314-88LTXI (BGA removed in datasheet Rev *W). The board is 120×90 mm. Canonical values: `Notes.md`, `bom.csv`.


Date: 2026-12-25. Base: PR #4 head `e05689801ccf00ceaea43a3d80f4c2566d0974e6`
(read back from GitHub before this lane). Status: **design completion on
paper — not fab-ready, not flight-ready.** The schematic/PCB do not yet
implement J9/J10 reselection, per-port switches, sync buffers, CC
network, or thermal vias; those are layout/schematic changes owed.
Sourced values cite lane-b/lane-c or the sources at the end; everything
else is labelled ASSUMPTION, CALCULATED, SPEC (procurement requirement,
exact part TBD), or UNVERIFIED. No value here was measured on hardware.

## 0. Decisions frozen by this lane

| Item | Decision | Replaces |
|---|---|---|
| Harness model | `harness.json` regenerated as harness.design JSON v1.3, 16 per-cable objects W01–W16, 27 connectors, 16 bundles with lengths (`generate_harness.py`, structural validation in-generator; app import still to verify) | Range objects `W03-W08`, `W09-W14`, sync in neither bundle |
| Downstream cables W03–W08 | Locking **C-to-C both ends**, 1.0 m, Newnex `U4S5C02C02-010` (USB 3.2, 60 W 20 V/3 A, dual screw-lock both ends [S7]); operating temperature **UNVERIFIED** | A-to-C (could not mate) |
| Upstream cables W01–W02 | A-to-C 1.0 m Newnex `U3HLA01C12-010`, −30…+80 °C, 5 V/3 A [S8]; Type-A end P-clamped (no lock exists) | — |
| Sync distribution J10 | Harwin Datamate J-Tek **20-pos (10+10) jackscrew**, −55…+125 °C, 3 A/contact family [S9]; 18 conductors = 6×(TRIG, STROBE, GND) + shield drain + spare; exact board/mating P/Ns TBD verify | 12P header (18 conductors could not fit) |
| Sync input J17 (new) | Datamate J-Tek 10-pos: TRIG_IN + STROBE1–6 + 2×GND + shield drain; W16 trunk from Orin GPIO, 1.0 m max | Sync assumed straight from Orin GPIO |
| Sync buffers | 4× `SN74LVC244A-Q1` (AEC-Q100, −40…+125 °C, max tpd 5.9 ns @3.3 V [S10]): trigger A/B + strobe A/B, split by hub power domain | No buffer, no level/jitter budget |
| Power inlet J9 | Molex Mega-Fit 4-pos dual-row header `76829-0004` (tin, −40…+105 °C, family up to 23 A/circuit [S11][S12]), 2×+5 V + 2×GND, **imposed design limit 6 A/circuit**; W15 feed 4×14 AWG, 1.0 m max | Binder M5 class 1 A/contact (≈2 A max) |
| Per-hub protection | `TPS25940-Q1` eFuse per hub (AEC-Q100 Grade 1 −40…+125 °C, 0.6–5.3 A adjustable, reverse-current blocking [S13]), limit set 1.5 A nominal | Unspecified per-hub eFuse |
| Per-port VBUS | `TPS2553-Q1` per used downstream port (AEC-Q100 Grade 1, adjustable limit [S14]), limit set 0.35 A nominal, EN from HX3 PWREN, FAULT to HX3 OVRCURR (polarity verify); DS4 disabled, unpopulated | No per-port switch; VBUS_DS unconnected |
| Hub rails | `TPS62813-Q1` buck per rail per hub (AEC-Q100 Grade 1, 2.75–6 V in, 3 A [S15]): 5 V→3.3 V and 5 V→1.2 V, ×4 total | Unspecified regulators |
| Thermal architecture | Conditioned zones + conduction cold plate + MLI + heaters + keep-alive rules (§5). External −40…+125 °C operating/survival with frozen parts remains **not met** | thetaJA still-air estimate |

## 1. Harness (per-cable)

| Cable | From → To | Part / spec | Length | Retention |
|---|---|---|---|---|
| W01 | Orin USB-A1 → J1 hub-A US | Newnex U3HLA01C12-010 A-to-C [S8] | 1.0 m | Screw-lock C end; P-clamp ≤50 mm from A plug + strain-relief loop |
| W02 | Orin USB-A2 → J2 hub-B US | same | 1.0 m | same |
| W03–W05 | J3–J5 → CAM1–3 | Newnex U4S5C02C02-010 C-to-C [S7] | 1.0 m ea | Dual screw-lock **both** ends |
| W06–W08 | J6–J8 → CAM4–6 | same | 1.0 m ea | Dual screw-lock both ends |
| W09–W14 | J10 → CAM1–6 M5 sync | Ximea CBL-S-M5-3P-PT-5M0-S [lane-c S21], free end crimped into J10 mating plug | 5.0 m ea, untrimmed, equal | M5 screw lock at camera; jackscrews at J10 |
| W15 | Power source → J9 | Custom 4×14 AWG, Mega-Fit crimps (SPEC) | 1.0 m max | Mega-Fit latch + P-clamp; not screw-lock — vibration test owed |
| W16 | Orin GPIO → J17 | Custom 10-cond. shielded trunk, Datamate both ends (SPEC) | 1.0 m max | Jackscrews both ends |

Rules carried from lane-c and still binding: screw-lock thread
compatibility (receptacle inserts vs cable screws, M2×0.4-6g on the
Newnex drawing [S7]) sample-verified before layout freeze; torque from
vendor, never invented, witness-mark after install; bend radius
≥50 mm, no bend within 30 mm of overmold; labels both ends; sync
cables separated from USB SS cables (≥50 mm parallel or cross at 90°);
shield to chassis at hub end only for sync, 360° shell termination for
USB. Bundle separation: hub-A cables (W01, W03–W05, W09–W11) and hub-B
cables (W02, W06–W08, W12–W14) route physically separated; W15/W16/J9/
J10/J17/board remain common-cause single points — this is a dual-hub
subsystem, not redundancy, until power and sync are also split.

Electrical notes (CALCULATED): camera VBUS drop on 1 m of 22 AWG
(loop ≈0.106 Ω) at 0.196 A max ≈21 mV — comfortable; upstream VBUS is
host-detect only in this design (self-powered), so W01/W02 VBUS drop
does not enter the camera budget. VBUS/GND conductor gauge inside the
Newnex cables is not in the public listing — SPEC ≥22 AWG, verify with
vendor / first-article measurement. CC conductor is modelled in every
USB cable; the board-side CC network (§3.4) does not exist yet, so
plug-flip behaviour is unresolved and cables must be orientation-
labelled until a mux is added.

## 2. GPIO sync: connector, buffer, levels, skew

Conductors: 6 cameras × (IN trigger, OUT strobe, GPIO_GND) = **18**,
landed on J10 pins TRIG1–6 / STROBE1–6 / GND1–6, plus SHIELD_DRAIN
(chassis) and SPARE. Each camera GND returns separately to the board
ground plane at J10 — no daisy-chaining, no shared return between
cameras. M5 pinout pin 1 = GPIO_GND, pin 3 = IN, pin 4 = OUT is from
lane-c [S26 there]; the skipped pin 2 and pigtail colours must be
verified by continuity on a sample before power (unchanged warning).

Buffer design (per hub group, so one hub rail failure cannot kill all
six triggers): trigger buffer and strobe buffer per group, each an
SN74LVC244A-Q1 using 3 of 8 channels (unused inputs tied to GND, OE
pulled to disable during power-up, enabled by supervisor after rails
good). Trigger path: Orin TRIG_IN (J17) → buffer → 47 Ω series at
driver → J10 TRIGn → 5 m cable → camera IN. Strobe path: camera OUT →
J10 STROBEn → 100 Ω series + 1 MΩ pull-down + ESD clamp (SPEC) →
buffer → J17 STROBEn → Orin. Buffer VCC = that hub's 3.3 V rail.

Levels: camera IN variants in Ximea docs are not consistent — one
adapter family specifies <0.3 V low / >1.3 V high, max 24 V, delay
<300 ns rising / <450 ns falling; another GPIO table specifies
VIL ≤0.8 V / VIH ≥2.0 V, input extremes −0.5…3.8 V [S16]. A 3.3 V LVC
output satisfies both high thresholds at light load and stays under
the 3.8 V extreme; camera OUT (>3.7 V high into 100 kΩ, <0.8 V low
[S16]) into an LVC input (accepts to 5.5 V [S10]) with 1 MΩ pull-down
(≪100 kΩ load) is likewise compatible on paper. **Which adapter/
firmware variant the MU051CG-SY units actually are is UNVERIFIED** —
confirm before layout; if the fitted variant is a 24 V IEC input
(ON ≥4 V), this buffer design is wrong and a 5 V/24 V driver stage is
required instead.

Skew budget (CALCULATED + UNVERIFIED terms, no total claimed):
buffer tpd max 5.9 ns [S10], channel-to-channel skew UNVERIFIED;
cable ≈25 ns common-mode (5 m × ~5 ns/m, lane-c), length-match spec
±50 mm ⇒ ±0.25 ns differential; 47 Ω into cable capacitance
UNMEASURED; camera input delay 300/450 ns [S16] dominates absolute
latency and its unit-to-unit variation is UNVERIFIED. Design
allocation: buffer+cable differential ≤10 ns, to be proven by
measurement (photodiode/LED target or camera timestamps, lane-c §5).
Anyone quoting sub-10 ns camera-to-camera sync from this budget alone
is overclaiming.

## 3. Power tree

```
5V source (7.0±0.5A budget, interpretation §3.1)
  └─ W15 4×14AWG ─ J9 Mega-Fit (2×+5V, 2×GND, 6A/circuit imposed limit)
       ├─ TVS + input bulk (SPEC, §4) ─┬─ TPS25940-Q1 eFuse A (1.5A)
       │                               │    ├─ TPS2553-Q1 ×3 → J3/J4/J5 VBUS (0.35A ea, 150µF ea)
       │                               │    ├─ TPS62813-Q1 → 3.3V_A (hub U1, buffers A)
       │                               │    └─ TPS62813-Q1 → 1.2V_A (hub U1)
       │                               └─ TPS25940-Q1 eFuse B (1.5A)
       │                                    ├─ TPS2553-Q1 ×3 → J6/J7/J8 VBUS
       │                                    ├─ TPS62813-Q1 → 3.3V_B (hub U2, buffers B)
       │                                    └─ TPS62813-Q1 → 1.2V_B (hub U2)
       └─ Heater/thermal-control power: SEPARATE feed, not J9 (§5.4)
Upstream VBUS (W01/W02): HX3 VBUS_US host-detect only, discharge
resistors per AN91378; never tied to downstream VBUS rail.
DS4 on each hub: disabled in configuration, PWREN tied off, no
connector/switch populated. VBUS_DS pin: local 5V or GND per
AN91378 charging-mode decision — record choice at schematic capture.
```

### 3.1 Load and the 7 A / 1.4× question (CALCULATED from lane-b)

Typical total 1.46 A at 5 V; worst allowed (cameras max, hubs at
1 W BGA limit, 85 % regulator efficiency ASSUMPTION) 1.65 A;
×1.4 derating ⇒ 2.31 A required. Per hub: 0.73 A typ / 0.82 A worst.
Against a 7.0±0.5 A / 5 V supply this passes with >2.8× margin.
If 7 A instead means guaranteeing 900 mA on every used downstream
port: 5.70 A raw, 7.98 A derated — **fails** the supply, and the
1.5 A eFuse / 0.35 A per-port settings below would (correctly) trip.
Actual-load sizing and full-spec-port sizing remain mutually
exclusive; this design sizes for actual cameras. Requirement owner
must still state which meaning and which rail the 7 A figure is.

### 3.2 J9 reselection arithmetic

Old J9: 1 A/contact, 2+2 split ⇒ ≈2 A max < 2.37 A derated load
(lane-b/c, Smart S-F1) — deleted. New J9 Mega-Fit: family up to
23 A/circuit, tin −40…+105 °C, gold −40…+120 °C [S11]; exact header
76829-0004 is 23 A / −40…+105 °C in distributor data [S12]. Fully-
loaded multi-circuit derating for this exact housing is UNVERIFIED,
so this design imposes **6 A/circuit** and requires a temperature-
rise test at the imposed limit. Pair capacity 12 A ≥ 7 A × 1.4 =
9.8 A; worst-contact current at 7 A total with ASSUMED 60/40
imbalance = 4.2 A ≤ 6 A (1.43× margin); at worst real load 1.65 A,
worst contact ≈0.99 A. W15 drop (14 AWG ≈8.46 mΩ/m per conductor,
parallel pairs, 1 m): ≈14 mV at 1.65 A, ≈59 mV at 7 A (CALCULATED).
J9 sits inside the conditioned hub zone (§5), so its +105 °C tin
rating has ≥35 °C margin to the 70 °C zone target; it does **not**
meet +125 °C exposed, and neither does the gold variant (+120 °C).
Mega-Fit latch retention under launch vibration is UNVERIFIED —
P-clamp + strain relief + vibration test, or move to a 38999 power
shell if qualification (not survival-by-design) is required. Split
J9 into two independent feeds (J9A/J9B, separate supplies) if a
redundancy claim is ever needed; one J9 is a single point of failure.

### 3.3 Protection settings

Per-hub eFuse TPS25940-Q1 limit 1.5 A nominal (±8 % [S13] ⇒
1.38–1.62 A): above per-hub derated requirement 0.82×1.4 = 1.15 A,
below W15/J9 imposed limits, reverse-current blocking prevents a
live downstream rail backfeeding a dead input. Soft-start/dVdt set
so charging per-hub bulk (3×150 µF downstream + rail bulk) stays
under the limit — capacitor values and dVdt component calculated at
schematic capture from the datasheet, not guessed here. Fault output
to supervisor/Orin GPIO (new net, schematic owed); auto-retry vs
latch-off variant choice recorded at capture (latch-off preferred for
a shorted camera cable: no thermal cycling into a fault in vacuum).
Per-port TPS2553-Q1 limit 0.35 A nominal: 1.79× camera max 0.196 A,
1.28× derated camera requirement 0.274 A. Camera inrush/enumeration
current is UNMEASURED (lane-b) — if inrush trips 0.35 A, raise toward
0.5 A only with measured data, never to 900 mA by default. RILM
resistor from datasheet equation at capture. Bulk 150 µF per port
(AN91378 value) must be **effective** capacitance at 5 V bias and
temperature — MLCC DC-bias derating or tantalum/polymer voltage
derating (≥50 % for tantalum) accounted in part choice (§4).
Backfeed: downstream VBUS exists only downstream of its per-port
switch; switch reverse behaviour when OUT > IN is a verification
item, plus a bleed/discharge path per port so an unplugged cable
does not sit charged (value at capture; USB discharge timing applies).

### 3.4 CC / orientation (requirement, not yet designed)

J1/J2 (device): Rd 5.1 kΩ on CC1 and CC2 to GND. J3–J8 (host):
Rp 56 kΩ to 5 V on CC1 and CC2 (default USB power, no PD contract;
cameras draw ≤0.196 A). Camera-side Rd assumed present in camera/
adapter — UNVERIFIED. SuperSpeed orientation mux (or dual-lane
routing) still owed by the SI lane; without it only one plug
orientation trains SS. Resistors AEC-Q200 −55…+125 °C class (§4).

## 4. BOM policy (see `bom.csv`)

Grade definitions [S17]: AEC-Q100 Grade 0 = −40…+150 °C ambient,
Grade 1 = −40…+125 °C, Grade 2 = −40…+105 °C, Grade 3 = −40…+85 °C.
Policy: **Grade 1 preferred for every new electronic part** (Grade 0
where it exists without redesign); passives AEC-Q200 X7R/C0G
−55…+125 °C class [S18]; connectors/cables rated for their thermal
zone (§5) with the zone target at least 15 °C inside the rating.
No Grade 0 part is selected in this lane — none was verified for
these functions, and Grade 0 electronics would not fix the frozen
hub (Grade-3 span, no AEC claim found, lane-b) or camera (0…50 °C).
Every BOM line carries its temperature rating and a status:
SELECTED (exact part + sourced rating), SPEC-TBD (requirement only,
exact part must be verified before purchase/layout), or FROZEN-GAP
(existing part that fails the goal, kept visible). Regulator ripple
gate: AVDD12/AVDD33 noise ≤20 mV p-p (lane-b); TPS62813-Q1 at
1.8–4 MHz into ferrite-isolated AVDD domains (AN91378 pattern) must
be measured — forced-PWM vs PFM choice and ferrite values at capture.
Crystal: 26 MHz ±150 ppm (lane-b) with SPEC −40…+125 °C AEC-Q200
class part TBD; EEPROM avoided (ROM/I2C-slave config) unless silicon
revision forces it (lane-b open item), DNP footprint only.

## 5. Thermal-environment engineering

### 5.1 The conflict, stated plainly

External −40…+125 °C as an **operating** requirement fails: hub
−40…+85 °C ambient / TJ ≤125 °C, camera 0…50 °C operating
(housing ≤65 °C), upstream cable −30…+80 °C, C-to-C cable temp
UNVERIFIED, M5 sync −25…+80 °C. As an **unpowered survival**
requirement it also fails: camera storage −25…+70 °C (hub storage
−65…+150 °C passes). No heatsink fixes an ambient above a rating,
and in vacuum there is no convection — thetaJA is invalid here
(Smart S-F3). The only honest paths are (a) conditioned local zones
inside a −40…+125 °C external environment, (b) substitute Grade 1
hub/camera/connectors, or (c) redefine the requirement. This lane
designs (a) and keeps (b)/(c) as programme decisions.

### 5.2 Engineered zones (targets, to be proven by test/model)

| Zone | Contents | Operating target | Hard limits inside |
|---|---|---|---|
| Hub zone | Board, J1–J10, J17, buffers, power | −20…+70 °C | Hub ≤85 °C ambient; J9 tin ≤105 °C; cable ends ≤80 °C |
| Camera zone ×6 (or ×2 groups) | Camera + adapter + M5 | +5…+40 °C | Camera 0…50 °C, housing ≤65 °C |
| Exposed cable runs | Any segment outside conditioned volume | Must stay inside cable rating | A-to-C −30…+80 °C; C-to-C UNVERIFIED; M5 −25…+80 °C |

Exposed runs are the weak point: a cable segment genuinely at
−40 °C or +125 °C external fails its rating regardless of enclosure
design at the ends. Route all cables inside the conditioned volume,
or insulate/heat-trace exposed segments and prove segment
temperature, or change connector family (38999-class, lane-c §3.2,
still only −40…+120 °C for Glenair). Do not claim the harness meets
−40…+125 °C because the enclosures do.

### 5.3 Vacuum conduction model (`thermal_vacuum_model.py`)

Analytic network only — conduction + radiation, no convection,
thetaJA not used. Sourced loads: board heat 1.54 W typ / 2.37 W at
hub BGA limit (incl. regulator loss at ASSUMED 85 % efficiency);
each camera 0.96 W. Headline results (full table in
`thermal-vacuum-results.txt`, all conductances ASSUMPTIONS):

- Hub junction: TJ = T_plate + P×(θJC 12 °C/W sourced + R_interface
  assumed 2–10 °C/W). At plate 70 °C, TJ = 79–92 °C across
  typ-to-limit power — junction is not the constraint; the 85 °C
  ambient rating on the local environment is.
- Parasitic leak into hub enclosure at 125 °C external / 70 °C
  internal: 1.1 W at G_par = 0.02 W/K, 2.75 W at 0.05, 5.5 W at
  0.10. Insulation quality (MLI + low-conductivity mounts + cable
  thermal leaks) dominates the hot case — G_par must be measured on
  a thermal-balance test article, not assumed.
- Cold-plate conductance to sink (hot case, internal 70 °C):
  G_plate ≥0.086 W/K for G_par = 0.05 and a 20 °C sink; ≥0.235 W/K
  if G_par = 0.10 and sink is 40 °C. A 0.10 W/K strap over 0.10 m
  needs ≈25 mm² copper / ≈60 mm² aluminium cross-section
  (CALCULATED, k assumed) — mechanically plausible, but the sink
  itself (spacecraft cold plate temperature / radiator view /
  lunar surface IR) is **undefined in the inputs** and is the
  largest open thermal item. A finned heatsink in vacuum only helps
  as a radiator with a cold view; 0.05 m² at ε=0.85 (ASSUMPTION)
  radiates ≈20 W from 70 °C to a 0 °C sink, and absorbs ≈27 W if
  it instead views a 125 °C environment — orientation/view factor
  decides sign.
- Cold case heaters (external −40 °C): hub enclosure to +10 °C
  needs 0 W at G_par = 0.02 (self-heating suffices), 0.96 W at
  0.05, 3.46 W at 0.10. One camera enclosure to +10 °C needs
  0.04 / 1.54 / 4.04 W at the same G_par values — camera zones are
  heater-dominated unless insulation is excellent. Cold-soak warm-up
  energy (ASSUMED masses): hub enclosure ≈6.2 Wh, one camera
  ≈1.5 Wh before losses.
- Survival transient: insulation only delays soak. ASSUMED camera
  mount 0.2 kg Al, G = 0.01 W/K: 40 °C → 70 °C storage limit in
  ≈2.2 h at 125 °C external. Unpowered −40…+125 °C survival for
  arbitrary duration is impossible with the frozen camera.

### 5.4 Thermal control design

- Cold plate: machined aluminium plate under the hub board, thermal
  vias + gap-pad interface under each hub (PCB change owed; pad
  conductivity/compression SPEC-TBD, outgassing screened), plate
  strapped (copper braid / heat pipe, SPEC) to the defined sink.
  Camera housings conductively mounted to their zone plate the same
  way — camera self-heat 0.96 W must leave by conduction, not air.
- Enclosure: MLI blanket (effective emissivity ASSUMED 0.03 in
  model), low-conductivity mounts, cable penetrations thermally
  broken / service loops inside the blanket. Materials outgassing
  (TML/CVCM) screened for every added material — laminate data in
  lane-c does not cover heaters, pads, MLI, or cable jackets.
- Heaters: polyimide film heaters (SPEC, dual redundant circuits per
  zone) on hub plate and each camera plate, powered from a
  **separate thermal-control feed** (heater watts are not in the
  J9/7 A budget; if they must share it, §3.1 is void and re-budget).
  Control: Grade 1 temperature sensors (SPEC-TBD) per zone +
  independent hardware thermostat cutouts (camera zone cutout
  ≤55 °C, hub zone ≤80 °C) so a controller/sensor failure cannot
  cook a camera. Heater on/off bands: camera zone on <8 °C, off
  >15 °C; hub zone on <−10 °C, off >0 °C (targets, tune by test).
- Interlocks: camera VBUS inhibited until camera zone >2 °C and
  <48 °C; hub power inhibited below −30 °C zone temperature
  (crystal/rail startup margin) — supervisor logic, schematic owed.
- Keep-alive: if survival at external extremes is required, thermal
  control (heaters hot-side sink path) stays powered for the whole
  survival period; that is an operating mode with a power budget,
  not passive survival. State duration + energy in the requirement.
- Verification: thermal-balance test in vacuum (or nitrogen-purged
  chamber as a stated approximation, never called vacuum) measuring
  G_par, R_interface, zone temperatures at hot/cold plateaus,
  heater duty cycle, and cold-start; correlated model update after.
  No thermal claim in this document survives contact with that test
  unchanged — that is expected and required.

## 6. What is still owed (not done by this lane)

1. Schematic/PCB implementation: J9/J10/J17 footprints, eFuses,
   per-port switches, buffers, CC network, thermal vias, supervisor
   interlocks; then ERC/DRC, BGA land pattern, impedance geometry
   (other lanes). Board area: Mega-Fit + Datamate + 4 buffers +
   8 switches/regulators will not fit the current 60×45 mm
   placement as-is — re-place, do not shrink clearances to fit.
2. Exact P/N verification for every SPEC-TBD BOM line (Datamate
   mating pair, Mega-Fit housing/crimps, crystal, TVS, ESD, bulk
   caps, heaters, sensors, TIM, MLI) incl. temperature + outgassing.
3. Newnex C-to-C cable temperature rating + screw-lock thread/torque
   sample verification; camera adapter GPIO variant + Rd presence.
4. Sink definition (temperature, conductance, radiator view) and
   survival duration/energy requirement from programme.
5. harness.design app import test of `harness.json`; KiCad schematic
   load/ERC/DRC; measured inrush, ripple, sync skew, thermal balance.

## Sources (this lane; lane-b/lane-c sources retained there)

- [S7] Newnex U4S5C02C02-010 C-to-C dual screw-lock, 60 W:
  https://www.ntcdistributing.com/usb-3-1-gen-2-c-male-with-dual-screw-locking-to-c-male-with-dual-screw-locking-cable/
  and drawing https://newnex.com/documents/drawings/U4S5C02C02-020.PDF
- [S8] Newnex U3HLA01C12 A-to-C, −30…+80 °C, 5 V/3 A @1 m:
  https://www.industrialcomponent.com/newnex/u3hla01c12/
- [S9] Harwin Datamate J-Tek −55…+125 °C, 3 A, jackscrew:
  https://www.mouser.com/en/ProductDetail/Harwin/M80-5001442?qs=7jyBjEprRBgr1y09ZPl%2F7w%3D%3D
- [S10] TI SN74LVC244A-Q1 AEC-Q100, −40…+125 °C, tpd max 5.9 ns:
  https://www.ti.com.cn/lit/gpn/SN74LVC244A-Q1
- [S11] Molex Mega-Fit family, −40…+105 °C tin / +120 °C gold, up to 30 A:
  https://www.molex.com/en-us/products/connectors/wire-to-board-connectors/mega-fit-connectors
- [S12] Molex 76829-0004 distributor data, 23 A, −40…+105 °C:
  https://www.mouser.dk/en/ProductDetail/Molex/76829-0004?qs=KpdAywxU0127%252BKA4qQrPHA%3D%3D
- [S13] TI TPS25940-Q1 Grade 1 eFuse, 0.6–5.3 A, reverse blocking:
  https://www.ti.com/product/TPS25940-Q1/part-details/TPS259401AQRVCRQ1
- [S14] TI TPS2553-Q1 Grade 1 power switch, adjustable limit:
  https://www.ti.com/document-viewer/TPS2553-Q1/datasheet/programming-the-current-limit-threshold-slvs8412942.html
- [S15] TI TPS62813-Q1 Grade 1 buck, 2.75–6 V, 3 A:
  https://www.ti.com/product/TPS62813-Q1?qgpn=tps62813-q1
- [S16] Ximea xiMU GPIO levels/delays (variant-dependent):
  https://www.ximea.com/Ximea/media/content/Files/ximu_technical_manual-DWL_manual.pdf
- [S17] AEC-Q100 grade definitions (TI SSZT325):
  https://www.ti.com/jp/lit/pdf/sszt325
- [S18] KEMET AEC-Q200 X7R MLCC −55…+125 °C:
  https://content.kemet.com/datasheets/KEM_C1023_X7R_AUTO_SMD.pdf
- Harness format v1.3:
  https://docs.harness.design/feature/local-files/json-format
