# Via-stub re-plan without back-drill (construction R4)

Simulation, calculation and file checks only. Nothing here was built or measured, and this is not a release for fabrication.

Base board: `49fd5eef...` (stackup rows `bf458058...`). Board on this branch: see `summary.json` (`board_sha256`).

## Final state of this branch: 0 of 24

Two pairs (USA_HTX, USB_HTX) are re-planned by hand onto the outer layers, as described below. The other four pairs
(DS3_HRX, DS4_HRX, DS6_HTX, DS7_HTX; 16 vias) get blind vias, top layer to In2, which needs a second press cycle:
see `BLIND-VIA-VARIANT.md` and `summary-blindvia.json`. Count of SuperSpeed vias over the 0.38 mm limit:
24 (base) -> 20 (first round) -> 16 (manual re-plan) -> 0 (with blind vias). The sections below describe the manual
part and are unchanged; where they say "16 of 24" they describe the board before the blind vias.

## What changed

Six SuperSpeed pairs change layers from the top layer to In2 through full-length vias, which leaves a 1.05 to 1.08 mm
unused barrel under In2 on each of their 24 vias (limit 0.38 mm, TI SLLSES1E).

A first pair, **USA_HTX**, is re-planned here so that its vias are used over their whole length:

- it leaves the hub pads on the top layer (the first 0.9 mm at 0.15 / 0.10 mm, then 0.21 / 0.11 mm), with no via under the hub;
- a via pair at about (61.6, 36.5) takes it to the bottom layer, just outside the ring of decoupling capacitors;
- it runs on the bottom layer at 0.30 / 0.17 mm (0.21 / 0.11 mm for about 1.7 mm beside three signal vias and 1 mm at the
  far end) to the existing via pair at the multiplexer.

Copper and parts moved for it: capacitor C128 0.35 mm towards the hub (its supply pad is 2.69 -> 2.36 mm from the hub
pin), capacitor C115 0.10 mm (1.48 -> 1.38 mm), two short tracks to each of C128's vias re-drawn, the two hub-side
USA_HTX vias and their 0.65 mm escape tracks removed. Nothing else moved. Netlist unchanged (339 of 339 nets).

The transform is `tools/r4_stub_replan.py` with `tools/r4_stub_replan.json`. It addresses every object by net,
reference, layer and position and stops if one is missing. Apply it to the base board:

    python3 tools/r4_stub_replan.py T1004625-Orin-Camera-Connection.kicad_pcb tools/r4_stub_replan.json

## Result (before -> after)

| Item | Before | After | Limit |
|---|---|---|---|
| SuperSpeed vias with a stub over the limit | 24 of 24 | 20 of 24 | 0 |
| USA_HTX stub | 1.083 mm | 0.000 mm | 0.38 mm |
| USA_HTX_P copper, hub pad to multiplexer pad | 47.95 mm | 46.26 mm | - |
| USA_HTX channel skew, TX1 / TX2 (2D cascade) | 0.13 / 0.25 ps | 0.04 / 0.16 ps | 0.64 ps |
| USA_HTX leg difference of the re-planned copper | - | 0.036 mm | 0.12 mm |
| ERC / DRC / unconnected / parity | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 |
| Same with the nine default-off check types on | 24 warnings | 24 warnings (same ones) | 0 new |
| Thermal holes under each hub | 36 / 36 | 36 / 36 | 36 |
| Pair copper on In5 | 0.000 mm | 0.000 mm | 0 |
| Pair to power track, leg-mm inside 0.3 / 0.6 mm | 141.8 / 414.0 | 141.7 / 405.0 | no worse |
| Insertion loss at 2.5 GHz, TX1 / TX2 of USA_HTX (2D cascade) | 1.47 / 1.87 dB | 1.22 / 1.59 dB | 2.5 dB |
| Return loss to 2.5 GHz, TX1 / TX2 of USA_HTX (2D cascade) | -12.09 / -9.33 dB | -12.04 / -9.21 dB | -10 dB |
| Channels over -10 dB return loss | 11 of 32 | 11 of 32 | 0 |
| New same-layer neighbour: USB 2.0 pair USA beside USA_HTX, bottom layer | none | 3.5 mm, -47.6 dB | -34 dB |

Read with care:

- Return loss of the two USA_HTX channels is 0.05 and 0.12 dB worse in the 2D cascade (TX2 was and stays over the
  limit). The 2D cascade models a via as a lumped element and does not model the stub, so it cannot show the gain
  the stub removal is for.
- The bottom-layer geometries are the solved outer-layer ones (0.30 / 0.17 mm 89.1 ohm, 0.21 / 0.11 mm 89.6 ohm,
  0.15 / 0.10 mm 95.5 ohm nominal). The all-worst tolerance corner of the outer target geometry fails, as it does on
  the top layer; the 0.21 / 0.11 mm corner on the bottom layer has no corner solve.
