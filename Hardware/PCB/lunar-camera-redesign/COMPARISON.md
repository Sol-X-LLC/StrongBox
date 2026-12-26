# Unconstrained redesign vs the T1004625 design

Compared: this directory (unchanged since 7a32d09) vs `Hardware/PCB/T1004625/` on branch `Xmas-Token-Maxxing` (PR #4), **board commit 7d549ee**, branch head 8b7b429 (2026-12-26 15:40 UTC; documents only after the board commit). Re-check before relying on a figure if that branch has moved.

Both are **paper designs. Neither is fabrication-ready and neither has been built or measured on hardware.** No figure here is a hardware measurement. "CAD" means a KiCad check or a length read from the layout file; "sim" and "calc" mean a model; lengths, masses and prices tagged [ASSUMED] are guesses. Nothing in T1004625 was deleted, renamed or edited by this comparison.

Thermal and mechanical figures for T1004625 are from the refit committed in 5a9a21f, run on board 59a26d8. Footprint positions are identical on 7d549ee (532 of 532, checked from the two board files); only copper moved, so the electro-thermal copper model is one routing pass old. Export classification (EAR 9A515 / ITAR) is undetermined for T1004625 and must be settled before any fabrication or vendor step on either design.

## Short verdict
- **Do not replace T1004625 with this yet.** The verdict is unchanged. T1004625 uses a camera that can be bought, with a vendor SDK, over USB, which has lunar-descent imaging use (SCALPSS 1.1), and its main board is now fully routed in CAD. This redesign has no selected, verified sensor and no Jetson driver.
- **This redesign is still the better architecture for the harsh-environment goal**, if the sensor and driver work is funded: one coax per camera, a dedicated link per camera, any one deserializer failure leaves 4 of 6 cameras, and -40..+125 C camera-side serializer silicon.
- **Neither design meets the task requirements**, and neither has closed signal integrity on its routed board.

**What changed since the comparison at a589ae1:** T1004625 went from 141 unconnected items to 0 (CAD), moved to the 88-QFN hub, fitted Grade 1 parts where they exist, added ESD arrays, 30 test points, 13 mounts and a refitted enclosure. Checking the routed board also showed problems that the earlier figures did not: most pair copper is not at the 90 ohm geometry, and USB 2.0 skew fails in one plug orientation on several ports.

## Requirements, both designs
| Requirement | T1004625 (PR #4) | Redesign |
|---|---|---|
| -40..+125 C, system | **Not met** (hubs and muxes +85, connectors +105 or below, camera 0..50) | **Not met** (deserializer +105, Orin Industrial +85, sensor not selected) |
| Locking connectors rated 40 g | **Not met**: fitted USB-C has no screw lock | **Unverified**: locking coax chosen, no 40 g rating verified, land pattern unverified |
| 5 MP at 60+ fps | **Not met**: camera 48 fps; shared hub about 26-33 fps (calc) | **Not met**: no selected sensor; temperature-grade candidate is 1.5 MP; link about 58 fps at 1920x1200 12-bit (calc) |
| "+-4 VDC" input | **Not met as written** (5 V design) | **Not met as written** (12 V design) |
| 30 x 30 mm board | **Not met**: 150 x 140 mm | **Not met**: 190 x 140 mm plus 6 heads of 56 x 62 mm |
| 100 mph survival | Not claimed | Not claimed |

## Side by side
| Item | T1004625 (PR #4) | Redesign | Basis |
|---|---|---|---|
| Link | USB 3.2 Gen1, 2 hubs x 3 cameras | FPD-Link III, one coax per camera, 3 dual deserializers, CSI-2 | design files |
| Hub / link silicon | CYUSB3314-88LTXI 88-QFN (-40..+85 ambient); stock is thin (`parts-decisions.md` 1) | DS90UB953A (-40..+125) + DS90UB954 (-40..+105) | datasheets |
| Camera | Ximea MU051CG-SY, 2472x2064, 0..50 C operating, storage -25..+70 | **Not selected.** ST VB56G4A (1124x1364, Tj -40..125) misses the 1920x1200 requirement; a 5 MP automotive part is unverified | research/B-parts.md |
| Resolution | **Better: 5.1 MP** | 1.5 MP with the temperature-grade candidate | |
| Bandwidth | 3 cameras share 5 Gb/s: at most 32.7 fps full frame 8-bit (26.1 at 80 % payload) | 1 link per camera; 2 cameras per CSI port: about 58 fps at 1920x1200 12-bit (calculated, 4 lanes x 800 Mb/s) | arithmetic |
| Sync | 6 x 5 m M5 cables + trunk + buffers | Trigger over the coax back channel; no sync cables | design |
| Cables per subsystem | 16 (W01-W16): 8 USB, 6 sync, power, sync trunk | 7: 6 coax + 1 power (14 conductors) | harness tables |
| Cable mass per subsystem (rough, [ASSUMED] g/m) | about 1.3 kg: 8 m USB at 50 g/m + 30 m sync at 30 g/m, before power and trunk | about 0.2 kg: 6 x 3 m RG316 at 10 g/m, before power | assumed lengths and masses |
| Main board | 150 x 140 mm, 8 layers, RO4003C + RO4450F | 190 x 140 mm, 8 layers, 2.4 mm, 370HR, plus 6 camera heads 56 x 62 mm | KiCad files |
| Board input power at the board connector, cameras included | 5 V: 1.67 A typical / 2.03 A design / 4.11 A bound (8.4 / 10.2 / 20.6 W), thermal model. Notes.md still gives 1.55 / 2.11 A from before the part swaps | 12 V: 1.48 A nominal / 1.63 A peak (17.8 / 19.6 W) incl. 6 heads at a conservative 228 mA; heaters extra. **Higher than T1004625 at typical and design load** | calc, both |
| ERC / DRC / unconnected / parity | 0 / 0 / 0 / 0, KiCad 10.0.9 (was 141 unconnected at a589ae1) | 0 / 0 / 0 / 0 on both boards, KiCad 9.0.9 | CAD |
| Controlled impedance, routed board | Cross-section solves to 89.3-91.8 ohm. **Not met on the board:** only about 45 % of SuperSpeed and 21 % of USB 2.0 pair copper is at the solved width and gap; 18 of 48 SuperSpeed and 4 of 8 USB 2.0 channels coupled under half their length; uncoupled sections about 103-130 ohm (one solver); no S-parameter or coupon result | 50/100 ohm widths solved and applied; **CSI legs not routed as coupled pairs**, so 100 ohm differential is not achieved by construction and was not checked; some coax legs off 50 ohm width; no S-parameter or coupon result for the boards | sim + CAD |
| Intra-pair skew | SuperSpeed: 48 of 48 within 0.12 mm (worst 0.083 mm, via barrels not counted). USB 2.0: **partial**, the other plug orientation is over the 1.25 mm limit on DS4 and DS7 (7.8 mm), upstream A and B (8.4 mm), DS8 (1.27 mm) | CSI-2: 0.00 mm on all 20 pairs (track length only) | CAD |
| Port power | Camera ports stay >= 4.75 V at the camera's draw with a 5.15-5.25 V supply; a 4.75-5.25 V supply cannot guarantee it; eFuse margin 0.01 A with three ports at the limit; 900 mA per port not met | Power-over-coax; coax-short transient unsolved, input TVS has no voltage margin | sim |
| Thermal, powered | Vacuum, conduction only: sink at or below about 25 C at design load (20 C allowing for mesh) with +125 C outside; 24 V heater 2 K short of -40 C with hubs off; camera needs conditioning. Mesh not fully converged | Tj about 90 C worst with chassis 70 C. Camera head passes only at a polar site with radiator and heater; 134 C at equator noon | sim, different assumed boundaries |
| Thermal, unpowered survival -40..+125 C | **Not met** | **Not met** (unpowered head falls below storage ratings in lunar night) | sim |
| Vibration / shock | 13 mounts fitted: 0.12-0.18 mm at 40 g, strain under the 500 ue screen; 3-sigma random 0.26-0.35 mm (assumed spectrum). Steinberg screen passes on a 140 mm span and **fails** on the 26.6 mm median mount spacing. 5 mm courtyard-to-hole rule fails (3.86 mm). Enclosure not analysed modally | Margin 1.19-1.57 at GEVS as built; **fails** with x2 chassis amplification (0.59-0.79), a lost mount (0.61), and the camera head is marginal (0.99) | sim, assumed masses; screens differ, not directly comparable |
| Enclosure | 208 x 150 x 31.1 mm CAD model with STEP, no solid interference (heights assumed) | No enclosure STEP fitted to the boards in this comparison | CAD |
| Fault containment | eFuse per hub and current-limited switch per camera port; one PCB, 5 V input and sync connector are shared; a hub loss takes 3 of 6 | A deserializer loss takes 2 of 6, camera or cable loss 1 of 6; shared board and input remain | design |
| Radiation data | None for hub or camera | None for SerDes or sensor | open |
| Software | Vendor SDK, mature | Sensor driver, device tree and SerDes configuration **not written** | |

## Cost per subsystem (rough, unquoted, [ASSUMED] ranges; do not budget from this)
| Item | T1004625 | Redesign |
|---|---|---|
| Cameras x6 | Quote only (Ximea publishes no price) | Custom head parts about USD 60-150 each at prototype quantity, **plus** lens, housing and engineering |
| Cables | 16 cables, vendor and custom assemblies (USB-C end not screw-locked on this board) | 7 cables |
| Bare + assembled boards (prototype lot) | Unmeasured (its fab-rfq pack) | Unmeasured; no quote requested |
| Non-recurring engineering | Close signal integrity, screw-lock and larger board, passive part numbers, bring-up | Finish routing, camera head, driver, sensor qualification: **clearly higher** |

The AGX Orin Industrial module (about USD 3,700 at one reseller) is the same need for both.

## What T1004625 got right
- A real, orderable, global-shutter 5 MP camera with an SDK: the shortest path to a working bench.
- Fully routed in CAD with independently re-run checks, a per-requirement result table (`COMPLETION-RESULT.md`), one generated BOM, a schema-valid harness file, three-solver impedance cross-sections, and a fab/RFQ and bring-up pack that this redesign does not have (those two packs still assume older parts).
- USB has flight use for lunar descent imaging; FPD-Link/GMSL have none that we found.

## What it got wrong or left at risk
- **Routed signal integrity is open** (impedance geometry and USB 2.0 orientation skew above).
- **Orin port wiring:** on the dev kit, all Type-A ports are behind a hub (NVIDIA SP-10900-001 section 2.1.2). J24 goes to SoC port 2 and J33 to SoC port 0, so **plug one camera hub into J24 and the other into J33**; two ports of the same stack share one uplink. (Its OWN-PRD D-9 still lists per-hub bandwidth as unverified.)
- The devkit is rated 0..35 C and is not flight hardware.
- Screw-lock receptacle chosen but not fitted: it needs about 150 x 182 mm.
- 399 of 489 board parts in `bom.csv` have no manufacturer part number.
- Camera 0..50 C operating; 3:1 bandwidth sharing caps full-frame rate; 30 m of sync cable is large mass and many failure points.
- harness.design app import untested (needs an account).

## Where this redesign is weaker
Sensor unselected; custom camera head (optics, housing, outgassing all open); no driver; unverified lands and uncoupled pairs; decoupling inductance and IR drop unchecked; coax-short transient unsolved (3.7 A, -9.8 V simulated); input TVS has no voltage margin; more input power; thinner vibration margin than the earlier 150 x 100 simulation assumed; no FPD-Link flight heritage. Its checks were not repeated for this update.

## What would decide it
1. Required resolution and frame rate (Blaze's PRD, still unreadable). If 5 MP is mandatory and soon, stay with USB or qualify an OX05C-class sensor.
2. A SerDes and sensor radiation test.
3. Whether camera-side temperature must really reach -40/+125 C.
4. An S-parameter solve or coupon on the T1004625 routed channels; a failure there weakens the case for keeping it.
5. Back-port ideas: the mounts are done (13 fitted); still open are the J24/J33 split, a chassis transmissibility check and a per-camera fault-containment review.
