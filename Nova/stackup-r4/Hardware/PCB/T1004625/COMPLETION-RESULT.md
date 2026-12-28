# T1004625 completion result (2026-12-26, board commit d72f88a)

**Bottom line:** the board is now fully routed (0 unconnected, DRC 0, ERC 0, schematic parity 0), up from 35 unconnected on d35c658. **It is not fab-ready and several requirements are not met.** The routed pairs are not signal-integrity clean: much of the pair copper is not at the 90 ohm geometry, and the unreported plug orientation of several USB 2.0 pairs is badly mismatched. Everything numeric is simulation or calculation; nothing was built or measured. Export classification (EAR 9A515 / ITAR) is undetermined and must be settled before any fabrication or vendor step.

PR: https://github.com/Sol-X-LLC/StrongBox/pull/4 (fork branch `Xmas-Token-Maxxing`, not merged). Files are under `Hardware/PCB/T1004625/`.

## Requirement by requirement

| Requirement | State | Evidence / what is left |
|---|---|---|
| Schematic and PCB pass ERC/DRC | **Met** | Independent re-run, KiCad 10.0.9, on d72f88a: ERC 0, DRC 0, unconnected 0, parity 0, also with zones refilled (`sims/verify/results/`). Rules, severities, exclusions, net classes and `.kicad_dru` are unchanged from d35c658; no exclusion was added. KiCad's five default ignored checks remain ignored |
| Netlist and pinout | **Met (paper)** | Design = schematic = PCB (339 nets, 0 mismatches). New hub QFN pin table checked against datasheet Rev *W (only two parser false positives, checked by hand); eFuse, buck and port-switch pins and set resistors checked against TI datasheets. Crystal pin numbering and three footprint lands remain unverified (`parts-decisions.md`) |
| 90 ohm differential, cross-section | **Met on paper** | 3 solvers per cross-section, F.Cu/B.Cu and In2/In5: 89.3 to 91.8 ohm (`si/README.md`) |
| 90 ohm differential, routed board | **Not met** | Only about 45 % of SuperSpeed and 21 % of USB 2.0 pair copper is at the solved width and gap (`sims/verify/results/pair-geometry.txt`). Uncoupled sections solve to about 103-130 ohm (one solver), outside 81-99. 18 of 48 SuperSpeed and 4 of 8 USB 2.0 channels are coupled under half their length. In5 runs next to the split In4 power layer |
| S-parameter / impedance coupon | **Not done** | No channel insertion/return loss, mode conversion, crosstalk or eye for the routed board; no coupon or TDR/VNA |
| SuperSpeed intra-pair skew <= 0.12 mm (AN91378) | **Met** | Measured independently: 48 of 48 channels connected, 0 over, worst 0.083 mm (end to end, via barrels not counted) |
| USB 2.0 intra-pair skew <= 1.25 mm (AN91378), either plug orientation | **Partial** | 8 of 8 connected. Every pair has one receptacle row that matches; the **other row does not** on DS4 (7.8 mm), DS7 (7.8 mm), upstream A and B (8.4 mm) and DS8 (1.27 mm) (own measurement; `skew-report.md` now shows both rows and names the same five, up to 8.19 mm with its pad-to-pad convention). Cause: unequal branch between the two receptacle pad rows. Owner: layout |
| Ports stay >= 4.75 V, several loaded | **Partial** | See the next section. Met at the camera's own draw with a 5.15-5.25 V supply; not met at 900 mA per port |
| 900 mA per port (USB 3 default) | **Not met** | TPS2553-Q1 limits at about 0.364 / 0.406 / 0.455 A (min / typ / max). That covers the camera (0.196 A maximum, datasheet-derived, unmeasured) with about 1.8x margin, but the muxes advertise Default current, so these are dedicated camera ports and not compliant USB sources (`parts-decisions.md` s6) |
| Three ports at the current limit without an eFuse trip | **Marginal (paper)** | 3 x 0.455 A + 0.47 A hub load = 1.84 A against an eFuse minimum of 1.85 A |
| -40 to +125 C, Grade 1 or better | **Not met** | Grade 1 parts are now fitted where they exist; hubs stop at +105 C (CYUSB3314-88LTXS), muxes at +85 C, connectors at +105 C or lower, camera 0 to 50 C; no Grade 0 part (`parts-decisions.md` s2) |
| Locking connectors rated 40 g | **Not met** | Fitted Molex 105450-0101 has no screw lock. The chosen Amphenol MUSBRM1CBQ0 needs >= 29 mm pitch and about 150 x 182 mm. No g rating found for any connector (`parts-decisions.md` s3) |
| 5 MP at 60+ fps | **Not met** | Camera maximum 48 fps; three cameras on one 5 Gbps uplink give about 26-33 fps at 8 bit (`parts-decisions.md` s4) |
| 200+ fps at reduced resolution | **Unverified** | Bandwidth fits on paper; camera support unconfirmed (s4) |
| "+-4 VDC" input | **Open, not met as written** | Design is 5 V; a nominal or bipolar 4 V reading needs another input stage (`parts-decisions.md` s5) |
| 30 x 30 mm board | **Not met** | 150 x 140 mm |
| ESD protection and test points | **Met (paper)** | ESD arrays at all 8 receptacles, 30 test points; netlist verified, no ESD test |
| Mounting holes | **Partial** | 14 holes (one added at (60,136) in pass 3); the project's own 5 mm courtyard-to-hole rule still **fails** (smallest gap 3.86 mm). The rule was not lowered |
| Crystal placement | **Partial** | About 3-4 mm from the hub pins, now with an F.Cu ground guard pour at each; not a stitched ring, no inner-layer keepout |
| BOM | **Partial** | One generated `bom.csv` (`generate_bom.py`; passive codes in `bom-mpn.csv`): 489 board parts, **487 with a part number**, 2 without (C101, C201: no -40..+125 C 1.5 uF 0402 found). Codes checked against distributor listings (2026-12-26), not ordered; DC-bias, stock and lifecycle unchecked; 3 other part numbers have no verified rating |
| Harness | **Partial** | `harness.json` passes schema v1, pin orders match the board; harness.design app import blocked (needs an account and an upload) |
| Cold plate, heater, enclosure, STEP fitted to the final placement | **Met (CAD only)** | Rerun on d72f88a (9ea6aa6): boss added for the 14th hole at (60,136), no solid interference, heights assumed (`thermal-mech/DESIGN.md` s9). Nothing made |
| Thermal, powered in vacuum | **Partial (model on 7d549ee copper)** | Needs a sink at or below about 25 C at the design case (20 C allowing for mesh), 39 C typical; 24 V heater is 2 K short of -40 C with hubs off (s9.2-9.3). Mesh not fully converged |
| -40 to +125 C unpowered survival | **Not met** | With sink and surroundings at +125 C everything reaches 125 C (s9.4) |
| 40 g static / random (electronics, simulation) | **Partial** | Rerun on d72f88a with 14 mounts (`impact-electronics/ANALYSIS.md` s11): 0.057 / 0.101 mm at 40 g (clamped / point). Steinberg screen passes with a 140 mm span; with the 23.0 mm median mount spacing, 40 g passes clamped and fails point support by 7 %, random fails both. Masses assumed; no test; no screw lock |
| +5V_IN track width | **Met (geometry)** | The 0.1 mm segments by U3 and its copy that the enclosure lane flagged (`thermal-mech/DESIGN.md` s9.2) are gone: all 12 are now 0.25 mm, which is the +5V_IN minimum on the board file. Current density not re-simulated |
| 100 mph survival | **Not met / not claimed** | `impact-electronics/ANALYSIS.md`, simulation |
| 8-layer Rogers stackup, outline +-0.05 mm, trace +-0.005 mm | **Blocked** | Needs a fabricator's confirmation and quote; none contacted |
| Notes.md under 4 paragraphs | **Met** | 3 paragraphs, updated to d72f88a (d43096f); its pair-geometry percentages were measured on 7d549ee and are the same on d72f88a |
| Own PRD | **Met (v0.1)** | `OWN-PRD.md`, re-tagged to d72f88a. Blaze's PRD is unreadable (repository returns 404) |
| PR #5 comparison refresh | **Met** | `COMPARISON.md` refreshed against 7d549ee (PR #5 commit a3321e2): do not replace T1004625 yet. Its thermal/vibration figures predate the 14th mount |

