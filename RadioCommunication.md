# StrongBox Radio Communication — Analysis and Redesign

**Status:** Proposed redesign, 2026-12-13  
**Mission context:** StrongBox / Air Plant One lunar greenhouse; approximately
0.61 m cube, twelve 5 MP cameras, semi-hard landing, target surface life of at
least 13.65 Earth days, and still images as a primary data product.  
**Requested architecture:** one S-band radio for communication with Earth and
one omnidirectional two-way radio for command and control (C&C).

## Executive decision

Do **not** fly the Globalstar STX3 as the lunar C&C radio. It is a one-way
(simplex) transmitter for Globalstar's Earth-orbiting LEO network. It has no
receiver, no command path, and no lunar coverage. It remains useful only as an
Earth/balloon test article.

Keep the SkyLabs NANOlink-boost-2 **class** of radio as a candidate for the
Earth link, but redesign the system around lunar distance. Its headline
4 Mbps rate is a LEO-style rate, not a Moon-to-Earth rate for a 5 W radio and a
small spacecraft antenna. With a 5 W transmitter, an approximately 11.5 dBi
quad-patch antenna, and a contracted 13 m-class S-band ground station, the
defensible planning rate is:

- **32 kbps nominal downlink** with useful margin;
- **64 kbps opportunistic downlink** when range, elevation, antenna pointing,
  and ground-station performance are favorable;
- **1–8 kbps uplink** for command, with 1–4 kbps as the robust planning range;
- **1–4 kbps Earth safe-mode downlink** through an S-band low-gain
  omnidirectional antenna switched to the same S-band radio.

Replace the Globalstar flight role with a **two-way UHF proximity radio**
(390–450 MHz class, approximately 1 W, omnidirectional crossed-dipole /
turnstile / quadrifilar-helix antenna) for C&C with a nearby lander, rover,
orbiter, or other host asset. Plan 1.2 kbps hailing/safe mode and 9.6 kbps
nominal local C&C; use higher rates only after the peer radio, antenna, range,
and protocol are known.

This gives two flight radios, but three antenna functions:

```text
                         Earth ground network
                    13 m-class S-band station(s)
                                  ^
                                  |  S-band DTE
                                  |  2025-2110 MHz up
                                  |  2200-2290 MHz down
                                  v
   +------------------- StrongBox -------------------+
   |                                                 |
   |  Radio 1: S-band full-duplex transceiver        |
   |     |-- RF switch -- medium-gain patch panel(s) |  nominal data
   |     `-- RF switch -- S-band low-gain omni       |  Earth safe mode
   |                                                 |
   |  Radio 2: UHF two-way proximity transceiver     |
   |     `-- diversity omni antennas                 |  local C&C
   |                                                 |
   |  Flight computer / Jetson / storage             |
   |  store-and-forward, image prioritization        |
   +-------------------------------------------------+
                                  ^
                                  |  UHF proximity C&C
                                  v
                    lander / rover / orbiter / host
```

> **Critical interpretation:** UHF is the right omnidirectional C&C choice for
> a nearby lunar asset. It is not, by itself, a direct-to-Earth command system.
> If StrongBox has no host/relay and must be commanded from Earth in any
> attitude, that function is provided in this redesign by Radio 1 switched to
> its S-band low-gain omni antenna. If the project instead requires the second
> radio itself to reach Earth, Radio 2 must be a second low-rate S-band
> transceiver, not UHF and not Globalstar; that variant needs explicit
> self-interference and frequency-separation design.

## 1. Assumptions and open decisions

This analysis assumes:

1. StrongBox lands on the Earth-facing side of the Moon with a usable view of
   Earth for scheduled passes. A far-side landing has no direct-to-Earth link
   and requires a lunar relay regardless of radio choice.
2. The spacecraft/payload can contract a 13 m-class or larger S-band ground
   station. A small backyard dish does not close a useful image link at lunar
   distance.
3. The final landed orientation is uncertain because of the semi-hard landing
   concept. Antenna design therefore cannot assume that one top patch always
   points at Earth.
4. Images are stored on board and transmitted selectively. Continuous video
   and uncompressed full-frame return from all twelve cameras are not credible
   with this radio class.
5. A host lander/rover/orbiter may exist, but its RF interface is not yet
   fixed. Do not purchase the UHF radio until the host frequency, protocol,
   polarization, data rate, and relay responsibility are in an ICD.

