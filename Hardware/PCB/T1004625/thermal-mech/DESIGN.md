# T1004625 thermal-mechanical + harness gap-fill (PRELIMINARY)

2026-12-26. Models and paper only: nothing built, measured, vibrated or thermal-tested.
Tags: [S] sourced, [C] computed by a script here, [A] ASSUMED.

## 1. Verdict

- Operating works only inside a controlled sink band. **Worst design case: sink -20..+15 C with no heater, -38..+15 C with the heater on a 24 V feed** (hubs off at -40 C sink falls 0.6 W short at 24 V; 28 V covers it). [C]
- External +125 C operating is not met. No heatsink can take a part below its sink or ambient.
- Survival interpretation: survival -40..+125 C unpowered, operating inside the conditioned envelope. **The assembly does not survive that** (section 5).
- Thermal vias under the hubs are mandatory. Without them TJ rise over the plate is up to 107 K, against 36 K with them. [C] The routed board has none.
- The 60x45 board cannot take 8 locking USB-C ports. The 120x90 geometry can.

## 2. Enclosure (`enclosure.py`, two STEP files)

| mm | 60x45 | 120x90 |
|---|---|---|
| Overall incl. flanges, excl. spacers/heater | 118 x 55 x 31.1 | 178 x 100 x 31.1 |
| Base mass (6061, 2.70 g/cm3) / lid [C] | 147 g / 12 g | 347 g / 49 g |
| Locking-port apertures cut | 4 of 8 | 8 of 8 |
| Aperture to mounting-pad clearance [C] | 1.1 | 11 |

- Base and walls are one part: 5 floor, 4 wall, 24 flange per end. Lid 1.5. [A]
- Board on four 6.4 dia bosses, 3 mm inset, M3, 5.0 standoff. J10 has 3.3 mm tails [S]. Top clearance 18. [A]
- Pedestals 18x18 under each hub and 10x10 under each regulator, with a gap pad compressed to 1.6. Pad candidate Laird Tflex 50000, 2.8 W/mK, TML 0.29 %, CVCM 0.04 % [S, search extract of a 2017 sheet]. 2.0 mm nominal compressed 20 % [A]; deflection force not checked.
- Four G-10 spacers 10 dia x 10 with titanium M4 screws. [A]
- Ports: 21 x 10.5 apertures for the 19.4 wide, 15.0 screw-pitch overmold [S, Newnex drawings]. Lid windows for J9/J10/J17 are placeholders.
- **All connector, hub and regulator positions on 120x90, and all connector envelopes, are ASSUMED.** Refit when the layout lane fixes them. On 60x45 the 45 mm edges cannot hold two overmolds clear of the corner pads, and J9/J10/J17 bodies were not proven to fit.
- A-to-C minimum bend is 12 x 6.3 = 75.6 mm [S]. The repo routing rule of 50 mm is too tight for W01/W02.
- Script checks: base is a single solid, solids valid, no pairwise interference above 0.01 mm3, STEP re-imports. The SVG views were not visually reviewed. No stress, modal or 40 g analysis of this enclosure.

**MLI:** wrap all faces outside the flange spacers, effective emissivity 0.03 [A]. Cut around strap and cables, lap cable exits, ground the layers, keep it off the thermostats' wiring terminals. Outgassing screen (ASTM E595) is owed for MLI, tapes, adhesive and jackets.

## 3. Thermal numbers

**Board over plate** (`fv_pedestal.py`, the repo FV solver with pedestal contact, contact resistance 1e-4 m2K/W per face [A]). Heat 2.57 W = 2 x 1.0 W hubs, 85 % regulators, 0.2 W extra logic/mux [A].

| With vias + regulator pedestals | board max rise | TJ rise |
|---|---|---|
| k x0.5 (design case) | 33.5 K (60x45), 29.5 K (120x90) | 36 K |
| k x1 | 17.9 K, 15.7 K | 26 K |

TJ uses theta_JC 12 C/W carried from the repo; it was quoted for the BGA, not re-verified for the 88-QFN. The mesh check at dx 0.25 (no-via case) differs by 0.4 K.

