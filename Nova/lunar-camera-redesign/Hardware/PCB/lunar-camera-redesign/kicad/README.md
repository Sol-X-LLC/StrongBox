# Lunar camera subsystem: KiCad 9 design, REV A0

**NOT fab-ready.** Both boards pass ERC/DRC with 0 unconnected items, but have unverified land patterns and open
electrical items (section 7). Nothing was built or bench tested.

## 1. Measured check results (KiCad 9.0.9, `kicad-cli`, `--severity-all --schematic-parity`)

| Board | ERC | DRC violations | Unconnected | Schematic parity |
|---|---|---|---|---|
| camera_interface_board (CIB), 190 x 140 mm, 8 layers | 0 | 0 | 0 | 0 |
| camera_head, 56 x 62 mm, 4 layers | 0 | 0 | 0 | 0 |

Raw reports: `<board>/out/erc.json`, `drc.json`, `check_summary.json`.
- ERC 0 is a weak check: passives and connectors have passive pins, and PWR_FLAG was added on 16 (CIB) and 6 (head)
  nets fed through passives.
- DRC used the zone fills stored by `pcbnew` (KiCad 9 CLI has no refill option).
- Some reference texts are hidden on silkscreen to clear silk warnings.

### CIB routing repair (2026-12-26, see `DEBUG.md`)

The 12 connections Freerouting left open were closed by `gen/repair.py` (grid A* with rip-up). Residuals from that:
- Repaired paths were placed for connectivity only. Supply/decoupling runs are long (some narrowed to 0.127-0.2 mm);
  e.g. DES1_VDD11_FPD0 copper is 10.9 mm total. **Decoupling loop inductance and IR drop are not checked.**
- VPOC1/3/5 are 0.2 mm (0.3 mm class width elsewhere); temperature rise not calculated.
- `DES*_RIN*` nets are in the 100 ohm differential class (0.226 / 0.129 mm), not 50 ohm (0.349 / 0.203 mm), although
  the RIN+ legs are single-ended coax signal. Only DES1_RIN0P (new) uses 0.349 / 0.203 mm; the other legs are unchanged.
- DES1_RIN0N path length is not computed by `measure.py` (mid-segment junction); its total copper is 12.3 mm.

## 2. Contents

- `camera_interface_board/`, `camera_head/`: `.kicad_pro/.kicad_sch/.kicad_pcb`, project symbol and footprint libs.
- `<board>/out/`: `gerbers.zip` (with drill), schematic PDF, top/bottom PNG, F.Cu SVG, netlist, Freerouting `.ses`,
  `route_lengths.json`, `fpd_path_mm.json`. Gerbers were not reviewed in a viewer.
- `bom.csv`: 114 lines, 476 placements for one CIB plus one head (a subsystem needs 6 heads).
- `gen/`: `design.py` (netlist source of truth) -> `gen_sch.py` (schematic) -> `kicad-cli` netlist -> `build_pcb.py`
  (placement, routing import, `tune.py` length matching). The PCB takes its nets from the exported schematic netlist.
  `run.sh gen|place|route|finish|check|repair` (after a re-route: finish, check, repair, check) expects `freerouting.jar` at `work/freerouting.jar` (not included).
  The CIB was routed with `-mp 8 -mt 0`; `run.sh route` passes `-mt 1`, so a re-route will differ.
- Schematics are one large sheet per board, connected by global labels (no drawn wires).

## 3. Stackup

CIB, 2.4 mm, 370HR, from `../sims/stackup.md`: L1 signal, L2 GND, L3 signal, L4 GND, L5 V12, L6 signal, L7 GND,
L8 signal. Dielectrics 0.2 / 0.25 / 0.25 / 0.664 / 0.25 / 0.25 / 0.2 mm.

| Geometry | L1/L8 | L3/L6 |
|---|---|---|
| 50 ohm single-ended (COAX) | 0.349 mm | 0.203 mm |
| 100 ohm differential (CSI, RIN/DOUT) width / gap | 0.226 / 0.200 mm | 0.129 / 0.200 mm |

Widths are applied. **The pairs are not routed as coupled pairs** (the autorouter routes each leg alone), so
100 ohm differential impedance is not achieved by construction and has not been checked.

Head: 1.6 mm, F signal, GND, GND, B signal. It reuses the 0.2 mm outer prepreg widths; no head stackup calculation
was done (2.4 mm was applied to the CIB only).