Decisions needed before detailed design:

| Decision | Why it changes the design |
|---|---|
| Landing site and Earth visibility | Sets pass duration, elevation, terrain masking, and whether DTE is possible at all |
| Host/relay provider | Determines UHF frequency/protocol and whether the host already provides Earth relay |
| Required image volume per day | Sets downlink rate, ground-station hours, power, and storage |
| Landed orientation / self-righting | Determines number and placement of patch panels |
| Available average and peak power | 5 W RF S-band transmission is approximately 17 W DC for the candidate radio |
| Ground-station provider and budget | Aperture and scheduled hours are part of the flight system, not an afterthought |
| Frequency licensing path | The radio cannot be operated merely because the hardware tunes to a band |

## 2. Analysis of the initial candidates

### 2.1 Globalstar STX3 — reject for flight

The initial file listed the Globalstar STX3 development kit as a possible
"omnidirectional transmitter." Globalstar describes the STX3 as a one-way
satellite transmitter operating over the Globalstar LEO satellite network.
The development-kit page likewise describes testing one-way satellite
communications. Published STX3 data include approximately 19 dBm RF output and
9-byte on-air payloads, repeated because the simplex device cannot know whether
a message was received.

That fails the requirement in four independent ways:

1. **It is not two-way.** There is no receiver and therefore no command,
   acknowledgement, retransmission request, or adaptive rate control.
2. **It is not a lunar network.** The satellites and gateways are an Earth
   service. A transmitter on the Moon is roughly 384,400 km from that network,
   not within its designed surface-coverage geometry.
3. **A larger antenna does not fix it.** This is a closed network with its own
   waveform, timing, certification, gateway, and service rules. StrongBox
   cannot turn it into a private Moon-to-Earth link by adding gain.
4. **The development kit is not flight hardware.** The kit operating range is
   listed as 0 to 50 °C and includes terrestrial development features. It is
   not evidence of vacuum, radiation, shock, or lunar thermal suitability.

**Disposition:** retain only for Earth surface / weather-balloon integration
tests if desired. Remove it from the flight C&C baseline and do not count a
successful Globalstar balloon message as lunar communications qualification.

### 2.2 SkyLabs NANOlink-boost-2 — conditional candidate, not yet a baseline

The satsearch listing for the NANOlink(-S)-boost reports:

| Parameter | Published value |
|---|---:|
| Function | Full-duplex S-band TM/TC, CCSDS |
| Transmit band | 2200–2300 MHz |
| Receive band | 2025–2110 MHz |
| RF output | Up to 37 dBm (5 W) |
| Data rate | Up to 4 Mbps, adjustable in flight |
| Receiver sensitivity | -95 dBm at 4 Mbps OQPSK |
| DC power | 17 W receive + transmit at 5 W RF; 1.9 W receive only |
| Mass / size | 248 g; 95 x 91 x 22 mm |
| Operating temperature | -10 to 50 °C |

This is the right general class for Earth communication: full duplex, CCSDS,
several watts, and the correct near-Earth/lunar S-band receive range. However:

- The transmit range must be constrained to the coordinated lunar downlink
  allocation, **2200–2290 MHz**, not operated above 2290 MHz merely because the
  hardware can tune there.
- 4 Mbps does not close from the Moon with a small antenna and a 13 m ground
  station; see Section 4. The vendor must confirm supported low-rate modes,
  coding, acquisition threshold, Doppler tolerance, and sensitivity at
  1, 4, 8, 16, 32, and 64 kbps.
- "-95 dBm at 4 Mbps" cannot be extrapolated into a low-rate sensitivity claim
  without the modem/FEC implementation data.
- -10 to 50 °C is a major qualification question for a lunar surface payload.
  The radio needs a controlled thermal enclosure/conduction path and vendor
  environmental data.
- Flight heritage on LEO CubeSats does not by itself qualify the unit for
  lunar radiation, vacuum thermal cycling, landing shock, or a 13.65-day
  surface mission.
- Ground compatibility must be proven with the selected ground provider's
  modem/baseband. "CCSDS" alone does not guarantee waveform, FEC, scrambler,
  frame-sync, ranging, or Doppler compatibility.

**Disposition:** keep as Candidate S-1 and issue the vendor RFI in Section 10.
Do not freeze the design until low-rate performance and environmental limits
are documented.

## 3. Redesigned architecture

