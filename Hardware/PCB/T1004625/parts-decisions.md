# T1004625 part decisions (2026-12-26): hub package, Grade 1, locking, frame rate, input voltage

Supply facts are as of 2026-12-26 and must be re-checked before any order. Thermal and bandwidth numbers are calculations. Nothing was built, measured, quoted or ordered. This file records the decisions; `unrouted-nets.md` and `COMPLETION-RESULT.md` say what the committed board actually carries, and until the layout applies these the board still has the old parts. Export classification (EAR 9A515 / ITAR) is undetermined and must be settled before any fabrication or vendor step.

## 1. Hub package: CYUSB3314-88LTXI (88-QFN)
| Fact | Source |
|---|---|
| Datasheet Rev *W (2026-08-13) ordering table has 88LTXI and no BVXI; the BGA is gone | [Infineon 001-73643](https://www.infineon.com/assets/row/public/documents/30/49/infineon-hx3-usb-3-0-hub-consumer-industrial-datasheet-en.pdf) |
| 88LTXI: Avnet 1176, Rochester 452 | [Findchips](https://www.findchips.com/search/CYUSB3314-88LTXI) |
| 88LTXI: DigiKey 0 in stock, 168 expected 2027-03-09, 26 weeks, "Active" | [DigiKey](https://www.digikey.com/en/products/detail/infineon-technologies/CYUSB3314-88LTXI/4833719) |
| BVXI: no authorised stock seen; no discontinuance notice found (search only) | [Findchips](https://www.findchips.com/search/CYUSB3314-BVXI), [Infineon part page](https://www.infineon.com/part/CYUSB3314-BVXI) still says active |

Decision: use the QFN. No answer from Infineon is needed to proceed. The BGA comes back only if Infineon confirms it in writing and someone wants it.

## 2. Temperature grade after the change order
| Part | Rating (C) | Grade 1 status |
|---|---|---|
| TPS25940-Q1 eFuse, TPS62813-Q1 buck, TPS2553-Q1 switch, SN74LVC1G02B-Q1 | -40..+125 | AEC-Q100 Grade 1 per TI datasheets |
| SN74LVC244A-Q1 | -40..+125 | automotive; TI states no grade number |
| TPD4E02B04-Q1, TPD4E05U06-Q1, TPD1E10B06-Q1 | -40..+125 | AEC-Q101 |
| KEMET T598 150 uF, Murata XRCGE crystal | -40..+125 (T598 lower limit -55) | AEC-Q200 |
| Amphenol MUSBRM1CBQ0 USB-C | -40..+105 | best screw-lock part with a drawing |
| Molex Micro-Fit J9-J11 | -40..+105 | - |
| **HX3 hub** | -40..+85 ambient, TJ -40..+125 | none; no Grade 1 USB 3 hub identified (TI TUSB8041-Q1 is also -40..+85) |
| **HD3SS3220 mux (x8)** | -40..+85 | none; no -Q1 version |
| Camera MU051CG-SY | 0..+50 operating, -25..+70 storage | none |

**The board is not a -40..+125 C board and these swaps do not make it one.** The hub and mux set 85 C, the connectors 105 C, the camera 50 C.

### 2.1 Hub heatsink and derating (calculated, not measured)
Rev *W 88-QFN: theta-JA 23.95 C/W, theta-JC 1.62 C/W. Vacuum has no convection, so theta-JA is not usable in flight; the path is EPAD, vias, gap pad, cold plate.

| Element | C/W | Assumption |
|---|---|---|
| Junction to EPAD | 1.62 | datasheet |
| 16 vias, 0.3 drill, 1.6 long | 11.0 | 25 um copper plating, unfilled, no plane spreading (conservative) |
| Gap pad | 3.3 | 1 mm, 3 W/mK, 10 x 10 mm effective |
| **Junction to cold plate** | **about 16** | |

| Cold plate | TJ at 0.644 W (datasheet typical, 3 SS devices) | TJ at 1.58 W (rail-maximum arithmetic) | Verdict |
|---|---|---|---|
| +70 C (design limit) | 80 | 95 | 30 C junction margin |
| +85 C | 95 | 110 | at the ambient rating, no margin on ambient |
| +100 C | 110 | 125 | **not allowed**: ambient rating exceeded |
| +125 C | 135 | 150 | **fails**: junction maximum exceeded |

Rules: keep the hub cold plate at or below +70 C and the air or radiative surroundings at or below +85 C. A heatsink only works toward a sink that is colder than that; it cannot fix a +125 C environment. A +125 C external environment needs the conditioned enclosure (`thermal-mech/`), active or radiative cooling, or a different hub. A time-limited excursion is not covered by any rating. At -40 C the hub is at its rating limit and the camera needs heaters.

## 3. Screw lock and 40 g
- Selected: **Amphenol MUSBRM1CBQ0**, drawing [P-MUSBR-M1CB-X0 rev C](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/p-musbr-m1cb-x0.pdf) (read from a web.archive.org copy; the live site refused the fetch): two M2x0.4 threads at 15.00 mm, IP67 flange with two panel screws at 23.50 mm, 30 through-hole pins, 10k cycles. [DigiKey](https://www.digikey.com/en/products/detail/amphenol-cs-commercial-products/MUSBRM1CBQ0/25817149): 571 in stock, USD 17.72 each, 14 weeks.
- Cost of the choice: the flange is 28.5 mm wide, so ports need at least 29 mm pitch and the board grows (about 150 x 182 mm with six ports on one edge).
- Rejected: Molex 2057141001 (-30..+85 C; drawing could not be fetched). Molex 105450-0101 (fitted now) has no screw lock.
- **40 g is still unverified.** No g rating is published for this receptacle or the Newnex cables. Screw lock plus panel mounting is a design measure; vibration and shock test is owed. Plug-to-receptacle fit is a drawing match (M2x0.4 at 15.0 mm), not a sample fit.

## 4. Frame rate at 5 MP (2472 x 2064, 8-bit)
One frame = 40.82 Mbit. Each hub has one 5 Gbps upstream; after 8b/10b coding the ceiling is 4.0 Gbps. 3.2 Gbps sustained is our planning assumption, unmeasured.

| Case | Needed | Per-camera fps possible |
|---|---|---|
| 3 cameras on one hub, 60 fps | 7.35 Gbps | 32.7 at 4.0 Gbps, **26.1** at 3.2 |
| 3 cameras on one hub, 48 fps (camera maximum) | 5.88 Gbps | same limit |
| 1 camera per 5 Gbps link, 48 fps | 1.96 Gbps | 48 |

**60+ fps at full 5 MP is not met, for two independent reasons:** the MU051CG-SY full-frame maximum is 48 fps ([Ximea listing](https://www.ximea.com/products/miniature-compact/ximu-smallest-industrial-usb-cameras)), and three cameras sharing a hub get about 26-33 fps. No PCB change fixes either.

The Orin side can bind too: NVIDIA forum replies say devkit USB ports can share one 10 Gbps root hub ([thread 250485](https://forums.developer.nvidia.com/t/what-is-total-usb-bandwith-of-the-4-usb-ports/250485), [thread 289218](https://forums.developer.nvidia.com/t/multiple-usb-cameras-limited-to-10gb-s-total/289218); not an official specification). If both hubs share it and it sustains 7.2 Gbps (assumed), six cameras get about 29 fps, so the per-hub limit still governs. Put the two hubs on separate root hubs and measure.

| Option for Blaze / Barklee | Result | Cost |
|---|---|---|
| A. Keep hardware, full frame 20-24 fps (our default) | meets neither 60 nor 48 | none |
| B. Keep hardware, reduce pixels for 60 fps: up to 2.22 MP per camera (for example 1632 x 1360 crop, or 1236 x 1032 binned at 1.84 Gbps per hub) | 60 fps, not 5 MP | camera ROI/binning rates unverified |
| C. One camera per host port (6 ports, needs a PCIe USB card or custom carrier), no hubs | 48 fps full frame | hubs and most of this board go away; still not 60 |
| D. Faster camera plus one 5 Gbps (or faster) link per camera | 60+ fps at 5 MP possible | new camera (not selected), new host I/O |

200+ fps at reduced resolution: 816 x 624 at 200 fps is 2.44 Gbps per hub, within 3.2; camera support is unverified. Question to put to the requirement owner: **is 60 fps or 5 MP the harder requirement?**

## 5. "+-4 VDC" versus the 5 V design
The design takes 5.15-5.25 V at J9 and passes it to camera VBUS. USB VBUS must be about 4.75-5.25 V, so no reading of "4 V" can feed the cameras directly.

| Reading of "+-4 VDC" | Meaning for the board |
|---|---|
| Nominal single 4 V | **not met**; needs a boost stage to 5.2 V (about 6 A class, not selected). The new eFuse would also not turn on (UV 4.33 V) until its divider is changed |
| Bipolar +4 V / -4 V (8 V across) | **not met**; needs a buck from 8 V; nothing on board uses a negative rail |
| A tolerance ("5 V, +-4 %" = 4.8-5.2 V) | met by the current design; this is our guess about intent, not evidence |

Decision: keep 5 V, state the requirement as **open / not met as written**, and ask. Over-voltage protection is now 5.84 V (under the mux 6 V absolute maximum).

## 6. Choices worth knowing about
- **Port limit about 0.36 A minimum** (TPS2553-Q1 with 64.9k). The camera draws 0.196 A maximum. This is below the 900 mA that the advertised Default USB current allows, so the ports are **not USB-compliant power sources**; they are dedicated camera ports. 24.9k restores about 0.96 A and then six faulted ports can exceed the input budget.
- eFuse 2.0 A (44.2k), so three ports in limit plus the hub (about 1.74 A) do not trip it. The alternate's 59.0k would.
- Micro-Fit stays for J9-J11: Harwin Datamate (-55..+125) would not raise the board limit, which the USB receptacle already holds at 105, and was out of stock on 2026-12-25 (`fab-rfq/bom-sourcing.md`).
- Passive MPNs are still not selected (BOM owner): require X7R/C0G and AEC-Q200.