- No ground via could be added beside the new via pair: the nearest ground via is 1.22 mm away (0.75 mm at the
  multiplexer end, unchanged).
- No 3D field solve was run on this board.

## The other pairs

DS3_HRX, DS4_HRX, DS6_HTX and DS7_HTX keep their stubs on this branch (16 vias). The state of each, with the exact
next step, is in "Second round: the four pairs still open" below. The prepared alternative for them is the blind-via
variant on branch `fable/r4-stub-blindvia-20261227`; it needs a second press cycle and is not for promotion. With
USB_HTX done here, the four blind vias of USB_HTX on that branch are no longer needed.

## Files

- `summary.json`: hashes, gate counts, per-pair numbers.
- `gates-standard.json`, `gates-all-on.json`: KiCad 10.0.9 rule-check summaries.
- `precheck.txt`: geometry precheck lines for this board.
- `REQUIREMENTS-R4-stub-replan.md`: 2D cascade requirement table for this board (CALCULATED).
- `apply-log.json`, `apply-log-usb.json`: what the transform removed, added and moved (first round, second round).
- `ground-via-search.txt`: every position tried for a ground via beside the USA_HTX via pair, with what blocks it.
- `straight-trials.txt`: rule-check result of putting each open pair straight onto the bottom layer, and the
  bottom-layer copper in its way.
- `ds3-hrx-trial.json`: numbers of the four DS3_HRX trial variants.

## Tried and not applied: wider copper straight after the new via pair

A 3D solve on an earlier board of this design showed that removing a stub alone can make a transition worse when a
narrow neck follows the via. On this board the copper after the new via pair is 0.21 / 0.11 mm (89.6 ohm nominal)
for 1.7 mm, not a 0.11 mm neck, and the In2 necks of USA_HTX went away with its In2 run.

Trial: 0.21 / 0.11 mm for only 0.6 mm, then 0.30 / 0.17 mm (no shorter is possible: the wide leg does not pass
between the new via and the DS4_EN via). It passed the rule checks 0 / 0 / 0 / 0 and removed the 3.5 mm neighbour
case, but the 2D cascade got worse, so it is not applied:

| USA_HTX, TX1 / TX2 | Base board | This branch | Wider trial |
|---|---|---|---|
| Return loss to 2.5 GHz | -12.09 / -9.33 dB | -12.04 / -9.21 dB | -11.51 / -8.77 dB |
| Insertion loss at 2.5 GHz | 1.47 / 1.87 dB | 1.22 / 1.59 dB | 1.25 / 1.65 dB |
| Channel skew | 0.13 / 0.25 ps | 0.04 / 0.16 ps | -0.47 / -0.35 ps |

The trial input is `widen-after-via-trial.json` (same transform, different centre line). No 3D solve of either
version was run, so the 3D question for this transition stays open.

## Second round: USB_HTX

Base for this round: board `30821282...` (the USA_HTX result above). Board after it: see `summary.json`.

**USB_HTX** now runs on the bottom layer between its two existing via pairs, so all four vias are used over their
whole length (stub 1.083 -> 0.000 mm). No via was added for the pair and its top-layer escape is untouched.

What had to move first:

- C215 (1 nF, +1V2_B) turned and moved 0.5 mm to just south of the corridor; its supply pad is 1.48 -> 1.16 mm from
  hub pin 12. It now takes +1V2_B from the via at the pin (new 0.20 mm track, 1.9 mm) and ground from the pad of C217.
- C228 (100 nF, +1V2C_B) moved 0.5 mm to the north-west of the corridor; its supply pad is 2.69 -> 3.57 mm from hub
  pin 8 (further away; no distance class is defined for this design, so the number is given as it is). Its last
  1.6 mm of supply track is 0.18 mm wide (was 0.25 mm); ground now comes from the ground via beside C216. The ground
  via that served only C228 at (61.7, 93.0) is removed.
- DS7_EN (enable, 0.10 mm) leaves the bottom layer for In2 on the same path between its two existing vias; In2 is
  free there once the pair has left it. No via added.

The run: 0.21 / 0.11 mm for 7.3 mm from the hub vias (between signal and power vias 1.3 mm apart), then 0.30 / 0.17 mm.
At about x = 50 it dips 1.9 mm to pass the end of a +3V3_A feed that crosses the corridor on the bottom layer; a
first, tighter dip put 1.5 mm of one leg within 0.3 mm of that feed and was dropped for that reason. The last 1 mm is
0.21 / 0.11 mm, drawn 0.3 mm off-centre into the far via pair so that the bottom-layer copper is 0.074 mm longer on
the P leg: the top-layer escapes are 0.08 mm longer on the N leg, and the In2 run used to carry that correction.