### 3.1 Radio 1 — S-band direct-to-Earth

**Role:** nominal telemetry, image/data downlink, Earth command uplink, and
Earth safe-mode communication through a low-gain antenna.

**Baseline specification to procure against:**

- Full-duplex S-band transceiver, CCSDS TM/TC;
- Uplink 2025–2110 MHz; downlink 2200–2290 MHz, single coordinated channel
  pair (final frequencies TBD by licensing/ground provider);
- RF output adjustable, with 5 W (37 dBm) available for nominal downlink and
  lower settings for test/thermal control;
- Downlink rates including 1, 4, 8, 16, 32, and 64 kbps;
- Uplink rates including 1, 4, and 8 kbps;
- Strong FEC and interleaving appropriate to the selected ground modem;
- Carrier acquisition and tracking over predicted lunar Doppler plus oscillator
  uncertainty; Doppler pre-compensation from ephemeris;
- Authenticated/encrypted command path (for example CCSDS Space Data Link
  Security / AES-GCM where supported), replay protection, and command counters;
- Two antenna ports or an external qualified RF switch: medium-gain patch
  panel(s) and low-gain omni;
- Housekeeping for forward/reflected power, PA temperature, receiver lock,
  RSSI/AGC, bit/frame errors, and reset reason;
- Watchdog and a hardware transmit inhibit for host/launch/range safety.

**Antennas:**

- One quad-patch medium-gain panel, approximately 11.5 dBi, on the expected
  zenith face. A representative 160 x 160 mm quad patch is compatible with the
  609 mm StrongBox face.
- Additional single-patch panels, approximately 6 dBi each, on side faces if
  landed orientation cannot be controlled. The flight software selects the
  panel with the best measured uplink during a scheduled acquisition sweep.
  This is a mass/harness trade, but it directly addresses the semi-hard
  landing risk.
- One or two S-band low-gain omni antennas (quadrifilar helix, turnstile, or
  crossed dipole) placed to minimize blockage by the steel frame. Budget
  0 dBi nominal and -3 dBi adverse gain; there is no truly isotropic antenna.
- Circular polarization consistent with the ground station. Verify axial ratio
  over the actual field of view and after mounting on the steel structure.

A deployable 0.5 m dish would provide roughly 19 dBi and could support a few
hundred kbps to a 13 m station, but deployment and pointing after a semi-hard
landing are major risks. Treat it as a later upgrade, not the baseline.

### 3.2 Radio 2 — UHF omnidirectional two-way C&C

**Role:** local command, control, health/status, and contingency data exchange
with a lander, rover, orbiter, or nearby surface asset. It also provides a
low-power local link during integration and Earth field tests.

**Baseline specification to procure against:**

- Two-way (half-duplex is acceptable) UHF transceiver in the coordinated
  390–450 MHz proximity/surface allocation;
- Approximately 1 W RF output (30 dBm), adjustable down for close-range work;
- 1.2 kbps hailing/safe mode, 9.6 kbps nominal C&C, and 38.4 kbps only for
  short range or a peer with a better antenna;
- FEC, CRC, addressing, acknowledgement/retry, and authenticated commands;
- Omnidirectional crossed-dipole/turnstile/quadrifilar antenna system, with
  two-antenna diversity if the landed attitude is unknown;
- Receive power preferably below 0.5 W and a scheduled wake/listen mode;
- Protocol selected by the peer: CCSDS Proximity-1 if interoperating with a
  relay orbiter/host that requires it; otherwise a documented packet protocol
  agreed in the host ICD.

Representative LEO CubeSat UHF radios show that the size/power class is
realistic. For example, GomSpace NanoCom AX100 variants cover 395–405 MHz or
430–440 MHz, 0.1–38.4 kbps, 24–30 dBm output, and about 24.5 g. EnduroSat UHF
transceivers cover 400–403 MHz or 430–440 MHz at up to about 19.6 kbps and
1–2 W class output. These are **examples, not selections**: an AX.25/GFSK LEO
TT&C radio will not interoperate with a Proximity-1 relay merely because both
are "UHF."

**Frequency caution:** lunar proximity allocations commonly pair
390–405 MHz and 435–450 MHz depending on link direction, while surface
wireless uses other coordinated channels. The exact transmit/receive pairing
must come from the host/relay ICD and spectrum coordination. Amateur-satellite
frequencies are not automatically available for a commercial lunar mission.

