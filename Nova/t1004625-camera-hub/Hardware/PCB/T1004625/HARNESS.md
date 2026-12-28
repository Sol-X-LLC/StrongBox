# T1004625 harness

Status 2026-12-26: a schema-checked model on paper. Nothing is built or measured, and it has not been imported into the harness.design app. Source: `generate_harness.py`.

| File | Contents | Connections (limit 100 on the free plan) |
|---|---|---|
| `harness.json` | full model, read by `generate_bom.py` | 125 |
| `harness-usb.json` | W01–W08 USB | 80 |
| `harness-sync-power.json` | W09–W16 sync, power, Orin trunk | 45 |

Check: `python3 thermal-mech/harness-schema-fix/validate_harness.py <file> v1.json`, where `v1.json` is <https://docs.harness.design/files/harness/schema/v1.json>. All three files: 0 schema errors, 0 rule errors, against the schema fetched 2026-12-26.

## Locking, end by end

| Cable | End A | Locks? | End B | Locks? |
|---|---|---|---|---|
| W01, W02 (Orin → J1, J2) | Orin USB Type-A | **No**: Type-A has no lock. P-clamp | J1/J2, Molex 105450-0101 | **No**: the cable has screws, the receptacle has no threads |
| W03–W08 (J3–J8 → cameras) | J3–J8, Molex 105450-0101 | **No**: no threads | camera adapter USB-C | **No**: the adapter face has no holes for cable screws (xiMU manual v260909, p. 49 and Figure 41, p. 53) |
| W09–W14 (J10 → cameras) | J10: 43025-2000 into header 43045-2012 | Yes, latch | camera M5, Binder 09 3105 81 03 | Yes, M5 screw |
| W15 (power → J9) | power source (not specified) | **Unknown**: the model shows a 43025-0400, which latches only if the source has a 43045-0412 header | J9: 43025-0400 into 43045-0412 | Yes, latch |
| W16 (Orin J30 → J11) | J30, 2×20 2.54 mm housing | **No**: no latch on this housing. Strain-relieve | J11: 43025-1400 into 43045-1412 | Yes, latch |

What would close the open ends (none applied; each needs a board or mechanical change):

- J1–J8: fit Amphenol MUSBRM1CBQ0 (571 in stock, 14 weeks lead). It needs about 29 mm port pitch and a board of about 150 × 182 mm. Its thread fit with the Newnex plug screws is unverified.
- Camera USB-C: a clamp bracket holding the plug to the adapter body, for example from its two M2 face screws (not designed).
- Orin Type-A and J30: a carrier board with locking connectors, or a bracket over the existing ones.

## Camera sync connector (the "GPIO 4-pin" item)

Source: [XIMEA xiMU technical manual](https://www.ximea.com/Downloads/Documents-downloads/xiMU-Smallest-USB-industrial-cameras_Technical-manual-DWL_manual-pdf) v260909, §2.10.5–2.10.6, pp. 49–51, read 2026-12-26.

- A bare MU051CG-SY has only a board-to-board connector (Hirose DF40). This harness needs the adapter **ADPT-MU-17x17-CX3-TC-V** (USB-C plus M5 I/O).
- The M5 I/O connector is Binder 09 3105 81 03 with **three contacts, numbered 1, 3 and 4**. There is no contact 2.

| Contact | Ximea name | Harness signal | Level (maker figures) |
|---|---|---|---|
| 1 | GPIO_GND | GND1–6 | common ground |
| 3 | INOUT (GPI/GPO index 2), set as input | TRIG1–6 | low < 0.3 V, high > 1.3 V, 24 V maximum |
| 4 | OUT (GPO index 1) | STROBE1–6 | TTL output, high > 4.5 V into 100 kΩ |

On paper this matches the board: a 3.3 V SN74LVC244A output through 68 Ω drives contact 3, and contact 4 drives an SN74LVC244A input (5.5 V tolerant) with 100 kΩ to ground.

The pin assignment is closed. Two things are not:

- **Pigtail wire colours** of CBL-S-M5-3P-PT-5M0-S are not published on the Ximea product page. Check by continuity before power.
- **The wording of the original "4-pin TODO"** is not available: the task's starter repository (`codimango/blazesanders-cua-tasks`) has not been readable. If it meant a camera GPIO connector, this answers it. If it meant a 4-contact power connector, the only one in this design is J9 (2×2 Micro-Fit). Only the task author can confirm which.

## Chosen parts against `bom-stock.csv` (cf04c22, as of 2026-12-26)

| Part | Used at | Stock | Lifecycle | Lead, weeks |
|---|---|---|---|---|
| Newnex U3HLA01C12-010 | W01, W02 | not found | not found | – |
| Newnex U4S5C02C02-010 | W03–W08 | not found | drawing published, status not stated | – |
| Ximea CBL-S-M5-3P-PT-5M0-S | W09–W14 | not published | Active (maker page) | – |
| Ximea MU051CG-SY | cameras | not published | listed by maker | – |
| Ximea ADPT-MU-17x17-CX3-TC-V | camera adapter | in harness.json and bom.csv | no DigiKey listing (2026-12-27) | – |
| Molex 105450-0101 | J1–J8 | 37863 (aggregator, undated) | Active (aggregator) | 8–37 |
| Molex 43045-0412 / 43025-0400 | J9 header / plug | 65396 / 164662 | Active | 15 / 6 |
| Molex 43045-2012 / 43025-2000 | J10 header / plug | 467 / 36381 | Active | 15 / 10 |
| Molex 43045-1412 / 43025-1400 | J11 header / plug | 10449 / 23843 | Active | 17 / 9 |
| Harwin M20-1072000 (P/N unverified) | J30 end | not found | not found | – |
| W15, W16 custom assemblies; crimp terminals | – | not checked | 18 AWG terminal code not confirmed; 26 AWG code not chosen | – |

Temperature: external −40…+125 °C is not met by the camera, cables or connectors (`bom.csv`, `parts-decisions.md`). Before any vendor or fabrication step, export classification (EAR 9A515 / ITAR) must be settled.

## harness.design import: blocked

Checked 2026-12-26 19:45 UTC: `app.harness.design/` and `/new` answer 307 to `/auth/login`, which offers only sign-in or sign-up. No account was created and nothing was uploaded.

To finish (owner: Barklee): sign in, then open `harness-usb.json` and `harness-sync-power.json`. These two fit the free plan's 100-connection limit; the 125-connection `harness.json` does not.
