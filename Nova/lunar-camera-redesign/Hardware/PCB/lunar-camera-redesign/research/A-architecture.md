# Lane A: camera-to-computer interface (6 cameras + 1 Jetson AGX Orin, x2 redundant)

All sources retrieved 2026-12-26. Labels: **[V]** verified (primary document read, or primary text returned by search), **[S]** single-source / secondary / snippet only, **[U]** unverified, my estimate or general knowledge, **[A]** assumption.

## 1. Recommendation

**GMSL2: one serializer per camera (MAX96717), one single-link deserializer per camera (MAX96714) into six separate CSI-2 x2 ports, one 50-ohm coax per camera carrying video, control, sync and power. Use the AGX Orin Industrial module on a custom carrier.**

- Fallback with fewer parts: 3x MAX96716A dual deserializers on CSI x4 ports (lose 2 cameras per deserializer failure).
- Close second: FPD-Link III/IV (same topology; TI parts).
- This choice is **weak on flight heritage**. No space flight of GMSL was found. The closest lunar precedent is USB3 + hub (section 7). Radiation and vacuum qualification are therefore mandatory, not optional.

## 2. Bandwidth math

Payload per camera = H x V x bits x fps. Aggregate = x6. [V arithmetic; camera modes A]

| Mode | per camera | x6 |
|---|---|---|
| 1920x1200, RAW8, 30 | 0.553 Gb/s | 3.32 Gb/s |
| 1920x1200, RAW12, 30 | 0.829 | 4.98 |
| 1920x1200, RAW12, 60 | 1.659 | 9.95 |
| 2448x2048 (IMX568, 5 MP), RAW12, 20 (or RAW8, 30) | 1.203 | 7.22 |
| 2448x2048, RAW12, 30 | 1.805 | 10.83 |

Design case [A]: 5 MP, RAW12, 30 fps (worst case). Add roughly 5-10% for packet overhead and blanking [U].

| Link | Line rate and coding | Usable | Fit at design case |
|---|---|---|---|
| GMSL2 6G | about 16% protocol + coding | **5.2 Gb/s per camera** [V, MAX96717 datasheet] | 35% used |
| GMSL2 3G | same | 2.6 Gb/s [V] | 69% |
| FPD-Link III | 4.16 Gb/s line; DS90UB953 CSI input 4 x 832 Mb/s = 3.33 Gb/s | about 3.3 [V limits, payload U] | 54% |
| FPD-Link IV | 7.55 Gb/s, 6 Gb/s video [V] | 6 | 30% |
| CSI-2 D-PHY 2.1 | 2.5 Gb/s/lane, no line code | x2 port = 5 Gb/s; 16 lanes = 40 Gb/s [V] | 36% |
| USB 3.2 Gen1 / Gen2 | 5 Gb/s 8b/10b = 4.0 / 10 Gb/s 128b/132b = 9.7 | practical about 3.4 / 8 [U] | 6 cameras on one port: **fails** (10.8 > 8). Split over 3 root ports: fits |
| 10GigE (MGBE) | 10 Gb/s data rate (64b/66b on wire); GVSP/UDP loses 1-3% | about 9.5 [U] | **fails** (10.8 > 9.5); 5 MP limited to about 25 fps |
| 1 / 2.5 / 5 GigE per camera | | 0.95 / 2.35 / 4.7 [U] | per camera OK at 2.5+, aggregate still capped by MGBE |
| CoaXPress CXP-6 / -12 | 8b/10b: 6.25 -> 5.0; 12.5 -> 10 Gb/s [U] | | ample |
| PCIe Gen4 x8 | 16 GT/s x 8 x 128/130 = 126 Gb/s | | ample |

GMSL2 path into Orin: 6 x 2 lanes x 2.5 Gb/s = 30 Gb/s of CSI capacity for 10.8 Gb/s of payload. Pixel rate 6 x 5.01 MP x 30 = 903 MPix/s, under the 1.85 GPix/s ISP figure [V].

## 3. What AGX Orin actually exposes

