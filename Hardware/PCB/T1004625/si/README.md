# Round 4 (si-r4): delay-matched USB2, hub-side spacing, new acceptance measures (2026-12-27, simulated / geometry, not measured)

Board sha256 `79742424...` (commit ef2b370). "Before" = board `ffd338fc...` (commit 40423fd). Routing only: no footprint,
placement, stackup or rule-file change; board size 150 x 140 mm unchanged.

**Acceptance measures** (`si_gates.py`, results `results/gates_r3.*` before, `gates_r4.*` after):

| Measure | Before | After |
|---|---|---|
| Delay skew with via barrels and layer velocity, SuperSpeed worst (48) | 0.50 ps | 0.50 ps |
| Delay skew, USB2 worst / channel-orientations over 0.66 ps (16) | 19.95 ps / 16 | 0.34 ps / 0 |
| Impedance-weighted test (every off-geometry stretch <= 0.10, root-sum-square <= 0.20), channels failing (64) [C4] | 0 | 0 |
| SDD11 worst, SuperSpeed to 2.5 GHz / USB2 to 720 MHz (limit -14 dB is ASSUMED) | -15.3 / -22.9 dB | -15.3 / -22.5 dB |
| SuperSpeed channels above the -18 dB device-pin reference (reference only) | 25 | 25 |

**Older figures, same boards:** flat-length skew 48/48 and 16/16 within 0.12 mm before and after (worst 0.090 / 0.060 mm);
pair copper at solved geometry SuperSpeed 84.2 % -> 84.2 %, USB2 79.6 % -> 76.9 %. The percent screen (80 %, assumed)
fails 27 channels before and 29 after: the two added are DS5 and DS8 USB2 (78.1 / 78.5 %), from the new vias.

**What changed**
- USB2: D- crosses D+ at each receptacle through an F-B-F dive (3.13 mm of barrel D+ did not have). D+ got the same
  barrel on its open trunk (two shallow dives; one F.Cu dive where the trunk is on B.Cu), a ground via beside each dive,
  and D- small length bulges so the flat lengths still match. Cost: 4 more vias on most D+ nets.
- DS5 and DS8: hub-side TX pair and RX pair moved apart (0.105 / 0.110 mm -> about 0.7 mm on the long runs).
- VBUS_J4, VBUS_J7, VBUS_J8 (via), J4/J5/J8_ID_N and two +3V3 taps moved away from pairs.
- In5: no pair copper on In5 (already true before this round), so no pair crosses the split power layer's islands.
  `pcb_measure.py refplane` shows no USB2 pair copper over another net (only via antipads); SuperSpeed copper was not
  re-routed beyond DS5 / DS8.

**Pairs still close to power copper or the opposite direction** (mm per leg summed; 253 mm within 0.42 mm of a power
track, 101 mm within 0.28 mm, down from 374 / 188; TX within 0.42 mm of RX 70 mm, down from 223). Dispositions, none
claimed unavoidable:
- DS8_HTX beside VBUS_J7, 0.141 mm, about 11 mm under 0.28: the corridor between DS8_HTX and DS7_HRX is about 1 mm and
  VBUS_J7 is 0.6 mm; it was kept toward the transmit pair. Fix needs a narrower track or another layer (power decision).
- DS4_HTX beside VBUS_J4, 0.105 mm, about 7 mm (x 82..88.5): the start is pinned by the J5_ID_N via at (87.2, 37.8).
- J5_RX1 beside VBUS_J5 (about 5 mm) and the other rows under 6 mm: connector, ESD and hub-pin escapes, not reworked.
- The 12 capacitor-side TX2 segments were deprioritised as the brief directed; not re-measured in this round.

**Limits of the numbers.** Via delay is priced at 6.27 ps/mm of barrel with no capacitance or stub: treat delays as good
to about 30 %. Matching equal barrel length is insensitive to that price only where both legs change between the same
layers; the D+ dives (In2-B, In2-F) and the D- dive (F-B) are different transitions, so the true residual can be a few
ps, not 0.34. Every via is a through via, so the shallow dives leave stubs. The SDD11 cascade uses ASSUMED via, ESD and
capacitor lumps; crosstalk, connectors and mode conversion are not modelled. The thermal and mechanical runs bound to
`ffd338fc` are now on a superseded board (no part or hole moved).

`r4/` holds the one-off transform that made the copper edits (`edit.py`); `routes.json` is the source of truth.

# Round 3 (pcb-coupling-r3): per-port template routing (2026-12-27, simulated / geometry, not measured)

