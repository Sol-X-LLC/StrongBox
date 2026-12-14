# StrongBox CO2 Cold-Gas Thruster Block — Design

Status: preliminary design, 2026-12-13. This document sizes a carbon-dioxide
cold-gas reaction-control system (RCS) for StrongBox attitude control during
lunar descent, including while a solid rocket motor is firing. It is not a
flight qualification, a pressure-vessel certification, or a procurement
specification. Every pressure, thrust, and torque number below is a design
target to be replaced by test data before flight hardware is frozen.

## 0. Bottom line

**Baseline: four corner thruster blocks, three nozzles per block, twelve
thrusters total, fed with CO2 vapor directly from one dedicated 2.5 lb
(1.134 kg) liquid-CO2 bottle. No pressure regulator. No greenhouse CO2
sharing during descent.**

Each thruster keeps the throat size already in `ThrusterBlock.sc`
(approximately 0.51 mm) and produces approximately:

| Bottle temperature | CO2 saturation pressure | Thrust per thruster |
|---:|---:|---:|
| 0 °C | 34.9 bar | 1.18 N |
| 10 °C | 45.0 bar | 1.52 N |
| 20 °C | 57.3 bar | 1.94 N |
| 25 °C | 64.3 bar | 2.17 N |

That is the right thrust class for StrongBox. The existing CAD nozzle is not
too small; it is correctly sized for direct, unregulated CO2 vapor feed. It
would be too small only if a regulator dropped the feed to about 20 bar,
where the same throat gives roughly 0.68 N.

The twelve-thruster layout gives, at 20 °C and with thrusters at
x = ±0.25 m, y = ±0.25 m on a 0.61 m-class spacecraft:

- approximately **1.1 N·m pure pitch or roll torque**;
- approximately **1.34 N·m pure yaw torque**;
- approximately **7.1 N maximum axial force** with all four up-thrusters
  firing, coupled with yaw that the tangential thrusters can cancel;
- a 90° bang-bang slew in roughly **3–4 s** for a 50 kg, 0.61 m cube
  (inertia about 3.1 kg·m²), before control-system settling time.

The system is for **attitude control and small trajectory trims only**. It
cannot hover StrongBox, cannot provide the primary landing Δv, and cannot
overpower a badly misaligned solid motor. At 5,000 N solid-motor thrust, a
1 mm thrust-line offset from the center of mass creates 5 N·m of disturbance
torque — about five times the cold-gas pitch authority. Solid-motor alignment,
center-of-mass control, and possibly thrust-vector control or jet vanes remain
primary design drivers. Cold gas trims a well-aligned burn; it does not rescue
a misaligned one.

## 1. Inputs used

### 1.1 Repository inputs

This design is based on the files in `Hardware/`:

- `Design and Test of an Economical Cold Gas Propulsion System.pdf`
  (Cardin & Acosta, VACCO, 14th Annual/USU Conference on Small Satellites);
- `ThrusterBlock.sc` — SolidCraft model containing a 12.7 mm diameter ×
  152.4 mm long cylinder with small canted thruster bodies at one end; the
  revolved thruster profile has an approximately 0.508 mm minimum diameter
  and approximately 4.0 mm maximum diameter;
- `StrongBoxDesign.sc` — StrongBox frame model, approximately 34 cm-class
  in the current CAD, with four corner posts;
- `PowerSourceSink.csv` — currently only a header row, so no usable power
  allocation could be taken from it.

The repository README describes StrongBox both as a 2.00 ft cube and as a
34 cm-class / 27U-class vehicle, with four 2.5 lb CO2 bottles, a CO2 cold-gas
four-nozzle thruster, a semi-hard landing at about 100 mph, and solid rocket
motor(s) for landing. Because the envelope is not frozen, this design uses a
50 kg reference spacecraft and checks both geometries:

| Case | Envelope | Mass | Approx. inertia, cube I = m·a²/6 |
|---|---:|---:|---:|
| Current CAD class | 0.34 m | 50 kg | 0.96 kg·m² |
| README cube | 0.61 m | 50 kg | 3.10 kg·m² |
| README cube, heavy | 0.61 m | 75 kg | 4.65 kg·m² |

Torque scales with thruster moment arm, so the smaller vehicle gets roughly
half the torque but also roughly one-third the inertia. Angular acceleration
is therefore similar in both cases. The design does not depend on resolving
the envelope first, but the firing tables do.

### 1.2 VACCO economical cold-gas system — what transfers and what does not

The VACCO paper is the right architectural starting point. Its key ideas are:

1. **Blowdown architecture, no regulator.** The whole system operates at tank
   pressure; thrusters are designed for inlet pressure up to 207 bar.
2. **Only four thrusters**, double-canted at 15° (21.5° total from the axial
   direction, thrust-vector components approximately 0.93 axial / 0.26 /
   0.26 lateral), giving pitch, yaw, roll, and Δv from four units.
3. **Latching thruster valves**: a 20 ms electrical pulse opens, another
   closes, magnetic latch holds state with zero power. VACCO reports about
   28–30 W during the pulse and over 95% valve-energy savings versus
   normally-closed valves for long Δv burns.