**Plate limit** = lowest of rating minus rise minus 10 K margin [A]: board local <= 85 C gives **41.5 C** (57.1 C at k x1). TJ <= 125 gives 78.8, receptacle 85 gives 75, A-to-C end 80 gives 70. Lower limit -20 C (zone target).

**Parasitic conductance to the environment** (W/K) [C on A]: MLI 0.004/0.010, G-10 0.008, Ti screws 0.018, 8 USB cables 0.031 (3 mm2 Cu, 0.3 m), sync/GPIO 0.006, power 0.011. **Total 0.078 (60x45), 0.084 (120x90).** Cables dominate.

**Strap:** 0.35 W/K plate to sink. Braid 197 mm2, 100 mm long, about 176 g, k = 0.7 x 390, two joints at 0.5 K/W each [A]. Bolt 2 x M4 under each flange. The area fits two 25 x 4 braids.

**Sink maximum** (external +125 C): Tsink = Tp - (Q + Gp (125 - Tp)) / Gs
= 41.5 - (2.57 + 0.078 x 83.5) / 0.35 = **15.4 C** (60x45), **14.0 C** (120x90). Nominal k: 34.5 / 33.4 C.

| Sink max C, 60x45 [C] | Gp x0.5 | Gp x1 | Gp x2 |
|---|---|---|---|
| Gs 0.20 | 12 | -4 | -37 |
| Gs 0.35 | 25 | 15 | -3 |
| Gs 0.60 | 32 | 26 | 15 |

A larger strap widens the hot side and raises heater power on the cold side. The sink temperature is not defined by any input; it is the programme's largest open item. If there is no cold plate, the equivalent radiator at 15 C is about 0.03 m2 (emissivity 0.85, deep-space view, no solar or regolith load [A]).

## 4. Heater, sensor, thermostats

- Demand to hold -10 C with sink and environment at -40: 0.35 x 30 + 0.078 x 30 = **12.85 W** hubs off, 11.1 W with hubs on (typical 1.74 W). [C]
- **Heater:** polyimide film 70 x 40 mm, **47 ohm**, on the underside of the plate. 12.3 / 16.7 / 21.8 W at 24 / 28 / 32 V; 0.68 A and 0.78 W/cm2 at 32 V. The feed voltage is [A] and separate from J9. Vacuum watt-density limit for the chosen film and adhesive is UNVERIFIED. Minco polyimide family is -200..+200 C [S]; no part number selected.
- Warm-up -40 to -20 C at 24 V, sink -40: 9 min (60x45), 19 min (120x90). [C, lumped, heat capacity of metal plus 60 g]
- **Sensor:** TI TMP117, -55..+150 C [S], on the plate between the hubs. Fit two. Catalog grade, not AEC-Q.
- **Circuit A (primary):** sensor + FET, on below -10, off above 0, in series with **TS1 over-temperature thermostat, opens +30, closes +20**.
- **Circuit B (redundant heater element):** **TS2 cold thermostat, closes -20, opens -10**, no electronics. It should have its own series cutout (TS3, not modelled in CAD).
- Why the cutout: heater stuck on at 32 V with sink at 15 C settles at **86 C** plate, above the hub rating. [C]
- Thermostat candidate Honeywell 3100 series: operating from **-29 C**, exposure -62..+288 [S]. TS2 at -20 is only 9 K inside that. DC contact rating at 0.7 A, setpoint tolerance, hysteresis and part numbers are UNVERIFIED.
- Power inhibit: hubs off below -30 C and above the plate maximum (supervisor, schematic owed).

## 5. Survival -40..+125 C, unpowered

Full table with sources: `ratings.csv`.