Board sha256 `ffd338fc...`. "Before" = board at commit 2bca242.

| Measure | Before | Now |
|---|---|---|
| SuperSpeed pair copper at solved geometry (`coupled_copper.py`) | 67.4 % | 84.2 % of 2688 mm |
| 16 long hub-mux / upstream channels (path-weighted, `sparam.py`) | 86.5 %, 0 under half | 89.0 %, 0 under half |
| 32 short connector-mux channels | 29.1 %, 30 under half | 72.5 %, 0 under half |
| USB2 pair copper at solved geometry | 21.8 % | 79.6 % of 1403 mm |
| SuperSpeed / USB2 end-to-end skew over 0.12 mm | 0 / 0 | 0 / 0 (worst 0.090 / 0.060 mm) |
| Worst SuperSpeed SDD11 to 2.5 GHz / SDD21 at 2.5 GHz | -11.4 / -1.67 dB | -15.3 / -1.61 dB |
| M3 mounting holes | 3.2 mm | 3.4 mm (smallest courtyard gap 5.02 mm) |

Still open: 24 short channels sit at 68-72 %, under the lane's assumed 80 % screen. DS3_HRX is 84.4 % (91.2 % before
round 2), so five of the six channels round 2 lost are back within 5 points and DS3_HRX is not.

**Where the copper is off the solved geometry** (`pinned.py`, `results/pinned_r3.{csv,json}`; each 0.1 mm sample is
named after the nearest pad of its own pair within 2 mm, mean mm per channel / worst channel):

| Section | SuperSpeed (48) | USB2 (16) |
|---|---|---|
| connector entry (receptacle pad pitch, B-row) | 0.44 / 1.05 | 2.14 / 3.16 |
| ESD array flow-through | 1.09 / 1.76 | 4.39 / 5.43 |
| AC capacitors | 0.24 / 0.71 | none |
| mux pins | 0.94 / 2.04 | none |
| hub pins | 0.56 / 2.74 | 1.55 / 1.97 |
| open run (bends, layer changes, skew serpentines; NOT pad-pitch pinned) | 1.18 / 5.99 | 8.48 / 12.30 |

The pad sections are set by part pitch. The "open run" row is not: it is what this routing left, and no claim is made
that it is physically unavoidable. The pad classes are a distance rule, not a proof that no other placement exists.

**Does it matter (same cascade, every off-geometry sample forced to the solved geometry):** worst SuperSpeed SDD21 at
2.5 GHz moves -1.61 -> -1.55 dB (any one channel by at most 0.074 dB); USB2 -0.72 -> -0.73 dB. Worst SuperSpeed SDD11
does not improve (-15.3 routed, -14.4 idealised): in this model the ASSUMED ESD, capacitor and via lumps set it.
Individual channels can differ by up to 32 dB in SDD11 where idealised copper has no lumps to hide behind (long hub
channels, -22 to -25 routed against about -54 idealised; still below -18 dB).

**Limits compared against** (secondary sources, TI; the USB-IF specification itself was not obtained):
- Insertion loss: USB 3.1 Gen 1 end to end at most 20 dB (TI SLLA432, Nov 2018, ti.com/lit/wp/slla432/slla432.pdf);
  USB 3.2 10 Gbit/s total 23 dB = 8.5 host + 8.5 device + 6 cable (TI TUSB1002A datasheet SLLSF63C, Jul 2024). The
  board channels (-0.23 to -1.61 dB at 2.5 GHz) use a small part of the 8.5 dB host share; connectors, packages, hub
  and mux silicon loss are not in the number, and the hub (CYUSB3314) is Gen 1.
- Return loss: no host-board channel limit was found in those sources. For reference only, the TUSB1002A device-pin
  limits are -18 dB (Rx) / -20 dB (Tx) to 2.5 GHz. 25 of 48 routed SuperSpeed channels are above -18 dB (32 with
  idealised copper), so against that reference the parts, not the coupling gaps, are what to check by VNA/TDR.
  This is NOT a compliance result.

**Rebuilding:** `routes.json` + `placement.json` are the source of truth and replay with `generate_kicad.py`.
`tools/port_template.py` (port-local copy of one template onto the 8 identical ports), `tools/route_usb2.py` and
`tools/close_nets.py` made most of it, followed by one-off passes (hub-side copper taken from the 5da0310 routing, single
copper yielding to pairs, small part nudges). A from-scratch run of the tools does not reproduce `routes.json`.

# Round 2 (superseded numbers): coupled length and S-parameters (2026-12-27, simulated / geometry, not measured)