4. **Thrust proportional to inlet pressure**: 0.5 N at 21 bar, approximately
   5 N at 207 bar, for their nitrogen thruster.
5. **Simple feed system**: tank, fill/drain valve, 20 µm filter, 1/4 in CRES
   manifold tubing, mounting plate as structure.
6. **Component-first test program**: proof pressure, external/internal
   leakage, coil resistance, power, dielectric, pull-in voltage, response,
   flow/thrust, and minimum impulse bit.

What transfers to StrongBox: blowdown simplicity, double-canted geometry,
thrust-proportional-to-pressure control by pulse-width compensation, filter
and fill/drain practice, and the test list.

What does **not** transfer directly:

- VACCO used **gaseous nitrogen at up to 207 bar**. StrongBox uses **liquid
  CO2 at 35–64 bar** in the intended temperature range. CO2 is
  self-pressurizing: while liquid remains, pressure is set by temperature,
  not by how much propellant has been used. That is better than nitrogen
  blowdown (nearly constant thrust) but introduces two-phase flow, dry-ice
  formation, and a hard temperature ceiling at the 31.0 °C critical point.
- VACCO's mission was orbital Δv and constellation maintenance over years,
  where latching-valve energy savings matter and a stuck-open thruster is a
  propellant-loss problem. StrongBox's critical use is minutes of descent
  with a solid motor firing, where valve energy is trivial and a stuck-open
  thruster is an immediate loss-of-control problem. **Flight thruster valves
  should therefore be normally closed (fail-closed), not latching.** Latching
  valves are still appropriate for isolation, where holding state without
  power is useful and a second series element can protect against failure.
- VACCO accepted coupled Δv with every attitude maneuver. During lunar
  descent, coupled axial force is acceptable and even helpful, but pure
  torque couples are still needed for pre-descent attitude control and for
  not disturbing the trajectory. Hence twelve thrusters in four blocks
  instead of four thrusters total. A four-thruster VACCO-style set remains a
  valid minimum test article, not the flight baseline.

## 2. Requirements

These are proposed requirements for design and test, to be confirmed against
the descent trajectory and solid-motor data when those exist.

| ID | Requirement | Rationale |
|---|---|---|
| RCS-1 | Provide pitch, roll, and yaw torque in both directions, with pure-torque combinations available | Attitude control before and during descent without trajectory disturbance |
| RCS-2 | ≥ 1.0 N·m pitch/roll and ≥ 1.2 N·m yaw at 10 °C bottle temperature, 0.61 m geometry | Slew and disturbance rejection with margin at cold bottle |
| RCS-3 | 90° slew in ≤ 5 s for the 50 kg reference spacecraft | Reorientation during descent timeline |
| RCS-4 | Minimum impulse bit ≤ 0.05 N·s per thruster | Fine pointing; about 0.007 rad/s rate change for a full-torque 20 ms pulse at I = 3.1 kg·m² |
| RCS-5 | Operate during solid-motor firing, including vibration, acceleration, and plume environment | Primary use case; valves and bottle must function under axial load |
| RCS-6 | No single valve failure causes loss of control | Stuck-open isolated by block isolation valve; stuck-closed covered by allocation redundancy |
| RCS-7 | ≥ 400 N·s usable total impulse with margin over a 200 N·s nominal descent budget | One 2.5 lb bottle provides about 667 N·s at Isp = 60 s |
| RCS-8 | Bottle temperature maintained 5–25 °C during descent operations | Keeps saturation pressure 40–64 bar; stays below critical point with margin |
| RCS-9 | No liquid CO2 reaches a thruster valve in normal operation | Liquid ingestion causes unpredictable thrust, freezing, and dry-ice blockage |
| RCS-10 | System safed for launch/host integration: two independent inhibits, relief path, no single-point inadvertent firing | Pressurized system on a host vehicle |

Explicit non-requirements: hover, primary landing Δv, large lateral
translation, and compensation of solid-motor misalignment greater than
roughly 0.3 mm at 5,000 N thrust. If the mission needs those, the answer is
a different propulsion system or thrust-vector control, not larger cold-gas
thrusters.

## 3. CO2 propellant behavior — the physics that drives the design

### 3.1 Self-pressurizing storage

CO2 stored as saturated liquid/vapor holds pressure at the saturation
pressure for its temperature while any liquid remains:

| Temperature | Saturation pressure | Liquid density | Vapor density |
|---:|---:|---:|---:|
| −10 °C | 26.5 bar | 983 kg/m³ | 71 kg/m³ |
| 0 °C | 34.9 bar | 927 kg/m³ | 98 kg/m³ |
| 10 °C | 45.0 bar | 861 kg/m³ | 135 kg/m³ |
| 20 °C | 57.3 bar | 773 kg/m³ | 194 kg/m³ |
| 25 °C | 64.3 bar | 711 kg/m³ | 243 kg/m³ |
| 30 °C | 72.1 bar | 593 kg/m³ | 334 kg/m³ |
| 31.0 °C | 73.8 bar (critical point) | 468 kg/m³ | 468 kg/m³ |