| Item | Before | After | Limit |
|---|---|---|---|
| SuperSpeed vias with a stub over the limit | 20 of 24 | 16 of 24 | 0 |
| USB_HTX stub | 1.083 mm | 0.000 mm | 0.38 mm |
| ERC / DRC / unconnected / parity | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 |
| Same with the nine default-off check types on | 24 warnings | 24 warnings (same types and counts) | 0 new |
| Netlist | 339 of 339 nets | 339 of 339 nets | identical |
| Thermal holes under each hub | 36 / 36 | 36 / 36 | 36 |
| Pair copper on In5 | 0.000 mm | 0.000 mm | 0 |
| Pair to power track, leg-mm inside 0.3 / 0.6 mm | 141.7 / 405.0 | 140.4 / 401.9 | no worse than the record |
| Insertion loss at 2.5 GHz, TX1 / TX2 of USB_HTX (2D cascade) | 1.39 / 1.70 dB | 1.13 / 1.45 dB | 2.5 dB |
| Return loss to 2.5 GHz, hub side, TX1 / TX2 | -13.12 / -10.53 dB | -13.94 / -10.41 dB | -10 dB |
| Return loss to 2.5 GHz, connector side, TX1 / TX2 | -12.05 / -9.71 dB | -14.56 / -10.52 dB | -10 dB |
| USB_HTX channel skew, TX1 / TX2 | -0.10 / -0.02 ps | -0.06 / 0.02 ps | 0.64 ps |
| USB_HTX_P copper in the channel model, TX1 / TX2 | 55.92 / 61.59 mm | 57.09 / 62.77 mm | - |
| Channels over -10 dB return loss (requirement row) | 11 of 32 | 11 of 32 | 0 |
| New same-layer neighbour closer than 0.70 mm for 3 mm or more | - | none | -34 dB |
| Pair copper inside via or pad anti-pads, bottom layer / In2 | 18.4 / 16.9 mm | 19.7 / 15.6 mm | 0 (row fails before and after) |
| Geometry precheck lines PASS / FAIL / UNMEASURED | 156 / 108 / 66 | 157 / 107 / 66 | all pass |

Read with care:

- One number is slightly worse: the hub-side return loss of the TX2 channel, by 0.12 dB (still inside the limit).
  The connector-side figure of the same channel improves by 0.81 dB and comes inside the limit.
- The 2D cascade models a via as a lumped element and does not model the stub. No 3D field solve was run.
- 7.3 mm of the bottom-layer run is at 0.21 / 0.11 mm (89.6 ohm nominal), which has no tolerance-corner solve on the
  bottom layer.
- No ground via was added beside either pair's transitions in this round. For USA_HTX every position within 1.0 mm
  of the new via pair is blocked by three or more other objects on some layer (list in `ground-via-search.txt`); the
  nearest ground via stays 1.22 mm away.
- The thermal cases were not repeated for the two moved capacitors.

## Second round: the four pairs still open

`straight-trials.txt` lists, for each pair, every rule violation when its In2 run is simply redrawn on the bottom
layer at the narrowest solved geometry (0.15 / 0.10 mm), and every bottom-layer object within 0.29 mm of that line.
Violations: DS3_HRX 21, DS6_HTX 23, DS4_HRX 49, DS7_HTX 61. (The standard rule check reports only the first error
per track; these counts are with every track error reported.)

### DS3_HRX: prepared and rule-clean, not applied (return loss worse in the 2D cascade)

Inputs: `tools/r4_stub_replan_trial_ds3_hrx.json` (length kept) and `tools/r4_stub_replan_trial_ds3_hrx_direct.json`
(direct). Apply either to the board of this branch with the same transform. What they do:

- C113 and C123 (1 nF, +1V2_A) move 0.26 mm away from the corridor; supply pad to hub pin 62: 1.31 -> 1.28 mm and
  2.50 -> 2.48 mm. Their link track is redrawn (0.25 -> 0.20 mm) and one ground track re-drawn.
- DS5_PWREN_N (0.10 mm) leaves the bottom layer for In2 on the same path; one of its vias is no longer needed and is
  removed.
- The +1V2_A feed (0.50 mm, bottom layer) crosses the corridor. There is no +1V2_A plane here, so the feed is hopped
  under the pair on In5: one new via at (80.15, 37.2), the existing via at (76.7, 34.4), In5 track 0.40 mm for 1.0 mm
  then 0.70 mm for 3.5 mm. Copper cross-section 0.0215 mm2 -> 0.0072 / 0.0126 mm2 (In5 copper is 0.018 mm thick):
  **reduced, not kept**; calculated added resistance about 4 milliohm plus two vias. Not simulated.
- The +5V_A feed (0.50 mm, bottom layer) is hopped the same way: two new vias on each side (83.0 / 83.5 and
  86.5 / 87.0, 30.55), In5 track 1.5 mm wide for 4.0 mm. Cross-section 0.0215 -> 0.0270 mm2 (kept).