Board sha256 `23ebad30...`. Before = head 8dbffb3 board; after = this board.

| Measure | Before | After |
|---|---|---|
| SuperSpeed pair copper at solved geometry (`coupled_copper.py`, all copper) | 55.4 % of 2747 mm | 67.4 % of 2802 mm |
| SuperSpeed pad-to-pad path at solved geometry (`sparam.py`) | 55.7 % | 67.9 % |
| 16 long hub-mux / upstream SuperSpeed channels | 70.9 %, 3 under half | 86.5 %, 0 under half |
| 32 short connector-mux SuperSpeed channels | 19.7 %, 31 under half | 29.1 %, 30 under half |
| SuperSpeed channels under half coupled, any spacing (`skew-report.md`, of 48) | 18 | 14 |
| USB2 copper at solved geometry | 21.8 % | 21.8 % (copper kept from the USB2 skew fix) |
| Worst SuperSpeed SDD11 to 2.5 GHz / SDD21 at 2.5 GHz | -10.9 / -1.67 dB | -11.4 / -1.67 dB |

Six channels lost more than 5 points (DS3_HRX, DS4_HRX, DS6_HTX, DS7_HTX, J6_RX1, USA_HRX). Per channel:
`results/channels_{before,after}.csv`; Touchstone (90 ohm differential) in `results/sparams_{before,after}/`.

**S-parameter method, solver count 3:** (1) `fd2d.py`, own 2D solver, gives Zdiff and eps_eff for every cross-section
on the board; (2) `sparam.py`, own cascade of those 0.1 mm sections with ASSUMED lumped via (1.42 nH, 0.62 pF), ESD
(0.5 pF) and AC-capacitor (0.5 nH) models, over all 64 channels; (3) openEMS v0.37.0 3D FDTD of one routed F.Cu leg
(`openems_channel.py`, J1_TX1, 35 um mesh): SDD11 -18.8 dB against -19.4 dB cascade, SDD21 -0.06 against -0.14 dB at
2.5 GHz. That check covers one short leg without vias; it does not validate the via, ESD or capacitor models.
Not modelled: connectors, cables, crosstalk, mode conversion, splits in reference planes, eye diagrams.

**Skew, two ways:** end to end through the series capacitor all 48 SuperSpeed channels are within 0.12 mm (`skew-report.md`).
Each side of the capacitor measured on its own, 12 short TX2 segments are over (worst 0.265 mm, J1_TX2; previous board 11,
worst 0.173 mm); the two sides offset each other. Evidence ledger for the gate script: `design-evidence.json`; the image
`results/board-old-vs-new.png` shows removed pair copper blue, new red.

Coupon design and test spec: `coupon/COUPON-SPEC.md` (not ordered or built).

**Rebuilding the routing:** `routes.json` is the source of truth and replays to the board with `generate_kicad.py`.
It was made with `route.py` (pairs first, then frozen) with `SEED=<previous routes.json>
KEEP='J[0-9]_RX2_[PN]|(US[AB]|DS[0-9])_D[PM]'`, then `tools/complete_nets.py` (`ASTAR_LIMIT=6000000`), then these
one-off edits: copper of J2_{CC,RX,TX}*, VBUS_US_B, J5_CC* and J5_TX2* taken from the previous routes.json, a few
optional GND vias dropped, and one J5_CC2 via moved 0.04 mm. A from-scratch `route.py` run does not reproduce it.

# 90 ohm on every routed signal layer (2026-12-26, simulated, not measured)

| Layers (same cross-section) | w / gap mm | fd2d.py (own 2D) | openEMS v0.37.0 full-wave, 16 / 10 / 6 um | atlc 4.6.1, 2 / 1 um |
|---|---|---|---|---|
| F.Cu, B.Cu (masked microstrip) | 0.14 / 0.11 | 89.89 | 91.7 / 91.0 / 90.5 | 90.2 / 89.3 |
| In2.Cu, In5.Cu (offset stripline) | 0.11 / 0.13 | 90.24 | 91.8 / 91.4 / 90.8 | 90.3 / 90.7 |

Three solvers per cross-section; values in `results/allayers_summary.json`. In1, In3 and In6 are ground planes and In4 is split power: no pairs are solved there. In5 is bounded on its near side (0.084 mm) by the split In4 layer; the solve assumes unbroken copper under the whole pair, so any In5 run over a split is outside this result. Core Dk 3.55, prepreg 3.52 for the stripline. Rerun: `python3 allayers.py fd2d|atlc 0.14 0.11 0.11 0.13`, `python3 openems_allayers.py ms|sl <mesh_um> <w_um> <s_um>`.