Source: NIST saturation properties for carbon dioxide.

Consequences:

- **Thrust is a thermometer.** Control software must measure bottle/manifold
  pressure and temperature and compensate pulse width. A fixed pulse gives
  65% more impulse at 25 °C than at 0 °C.
- **Temperature control is pressure control.** Heaters, insulation, and sun
  shading on the bottle are propulsion components, not thermal afterthoughts.
- **Above 31 °C there is no liquid/vapor distinction.** Pressure then rises
  steeply with temperature at constant volume, especially at high fill
  density. The bottle must never be allowed to soak hot in lunar sunlight or
  during ground operations. Fill mass must respect the bottle manufacturer's
  fill-density limit so thermal expansion cannot hydraulically lock the
  bottle.
- **Evaporation cools the bottle.** Vaporizing CO2 absorbs roughly
  150 kJ/kg at 20 °C. Expelling 100 g of vapor removes about 15 kJ
  (4.2 Wh) of heat from the remaining liquid. Sustained firing therefore
  drops bottle temperature and pressure unless heater power or thermal mass
  replaces it. Short descent pulses are fine; long continuous burns are not.
- **Propellant quantity cannot be gauged by pressure** while liquid remains.
  Quantity must be tracked by integrated pulse impulse (bookkeeping),
  temperature/pressure history, and pre-flight weighing. A pressure drop
  below saturation pressure for the measured temperature means the liquid is
  gone and only vapor blowdown remains — treat that as the low-propellant
  warning.

### 3.2 Two-phase flow and dry ice

CO2's triple point is −56.6 °C at 5.18 bar. Expanding CO2 from 45–64 bar to
vacuum through a nozzle necessarily crosses into conditions where solid CO2
(dry ice) can form in the diverging section. Published CO2 cold-gas systems
still achieve about 60–65 s specific impulse (theoretical about 67 s;
measured about 61 s in standard tables), so this is manageable, but it must
be tested, not assumed away:

- Draw **vapor only** from the bottle. Liquid reaching the valve flashes,
  freezes, and can block a 0.51 mm throat.
- Keep the valve seat immediately upstream of the nozzle throat to minimize
  dead volume where liquid can collect and flash.
- Heat each thruster block (about 2 W per block allocation) so the manifold
  and nozzle stay warm enough to sublime dry-ice deposits between pulses.
- Prefer a short, smooth diverging section. The CAD profile (about 4.8 mm
  long, 4.0 mm exit) is a reasonable start; Section 5 lengthens it slightly
  for efficiency while keeping it short enough to limit dry-ice residence.
- Qualify by test at worst-case cold bottle, longest pulse, and highest
  pulse rate, with thrust measured in vacuum — sea-level testing will not
  reproduce the expansion or the freezing.

### 3.3 Specific impulse and mass flow

Design values, deliberately conservative:

- Isp = **60 s** for budgeting (expect 60–65 s measured in vacuum at
  10–25 °C; do not budget the theoretical 67 s).
- Mass flow per thruster at 1.94 N: ṁ = F/(Isp·g0) ≈ **3.3 g/s**.
- Four thrusters firing together: about 13 g/s. A 10 s four-thruster burn
  uses about 130 g — more than 10% of the bottle. Descent firing must be
  pulsed and purposeful, not continuous.
- Total impulse from one 2.5 lb bottle: 1.134 kg × 60 s × 9.81 ≈
  **667 N·s**, equivalent to about 13 m/s Δv for a 50 kg spacecraft if all
  fired axially. Attitude control needs far less; see Section 7.

## 4. System architecture

```text
                 ┌──────────────────────────────────────────────┐
                 │ Dedicated propulsion CO2 bottle, 2.5 lb      │
                 │ liquid + vapor, vapor outlet, heater,        │
                 │ insulation, temperature + pressure sensors   │
                 └──────────────────┬───────────────────────────┘
                                    │
                    fill/drain valve + cap (two leakage interrupts)
                                    │
                    relief valve ───┴─── vent to safe direction
                                    │
                    latching isolation valve (launch inhibit 1)
                                    │
                    20–40 µm filter
                                    │
                    manifold ring (1/4 in CRES tube)
                    pressure transducer + temperature sensor
              ┌─────────────┬───────┴───────┬─────────────┐
              │             │               │             │
        block isolation  block isolation  ...           ...
              │             │
        ┌─────┴─────┐ ┌─────┴─────┐
        │ Block C1  │ │ Block C2  │   C3, C4 identical
        │ U  D  T   │ │ U  D  T   │
        └───────────┘ └───────────┘
```

Design choices and why:

1. **One dedicated propulsion bottle.** The README's four 2.5 lb bottles
   should not be manifolded together for propulsion, and propulsion should
   not share a bottle with the greenhouse CO2 supply during descent.
   Manifolding all four creates a single leak path that can lose everything,
   complicates center-of-mass control as liquid moves, and gives far more
   impulse (about 2,670 N·s) than attitude control can use. Keep the other
   bottles isolated for the greenhouse / reserve. If redundancy is required,
   add a second propulsion bottle with its own isolation valve, normally
   closed, not a common manifold.