| Resource | Fact | Source |
|---|---|---|
| CSI | 16 lanes, D-PHY 2.1 (40 Gb/s) / C-PHY 2.0; up to six ports concurrently (six x1 or x2, or four x4); 16 virtual channels per link | [V] DS |
| USB (module) | xHCI, up to 3x USB 3.2 Gen2 + 4x USB 2.0; UPHY lanes shared with PCIe and MGBE | [V] DS |
| USB (devkit) | 2x Type-C on their own SoC ports. **All four Type-A sit behind a hub** (carrier spec section 2.1.2 "Type A Stacked Connectors from Hub"; J24 pins trace to SoC port 2). J24 Gen2, J33 Gen1; 2 A VBUS per stack | [V] CB |
| Ethernet | **One** MGBE (2.5/5/10G, XFI) + one 1G RGMII; devkit RJ45 up to 10G | [V] DS, CB |
| PCIe | Gen4; devkit x16 slot wired x8 | [V] CB |
| Devkit CSI | 16 lanes, 6 x2 or 4 x4 | [V] CB |
| Devkit temperature | 0 to 35 C. **Not flight hardware** | [V] CB |
| Module TTP temperature | Industrial -40 to 85 C; commercial -25 to 80 C | [V] DS |
| Industrial module shock/vib | 50 g 6 ms operating shock; 140 g 2 ms non-op; 2.83 Grms 10-1000 Hz with temperature cycling, operating | [V] DS (ISO 16750-3 / IEC tests) |
| Commercial module shock/vib | 50 g and 2 Grms, **non-operating** only | [V] DS |

DS = Jetson AGX Orin Series Data Sheet DS-10662-001 v1.5, https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5380/Jetson_AGX_Orin_Series_Data_Sheet_DS-10662-001_v1.5.pdf
CB = DevKit Carrier Board Spec SP-10900-001 v1.1, local copy `Documentation/NVIDIA_AGX_INFO/`.

The NVIDIA industrial tests are automotive/JEDEC screens, not launch or landing qualification. Neither module is rated for vacuum in anything I read.

## 4. Option comparison

| | Sync/trigger | Cable and length | Conductors per camera; mass | Power over cable | Link silicon temp | Jetson drivers | SPOF / fault containment |
|---|---|---|---|---|---|---|---|
| **GMSL2** | GPIO forwarded over reverse channel; delay-compensated 15 us fixed (deser->ser), 6 us uncompensated [V] | Coax 15 m at 6G/105 C (3.2 mm foam), 9 m for 2.7 mm solid [S, ADI/Arrow table] | 1 coax (centre + shield); RG174 13 g/m, RTK031 19-20 g/m [V, IEEE 802.3 slide] | Yes, PoC | -40 to +105 C ambient (MAX96717/714/716A/724) [V] | NVIDIA reference: MAX9295/9296 [V]; MAX96714/96717 in upstream Linux patches [S]; vendor L4T packages [S]. Expect device-tree and driver work | Per-camera link, per-camera deser possible |
| **FPD-Link III/IV** | BCC GPIO frame sync [S] | Coax about 10-15 m [U] | 1 coax | Yes, PoC | UB953/960 -40 to +105; UB971 -40 to +115 [V/S, TI] | Vendor drivers; less NVIDIA reference material [U] | As GMSL2 |
| **USB3 + hubs** | Separate trigger wires to each camera | Passive about 3 m [U] | about 9 + shield, plus 2-3 trigger; about 40-60 g/m [U] | VBUS | Hub USB7206 commercial/industrial grades only [V]; -40 to +85 [U] | Excellent (UVC/vendor SDK) | Hub or host port takes all cameras behind it; enumeration recovery |
| **CSI-2 direct** | Sensor XVS/XTRIG wire, or MCU fan-out | **25-30 cm max** of PCB trace [V, ADI AN-1337] | about 15-22 pins FPC [U]; very light but fragile connectors | Separate pins | No link silicon | Good once sensor driver exists | Good per port; no galvanic or long-line isolation |
| **GigE / 10GigE Vision** | PTP and/or trigger wires | 100 m | 8 + shield (+2 trigger); about 45-70 g/m [U] | PoE | 10G PHY AQR113C industrial -40 to 108 C [V, Marvell]; cameras often much narrower [U] | Aravis/vendor SDK | **Switch is a SPOF** (only one MGBE, 6 cameras) |
| **CoaXPress + PCIe grabber** | Very good (uplink trigger) | Coax tens of metres [U] | 1 coax per camera | PoCXP [U] | Grabbers typically about 0-55 C [U]; one extended-temp board announced [S] | ARM64 support exists from some vendors (BitFlow on AGX Orin [S]) | **One card in one slot**; large, heavy, fan-cooled designs |

Sync design for GMSL2: one trigger source (small MCU or Orin timer pin) fans out to all six deserializers, delay-compensated mode on, so all links see the same fixed delay. Camera-to-camera skew should be about microsecond level or better [U, measure it]. The same source can feed both subsystems, but then it needs its own redundancy.