**Routed board against these cross-sections:** the table above is the intended geometry. How much pair copper actually has it, and what the other widths/gaps solve to (`offgeometry.py`, fd2d only, one solver): see `../sims/verify/results/pair-geometry.txt` and `results/offgeometry_fd2d.json`. Uncoupled 0.10 / 0.14 mm outer copper is about 130 / 113 ohm differential, uncoupled 0.10 mm inner about 107 ohm (window 81-99).

**Not covered (gap):** no S-parameter result (no insertion/return loss, mode conversion or eye for vias, connectors, ESD parts, AC capacitors or crosstalk) and no coupon or TDR measurement. The antmicro wrapper disagreed with the cross-section solvers and is not used (below). Closing it needs a full-channel 3D solve of the routed pairs, then a fabricated impedance coupon measured by TDR/VNA; any fabrication step is subject to export classification (EAR 9A515 / ITAR, undetermined).

# 90 ohm on every routed signal layer (2026-12-26, simulated, not measured)

| Layers (same cross-section) | w / gap mm | fd2d.py (own 2D) | openEMS v0.37.0 full-wave, 16 / 10 / 6 um | atlc 4.6.1, 2 / 1 um |
|---|---|---|---|---|
| F.Cu, B.Cu (masked microstrip) | 0.14 / 0.11 | 89.89 | 91.7 / 91.0 / 90.5 | 90.2 / 89.3 |
| In2.Cu, In5.Cu (offset stripline) | 0.11 / 0.13 | 90.24 | 91.8 / 91.4 / 90.8 | 90.3 / 90.7 |

Three solvers per cross-section; values in `results/allayers_summary.json`. In1, In3 and In6 are ground planes and In4 is split power: no pairs are solved there. In5 is bounded on its near side (0.084 mm) by the split In4 layer; the solve assumes unbroken copper under the whole pair, so any In5 run over a split is outside this result. Core Dk 3.55, prepreg 3.52 for the stripline. Rerun: `python3 allayers.py fd2d|atlc 0.14 0.11 0.11 0.13`, `python3 openems_allayers.py ms|sl <mesh_um> <w_um> <s_um>`.

**Not covered (gap):** no S-parameter result (no insertion/return loss, mode conversion or eye for vias, connectors, ESD parts, AC capacitors or crosstalk) and no coupon or TDR measurement. The antmicro wrapper disagreed with the cross-section solvers and is not used (below). Closing it needs a full-channel 3D solve of the routed pairs, then a fabricated impedance coupon measured by TDR/VNA; any fabrication step is subject to export classification (EAR 9A515 / ITAR, undetermined).

# Differential impedance of the SuperSpeed pairs (board geometry: w 0.14 mm, gap 0.11 mm)

Outer microstrip on one ply RO4450F (0.102 mm, Dk 3.52) over a solid plane, 35 um copper, LPI mask assumed Dk 3.5 / 20 um. 2.5 GHz. Simulated, not measured.

| Solver | Zdiff (ohm) | Mesh |
|---|---|---|
| fd2d.py (own 2D finite difference; within 0.3 % of the exact coupled-stripline solution on its validation cases) | 89.89 extrapolated | 2 / 1 / 0.5 um |
| openems_b.py (openEMS v0.37.0, commit 974294b, full-wave) | 91.7 / 91.0 / 90.5 | 16 / 10 / 6 um |
| atlc 4.6.1 (apt) | 90.2 / 89.3 | 2 / 1 um |

Sensitivity (2D, ohm): w 0.12/gap 0.13 -> 99.2; w 0.16/gap 0.09 -> 80.8; h 0.087 -> 85.1; h 0.117 -> 93.5; Dk 3.45/3.59 -> 90.4/89.2; mask 10/35 um -> 93.3/86.0; no mask -> 98.6.
Etch +-0.02 mm uses the whole +-10 % window, so the fabricator must control the impedance and supply a coupon.

Run: `python3 fd2d` functions via `microstrip(0.14, 0.11, 0.001)`; `python3 openems_b.py ms 6` (needs openEMS Python bindings).

Antmicro wrapper: gerber2ems (github.com/antmicro/gerber2ems, commit 61136c9) ran on an 8 mm coupon at 0.26/0.127 on 0.203 mm and gave 106.0 / 104.5 / 103.4 ohm at 20 / 10 / 5 um. It models zero-thickness copper and no mask (my 2D solver with t ~ 0 gives 108.1-108.6), so it is a trend check and was not used for the final number. See also ../sims/si/NOTES.md (Lane 3).