## Port voltage (ngspice, simulation)
`sims/power/ports.py grade1` with the fitted parts (TPS25940-Q1, TPS2553-Q1, T598) and copper resistance computed from this board's VBUS tracks (identical on d72f88a) (83 to 111 mohm per port, `sims/verify/results/vbus_r.json`). Stated assumptions: supply plus cable 50 mohm and 500 nH, J9 contacts 10 mohm, eFuse 42/64 mohm and switch 85/135 mohm (typ/max), 0.47 A hub load per eFuse, 1 us load step (`sims/power/results/assumptions_grade1.json`). Minimum supply voltage that keeps every loaded receptacle at 4.75 V or more, worst-case parts:

| Load per port | 1 port | 3 ports on one hub | 6 ports |
|---|---|---|---|
| 0.196 A (camera maximum) | 4.91 V | 4.97 V | 5.01 V |
| 0.364 A (minimum switch limit) | 4.97 V | 5.07 V | 5.14 V |
| 0.9 A (hypothetical: the switch limits first) | 5.16 V | 5.40 V | 5.58 V |

So the 5.15-5.25 V supply window (OWN-PRD P-6) is required at the limit; a 4.75-5.25 V supply (P-4) cannot guarantee 4.75 V at the ports. The eFuse over-voltage trip is about 5.84 V.

## Outside this run
Needs Barklee / Blaze: PRD and repository access, the temperature, frame-rate, input-voltage, port-current and board-size decisions, review and merge. Needs money or hardware: fab quote and coupon, bench, thermal-vacuum and vibration tests, ordering (QFN hub stock is thin).

## Owed and doable without them
Re-route the uncoupled pair sections and the mismatched USB 2.0 orientation branches; run a full-channel S-parameter solve; clear the 5 mm mount rule; fit the screw-lock receptacle if the larger board is accepted; close the C101/C201 value and check capacitor DC bias.