## 5. Thermal

No option survives raw lunar surface swings on the silicon alone. All need survival heaters, conduction paths (vacuum, no fans) and MLI [U, general]. The ranking is about margin: GMSL2/FPD at -40/+105 beats the Orin Industrial limit of -40/+85, so **the computer, not the link, sets the box limit**. Coax is rated -40 to +105 C [V]; exposed external runs colder than -40 C need PTFE/space-grade coax [U]. Camera sensor temperature limits (often -30 or -40 to +85) are lane B's scope [U].

## 6. Radiation

| Item | Data found |
|---|---|
| Jetson AGX Orin | Proton SEE + Co-60 TID study; limit about **19 krad(Si)** [S, abstract snippet] https://ieeexplore.ieee.org/document/10265818 , https://www.aminer.cn/pub/651f325b3fda6d7f06754b1b/single-event-effects-and-total-ionizing-dose-radiation-testing-of-nvidia-jetson . SEL result not retrieved. |
| Jetson TX2i (context) | powered parts failed 15-25 krad(Si) [S] https://ieeexplore.ieee.org/document/10265826/ |
| GMSL / FPD-Link SerDes | **No public TID/SEE/SEL data found** (limited search; not proof none exists) |
| USB3 hub ICs, 10G PHYs, CXP parts | None found for specific parts |
| MoonRanger (TX2i, cameras, interface board) | powered test to 4 krad without adverse effect [V] https://labs.ri.cmu.edu/moonranger/wp-content/uploads/sites/24/2021/07/MR-AVI-0068_Radiation-Survival-Summary.pdf |

Required whatever the choice: proton SEE/TID test of the SerDes pair, per-camera current-limited and power-cycleable PoC switch (latch-up protection), link-lock and CRC watchdog with auto re-init.

## 7. Flight heritage

- **USB3 + hub, on the Moon:** SCALPSS 1.1 on Firefly Blue Ghost (landed 2025-03-02) used FLIR Chameleon3 USB cameras, a data storage unit (Mars 2020 EDLCam build-to-print) with a USB 3.0 port to a hub (4 cameras) plus 2 USB 2.0 cameras. It imaged the landing and ran about 14 days. [V] https://ntrs.nasa.gov/api/citations/20250001741/downloads/SCALPSS_CLPS_CS-6_Payload_Workshop_250224.pdf , https://www.nasa.gov/general/nasa-cameras-on-blue-ghost-capture-first-of-its-kind-moon-landing-footage
- SCALPSS 1.0 flew on IM-1; operated in transit and on surface, did not capture descent for mission reasons [V/S] https://phys.org/news/2024-12-nasa-cameras-capture-interaction-blue.html
- Mars 2020 EDLCam: two USB3 hubs in series for the parachute uplook cameras; EDLCam was isolated from the rover, i.e. **non-critical** [V] https://pmc.ncbi.nlm.nih.gov/articles/PMC7686239
- Later SCALPSS electronics (MSE-lite, planned) list 1 Gb/s Ethernet ports to cameras [V, same workshop PDF].
- Ingenuity navigation camera over MIPI CSI-2 (Mars) [U; only a low-quality secondary source retrieved].
- GMSL, FPD-Link, CoaXPress in space: **none found**.

SCALPSS/EDLCam are short-duration documentation payloads, not GNC-in-the-loop. That heritage shows USB parts can survive the trip. It does not show they are safe in a control loop.

## 8. Weighted score

Scores 1-5 are my engineering judgement [U]; total = weighted mean x 20.

| Criterion | Weight | GMSL2 | FPD III/IV | USB3 hubs | CSI direct | GigE/10G | CXP/PCIe |
|---|---|---|---|---|---|---|---|
| Bandwidth margin | 15 | 5 | 4 | 2 | 5 | 2 | 5 |
| Temperature grade / thermal | 15 | 5 | 5 | 3 | 4 | 3 | 1 |
| Shock/vib robustness | 15 | 5 | 5 | 2 | 2 | 3 | 2 |
| Sync/trigger | 10 | 5 | 5 | 3 | 4 | 4 | 5 |
| Cable length/mass | 10 | 5 | 5 | 2 | 1 | 3 | 4 |
| Fault containment | 15 | 5 | 5 | 2 | 4 | 2 | 2 |
| Flight heritage / radiation evidence | 10 | 1 | 1 | 5 | 3 | 2 | 1 |
| Jetson driver maturity | 10 | 4 | 3 | 5 | 4 | 4 | 2 |
| **Total /100** | 100 | **90** | **85** | **57** | **69** | **56** | **54** |