- **Fail:** camera (storage -25..+70), A-to-C cables (-30..+80), sync cable and M5 (-25..+80, Binder equivalent), J1-J8 USB-C receptacle candidate (-30..+85), J9 header and mate (+105).
- **Unverified, treat as fail:** C-to-C cables (no rating published), J10 cable mate, both Orin-end connectors, HD3SS3220 storage rating.
- **Pass on published ratings:** Harwin Datamate headers, TPS automotive parts (-40..+125 operating), hub silicon unpowered (storage -65..+150, from repo), gap pad, heater, sensor, thermostat exposure.
- No 40 g shock or vibration rating was found for any connector or cable in this set. Screw and jackscrew locking is not proof of 40 g.

Passive insulation does not help for a long soak (time constant 8 to 16 min). With the strap connected, plate = (0.35 Ts + Gp x 125)/(0.35 + Gp): staying at or below 80 C needs **sink <= about 69 C**. A 125 C sink puts the plate at 125 C. At -40 C sink and external, unpowered parts go to -40 C.

## 6. Harness (`harness.json`, `generate_harness.py`)

**Published-schema check** (docs.harness.design/files/harness/schema/v1.json, plus the editing-guide rules):
- Repo v1.3 file: **52 schema errors, 15 rule errors** (`validation-original-v1.3.txt`).
- Fixed file: **0 rule errors, 1 schema error** (`validation-fixed-v1.4.txt`). The schema demands `version: 1`; the published format docs demand 1.3. With version set to 1 in a throwaway copy it has 0 errors. I kept 1.3; this is an upstream contradiction.

**Fixes:**
1. USB-A ends had a CC pin and core. A-to-C has none: Rp 56k sits in the C plug [S drawing]. Replaced by the A-plug GND drain. J1/J2 CC are therefore intentionally unwired.
2. Cable core colours did not match their parts; now follow the Newnex drawings. Ximea sync colours remain placeholders.
3. Disallowed widths and cable `label` removed.
4. W15 had a shield and shells it cannot have (unshielded wire, plastic Mega-Fit). Datamate shells removed.
5. Sync shields ran to both ends and a non-existent J10 shell. Now hub end only, six joined at a splice to J10 SHIELD_DRAIN. Camera-end bonding in the Ximea assembly needs a continuity check.
6. J9 limit note 5 A corrected to 6 A (matches BOM). C-to-C OD 4.8 corrected to 4.6 mm.

**GPIO trunk W16 / J17:** it was complete as a signal list (TRIG_IN, STROBE1-6, two grounds, shield) but:
- the drain was both a core and the shield; now the shield only (9 cores);
- the Orin end was modelled as a Datamate, which the Orin does not have; now a TBD 40-pin header housing. Pin numbers, GPIO assignment, drive strength through the carrier level shifters and locking are all open;
- two grounds serve seven signals; J17/J10 cable-half part numbers, crimps and wire are unselected;
- the Orin end of W16 has no positive lock, so the locking requirement is not met there or at the Orin USB-A ports.

**Not modelled:** second SuperSpeed lane pair and SBU in the C-to-C cable (needed if the HD3SS3220 muxes are fitted), HD3SS3220 board changes.

**Import into harness.design: NOT done.** app.harness.design redirects to `/auth/login` (Google, Apple or email). The docs say Open > Local File in the web app "creates a new harness in your account ... saved to the cloud". Import therefore needs an account and uploads the file to a third party; neither was permitted. The desktop app also requires sign-in per the Terms. Also, the free plan is **limited to 100 connections per harness** (Terms) and this file has 119 conductors, so it may need the paid plan; the app's counting rule is unverified.

## 7. Owed

Sink temperature, conductance and survival duration from the programme; real board layout and connector positions; vias and pedestal keep-outs on the PCB; thermostat, heater, strap and pad part numbers; outgassing screen; thermal-balance vacuum test; 40 g analysis and test; vendor temperature data for C-to-C and Ximea cables.

## Reproduce

In a sandbox with cadquery 2.8.0, numpy, scipy, pyamg, jsonschema (`versions.txt`), all files in one directory: `fv_pedestal.py` (needs `thermal_fv.py`, copied from repo `sims/thermal`), then `enclosure.py`, then `thermal_budget.py`; `generate_harness.py`; `validate_harness.py harness.json v1.json`.