### 3.3 Operating modes

| Mode | Radio / antenna | Planning rate | Purpose |
|---|---|---:|---|
| Host-attached / cruise | UHF omni; S-band off or inhibited | 1.2–9.6 kbps | Host C&C, health, time sync, file transfer |
| Descent / landing | UHF beacon + S-band LGA beacon if permitted | 1–4 kbps | Critical-event telemetry; do not depend on patch pointing |
| Landed nominal | S-band patch panel | 32 kbps down, 1–8 kbps up | Images, telemetry, commands during ground passes |
| Landed opportunistic | S-band patch panel | 64 kbps down | Bulk image return when link margin is measured, not assumed |
| Earth safe mode | S-band LGA omni | 1–4 kbps down, 1–4 kbps up | Recovery regardless of patch orientation |
| Local safe mode | UHF omni | 1.2–9.6 kbps | Host/rover/orbiter C&C and contingency relay |
| Earth test | UHF and/or S-band into loads/attenuators | All flight rates | End-to-end test without radiating unlicensed lunar channels |

Only one high-power transmitter should operate at a time until EMC testing
proves simultaneous S-band/UHF operation does not desense either receiver or
upset the Jetson, cameras, LIDAR, or power system.

## 4. Link-budget analysis

### 4.1 Method and assumptions

Free-space path loss:

```text
FSPL(dB) = 32.44 + 20 log10(distance_km) + 20 log10(frequency_MHz)
```

Received power and energy per bit:

```text
Pr(dBm)   = Pt + Gt + Gr - FSPL - losses
Eb/N0(dB) = Pr - 10 log10(k * Tsys * 1000) - 10 log10(bit_rate)
```

Planning assumptions:

- Worst-case Earth-Moon distance: **406,700 km** (near apogee), not the
  384,400 km mean;
- S-band downlink: 2250 MHz, FSPL **211.7 dB**;
- S-band uplink: 2070 MHz, FSPL **211.0 dB**;
- Spacecraft S-band transmit power: **37 dBm (5 W)**;
- Ground-station antenna efficiency: 55%, giving approximately 47.1 dBi for
  13 m and 50.0 dBi for 18 m at 2250 MHz;
- Downlink losses: **3 dB** total for cable/RF switch, pointing/polarization,
  atmosphere, and miscellaneous implementation geometry;
- Ground system temperature: **150 K**;
- Spacecraft receiver system temperature: **500 K** for uplink planning;
- Required Eb/N0: **7 dB** placeholder for coded modem performance, plus a
  **3 dB link-margin policy**, for a **10 dB planning target**.

The 7 dB required Eb/N0 is not a vendor claim. Replace it with measured
BER/frame-error performance for the exact waveform, FEC, modem, and Doppler
profile before CDR. Every 1 dB of extra loss or required Eb/N0 removes about
21% of the supportable bit rate.

### 4.2 S-band downlink to Earth

Eb/N0 at lunar apogee, 5 W spacecraft transmitter:

| Spacecraft antenna | Ground dish | 8 kbps | 16 kbps | 32 kbps | 64 kbps | 128 kbps |
|---|---:|---:|---:|---:|---:|---:|
| Quad patch, 11.5 dBi | 13 m | 18.8 | 15.8 | **12.8** | 9.7 | 6.7 |
| Quad patch, 11.5 dBi | 18 m | 21.6 | 18.6 | 15.6 | **12.6** | 9.6 |
| Single patch, 6 dBi | 13 m | 13.3 | **10.3** | 7.3 | 4.2 | 1.2 |
| Single patch, 6 dBi | 18 m | 16.1 | 13.1 | **10.1** | 7.1 | 4.1 |
| Omni, 0 dBi | 13 m | 7.3 | 4.3 | 1.3 | -1.8 | -4.8 |
| Omni, -3 dBi adverse | 13 m | 4.3 | 1.3 | -1.7 | -4.8 | -7.8 |

At 4 kbps, the 0 dBi omni case gives about 10.3 dB Eb/N0 and the -3 dBi
adverse case about 7.3 dB. At 1 kbps, those become about 16.3 dB and 13.3 dB.
That is why Earth safe mode is planned at **1–4 kbps**, not tens of kbps.

Conclusions:

1. **32 kbps** is the correct nominal design point for a quad patch and a
   13 m-class station.