2. **Bottle on the spacecraft axis, near the center of mass.** Propellant
   consumption then moves the center of mass minimally, which matters
   because solid-motor thrust-line offset is the dominant disturbance.
   Mount the bottle so its vapor outlet stays in vapor under descent
   acceleration (axial load settles liquid toward the bottom of the bottle;
   put the vapor pickup at the top in the descent attitude, with an
   anti-slosh / liquid-trap feature for other attitudes). In free fall
   before descent, liquid position is not guaranteed — the feed design must
   tolerate occasional liquid reaching the trap, and the trap must not pass
   it to the valves. An expansion/accumulator volume in the manifold ring,
   held below saturation pressure by the pressure drop of firing, helps
   vaporize small liquid carryover; this is the same principle as the
   main-tank/expansion-tank arrangement used on the INSPIRE CubeSat
   cold-gas thruster.
3. **No regulator.** CO2 saturation pressure is the regulator. Removing the
   regulator removes its freezing, droop, lockup, and failure modes, and
   keeps the VACCO economical architecture. The cost is thrust variation
   with temperature, handled by pressure-compensated pulse width.
4. **Normally-closed thruster valves.** Descent valve energy is negligible:
   even 12 valves at 15 W for 60 s of total firing is about 11 kJ (3 Wh).
   Fail-closed behavior is worth far more than latching-valve energy
   savings here. Latching valves are used only for isolation.
5. **Two inhibits for launch/host safety**: the latching isolation valve
   closed, plus electrical inhibit (valve drive power removed / shorting
   plug) until deployment or descent initiation. Relief valve vents away
   from optics, antennas, and the greenhouse.
6. **Filter upstream of the manifold**, 20–40 µm absolute, following VACCO
   practice. The 0.51 mm throat is large compared with the filter rating;
   the filter protects valve seats, which are the leak-critical surfaces.

### 4.1 Pressure design targets

| Parameter | Target | Note |
|---|---:|---|
| Normal operating pressure | 40–64 bar | Bottle at 5–25 °C |
| Maximum expected operating pressure (MEOP) | 90 bar | Covers 30 °C saturation (72 bar) plus transients; final value from bottle rating and relief setting |
| Proof pressure | 1.5 × MEOP | Component and assembled-system proof test |
| Burst pressure | ≥ 2.5 × MEOP | Design target; verify against applicable pressure-vessel standard and host requirements |
| Relief valve set pressure | Below weakest component, above 72 bar | Must not vent during normal hot-day ground ops; must protect bottle/manifold |
| Valve rating | ≥ MEOP, CO2-compatible seals | Kel-F / PTFE-class seats; check explosive-decompression resistance |
| Leakage | ≤ 1×10⁻⁵ sccs per thruster seat class | VACCO reported 3–9×10⁻⁷ sccs GHe internal leakage at 248 bar for their thrusters; StrongBox target can be looser but must be measured |

The commercial 2.5 lb CO2 bottle must be a certified pressure vessel with
known service pressure, test pressure, fill-density limit, and temperature
limits. Do not fly a beverage/paintball bottle on the basis of its label
alone; obtain the manufacturer's data and the host/launch provider's
pressure-system requirements early. This is likely to be the longest-lead
safety item in the whole RCS.

## 5. Thruster block design

### 5.1 Layout

Four identical blocks, one at each vertical corner post of the frame
(the corner tubes in `StrongBoxDesign.sc` are the natural mounting
locations). Each block contains three valve/nozzle cartridges:

- **U (up)**: thrust vector mostly +Z (axial, aiding deceleration), canted
  so its lateral component is tangential;
- **D (down)**: thrust vector mostly −Z, lateral component tangential in
  the opposite sense;
- **T (tangential)**: thrust vector horizontal and tangential, for yaw.

Coordinates: +Z is the solid-motor thrust direction (away from the lunar
surface during descent). Blocks sit at x = ±a, y = ±a with a = 0.25 m for
the 0.61 m vehicle (a ≈ 0.13 m for the 34 cm CAD vehicle). U/D cartridges
are at z = ±0.25 m respectively (scaled with the vehicle); T cartridges are
near z = 0.

U/D cant: thrust-vector axial component 0.933, tangential lateral component
0.359 — equivalent to the VACCO 15° double-cant (21.5° from axial) rotated
so the lateral component is purely tangential. T direction alternates by
diagonal: blocks C1/C3 fire CCW tangential, C2/C4 fire CW tangential, so
diagonal T pairs produce pure yaw in either direction with cancelling
lateral force.

This geometry was checked with a non-negative least-squares allocation over
the twelve thruster wrench columns (force + torque per unit firing). The
allocation matrix is full rank (6), and pure pitch, roll, yaw, and axial
combinations exist with every thruster at or below full duty. Representative
results at 1.94 N per thruster, a = 0.25 m:

| Desired wrench | Achievable | Comment |
|---|---:|---|
| Pure pitch or roll | ≈ 1.1 N·m | U/D combinations; T assists yaw cancellation |
| Pure yaw | ≈ 1.34 N·m | Diagonal T pair at full duty |
| Axial +Z | 7.1 N | All four U; yaw coupled unless T cancels |
| Axial −Z | 7.1 N | All four D; yaw coupled unless T cancels |
| Lateral X or Y | ≈ 2.7 N | T pairs; for small trajectory trims only |

At 10 °C bottle temperature thrust falls to 1.52 N and torques scale to
about 0.87 N·m pitch/roll and 1.05 N·m yaw — still useful, which is why
RCS-2 is specified at 10 °C and why bottle heating to at least 10 °C before
descent is an operational requirement, not a preference.

For the 34 cm CAD vehicle (a ≈ 0.13 m, I ≈ 0.96 kg·m² at 50 kg), pitch
torque is about 0.58 N·m and angular acceleration about 0.60 rad/s² —
comparable to the large vehicle (1.1 N·m / 3.1 kg·m² ≈ 0.35 rad/s²).
The small vehicle is actually more agile; its problem will be disturbance
torque from the solid motor, not slew rate.

### 5.2 Nozzle cartridge

Retain the CAD throat; refine the rest:

| Parameter | Value |
|---|---:|
| Throat diameter | 0.51 mm (keep CAD 0.508 mm) |
| Throat area | 0.203 mm² |
| Exit diameter | 4.0 mm (keep CAD) |
| Expansion ratio | ≈ 62:1 |
| Diverging length | 10–12 mm, bell or 15° half-angle cone |
| Converging section | Smooth radius into throat; no sharp corner |
| Inlet plenum diameter | ≈ 6 mm |
| Valve seat location | Immediately upstream of plenum; minimize dead volume |
| Material | 316L stainless or Inconel nozzle insert; hard, erosion-resistant throat |
| Throat tolerance | ±0.01 mm (≈ ±4% thrust); calibrate each cartridge by flow test |

Ideal-gas sizing check (γ ≈ 1.29, T0 = 293 K): expansion ratio 50–62 gives
exit Mach about 5.0–5.2, ideal Isp about 65–66 s, ideal thrust coefficient
about 1.81–1.82. Applying a 0.92 efficiency derate (Cf ≈ 1.67) gives the
thrust table in Section 0. Expansion beyond about 50:1 buys almost nothing
(ideal Isp rises only from 65.4 s at 50:1 to 66.6 s at 100:1) while making
the nozzle longer, colder, and more dry-ice-prone. The CAD exit diameter is
already in the right place.

Sea-level test warning: a 62:1 nozzle is grossly overexpanded at sea level
and will flow-separate. Thrust measured on a bench in air will be far below
vacuum thrust and must not be used to resize the throat. Size by vacuum
test or by choked mass-flow measurement, which is ambient-independent.

### 5.3 Block mechanical design

- Manifold block approximately 40 × 40 × 30 mm machined from 316L stainless
  (pressure integrity, CO2 compatibility, weldability) or hard-anodized
  7075 aluminum if mass forces it, with stainless nozzle inserts. Final
  material choice follows the pressure-vessel analysis, not preference.
- The CAD 12.7 mm × 152.4 mm cylinder is retained as the corner-post
  structural sleeve / feed-line route, **not** assumed to be a pressure
  vessel. The actual pressure boundary is the machined block, the CRES feed
  tube inside the sleeve, and qualified fittings. If the cylinder is later
  intended as an accumulator, its wall thickness, material, welds, proof,
  and burst must be designed and tested as a pressure vessel.
- Each cartridge is replaceable without disturbing the manifold pressure
  boundary welds: threaded cartridge with metal or Kel-F/PTFE seal,
  lock-wired or otherwise positively retained against vibration and the
  semi-hard landing shock.
- Plume keep-out: U nozzles exhaust down-and-outward, D nozzles
  up-and-outward, T nozzles horizontally outward. Verify plume impingement
  on frame, antennas, cameras, solar panels, and the solid-motor nozzle in
  CAD with a conservative plume cone (at least 30° half-angle for
  impingement screening). Bottom D/U plumes will raise regolith dust near
  touchdown; inhibit non-essential firing in the final seconds if dust
  obscures landing cameras, and accept the attitude risk explicitly in the
  descent timeline.
- Thermal: 2 W heater per block (allocation), temperature sensor per block,
  insulation where it does not trap plume heating. Blocks must start descent
  warm; a cold-soaked block is a dry-ice trap.
- Electrical: one driver channel per valve (12 channels), current sensing
  per channel for stuck-valve / open-coil detection, flyback protection,
  and a hardware watchdog that removes valve drive power if the flight
  computer stops commanding. Maximum simultaneous valves limited by power
  and by manifold pressure droop (Section 6).

### 5.4 Valve specification targets

| Parameter | Target |
|---|---:|
| Type | Normally-closed solenoid, direct-acting, CO2 service |
| Inlet pressure | 0–90 bar operating (MEOP), proof 135 bar |
| Response | Open ≤ 10 ms, close ≤ 10 ms at minimum bus voltage |
| Minimum repeatable pulse | 20 ms commanded |
| Impulse bit at 20 ms, 20 °C | ≈ 0.039 N·s |
| Cycle life | ≥ 100,000 cycles demonstrated |
| Seat leakage | ≤ 1×10⁻⁵ sccs class, measured |
| Temperature | −40 to +60 °C operating target |
| Power | ≤ 15 W per valve while energized (allocation) |
| Seals | Kel-F / PTFE class; no elastomer that CO2 explosive decompression destroys |