- The pair: 0.21 / 0.11 mm for 2.0 mm past the capacitors, 0.30 / 0.17 mm, 0.15 / 0.10 mm for 3.2 mm between four
  signal vias, then 0.30 / 0.17 mm into the far via pair (the In2 run had 6.4 mm of 0.11 to 0.14 mm necks there).

Rule checks with either input: ERC / DRC / unconnected / parity 0 / 0 / 0 / 0; nine default-off types on: the same
24 warnings; netlist 339 of 339; thermal holes 36 / 36; SuperSpeed vias over the stub limit 16 -> 12 of 24; pair to
power track leg-mm inside 0.3 / 0.6 mm 140.9 / 407.1 (direct) and 140.9 / 413.6 (length kept), record 141.8 / 414.0.

Why it is not applied (2D cascade, RX1 / RX2 channel of DS3_HRX; before = this branch):

| Variant | New copper per leg | Channel delay | Return loss hub side | Return loss connector side | Insertion loss 2.5 GHz | Channels over -10 dB (requirement row) |
|---|---|---|---|---|---|---|
| Before (In2) | 61.79 mm | 399.8 ps | -13.05 / -12.98 dB | -11.91 / -12.89 dB | 1.61 / 1.60 dB | 11 of 32 |
| Direct, narrow (first try) | 62.45 mm | 356.5 ps | -9.16 / -10.38 dB | -8.75 / -9.98 dB | 1.85 / 1.70 dB | 12 of 32 |
| Direct (`..._direct.json`) | 61.84 mm | 353.6 ps | -8.04 / -9.56 dB | -7.43 / -8.69 dB | 2.07 / 1.84 dB | 13 of 32 |
| L-shaped path | 68.17 mm | 387.2 ps | -9.10 / -10.67 dB | -8.17 / -9.46 dB | 1.89 / 1.65 dB | 12 of 32 |
| Length kept (`..._ds3_hrx.json`) | 70.32 mm | 398.7 ps | -10.14 / -11.73 dB | -9.02 / -10.39 dB | 1.70 / 1.51 dB | 11 of 32 |

The bottom-layer run is electrically shorter than the In2 run, which moves the reflection ripple of this channel
model so that a peak falls inside 0.1 to 2.5 GHz. In the direct variant the loss at 0.24, 1.25 and 5 GHz is lower
than before (0.61 -> 0.55, 1.02 -> 0.93, 6.68 -> 5.54 dB) and the board-only eye is larger (357 -> 394 mV); only the
2.5 GHz point and the return-loss window are worse. Keeping the electrical length brings the requirement row back
to 11 of 32, but both channels stay 1.3 to 2.9 dB worse in return loss and one side of RX1 crosses the limit, at the
cost of 8.5 mm more copper and two re-layered supply feeds. The 2D cascade counts the full via barrel and does not
model the stub that the change removes, so this needs a 3D solve of the transition before anyone applies it.

### DS6_HTX and DS4_HRX: no bottom-layer run exists

- DS6_HTX has to cross the USB 2.0 pair DS6, which runs on the bottom layer from the hub to the connector (0.30 mm
  tracks at y = 87.27 / 87.74 from x = 79.0 to 98.6 / 118.7 and on to x = 133.7), and the 0.60 mm VBUS_J8 feed.
- DS4_HRX has to cross the USB 2.0 pair USA, which runs on the bottom layer 0.4 to 0.7 mm east of the DS4_HRX hub
  vias (tracks at x = 74.58 / 74.83, y = 36.7 to 37.95), then nine +1V2_A tracks, VBUS_J5 and J5_ID_N.
- Next step for either (not tried): a top-layer bridge over the USB 2.0 pair, which costs two more via pairs on the
  SuperSpeed pair, or moving the USB 2.0 pair to In2 at the crossing, or the blind vias.

### DS7_HTX: boxed in by the capacitor ring on both sides

- Straight line: three +1V2_B ring tracks (y = 93.0, 93.1, 93.7, x = 73.0 to 76.7), C211, C221, C224, VBUS_J7
  (two 0.60 mm tracks) and VBUS_J8.
- A southern path was checked: both VBUS feeds and J8_ID_N end at vias on y = 97.0 to 97.1, so a run at y = 97.8 or
  below passes them without a crossing. Between the hub vias and that line it meets 21 objects (listed at the end
  of `straight-trials.txt`): the ground via at (76.4, 95.2) with five ground tracks, C212, C219 and C220, the
  +1V2_B ring track at y = 96.7, RESET_B_N, and seven signal or supply vias (x = 77.0 to 82.3).
- Next step (not tried): move that ground via with C219 and C220, move RESET_B_N to In2, then
  search the via field at x = 79 to 82 for a 0.59 mm slot; if none, the blind vias.