## 4. Routed lengths

- CSI-2 (track length only, no via or package delay): intra-pair mismatch 0.00 mm on all 20 pairs (15 CIB, 5 head);
  pair-to-clock at most 1.0 mm (targets 0.08 / 2.5 mm). Script-added jogs do the matching.
  CIB lengths: port A 107 mm, port C 93 mm, port E 139 mm (SIMS.md assumed 100 mm on the CIB).
- FPD-Link connector pad -> AC cap -> SerDes pin, excluding the cap body and stubs: CIB cameras 1-6 are 40.2 to
  43.6 mm (limit 50 mm; camera 1 is 40.2 mm); head about 31 mm.

## 5. Power tree and derating (one subsystem; calculated, not measured)

`12 V -> F1 5A -> SMBJ12CA -> LM74700 + N-FET -> TPS25940 -> V12 -> { 6 x TPS1H000 -> PoC -> head ; 3 x LMR33630 -> 1.8 V -> UB954 }`
Head: `VPOC -> LMR33630 3.8 V -> TLV75528 2.8 V` and `VPOC -> LMR33630 1.8 V`.
Camera current uses the SIMS.md 228 mA peak; this file's own estimate is 86 mA (assumed sensor load 50 mA at 1.8 V,
80 mA at 2.8 V). Heater adds 97 mA.

| Part / rail | Load | Rating | Use |
|---|---|---|---|
| F1 fuse | 1.54 A (2.12 A all heaters) | 5 A | 31 % (42 %), no temperature derating applied |
| TPS25940 (trip about 2.96 A) | 1.54 A (2.12 A) | trip / 4.78 A abs | 52 % (72 %) of trip |
| TPS1H000 per channel | 0.23 A (0.33 A heater on) | 0.40 A limit | 57 % (81 %) |
| BLM18HE152 beads | 0.23 (0.33) A | 0.5 A at 85 C | 46 % (65 %); 88 % at 440 mA limit tolerance |
| NLCV32T 10 uH | 0.23 (0.33) A | 0.45 A | 51 % (72 %); **98 % at 440 mA** |
| 1008PS 4.7 uH | 0.23 (0.33) A | 0.70 A | 33 % (46 %) |
| FAKRA contact | 0.33 A | 1 A DC | 33 % |
| Heater resistors (each of 4) | 0.28 W (0.34 W at 12.6 V) | 1 W 2512 | 28 % (34 %), head temperature derating not applied |
| CIB LMR33630 (each) | 0.29 A | 3 A | 10 % |
| Head 1.8 V buck | 0.28 A | 3 A | 9 % |
| Head 3.8 V buck | 0.08 A | 3 A | 3 % |
| Head TLV75528 | 0.08 A, 0.08 W | 0.5 A | 16 % |
| V12 on TPS25940 / LMR33630 / TPS1H000 | 12 V | 18 / 36 / 40 V | 67 / 33 / 30 % |
| 25 V ceramics on 12 V | 12 V | 25 V | 48 % |
| SMBJ12 TVS standoff | 12 V (12.6 V at +5 %) | 12 V | **100 to 105 %** |
| SMBJ12 clamp vs TPS25940 abs max | 19.9 V | 20 V | **99.5 %, no margin** |

Inductor XAL4030 and capacitor DC-bias derating were not checked.
Dividers: UVLO 9.1 V, OVP 13.9 V. Six shorted channels draw about 2.6 A, below the eFuse trip (calculated).

## 6. Harness (every cable)

| Cable | Per subsystem | Conductors each | Per subsystem | Vehicle (x2) |
|---|---|---|---|---|
| Camera coax (video, control, trigger, power) | 6 | 2 (center + shield) | 6 cables, 12 conductors | 12 / 24 |
| 12 V input to CIB (J1) | 1 | 2 | 1 / 2 | 2 / 4 |
| External trigger (J3), bench only; flight uses Orin GPIO over J509 | 0 (1 bench) | 2 | 0 (1 / 2) | 0 (2 / 4) |
| Camera power or sync cables | 0 | - | 0 | 0 |
| CIB to Orin | mezzanine J2, no cable | - | 0 | 0 |
| **Flight total** | | | **7 cables, 14 conductors** | **14 cables, 28 conductors** |

Not counted: chassis bond straps, Orin carrier power and data, radiator or thermostat wiring if mounted off-board.