2. **64 kbps** is credible with an 18 m-class station, a larger spacecraft
   antenna, better measured modem performance, or favorable geometry. It
   should be an adaptive/opportunistic mode.
3. **4 Mbps is not credible** in this architecture. It is about 21 dB beyond
   the 32 kbps case; closing it would require roughly 125 times more link
   power/aperture product, before margin.
4. A 3 m-class LEO ground station is not a lunar image-return station for this
   spacecraft. Ground aperture is a mission-critical procurement.
5. KSAT's newer 20 m-class lunar network is described for X/Ka-band; its
   13 m-class network is the S/X-band service. Do not assume a 20 m S-band
   aperture is available without a provider quote. NASA Near Space Network
   listings also show 13 m-class S/X assets at commercial sites, which is why
   13 m is the planning baseline.

### 4.3 S-band uplink command

Example: 100 W ground transmitter, 4 dB total losses, spacecraft receiver
Tsys 500 K, lunar apogee.

| Ground dish | Spacecraft antenna | 1 kbps | 4 kbps | 8 kbps | 16 kbps |
|---|---|---:|---:|---:|---:|
| 13 m | Patch, 6 dBi | 29.1 | 23.1 | 20.0 | 17.0 |
| 13 m | Omni, 0 dBi | 23.1 | 17.1 | 14.0 | 11.0 |
| 13 m | Omni, -3 dBi adverse | 20.1 | 14.1 | 11.0 | 8.0 |
| 7.3 m | Omni, 0 dBi | 18.1 | 12.0 | 9.0 | 6.0 |

The uplink is not the limiting link if a real lunar ground station is used.
Command at **1–4 kbps** for robustness and acquisition; use 8 kbps only after
receiver sensitivity and Doppler acquisition are measured. Ground transmitter
power, licensing, and station scheduling still have to be contracted.

### 4.4 UHF local C&C link

Example: 1 W (30 dBm), 0 dBi omni at both ends, 437 MHz, 4 dB losses,
receiver Tsys 500 K.

| Range | FSPL | Eb/N0 at 9.6 kbps | Eb/N0 at 38.4 kbps | Interpretation |
|---:|---:|---:|---:|---|
| 1 km | 85.2 dB | 72.5 dB | 66.5 dB | Reduce power; receiver overload/EMC is the concern |
| 10 km | 105.2 dB | 52.5 dB | 46.5 dB | Very large margin |
| 100 km | 125.2 dB | 32.5 dB | 26.5 dB | Surface/orbiter proximity link is easy in free space |
| 1000 km | 145.2 dB | 12.5 dB | 6.5 dB | 9.6 kbps plausible; 38.4 kbps needs better peer antenna/margin |
| 5000 km | 159.2 dB | -1.4 dB | -7.5 dB | Not a planning case for omni-to-omni 1 W |

Real lunar surface links add terrain blockage, regolith multipath, antenna
detuning, polarization mismatch, and host-structure shadowing. The table shows
why UHF is excellent for local C&C and why free-space margin should be spent
on robustness, not on promising high-rate video.

### 4.5 Image-return reality check

Assuming 25% protocol/retransmission overhead:

| Compressed image size | At 8 kbps | At 32 kbps | At 64 kbps |
|---:|---:|---:|---:|
| 0.2 MB thumbnail/ROI | 4.2 min | 1.0 min | 0.5 min |
| 1 MB | 20.8 min | 5.2 min | 2.6 min |
| 2 MB | 41.7 min | 10.4 min | 5.2 min |
| 5 MB | 104 min | 26 min | 13 min |

A 4-hour ground pass at 32 kbps returns about 57.6 MB before operational
inefficiencies. Therefore the data system must:

- transmit health and thumbnails first;
- select regions of interest and best frames on board;
- use progressive/resolution-layered image coding where practical;
- store full-resolution images for later selective downlink;
- use file-level acknowledgement and selective retransmission;
- never let twelve cameras produce an unmanaged queue that blocks command,
  health, or the best science image.

## 5. Antenna and landed-orientation design

The semi-hard landing makes antenna placement a system design issue, not a
radio accessory.

1. **Measure the pattern on the real structure.** The 304L steel frame,
   cameras, Jetsons, batteries, CO2 bottles, and regolith will distort patch
   and omni patterns. Vendor free-space gain is only a starting point.
