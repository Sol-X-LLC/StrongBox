# T1004625 bring-up 02: USB enumeration and camera test matrix

Scope: 6x Ximea MU051CG-SY, 3 per HX3 hub, 2 hubs, Jetson AGX Orin host. **Test plan only. Nothing has been built, powered or measured.** Throughput, inrush, error rates and enumeration behaviour are all UNMEASURED.

**Status: blocked.** The committed design at 5a7036b cannot run these steps (see "Design gaps that block this test"). Limits marked ASSUMPTION are proposals, not requirements.

## 1. Setup

| Item | Value | Source |
|---|---|---|
| Hubs | U1, U2 = CYUSB3314-BVXI, 1 upstream + 4 downstream (DS4 disabled), 5 Gbps | `bom.csv`; lane-b §1.1; power-thermal §3.3 |
| Camera | 2472 x 2064, 48 fps full resolution, USB 3.2 Gen 1 class, Type-C via adapter | lane-b §2 |
| Camera power | 5 V (4.5-5.5 V); 0.94 W idle, 0.98 W max (0.196 A) | lane-b §2 |
| Per-port limit | 0.35 A nominal (not yet in schematic) | power-thermal §0, §3.3 |
| Host ports | 2x Orin USB-A. Devkit: A next to Ethernet 10 Gbps, next to 40-pin header 5 Gbps; record which are used | lane-c §4.1; lane-b §3 (J24 Gen 2, J33 Gen 1) |
| Host software | JetPack/L4T, kernel, XIMEA API version: record; none is pinned on branch | ASSUMPTION |
| Ambient | Room, inside camera 0..50 C (optimal 10..25 C). Temperature corners belong to the thermal-vacuum plan | lane-b §2 |

### Cable set (serialise each; keep the same cable on the same port unless the step swaps it)

| Cable | Path | Part | Length | Temp | Source |
|---|---|---|---|---|---|
| W01 | Orin USB-A1 to J1 (hub A upstream) | Newnex U3HLA01C12-010, A-to-C | 1.0 m | -30..+80 C | power-thermal §1; `bom.csv` |
| W02 | Orin USB-A2 to J2 (hub B upstream) | same | 1.0 m | same | same |
| W03 / W04 / W05 | J3 / J4 / J5 to CAM1 / CAM2 / CAM3 | Newnex U4S5C02C02-010, C-to-C, screw-lock both ends | 1.0 m | UNVERIFIED | power-thermal §1; `harness.json` |
| W06 / W07 / W08 | J6 / J7 / J8 to CAM4 / CAM5 / CAM6 | same | 1.0 m | UNVERIFIED | same |

Source conflict: lane-c §4.1 assumes all eight USB cables are A-to-C with Type-A downstream; power-thermal §0, `harness.json` and `bom.csv` use C-to-C downstream. This plan follows the latter.

## 2. Expected topology (to confirm, UNMEASURED)

```
Orin SS root port 1 -- W01 -- [U1 hub A] -- W03/W04/W05 -- CAM1/2/3
Orin SS root port 2 -- W02 -- [U2 hub B] -- W06/W07/W08 -- CAM4/5/6
```

A USB 3 hub normally appears twice (a SuperSpeed hub at 5000 Mb/s and a USB 2.0 hub at 480 Mb/s); cameras must appear only under the 5000 tree. Infineon vendor ID 04b4 and XIMEA vendor ID 20f7 are from general knowledge, ASSUMPTION; record actual VID/PID.

Capture per run: `lsusb -t`, `lsusb -v`, `/sys/bus/usb/devices/*/{speed,version,serial}`, `dmesg -w` from before power-on, XIMEA serial list. Build a serial-to-port map so CAM1-6 identity does not depend on enumeration order.

## 3. Enumeration, orientation, boot, hot-plug

Preconditions for all: electrical bring-up passed (rails, eFuses, port switches, VBUS at each camera within 4.5-5.5 V).