VACCO's latching thruster (V1E10703-01: 0.5 N at 300 psia, 5 N at
3000 psia, 20 ms latch pulse, about 30 W during pulse, CRES/Kel-F) proves
the valve technology class, but its thrust/pressure curve is for nitrogen
blowdown to 207 bar. A StrongBox valve is a lower-pressure, fail-closed
relative; do not assume the VACCO part number drops in without a CO2
compatibility and thrust calibration program.

## 6. Control and operations

### 6.1 Pulse-width compensation

Thrust is proportional to manifold pressure, so commanded impulse is
controlled by pulse width:

```text
impulse ≈ F(P) × t_pulse,   F(P) ≈ 0.0339 N/bar × P[bar]   (0.51 mm throat)
t_pulse = desired_impulse / F(P_measured)
```

The coefficient 0.0339 N/bar comes from the Section 0 table and must be
replaced by each cartridge's vacuum calibration. Control loop:

- IMU attitude/rate feedback at the highest practical rate during descent;
- allocation by precomputed firing tables or on-board non-negative least
  squares over the twelve-thruster wrench matrix, with thruster health
  masking;
- pulse widths clamped to 20–200 ms, pulse rate limited so manifold
  pressure can recover and bottle cooling stays bounded;
- feedforward term for estimated solid-motor misalignment torque, updated
  from observed angular acceleration during the burn;
- hard limits: maximum total impulse per descent phase, maximum continuous
  on-time per valve, bottle temperature/pressure operating box, and
  automatic isolation of a block whose firing does not match commanded
  response.

### 6.2 Manifold pressure droop

Four thrusters at 3.3 g/s each draw about 13 g/s of vapor. The manifold
ring and feed lines must supply that without excessive pressure drop,
because droop is thrust loss and allocation error. Design targets:

- pressure drop bottle-to-block ≤ 5% of manifold pressure at maximum
  simultaneous flow (four thrusters);
- 1/4 in CRES manifold tubing per VACCO practice, short runs, generous bend
  radii, no unnecessary fittings;
- verify by test: fire worst-case combinations into vacuum and record
  manifold pressure and thrust together. If droop exceeds target, enlarge
  the manifold accumulator volume before enlarging lines.

### 6.3 Descent operations concept

1. **Before descent**: bottle heated to 10–25 °C, isolation valve opened,
   leak check by manifold pressure hold, one short test pulse per block if
   trajectory allows, allocation tables loaded for measured pressure.
2. **Solid-motor ignition**: expect a torque transient. RCS active with
   rate damping; do not inhibit during the burn — that is when it is needed.
   Feedforward misalignment estimate converges in the first second.
3. **During burn**: pitch/roll/yaw damping and pointing; axial cold-gas
   force is a negligible supplement to the solid motor and must not be
   counted in landing Δv.
4. **After burnout / terminal descent**: attitude hold for landing cameras
   and touchdown orientation; lateral trims only within the small authority
   available (about 2.7 N lateral, 0.05 m/s² at 50 kg — this corrects
   drift, it does not dodge hazards).
5. **Touchdown**: isolation valve closed on touchdown detection or timer;
   vent/ safe the manifold if the surface mission does not need RCS.
   Preserve remaining CO2 only if a surface use is planned; otherwise a
   pressurized bottle in a crashed/tipped vehicle is a hazard to recovery
   and to nearby hardware.

### 6.4 Failure detection and response

| Failure | Detection | Response |
|---|---|---|
| Valve stuck open | Angular rate / acceleration mismatch, manifold pressure decay, coil current normal but flow continues | Close that block's isolation valve; reallocate with remaining 9 thrusters; declare degraded mode |
| Valve stuck closed / open coil | No response to command, coil current absent or abnormal | Mask thruster in allocation; continue |
| Block leak | Manifold pressure decay with all valves closed | Close block isolation; if decay continues, close main isolation and safe the system |
| Bottle cold (< 5 °C) | Temperature/pressure below operating box | Heaters on, delay descent if timeline allows; allocation uses measured pressure; expect reduced torque |
| Bottle hot (> 28 °C) | Temperature approaching critical point | Shade/cool if possible; do not open isolation into a hot manifold without relief-path verification; relief valve is last resort |
| Liquid carryover | Thrust spikes/dropouts, block temperature plunge, pressure oscillation | Stop firing that block, let trap/accumulator vaporize, resume at reduced pulse rate; investigate bottle orientation/ullage before next use |
| Flight-computer failure | Watchdog timeout | Valve drive power removed (fail-closed), isolation valve remains as-is; spacecraft is ballistic — acceptable only because solid burn is already committed |

## 7. Budgets

### 7.1 Propellant / impulse budget

Reference descent, 50 kg spacecraft, Isp = 60 s:

| Item | Impulse | CO2 mass |
|---|---:|---:|
| Pre-descent attitude acquisition and test pulses | 20 N·s | 34 g |
| Descent attitude control, nominal | 120 N·s | 204 g |
| Terminal descent / touchdown orientation | 30 N·s | 51 g |
| Subtotal | 170 N·s | 289 g |
| Margin 100% | 170 N·s | 289 g |
| **Budgeted usable** | **340 N·s** | **578 g** |
| One 2.5 lb bottle capacity | 667 N·s | 1,134 g |
| Remaining after budgeted use | 327 N·s | 556 g |

One bottle is therefore sufficient with roughly 2× margin over the budgeted
use, and the budgeted use already carries 100% margin over nominal. If
descent simulations later show continuous disturbance rejection against a
misaligned solid motor, this budget collapses: countering even 1 N·m for
60 s with a 0.5 m couple needs about 240 N·s of thruster impulse. That is
another reason alignment, not propellant, is the design driver.

### 7.2 Mass budget (allocations, not vendor data)

| Item | Allocation |
|---|---:|
| CO2 propellant (one bottle) | 1.13 kg |
| Bottle, valve, mount, heater, insulation | 1.8 kg |
| 12 valve/nozzle cartridges at 0.12 kg | 1.44 kg |
| 4 manifold blocks + block isolation valves | 1.2 kg |
| Manifold ring, filter, fill/drain, relief, sensors | 0.6 kg |
| Drivers, harness, heaters, electronics | 0.4 kg |
| **Total** | **≈ 6.6 kg** |

### 7.3 Power budget (allocations)

| Item | Power | Duty |
|---|---:|---|
| Bottle heater | 10 W | Thermostat, pre-descent and descent |
| Block heaters, 4 × 2 W | 8 W | Thermostat |
| Valve drivers | ≤ 15 W per energized valve, ≤ 4 at once | Pulsed; average ≪ peak |
| Sensors / electronics | 2 W | Continuous during operations |

Peak electrical load is set by simultaneous valves; average load is set by
heaters. Both must be checked against the spacecraft power system once
`PowerSourceSink.csv` contains real data.

## 8. What this system cannot do — solid-motor interaction

Class O solid motor total impulse is 20,480–40,960 N·s. Over a roughly 5 s
burn that is roughly 4,000–8,000 N average thrust. Disturbance torque from
thrust-line offset d is T = F·d:

| Solid thrust | d = 0.1 mm | d = 0.5 mm | d = 1 mm | d = 5 mm |
|---:|---:|---:|---:|---:|
| 2,000 N | 0.2 N·m | 1.0 N·m | 2.0 N·m | 10 N·m |
| 5,000 N | 0.5 N·m | 2.5 N·m | 5.0 N·m | 25 N·m |
| 10,000 N | 1.0 N·m | 5.0 N·m | 10 N·m | 50 N·m |

Cold-gas pitch authority is about 1.1 N·m. Therefore:

- Thrust line must pass within roughly **0.2 mm of the center of mass** at
  5,000 N for cold gas to hold attitude with margin during the burn, or
- the motor needs **thrust-vector control / jet vanes**, or
- the vehicle needs **spin stabilization** about the thrust axis (which
  fights steering and camera pointing), or
- the descent profile must accept **open-loop attitude drift during the
  burn** and correct after burnout, if the landing timeline and terrain
  allow it.

Required work, in order: measure mass/CG/inertia of the flight-configured
vehicle; spin/balance and shim the motor mount; static-fire the motor on a
thrust stand that measures side force and moment, not just axial thrust;
then decide whether cold gas alone closes the descent attitude budget.
Do not size cold-gas thrusters up to fight the motor — at 5 N·m disturbance
the required thrusters, valves, and propellant stop being a cold-gas system
in any economical sense.

## 9. Test program

Adapted from the VACCO component/system test list, extended for CO2 and
lunar descent. No flight firing of the solid motor with RCS until the
ground tests below are complete and reviewed.

### 9.1 Component tests

1. Visual / dimensional inspection, throat diameter measurement per cartridge.
2. Proof pressure (1.5 × MEOP) and burst (sample articles, ≥ 2.5 × MEOP).
3. External leakage and internal seat leakage, helium, at MEOP.
4. Coil resistance, pull-in/drop-out voltage over temperature, dielectric.
5. Response time and minimum impulse bit, vacuum, at 0/10/20/25 °C bottle
   equivalent pressure.
6. Flow calibration: choked mass flow vs inlet pressure per cartridge.
7. Vacuum thrust: thrust vs pressure, Isp, pulse-width linearity, repeatability.
8. Dry-ice endurance: longest pulse, highest pulse rate, coldest bottle,
   warmest block and coldest block; inspect throat after.
9. Liquid-carryover test: deliberate liquid ingestion into trap/accumulator
   (ground article only), verify valves are protected or fail safe.
10. Cycle life to 100,000 cycles on a qualification valve.
11. Vibration, shock (including semi-hard landing spectrum), thermal vacuum,
    then full functional retest.

### 9.2 System tests

