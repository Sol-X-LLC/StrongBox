# Unconstrained redesign vs the T1004625 design

Compared: this directory vs `Hardware/PCB/T1004625/` on branch `Xmas-Token-Maxxing` (PR #4) at commit **a589ae1** (2026-12-26 04:51 UTC). That branch is moving; re-check before relying on a figure. Figures below are for its parent-directory 150 x 140 board; a589ae1 also adds an alternate board in `lane1-revb-qfn/` (88-QFN hub, datasheet Rev *W) that does not yet pass DRC (1693 violations, 182 unconnected).
Both are **paper designs. Neither is fabrication-ready and neither has been built or measured.** Nothing in T1004625 was deleted, renamed or edited.

## Short verdict
- **Do not replace T1004625 with this yet.** T1004625 uses a camera that can be bought, with a vendor SDK, on a link with lunar-landing flight history (USB cameras and a hub on SCALPSS 1.1). This redesign has no selected, verified sensor and no Jetson driver.
- **This redesign is the better architecture for the harsh-environment goal**, if the sensor and driver work is funded: one coax per camera, a dedicated link per camera, any one deserializer failure leaves 4 of 6 cameras, and -40..+125 C camera-side link silicon.

## Side by side
| Item | T1004625 (PR #4) | Redesign | Basis |
|---|---|---|---|
| Link | USB 3.2 Gen1, 2 hubs x 3 cameras | FPD-Link III, one coax per camera, 3 dual deserializers, CSI-2 | design files |
| Hub / link silicon | CYUSB3314-BVXI (-40..+85). Its notes: current datasheet Rev *W no longer lists this part/package | DS90UB953A (-40..+125) + DS90UB954 (-40..+105) | datasheets |
| Camera | Ximea MU051CG-SY, 2472x2064, 0..50 C operating, storage -25..+70 | **Not selected.** ST VB56G4A (1124x1364, Tj -40..125) misses the 1920x1200 requirement; a 5 MP automotive part is unverified | research/B-parts.md |
| Resolution | **Better: 5.1 MP** | 1.5 MP with the temperature-grade candidate | |
| Bandwidth | 3 cameras share 5 Gb/s: at most 32.7 fps full frame 8-bit (26.1 at 80 % payload) | 1 link per camera; 2 cameras per CSI port: about 58 fps at 1920x1200 12-bit (calculated, 4 lanes x 800 Mb/s) | arithmetic |
| Sync | 6 x 5 m M5 cables + trunk + buffers | Trigger over the coax back channel; no sync cables | design |
| Cables per subsystem | 16 (W01-W16): 8 USB, 6 sync, power, sync trunk | 7: 6 coax + 1 power (14 conductors) | harness tables |
| Cable mass per subsystem (rough, [ASSUMED] g/m) | about 1.3 kg: 8 m USB at 50 g/m + 30 m sync at 30 g/m, before power and trunk | about 0.2 kg: 6 x 3 m RG316 at 10 g/m, before power | assumed lengths and masses |
| Main board | 150 x 140 mm, 8 layers, 1.6 mm, Rogers | 190 x 140 mm, 8 layers, 2.4 mm, 370HR, plus 6 camera heads 56 x 62 mm | KiCad files |
| Board input power | 1.55 A typ / 2.11 A max at 5 V (7.8 / 10.6 W), its notes | 1.48 A nominal / 1.63 A peak at 12 V (17.8 / 19.6 W) incl. 6 camera heads at a conservative 228 mA; heaters extra. **Higher than T1004625** | calculated, both |
| ERC / DRC | ERC 0 errors, 0 warnings; DRC 0 violations, **141 unconnected** (32 of 64 SuperSpeed pairs unrouted), KiCad 10.0.9 | ERC 0, DRC 0 violations, 0 unconnected, parity 0 on both boards; coax traces partly off 50 ohm width (KiCad 9.0.9) | each project's reports |
| Controlled impedance | 90 ohm geometry solved 89.3-90.5 ohm; over length budget on 18 pairs | 50/100 ohm widths solved and applied; **CSI legs not routed as coupled pairs**, so 100 ohm differential is not achieved | sims |
| Thermal | Conditioned enclosure + heaters; camera and cables miss -40/+125 | Board passes (Tj about 90 C worst, chassis 70 C). Camera head passes only at a polar site with radiator and heater; 134 C at equator noon | models, assumed conductances |
| Vibration / shock | 150x140 screened (commit 7434b2a): its 4 holes fail the deflection screen, 11 recommended, not yet on the board | Margin 1.19-1.57 at GEVS as built; **fails** with x2 chassis amplification (0.59-0.79), a lost mount (0.61), and the camera head is marginal (0.99) | sims/asbuilt.out |
| 100 mph | No survival claim | No survival claim (2.55 m stopping distance at 40 g) | physics |
| Fault containment | Shared board, power input, sync connector; a hub loss takes 3 of 6 | A deserializer loss takes 2 of 6, camera or cable loss 1 of 6; shared board and input remain | design |
| Radiation data | None for hub or camera | None for SerDes or sensor | open |
| Software | Vendor SDK, mature | Sensor driver, device tree and SerDes configuration **not written** | |

## Cost per subsystem (rough, unquoted, [ASSUMED] ranges; do not budget from this)
| Item | T1004625 | Redesign |
|---|---|---|
| Cameras x6 | Quote only (Ximea publishes no price) | Custom head parts about USD 60-150 each at prototype quantity, **plus** lens, housing and engineering |
| Cables | 16 cables, vendor and custom locking assemblies | 7 cables |
| Bare + assembled boards (prototype lot) | Unmeasured (its fab-rfq pack) | Unmeasured; no quote requested |
| Non-recurring engineering | Finish routing, bring-up | Finish routing, camera head, driver, sensor qualification: **clearly higher** |

The AGX Orin Industrial module (about USD 3,700 at one reseller) is the same need for both.

## What T1004625 got right
- A real, orderable, global-shutter 5 MP camera with locking cables and an SDK: the shortest path to a working bench.
- Honest frozen-part gap list, ERC 0 on a datasheet-verified hub netlist, three independent impedance solutions, a fab/RFQ and bring-up pack that this redesign does not have.
- USB has flight use for lunar descent imaging; FPD-Link/GMSL have none that we found.

## What it got wrong or left at risk
- **Orin port wiring:** on the dev kit, all Type-A ports are behind a hub (NVIDIA SP-10900-001 section 2.1.2). J24 goes to SoC port 2 and J33 to SoC port 0, so **plug one camera hub into J24 and the other into J33**; two ports of the same stack share one uplink. (Its OWN-PRD D-9 lists this as unverified.)
- The devkit is rated 0..35 C and is not flight hardware.
- Camera 0..50 C operating; hub part and package dropped from the current datasheet.
- 3:1 bandwidth sharing caps full-frame rate; 30 m of sync cable is large mass and many failure points.

## Where this redesign is weaker
Sensor unselected; custom camera head (optics, housing, outgassing all open); no driver; unrouted or uncoupled items above; coax-short transient unsolved (3.7 A, -9.8 V simulated); input TVS has no voltage margin; more input power; thinner vibration margin than the earlier 150 x 100 simulation assumed; no FPD-Link flight heritage.

## What would decide it
1. Required resolution and frame rate (PRD). If 5 MP is mandatory and soon, stay with USB or qualify an OX05C-class sensor.
2. A SerDes and sensor radiation test.
3. Whether camera-side temperature must really reach -40/+125 C.
4. Ideas worth back-porting to T1004625 now: J24/J33 split, adding the 11 mounts its own screen recommends, a chassis transmissibility check, per-camera fault containment review.