2. **Avoid deployable tape antennas as the only C&C path.** They are common on
   LEO CubeSats but are vulnerable to landing shock, dust, snagging, and
   uncertain orientation. Prefer fixed crossed dipoles/turnstiles or protected
   quadrifilar helices.
3. **Use diversity.** Two UHF omni antennas and, if mass allows, two S-band LGA
   antennas on different faces/corners reduce the chance that the only antenna
   faces the ground or is shadowed by the frame.
4. **Select patch panels by measurement.** During a scheduled pass, the ground
   transmits an acquisition signal; StrongBox measures RSSI/lock on each panel
   and selects the best. Combine that with IMU gravity direction and Earth
   ephemeris. Do not rely on a magnetometer alone on the Moon.
5. **Budget switch loss.** Every RF switch, cable bend, connector, and
   mismatch comes directly out of the 3 dB loss allowance.
6. **Protect against reflected power.** A patch buried in regolith or pressed
   against structure can present a severe mismatch. The PA needs reflected-
   power sensing, foldback, and a no-damage requirement into worst-case VSWR.
7. **Keep antennas away from the solid-motor plume and impact crush zones**
   where possible, and test after representative shock/drop exposure.

## 6. Ground segment, spectrum, and operations

The ground segment must be designed with the flight radio:

- Contract **13 m-class or larger S-band** service with transmit and receive,
  Doppler tracking, ranging if required, and baseband compatibility testing.
  Candidate service classes include KSAT Lunar 13 m S/X, SSC/NASA Near Space
  Network commercial stations, NASA LEGS/DSN where eligible, or a host/relay
  provider. Availability and price require direct quotes.
- Plan station longitude coverage around the landing site's Earth-view
  windows. Continuous coverage needs multiple longitudes; a small mission may
  instead buy scheduled passes and store data between them.
- Coordinate frequencies early through the appropriate FCC/NTIA/ITU and
  SFCG/lunar coordination path, launch provider, and host provider. Lunar DTE
  S-band planning bands are 2025–2110 MHz up and 2200–2290 MHz down.
- Include one-way light time of about **1.28 seconds** at mean distance and
  about **2.56 seconds** round trip, plus ground/processing delay. C&C must be
  supervisory and file/sequence based, not joystick control.
- Pre-compensate Doppler and provide acquisition windows. At 2250 MHz, a
  1 km/s radial velocity is about 7.5 kHz of Doppler; the actual profile must
  come from the mission ephemeris and oscillator stability budget.
- Authenticate commands, protect against replay, maintain command counters,
  and require two-step arming for hazardous actions such as propulsion,
  heaters, deployment, or transmitter high-power modes.
- Record raw/baseband data during early passes so weak-signal decoding can be
  improved on the ground after the fact.

## 7. Power, thermal, and environmental constraints

- Candidate S-band radio: **17 W DC** while transmitting 5 W RF, so roughly
  12 W becomes heat in/near the radio. Four hours of transmission is about
  **68 Wh** for the radio alone.
- Candidate receive-only power is **1.9 W**. Listening continuously for
  13.65 days would consume about **622 Wh**, before heaters or computing.
  Use scheduled listen windows, a low-power wake receiver/timer, and host/UHF
  wake-up where available.
- UHF receive should be duty-cycled as well, even though representative radios
  are roughly 0.2–0.5 W in receive.
- In vacuum there is no convective cooling. Provide a conduction path from PA
  to structure/radiator, temperature sensors, thermal foldback, and a maximum
  transmit duty cycle verified in thermal-vacuum test.
- The candidate S-band operating range of -10 to 50 °C and representative UHF
  ranges around -30 to 85 °C do not prove lunar survival. The avionics bay
  thermal design, heaters, insulation, battery limits, and lunar day/night
  profile decide whether COTS radios can be used.
- Qualify for launch vibration, landing shock, dust/regolith exposure,
  radiation upset/latch-up response, outgassing, and battery/power transients.
  A radio that resets during landing must autonomously return to a known
  beacon/listen state without ground intervention.

## 8. Test plan redesign

The README test idea—Globalstar omni plus S-band patch at 400 miles from a
weather balloon at 100,000 ft—is useful integration experience, but it does
not validate a lunar link. At 644 km, S-band free-space loss is about
155.7 dB. At lunar apogee it is about 211.7 dB. The difference is **56 dB**,
a factor of about 400,000 in power.

Redesign the test campaign as follows:

1. **Bench link emulator:** flight radios, flight harness, calibrated
   attenuators, noise source, Doppler/delay simulation, and the actual ground
   modem or provider test modem. Measure BER/frame loss versus Eb/N0 at every
   planned rate.
2. **Antenna range test:** measure patch and omni patterns mounted on a
   representative StrongBox frame, in multiple tipped orientations, over a
   regolith simulant surface where practical.
3. **EMC test:** operate Jetsons, cameras, LIDAR, heaters, DC/DC converters,
   and both radios together. Check receiver desense and spurious emissions.
4. **Environmental test:** thermal-vacuum, vibration, and representative
   shock/drop, followed by full RF functional and sensitivity tests.
5. **Host/relay compatibility test:** UHF waveform, protocol, addressing,
   timing, Doppler, and relay file transfer with the actual peer or a provider-
   approved simulator.
6. **Ground-station compatibility test:** end-to-end acquisition, Doppler,
   command authentication, telemetry framing, ranging if used, and weak-signal
   decode with the contracted provider.
7. **Balloon/field test:** only after bench qualification. Add attenuation or
   reduce power/antenna gain to emulate lunar Eb/N0, inject 1.28 s delay, use
   licensed frequencies, and score the test at 1–64 kbps flight rates. A
   Globalstar message during this test is a separate Earth-IoT demo, not a
   pass/fail criterion for lunar C&C.
8. **Operations rehearsal:** missed pass, tipped spacecraft, wrong patch
   selected, low battery, radio reset, corrupted image queue, delayed command
   acknowledgement, and safe-mode recovery using only the omni links.

## 9. Risks and decision gates

| Risk | Consequence | Mitigation / gate |
|---|---|---|
| No contracted 13 m-class S-band station | Image link collapses to very low rate | Get provider quote and compatibility letter before radio freeze |
| Host UHF interface undefined | Wrong frequency/protocol purchased | No UHF procurement until host ICD or relay decision |
| Landed orientation unknown | Patch points at horizon/ground | Multi-panel selection, S LGA safe mode, UHF diversity |
| Candidate radio lacks low-rate sensitivity data | 32 kbps plan is unproven | Vendor measured data and bench BER test |
| Thermal range inadequate | Radio shutdown or damage | Thermal design plus TVAC; consider space-grade alternative |
| Power budget underestimated | Passes shortened; heaters/compute starved | Energy model per pass and per lunar day; duty-cycle receivers |
| Frequency coordination delayed | Cannot legally radiate as planned | Start licensing/coordination before CDR |
| Far-side or terrain-masked landing | No DTE link | Relay architecture or landing-site constraint |
| Image queue unmanaged | Best data never reaches Earth | Thumbnail-first, selective retransmission, storage quotas |

**Gate G1 — Mission interface:** landing region, host/relay, data volume, and
power allocation are written down.  
**Gate G2 — Ground/spectrum:** ground provider class, channel plan, and
licensing path are identified with cost/schedule.  
**Gate G3 — Radio evidence:** vendor low-rate, Doppler, environmental, and
ground-modem compatibility data are received.  
**Gate G4 — Antenna evidence:** patterns measured on representative structure
in tipped orientations close the link with margin.

## 10. Vendor / provider RFI checklist

Ask SkyLabs or any S-band vendor:

1. Exact supported uplink/downlink rates below 64 kbps and required Eb/N0 or
   sensitivity at each rate, modulation, FEC, and frame length;
2. Carrier acquisition range/time, Doppler rate tolerance, oscillator stability,
   phase noise, and ranging capability;
3. Whether transmit can be restricted to a coordinated channel within
   2200–2290 MHz and what spurious/harmonic emissions are guaranteed;
4. Ground modem/baseband compatibility and whether a test modem or waveform
   ICD is available;
5. Antenna-port architecture, RF switch options, reflected-power tolerance,
   and PA foldback behavior;
6. Operating/survival temperature, vacuum thermal derating, vibration/shock,
   radiation tolerance, latch-up protection, and flight heritage environment;
7. Power consumption by mode, inrush, supply range, and behavior on brownout;
8. Command authentication/encryption options, key management, replay
   protection, and secure boot/firmware update;
9. Export controls, lead time, price, spares, and engineering-model availability.

Ask UHF vendors and the host/relay provider:

1. Exact transmit/receive frequencies, duplex/half-duplex operation, channel
   spacing, polarization, data rates, waveform, FEC, and protocol;