| ID | Step | Procedure | Pass criterion (ASSUMPTION unless sourced) |
|---|---|---|---|
| USB-01 | Camera and cable baseline, no hub | Each camera direct to an Orin port on one known cable; stream 60 s | 6/6 enumerate at 5000 and stream; isolates camera/host faults from board faults |
| USB-02 | Hub only | W01, then W02, then both, with no cameras | SS hub 5000 + HS hub 480 per hub; 4 ports or 3 if DS4 disabled; no dmesg errors |
| USB-03 | Port-by-port | One camera (same unit, same cable) on J3, J4, J5, J6, J7, J8 in turn; then each W03-W08 with its own camera | 6/6 ports at 5000; correct parent hub; 60 s stream, 0 lost frames |
| USB-04 | Hub population | Per hub 1, 2, 3 cameras; then 3+3 | All present each time; no re-enumeration of already-running cameras |
| USB-05 | Plug orientation | Section 3.1 matrix | Every combination enumerates at 5000 |
| USB-06 | Cold boot, all six | Board 5 V off, Orin off, at least 60 s; power order A: board then Orin; order B: Orin then board. 20 cycles each order | 6/6 at 5000 every cycle; record time to sixth camera (limit 30 s after host USB stack start) |
| USB-07 | Warm boot | `sudo reboot` 20 times, board powered throughout | 6/6 at 5000 every cycle; no hub power-cycle needed |
| USB-08 | Board power-cycle, host running | J9 5 V off/on 20 times | 6/6 return unaided; no eFuse or port-switch fault |
| USB-09 | Camera hot-plug | Unplug/replug each of W03-W08 at the board end 10 times, then at the camera end 10 times, other five streaming | Re-enumerates at 5000; other five lose 0 frames; same hub's eFuse does not trip |
| USB-10 | Upstream hot-plug | Unplug/replug W01 while hub B streams, then swap roles; 10 times each | Affected 3 return; other hub unaffected |
| USB-11 | Host port and cable swap | Swap W01/W02 between Orin ports; rotate W03-W08 across J3-J8 | Fault follows either the port or the cable; record which |
| USB-12 | Suspend/resume | Host suspend and wake, 10 cycles (skip if the mission never suspends) | 6/6 return at 5000 |

Screw locks: torque per vendor before streaming steps; hot-plug steps leave screws backed out. Count mating cycles (lane-c §3.1 cites 10k for the candidate receptacle).

### 3.1 USB-05 orientation matrix

"N" = reference marking up, "F" = flipped 180 degrees. Type-A ends have one orientation. Screw-lock hardware may prevent flipping: verify on samples and record.

| Link | Combinations (board end x far end) | Count | Expected with proper CC + SS mux | Expected on the current design |
|---|---|---|---|---|
| W01 at J1, W02 at J2 | C end N, F (A end fixed) | 2 x 2 = 4 | SS in both | SS in one only (power-thermal §3.4). Symbol wires only A6/A7 for USB 2.0, so the flipped plug may give nothing at all (ASSUMPTION about the final footprint) |
| W03-W08 at J3-J8 | board N/F x camera-adapter N/F | 6 x 4 = 24 | SS in all 4 | SS only when each end happens to be the right way; no downstream D+/D- routed, so no HS fallback (`Notes.md`) |

Run all 28 combinations. Until the mux exists, record the working orientation per port, label plugs (power-thermal §1) and do not mark USB-05 passed.

## 4. Bandwidth matrix (arithmetic only; real throughput UNMEASURED)

Bits per frame = 2472 x 2064 x depth: 8-bit 40,817,664; 10-bit 51,022,080; 12-bit 61,226,496. Assumes tightly packed pixels and no protocol or blanking overhead. 10/12-bit support, packed formats and 48 fps at those depths on MU051CG-SY are ASSUMPTION, to be read from the camera in USB-13.

Per-camera fps bound = min(48, link rate / (N x bits per frame)).

- Raw line rate 5.0 Gbps: not achievable.
- 8b/10b payload bound: 5.0 x 8/10 = 4.0 Gbps, before USB protocol overhead (`Notes.md`).
- Camera maximum 48 fps (lane-b §2).

| Cameras on one hub | Depth | Raw 5 Gbps bound (fps) | 4.0 Gbps payload bound (fps) | Usable ceiling = min with 48 | Offered at 48 fps (Gbps, N x bits x 48) |
|---|---|---|---|---|---|
| 1 | 8 | 122.5 | 98.0 | 48 | 1.96 |
| 1 | 10 | 98.0 | 78.4 | 48 | 2.45 |
| 1 | 12 | 81.7 | 65.3 | 48 | 2.94 |
| 2 | 8 | 61.2 | 49.0 | 48 (2% margin) | 3.92 |
| 2 | 10 | 49.0 | 39.2 | 39.2 | 4.90 |
| 2 | 12 | 40.8 | 32.7 | 32.7 | 5.88 |
| **3** | **8** | 40.8 | 32.7 | **32.7** | 5.88 |
| **3** | **10** | 32.7 | 26.1 | **26.1** | 7.35 |
| **3** | **12** | 27.2 | 21.8 | **21.8** | 8.82 |