12. Assembled proof and leak test; relief-valve set-point verification.
13. Manifold droop test at maximum simultaneous firing.
14. Bottle thermal test: heater control 5–25 °C, evaporation cooling during
    worst-case firing profile, hot-soak behavior and relief margin.
15. Hardware-in-the-loop descent simulation: real valves/blocks, simulated
    IMU and solid-motor disturbance, allocation and FDIR verification,
    stuck-open/stuck-closed fault injection.
16. Plume impingement and dust test: firing near representative structure
    and regolith simulant; camera obscuration assessment.
17. Integrated static fire (only after safety review): solid motor plus RCS
    on a moment-measuring stand, verifying alignment and control authority.
18. Drop / semi-hard landing test with pressurized system safed and then
    with flight-like inhibits, verifying no inadvertent firing or rupture.

### 9.3 Safety rules for ground work

- Treat every pressurized bottle and manifold as a pressure vessel: rated
  components, relief path, restrained lines, eye protection, no heating a
  sealed bottle with an uncontrolled heat source.
- CO2 is an asphyxiant and a cold-burn hazard; vent outdoors or with
  ventilation and oxygen monitoring in enclosed spaces.
- Remote firing for first pressurization, proof, burst, and any test with a
  new bottle or manifold.
- Solid-motor tests follow their own range safety process; cold-gas work
  does not authorize motor work.

## 10. CAD changes required

To bring `ThrusterBlock.sc` / `StrongBoxDesign.sc` in line with this design:

1. Keep throat diameter 0.508 mm and exit diameter 4.0 mm; lengthen the
   diverging section to 10–12 mm with a smooth bell/cone profile and a
   radiused converging section.
2. Replace the single cluster of canted thrusters at the end of the
   12.7 × 152.4 mm cylinder with a machined manifold block containing three
   cartridges (U/D/T) with the orientations in Section 5.1; retain the
   cylinder as corner-post sleeve / feed route unless it is redesigned as a
   qualified pressure vessel.
3. Place four blocks at the frame corner posts; model plume keep-out cones,
   feed-line routing inside the posts, block isolation valves, heaters, and
   harness.
4. Add the dedicated propulsion bottle on the spacecraft axis with mount,
   heater, insulation, vapor pickup, fill/drain, relief vent path, and
   sensors; keep greenhouse bottles physically and pneumatically separate.
5. Add mass properties: every block, cartridge, line, and bottle with
   material density, so CG/inertia and motor thrust-line offset come from
   CAD and are then verified by measurement.
6. Freeze the envelope question (34 cm CAD vs 0.61 m README cube) or carry
   both configurations parametrically; firing tables and torque numbers
   must state which geometry they use.

## 11. Open decisions and gates

| Gate | Decision / evidence needed | Blocks |
|---|---|---|
| G1 | Spacecraft mass, CG, inertia, envelope (34 cm vs 0.61 m) | Final torque/slew verification |
| G2 | Solid motor selection, thrust curve, alignment method, TVC/jet-vane decision | Whether cold gas alone closes descent attitude |
| G3 | Certified CO2 bottle data: service/test pressure, fill density, temperature limits, host pressure-system requirements | MEOP, relief setting, safety approval |
| G4 | Valve selection with CO2 compatibility data at 90 bar MEOP | Cartridge design freeze |
| G5 | Descent timeline: burn duration, slew requirements, camera/dust constraints, touchdown attitude | Impulse budget and operations concept |
| G6 | Vacuum thrust + dry-ice test data at temperature extremes | Thrust table, pulse compensation, heater sizing |
| G7 | Power allocation from a completed `PowerSourceSink.csv` | Heater/valve simultaneous-firing limits |

Bottom line: build one vacuum-testable thruster cartridge and one corner
block first, measure thrust and dry-ice behavior with CO2 at 35–64 bar, and
static-fire the solid motor on a moment stand. Those two test results —
cartridge performance and motor misalignment torque — decide whether this
twelve-thruster CO2 system is the flight RCS or only the trim system for a
vehicle that also needs thrust-vector control.

## References

- Cardin, J. M. & Acosta, J., "Design and Test of an Economical Cold Gas
  Propulsion System," VACCO Aerospace Products, 14th Annual/USU Conference
  on Small Satellites. Copy in this repository:
  `Hardware/Design and Test of an Economical Cold Gas Propulsion System.pdf`.
- VACCO V1E10703-01 Low Power Cold Gas Thruster datasheet (latching valve,
  0.5 N at 300 psia, 5 N at 3000 psia, CRES/Kel-F).
- NIST Chemistry WebBook, saturation properties for carbon dioxide
  (saturation pressure/density vs temperature; critical point 31.0 °C,
  73.8 bar).
- Stevenson, T. et al., "Design and Testing of a Cold Gas Thruster for an
  Interplanetary CubeSat Mission," Journal of Small Satellites (INSPIRE
  main-tank/expansion-tank saturated-propellant architecture; about 60 mN,
  65 s Isp).
- Standard cold-gas propellant tables: CO2 theoretical Isp about 67 s,
  measured about 61 s, liquid storage.