## 7. Residuals

### Pinout and land-pattern sources
Pin numbers verified in manufacturer documents: DS90UB954-Q1, DS90UB953A-Q1, LMR33630-Q1 (RNX), TPS25940-Q1,
TPS1H000-Q1, LM74700-Q1, SN74LVC1G17-Q1, TLV755P (DBV column of the pin table), and J509 from NVIDIA SP-10900-001
v1.1 Table 3-1. BSS138, oscillator, N-FET and PowerPAK pinouts follow KiCad / common convention and are **not verified**.

1. FAKRA land pattern is **UNVERIFIED** (drawn from mechanical views; Rosenberger MB_355 not obtained).
2. 1008PS inductor land pattern is **UNVERIFIED**.
3. Samtec QTH-060-01-H-D-A footprint was drawn from Samtec print rev M; check mating orientation 1:1 (it is on B.Cu).
4. KiCad generic land patterns for TPS25940, TPS1H000, LMR33630 (RNX0012C) were not compared with TI drawings.
5. Devkit mezzanine mechanical fit (board size, J2 position, height) is not checked.
6. Jetson 4-lane mapping (data lanes 2/3 = next CSI brick's D0/D1) is assumed; confirm in the Orin design guide.
7. Sensor connector on the head is a **PLACEHOLDER** with a pin order chosen for routing; the sensor is not frozen.
8. Placeholder or TBD parts: N-FET, 25 MHz oscillators, fuse, ferrites, ESD/TVS, thermostat. See `bom.csv` status.

### Electrical, open
9. **Coax short transient (SIMS.md: 3.7 A, -9.8 V): OPEN.** ESD footprints exist at every coax node but are DNP, part TBD.
10. TVS standoff and clamp have no margin (table above).
11. PoC current vs TI guidance: TI suggests under 150 mA through the beads; 228 mA (325 mA with heater) exceeds it.
    The datasheet is recorded as the constraint; impedance under DC bias must be measured.
12. 400 mA limit (+10 %) is close to the 10 uH rating.
13. No simulation or measurement of this exact PoC layout. Only the L2 anti-pad under the first bead pad is implemented;
    no ground stitching at coax launches or CSI layer changes, and ESD/AC-cap stubs are not controlled.
14. CSI: uncoupled legs, 2 to 3 vias per leg, layers not kept to one per port, crosstalk spacing (0.6 mm) not enforced.
15. TI Fig. 8-4 appears to draw VDD_SEL toward 1.8 V; the pin table says LOW selects the internal LDO. Pin table followed.

### Changes against SIMS.md / architecture
16. MAX20089 replaced by one TPS1H000-Q1 per channel (MAX20089 pin data not obtainable). Its 1 ohm FET and
    latch-off timing were not in the sim. DELAY cap gives latch-off; toggle the enable to restart.
17. Channels are **off at power-up**; software must enable them at least 3 ms apart (UB954 GPIO4/5). Not written.
    A BSS138 pair translates 1.8 V GPIO to the switch's 2 V minimum input; power-up glitch behaviour not simulated.
18. LM74800 -> LM74700 + one N-FET; LM61460 -> three LMR33630 (one per deserializer, fault containment).
19. As-built geometry re-run (`../sims/asbuilt.out`): CIB vibration margin 1.19-1.57 at GEVS, FAILS with x2 chassis
    amplification (0.59-0.79) or one lost mount (0.61); camera head 0.99 (marginal FAIL). CIB thermal passes (Tj 90 C).
19a. Coax/receiver-input traces off the 50 ohm width: about 279 mm of 559 mm drawn 0.30 mm (target 0.349) and 34 mm
    at 0.226/0.129 mm. Widening all of them gives 26 clearance violations, so it needs a re-route.
19b. Long, narrow power and decoupling runs from the repair pass are not checked for IR drop, inductance or heating.
20. Head heater: 4 x 470 ohm plus thermostat header, all DNP. Isolating standoffs and radiator are mechanical, not designed.

### Qualification and process
21. TLV75528 is not AEC-Q100; J1 and J3 are not flight connectors; generic passives have no MPN.
22. No radiation (TID/SEL), outgassing or stock check. Operating range is limited by the UB954 (+105 C ambient).
23. No Jetson driver or device tree, no register configuration, no assembly drawing or pick-and-place file.