- Both hubs: aggregate payload bound 2 x 4.0 = 8.0 Gbps only if the two host ports are independent through the Orin controller and memory (UNMEASURED). Six cameras at 48 fps 8-bit offer 11.76 Gbps.
- If 10/12-bit is delivered in 16-bit words (81,635,328 bits/frame), 3-camera bounds fall to 20.4 (raw) / 16.3 fps (payload).
- ROI for 48 fps with 3 cameras, payload bound, assuming data and frame rate scale with rows: 2064 x bound / 48 = at most 1404 / 1123 / 936 rows at 8/10/12-bit.
- `harness.json` note also quotes "~32.7 at 80% usable", numerically the payload bound; it leaves no allowance for protocol overhead. lane-c §4.1 "practically ~4 Gbps usable" likewise is a ceiling, not a measurement.
- Required fps, depth and ROI: UNKNOWN (PRD).

## 5. Streaming and error tests

| ID | Step | Procedure | Pass criterion (ASSUMPTION) |
|---|---|---|---|
| USB-13 | Camera capability capture | Query supported data formats, packing, fps range per depth, transport bandwidth limit control, frame counters and skipped-frame counters (XIMEA API names to be confirmed against its documentation) | Recorded for all six; section 4 assumptions confirmed or table corrected |
| USB-14 | Host configuration | Record `usbcore.usbfs_memory_mb`, Orin power mode, IRQ affinity, data sink (RAM, not disk, for link tests) | Settings recorded and identical for all runs; raise usbfs memory if transfer allocation fails |
| USB-15 | Throughput sweep, one hub | N = 1, 2, 3; depth 8/10/12; raise fps in steps to first lost frame; 5 min per point; repeat hub B | Record highest loss-free fps and MB/s per cell. Characterisation; no point may cause a disconnect or link downgrade |
| USB-16 | All six, sustained | 3+3 at 90% of the loss-free fps from USB-15, per depth; 1 h per port minimum (lane-c §5) | 0 lost frames, 0 disconnects/resets, all stay at 5000 |
| USB-17 | Soak | USB-16 at the mission depth/fps for 8 h | Same as USB-16; no upward trend in error counters |
| USB-18 | Overload behaviour | 3 cameras per hub at 48 fps 8-bit (5.88 Gbps offered) for 10 min | Frames drop or rate is throttled, but no disconnect, hang or kernel fault; recovers when fps is reduced |
| USB-19 | Error counters | Snapshot before/after USB-09, -15, -16, -17 (list below) | Link error count per link per hour at most 18; zero resets, disconnects and speed downgrades |

Counters for USB-19 (availability on the Orin kernel UNMEASURED; verify in USB-02):

| Counter | Where (ASSUMPTION) |
|---|---|
| Downstream SS link errors, per hub port | Hub class request GET_PORT_ERR_COUNT (USB 3.x), read over libusb |
| Root-port link errors (W01/W02 links) | xHCI PORTLI, e.g. debugfs `/sys/kernel/debug/usb/xhci/*/ports/port*/portli` |
| Resets, disconnects, `error -71/-110`, babble, stalls | `dmesg`, `usbmon` trace for failures |
| Lost/skipped frames, transfer errors | XIMEA API counters and frame-number gaps |
| eFuse and per-port switch faults | Fault nets / hub port over-current status (nets owed) |

Limit arithmetic: 5e9 bit/s x 3600 s = 1.8e13 line bits/h; at an assumed BER of 1e-12 that is 18 errors/h. Camera-to-hub and hub-to-host counters are separate links, since the hub regenerates the signal (lane-c §0).

## 6. SI-related link checks

**90 ohm differential is not met as routed.** Direct openEMS: 108.8 ohm bare, 103.8 ohm masked at w 0.28 / gap 0.27 mm; the window used is 90 +/- 9 ohm (lane-sims-impact §1; `sims/si/NOTES.md`). lane-c §1.4 calls for 90 ohm +/-10%. The earlier "about 115 ohm" (`generate_kicad.py`) is the zero-copper-thickness estimate. Mask properties in the solver are assumed; nothing is measured. Passing enumeration on a bench with 1 m cables does not close this.

| ID | Step | Procedure | Pass criterion |
|---|---|---|---|
| USB-20 | Impedance | TDR on fab coupon and on a sacrificial assembled board, each SS pair and USB 2.0 pair | 90 ohm +/-10% (lane-c §1.4). Expected to fail on current geometry |
| USB-21 | Link training and speed | 100 replugs per port (scripted port power-cycle where possible); count trainings ending at 480 or failing | 100/100 at 5000 (ASSUMPTION) |
| USB-22 | Transmitter eye / compliance | SS compliance pattern at hub downstream and upstream connectors through a Type-C test fixture | USB 3.2 Gen 1 transmitter mask (USB-IF); fixture and scope owed |
| USB-23 | Cable margin | Repeat USB-16 with a longer C-to-C cable (2 m) on each port, one at a time | Characterisation only; shows whether the 1 m set has headroom |
| USB-24 | Coexistence | USB-16 with sync W09-W14 toggling and heaters switching | Error counts no higher than the quiet run |