2. Whether CCSDS Proximity-1 is required or whether a simpler packet protocol
   is accepted;
3. Peer antenna gain/pattern, receiver sensitivity, transmit EIRP, range and
   Doppler profile, and relay data-volume allocation;
4. Wake-up/hailing procedure, addressing, acknowledgement/retry, time sync,
   and contingency behavior;
5. Environmental qualification and antenna options suitable for landing shock.

Ask ground-station providers:

1. S-band aperture, G/T, EIRP, transmit power, polarization, Doppler/range
   capability, and minimum elevation;
2. Supported waveforms/FEC/modems and compatibility-test process;
3. Pass availability for the landing site/date, scheduling lead time, data
   delivery latency, and price per pass/hour;
4. Frequency coordination support and required spacecraft RF documentation.

## 11. Bottom-line recommendation

Build the flight communications system as:

1. **One 5 W-class S-band full-duplex radio** for Earth, operated mainly at
   **32 kbps down / 1–8 kbps up**, with a quad-patch medium-gain antenna and a
   contracted **13 m-class** ground station.
2. **One approximately 1 W UHF two-way omnidirectional radio** for local C&C
   with the host/lander/rover/orbiter, planned at **1.2 kbps hail / 9.6 kbps
   nominal**.
3. **An S-band low-gain omni antenna switched to Radio 1** for Earth safe-mode
   recovery at **1–4 kbps**, because UHF local C&C does not replace direct
   Earth command.
4. **No Globalstar STX3 in the flight design.** Keep it, if at all, as an
   Earth-only test/demo device.
5. **Store-and-forward image operations** sized to tens of MB per pass, not
   continuous video or unmanaged full-frame return.

The next engineering action is not buying radios. It is closing Gate G1/G2:
confirm landing/host architecture, required MB/day, power allocation, ground-
station provider class, and frequency path. Those five answers determine
whether the NANOlink-class radio and a COTS UHF radio are sufficient or whether
StrongBox needs a more space-qualified transponder and/or a relay service.

## References

- Initial candidate file: Globalstar STX3 development kit,
  <https://www.globalstar.com/en-us/products/iot/stx3-development-kit>
- Globalstar STX3 sales sheet (one-way operation, output power, environment),
  <https://www.globalstar.com/getmedia/2b486e44-178a-431c-af1d-23cc59ed6b83/stx3-sales-sheet.pdf>
- SkyLabs NANOlink(-S)-boost listing (bands, 5 W, rates, sensitivity, power,
  mass, temperature),
  <https://satsearch.co/products/skylabs-nanolink-boost-2-s-band-tm-tc-ccsds-communication-subsystem>
- NASA HLS RF Communications Concept of Operations, lunar frequency table,
  <https://ntrs.nasa.gov/api/citations/20250003508/downloads/HLS-CONOP-008_Sustained_Phase_HLS_RF_ConOps_Rev_A.pdf>
- KSAT Lunar (13 m-class S/X network; 20 m-class X/Ka network),
  <https://www.ksat.no/ground-network-services/ksat-lunar/>
- NASA Near Space Network complexes (commercial 13 m-class S/X assets),
  <https://www.nasa.gov/directorates/heo/scan/services/networks/near_space_network/complexes>
- GomSpace NanoCom AX100 representative UHF radio data,
  <https://newspacemarket.com/products/nanocom-ax100/>
- EnduroSat UHF Transceiver representative data,
  <https://satsearch.co/products/endurosat-uhf-transceiver-ii>
- Electra proximity-link payload description (390–450 MHz, Proximity-1),
  <https://discovery.larc.nasa.gov/PDF_FILES/29Electra_Description.pdf>
- Representative S-band quad-patch antenna data (11.5 dBi, 160 x 160 mm),
  <https://www.iq-spacecom.com/images/images/shop/datasheets/202288--03-90.pdf>

## Original candidate links preserved

- Globalstar STX3 development kit:
  <https://www.globalstar.com/en-us/products/iot/stx3-development-kit>
- SkyLabs NANOlink S-band subsystem:
  <https://satsearch.co/products/skylabs-nanolink-boost-2-s-band-tm-tc-ccsds-communication-subsystem>
- Link-budget calculators originally listed:
  <https://www.everythingrf.com/rf-calculators/link-budget-calculator> and
  <https://www.pasternack.com/t-calculator-link-budget.aspx>