Sensitivity, heritage weight raised from 10 (others fixed): at 25, GMSL2 81 / USB 63; at 40, 74 / 67; at 60, 67 / 71. USB wins only if heritage is weighted above about 51 against 90 for everything else (about 36% of the total).

## 9. What would flip the decision

1. SerDes proton/heavy-ion test shows destructive latch-up or unrecoverable functional interrupts: try FPD-Link, else USB3 (split over 3 root ports, no single hub).
2. Schedule forbids radiation/TVAC qualification and the program demands flown architecture: USB3 as SCALPSS did, accepting separate trigger wiring and hub SPOFs.
3. All six cameras sit within about 25 cm of the Orin and share its thermal zone: CSI-2 direct (fewest parts).
4. Modes drop to 2.3 MP / 30 fps and the vehicle already has a qualified rad-tolerant TSN/Ethernet switch: GigE Vision becomes viable.
5. Need above 5.2 Gb/s per camera: GMSL3 or FPD-Link IV (check Orin lane budget).
6. A flight-rated camera that the program must use offers only USB or GigE.

## 10. Recommended architecture notes and open risks

- Six x2 CSI ports, one deserializer each: a deserializer, coax, serializer or camera fault loses one camera. Verify the six-port lane mapping and device tree on a carrier early [U].
- Remaining single points per subsystem: Orin module, carrier power, trigger source, shared I2C buses (isolate with a mux). Covered only by the second subsystem. Decide whether fields of view overlap so that 6 surviving cameras meet GNC needs [A].
- Do not cross-strap one camera to two Orins through replication; it couples the redundant halves [U judgement].
- Drivers: budget for bring-up (serializer + deserializer + sensor, JetPack version pinned).
- Camera heads will likely be custom (sensor + MAX96717); COTS GMSL cameras are usually narrower in temperature and not vacuum-rated [U].
- MAX96714 and MAX96716A have not had their datasheets read in full here; temperature range is from ADI product text [S].

## Other sources

- MAX96717 datasheet: https://datasheet.lcsc.com/datasheet/pdf/3132c9d7213d449136a8d65936bcf8b1.pdf?productCode=C20266128
- MAX96724: https://www.analog.com/media/en/technical-documentation/data-sheets/max96724.pdf ; cable table https://www.arrow.com/en/resources/articles/2024/04/max96724--quad-tunneling-gmsl2-1-to-csi-2-deserializer.html
- MAX96714 https://www.analog.com/en/products/max96714f.html ; MAX96716A https://www.analog.com/media/en/technical-documentation/data-sheets/max96716a.pdf
- NVIDIA GMSL framework: https://docs.nvidia.com/jetson/archives/r36.5.2/DeveloperGuide/SD/CameraDevelopment/JetsonVirtualChannelWithGmslCameraFramework.html
- Upstream driver series: https://lwn.net/Articles/1049708
- DS90UB960 https://ti.com/product/DS90UB960-Q1 ; UB953 https://ti.com/lit/ds/symlink/ds90ub953-q1.pdf ; UB971 https://www.ti.com/lit/ds/symlink/ds90ub971-q1.pdf
- CSI length: https://www.analog.com/en/resources/app-notes/an-1337.html
- Coax mass/temperature: https://www.ieee802.org/3/NGAUTO/public/feb17/mueller_NGAuto_1a_0217.pdf
- USB7206: https://ww1.microchip.com/downloads/en/DeviceDoc/00002875C.pdf
- AQR113C: https://www.marvell.com/content/dam/marvell/en/public-collateral/transceivers/marvell-phys-transceivers-aqrate-gen4-product-brief.pdf
- IMX568 MIPI module: https://framos.com/products/modules/framos-sensor-modules/fsm-imx568-development-kit

## Correction (coordinator, 2026-12-26)
Section 3 says all four dev kit Type-A ports are behind one hub path (SoC port 2). NVIDIA SP-10900-001 v1.1 Tables 2-3/2-4 show the J24 stack on SoC port 2 and the J33 stack on SoC port 0, both "from Hub". Two ports from different stacks have separate SoC uplinks. The architecture choice does not change.
The final selection was FPD-Link III, not GMSL2: see ../ARCHITECTURE.md.