SI limits of the current evidence: the sims are a bare/masked straight coupon only; vias, AC-coupling caps, ESD parts, connector footprints and loss budget were not evaluated (lane-sims-impact §1). lane-c §2.4 targets SS PCB length at most 50 mm (hard max 100 mm) and intra-pair match at most 0.127 mm: check on the routed board before USB-20.

## 7. Record per run

Board serial, design commit, camera serials, cable IDs (W01-W08), port map, orientation per plug, host ports, software versions, ambient, depth/fps/ROI, per-camera frames expected/received, counter deltas, dmesg file. Fail = keep the logs and do not reseat before capturing them.

Order: USB-01, -02, -03, -05, -04, -06..-12, -13, -14, -15, -16, -19, -17, -18, then -20..-24 (-20 before powering the sacrificial board).

## 8. Re-check after the QFN88 redesign

Per dispatch brief, unverified on branch: CYUSB3314-88LTXI, 120 x 90 mm, ERC 0, routing in progress. Re-check:

- Part facts: temperature range, the BGA 1 W limit and thetaJA (lane-b §1) are package-specific.
- Pin numbers replace BGA ball names (lane-b §1.2); pin-straps, MODE_SEL, DS4 disable and port-power polarity (AN91378 says straps apply to the 88-pin QFN, lane-b §1.4).
- Connector references J1-J8, port-to-DS mapping, and whether the blocking gaps listed at the end are closed; then revise the "current design" column in 3.1.
- Test points, fault nets and probe access.
- Impedance: stackup, trace geometry, length, vias. The `sims/si` coupon results apply only if L1 geometry and stackup are unchanged.

## PRD-dependent unknowns

- Required fps, bit depth, ROI, number of simultaneously streaming cameras, latency and allowed frame loss.
- Host: devkit or custom carrier, which ports, JetPack version.
- Boot-to-six-cameras time limit; hot-plug and suspend needs; soak duration.
- Allowed link error rate; whether USB-IF compliance is required or only function.
- Flip-independent plugging required, or keyed/labelled orientation acceptable.
- Temperature, vibration and vacuum conditions under which streaming must be maintained.

## Design gaps that block this test

Read from `generate_kicad.py` and the committed `.kicad_sch`/`.kicad_pcb` at 5a7036b.

| Gap | Effect | Blocks |
|---|---|---|
| Downstream VBUS_DSA1-DSB3 nets reach only the connector pad; no switch or source. The 150 uF "VBUS bulk" caps are netted to VBUS_5V instead | Cameras get no power | All camera steps |
| J9, eFuses and bucks are on their own isolated nets (e.g. J9_VIN_5V), not tied to VBUS_5V or VDD12/VDD33 | Board cannot be powered | All steps |
| J1 and J2 VBUS share one net, VBUS_US_SENSE, shorting the two Orin port VBUS rails; the hubs do not sense it | Back-feed risk between host ports; no host-detect. Fix before connecting both W01 and W02 | USB-02 onward |
| No downstream D+/D- nets or routing | No USB 2.0 hub path to cameras; not a compliant hub | USB-02, -05 |
| No CC Rp/Rd; one SS lane only; no orientation mux; only A6/A7 for D+/D- | Orientation-dependent links; C-to-C behaviour undefined | USB-05 |
| No SS TX AC-coupling capacitors (`Notes.md`) | SS links not to specification | All SS steps |
| Hub symbol is a 24-pin abstraction with no PWREN, OVRCURR, MODE_SEL, RREF, strap pins; BGA map preliminary; single-pin XTAL | Hub cannot configure or start as drawn | All steps |
| PCB has zero vias, placeholder routes with expected shorts; schematic did not load in KiCad 7.0.11 (`Notes.md`) | No buildable board | All steps |
| SS geometry is 103.8 ohm masked, outside 90 +/- 9 | USB-20 expected fail | USB-20 |
| No test points, fault readback or per-port power control from the host | VBUS/fault observation needs rework; scripted power-cycle not possible | USB-09, -19, -21 |
| Screw-lock receptacle P/N TBD; C-to-C temperature UNVERIFIED (`bom.csv`) | Orientation and mating checks cannot be finalised | USB-05, -09 |

Until these are closed, only USB-01 and USB-13/14 (cameras direct to Orin) can run. An HX3 evaluation board could serve as a hub surrogate for USB-02 to -18 (ASSUMPTION); its results would not qualify this board.
