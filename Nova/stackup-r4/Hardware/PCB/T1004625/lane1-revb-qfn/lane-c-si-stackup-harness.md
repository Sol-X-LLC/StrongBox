# Lane C — SI / Stackup / Connectors / Harness

> **Rev B errata (2026-12-25):** the closed-form impedance tables below are superseded by a 2D field solve (fd2d, cross-checked openEMS 0.0.35 + atlc 4.6.1 within ~1.5 %; `si-solver/`, `si-solver-results.json`). Rev A routed W 0.28 / S 0.27 = **102.9 Ω** with mask (108.4 Ω bare), not ~115 Ω. Rev B routes SuperSpeed on F.Cu/B.Cu at **W 0.30 / S 0.17 = 90.8 Ω** with mask (SIMULATED). The "0.28 / 0.17 fab starting point" solves to ~93 Ω masked. The symmetric-stripline 0.18/0.15 estimate is wrong for the asymmetric In2 stack (solved: 0.135/0.15 = 90.0 Ω). Centre bond line: **0.202 mm** in the generator (2× RO4450F 4 mil, nominal 0.203; fab may adjust to hit 1.60 mm); read 0.204 below as 0.202.


**Date:** 2026-12-25 · **Status:** research/design estimate, not fab-release. All impedance geometries below are starting points for the fabricator's field solver + impedance coupon; no geometry here should be etched unconfirmed.

## 0. Assumptions (stated because no prior lane files were in the workspace)

1. Topology: 1× Jetson Orin host → **2× hub boards** → **3 cameras per hub = 6 cameras**. Each USB segment (Orin→hub, hub→camera) is a separate 5 Gbps SuperSpeed link; the hub regenerates the signal, so the two 1 m cables are **not** one 2 m channel.
2. Cameras are XIMEA-type (inferred from the specified GPIO cable `CBL-S-M5-3P-PT-5M0-S`, which XIMEA lists for xiQ-S7/xiMU/xiSpec) with a **USB Type-C** data port (e.g. via Type-C adapter). If the actual cameras are USB3 Micro-B, §4.3 gives the swap; counts do not change.
3. Hub board is 8-layer, 1.6 mm finished, carries upstream USB-C (screw-lock), 3× downstream USB-C (screw-lock), sync/trigger distribution, and a 4-pin auxiliary power input.
4. Environment goal −40…+125 °C is treated as a *goal to test against*, not assumed met. §3.4 is explicit about where COTS parts fail it.

---

## 1. Stackup

### 1.1 Materials and sourced Dk

| Material | Dk (process) | Dk (design, use for impedance) | Df | Source |
|---|---|---|---|---|
| Rogers RO4003C core | 3.38 ± 0.05 @ 10 GHz | **3.55** | 0.0027 @ 10 GHz | Rogers [S1][S2] |
| Rogers RO4450F bondply/prepreg (4 mil sheet) | 3.52 ± 0.05 @ 10 GHz | 3.52 (use as-is; no separate design value published) | 0.0040 | Rogers [S3] |
| FR-4 (hybrid inner layers only), Tg170 class | 4.2–4.5 @ 1 GHz; ~4.1–4.35 @ 1 GHz stripline for Tg170 | **4.2** nominal, fab-specific | ~0.02 | [S4][S5] |

Notes that matter:

- **Use design Dk 3.55, not 3.38, for RO4003C impedance math.** Rogers publishes both: 3.38 is the clamped-stripline process value, 3.55 is the value intended for microstrip/stripline impedance calculation [S1][S2]. Using 3.38 overestimates Zdiff by ~2 Ω in the geometry below (§2.3).
- RO4450F is supplied as a **4 mil (0.102 mm) sheet**; thicker bond lines are multiple sheets [S3][S6]. RO4003C standard core thicknesses include 0.203 / 0.305 / 0.406 / 0.508 mm [S7].
- RO4003C Tg > 280 °C, but it is **not UL 94 V-0** [S2] — check whether the program's flammability requirement cares.
- Outgassing (NASA method, Rogers data): RO4003C TML 0.06 %, CVCM 0.00 %; RO4450F TML 0.37 %, CVCM 0.05 % [S8]. Both are low; RO4450F CVCM is the larger term and should be carried in the materials list, not assumed zero.

### 1.2 Recommended construction — Option A: full Rogers

Symmetric about the centre, 4 double-clad cores + 3 bond lines. Copper: outer 35 µm finished (0.5 oz base + plate), inner 18 µm (0.5 oz).

| # | Layer | Material | Thickness (mm) | Function |
|---|---|---|---|---|
| L1 | Cu | — | 0.035 | **Signal — SuperSpeed microstrip**, components |
| D12 | Core | RO4003C | 0.203 | |
| L2 | Cu | — | 0.018 | **GND plane** (reference for L1) |
| D23 | Prepreg | RO4450F ×1 | 0.102 | |
| L3 | Cu | — | 0.018 | **Signal — stripline** (SS overflow, USB 2.0, GPIO) |
| D34 | Core | RO4003C | 0.305 | |
| L4 | Cu | — | 0.018 | **GND plane** |
| D45 | Prepreg | RO4450F ×2 | 0.204 | centre bond line |
| L5 | Cu | — | 0.018 | **PWR plane** (5 V / 3.3 V splits) |
| D56 | Core | RO4003C | 0.305 | |
| L6 | Cu | — | 0.018 | Signal — low-speed / GPIO / power pours only (see below) |
| D67 | Prepreg | RO4450F ×1 | 0.102 | |
| L7 | Cu | — | 0.018 | **GND plane** (reference for L8) |
| D78 | Core | RO4003C | 0.203 | |
| L8 | Cu | — | 0.035 | **Signal — SuperSpeed microstrip**, components |

**Thickness check:**

```
Dielectric: 0.203+0.102+0.305+0.204+0.305+0.102+0.203 = 1.424 mm
Copper:     2×0.035 + 6×0.018                          = 0.178 mm
Finished:                                              = 1.602 mm  ≈ 1.6 mm ✓
```

(Solder mask adds ~0.02–0.03 mm per side; if 1.60 mm is a hard mechanical envelope including mask, tell the fab — they will trim the centre bond line. Standard finished-thickness tolerance is ±10 % unless tightened on the fab drawing.)

Layer-use rules that follow from this geometry:

- **SuperSpeed pairs live on L1, L3, L8 only.** L3 is stripline between L2 GND (0.102 mm above) and L4 GND (0.305 mm below) — asymmetric, but both references are solid GND. L6 sits between L5 PWR and L7 GND; a split PWR plane is a bad SS reference, so L6 is restricted to GPIO/I²C/enables/power pours. This is a deliberate trade: 3 clean SS layers are enough for 1 upstream + 3 downstream ports (8 SS pairs + 4 USB 2.0 pairs).
- L4/L5 plane-pair capacitance is small: C/A = ε₀·εr/d = 8.854e-12 × 3.52 / 2.04e-4 ≈ **15 pF/cm²**. Do not rely on it for decoupling; place discrete caps at the hub IC and each VBUS switch.
- Keep copper balance symmetric (L1↔L8, L2↔L7, L3↔L6, L4↔L5) to limit bow/twist, especially in the hybrid.

### 1.3 Option B: hybrid FR-4/Rogers (cost option, recommended if budget-driven)

Same geometry, same thicknesses — only materials change:

| Dielectric | Option A | Option B (hybrid) |
|---|---|---|
| D12, D78 (outer cores) | RO4003C 0.203 | **RO4003C 0.203 (unchanged)** |
| D23, D67 | RO4450F ×1, 0.102 | **RO4450F ×1, 0.102 (unchanged — Rogers-to-FR-4 bond)** |
| D34, D56 (inner cores) | RO4003C 0.305 | FR-4 Tg170 core, 0.30–0.31 nominal |
| D45 (centre) | RO4450F ×2, 0.204 | FR-4 prepreg, e.g. 2116 ×2, ~0.20–0.24 pressed — fab tunes sheet count to hit 1.60 mm |

Why this is the right place to save money:

- The **outer microstrip geometry (where most SS pairs route) is identical** in both options — same Dk, same height, same trace width. No re-layout.
- Only L3 stripline sees FR-4 (one side), so only its width changes (§2.2).
- Savings: two 0.305 mm Rogers cores + centre Rogers bond line per panel — the thickest Rogers in the stack. Rogers laminate is the dominant material cost in Option A; a hybrid typically prices much closer to an FR-4 board than to a full-Rogers board. (No dollar figure quoted: panel size, quantity, and fab are unknown — get both options quoted on the same RFQ.)
- Risks to qualify with the fab: (a) Rogers/FR-4 CTE mismatch and warpage over thermal cycling — hybrid Rogers/FR-4 is a standard, fab-supported construction [S3], but −40…+125 °C cycling is beyond ordinary commercial qualification, so ask for the fab's hybrid experience and consider a thermal-cycle coupon; (b) FR-4 Dk tolerance (±0.2-ish vs Rogers ±0.05) widens L3 impedance spread — another reason to keep most SS on L1/L8; (c) FR-4 Tg170 vs a +125 °C environment leaves less margin than RO4003C's >280 °C Tg — if the board genuinely soaks at +125 °C, Option A (or a higher-Tg hydrocarbon inner core) is the honest choice.
- **Honest baseline:** for 5 Gbps over ≤100 mm of PCB, even all-FR-4 would very likely work electrically. Rogers here buys Dk stability over temperature, low outgassing, and Tg margin — not basic function. If none of those three is a program requirement, say so and save the money; if any one is, Option B keeps most of the benefit.

### 1.4 Fab-drawing callouts

- Controlled impedance: **90 Ω ±10 % differential** on L1/L3/L8 (tighter than the ±15 % in TI's hub guidance [S9], achievable with coupon), single-ended 50 Ω ±10 % if used.
- Impedance coupon on every panel, TDR report with the lot.
- Pressed dielectric thicknesses as tabled; fab may adjust prepreg sheet count ±1 at centre only, and must re-solve trace width if D12/D78 pressed height moves >±5 %.
- Specify RO4003C design Dk 3.55 / RO4450F 3.52 on the drawing so the fab's solver starts from the same numbers.

---

## 2. USB 3 SuperSpeed (5 Gbps) SI

Target: **90 Ω differential** (TI hub layout guidance: 90 Ω ±15 % for SS pairs [S9]; design to ±10 %).

### 2.1 Outer-layer microstrip (L1/L8) — calculation

Formula (IPC-2141A edge-coupled microstrip) [S10]:

```
Z0    = 87/√(εr+1.41) · ln( 5.98h / (0.8w + t) )
Zdiff = 2·Z0 · ( 1 − 0.48·exp(−0.96·s/h) )
```

Inputs: εr = 3.55 (RO4003C design Dk), h = 0.203 mm, t = 0.035 mm, w = trace width, s = edge-to-edge gap.

Worked example, w = 0.32 mm, s = 0.20 mm:

```
Z0    = 87/√4.96 · ln(5.98×0.203 / (0.256+0.035))
      = 39.07 · ln(1.214/0.291) = 39.07 × 1.428 = 55.8 Ω
Zdiff = 2 × 55.8 × (1 − 0.48·exp(−0.96×0.20/0.203))
      = 111.6 × (1 − 0.48×0.388) = 111.6 × 0.814 = 90.8 Ω ✓
```

Candidate geometries (bare copper, no solder mask):

| w (mm) | s (mm) | Z0 (Ω) | Zdiff (Ω) | Comment |
|---|---|---|---|---|
| 0.32 | 0.20 | 55.8 | **90.8** | Bare-copper nominal |
| 0.30 | 0.17 | 58.0 | 91.1 | |
| 0.28 | 0.17 | 60.3 | 94.8 | **Recommended fab starting point** (see mask note) |
| 0.28 | 0.15 | 60.3 | 92.2 | Tighter fanout |
| 0.25 | 0.20 | 64.1 | 104.4 | Too high — do not use |

**Solder-mask correction:** IPC-2141 ignores mask; mask over the pair lowers Zdiff by roughly 4–6 % [S10]. So the geometry that measures 90 Ω on a masked board starts ~4 % high in the bare calculation — hence **w = 0.28 mm / s = 0.17 mm (≈94.8 Ω bare → ~90 Ω masked)** as the number to hand the fab, with the coupon as arbiter. Pair centre-to-centre pitch = 0.45 mm, which fans out from 0.5 mm-pitch USB-C pads without extreme necking; neck down only in the pad escape (<2 mm) and taper back.

Propagation: εeff = 0.475×3.55+0.67 = 2.36 → delay = √2.36 / c ≈ **5.1 ps/mm**.

### 2.2 Inner-layer stripline (L3) — estimate

Plane-to-plane b = 0.102+0.305 = 0.407 mm, trace offset toward L2 (asymmetric — closed-form stripline assumes centred, so this is an estimate only). Using Z0 = (60/√εr)·ln(1.9b/(0.8w+t)), Zdiff = 2·Z0·(1−0.347·exp(−2.9s/b)) [S10], t = 0.018 mm:

| Case | εr (weighted) | w / s (mm) | Zdiff est. |
|---|---|---|---|
| Option A full Rogers | (0.102×3.52+0.305×3.55)/0.407 ≈ 3.54 | 0.18 / 0.15 | ≈ 88 Ω |
| Option B hybrid (FR-4 below) | (0.102×3.52+0.305×4.2)/0.407 ≈ 4.03 | 0.15 / 0.15 | ≈ 91 Ω |

Start L3 at **w = 0.18, s = 0.15 (A)** or **w = 0.15, s = 0.15 (B)**; fab solver must model the asymmetry explicitly. Stripline delay ≈ √3.54/c ≈ **6.3 ps/mm** — do not length-match a pair split across microstrip/stripline by physical length; match by delay (1 mm stripline ≈ 1.23 mm microstrip).

### 2.3 Sensitivity (L1, w 0.32 / s 0.20 base = 90.8 Ω)

| Perturbation | Zdiff | Δ |
|---|---|---|
| Etch w +20 µm | 87.4 Ω | −3.4 |
| Etch w −20 µm | 94.4 Ω | +3.6 |
| Pressed h +10 % | 94.9 Ω | +4.1 |
| Pressed h −10 % | 86.0 Ω | −4.8 |
| εr = 3.38 (process Dk, wrong input) | 92.4 Ω | +1.6 |
| Solder mask (−5 %) | ~86 Ω | −4.5 |

Conclusion: pressed-height control and etch compensation dominate; all single perturbations stay inside 90 Ω ±10 % (81–99 Ω), but stacked worst cases do not — hence coupon + fab width adjustment authority on the drawing.

### 2.4 Routing rules

- **Intra-pair length match ≤ 0.127 mm (5 mil)** for SS pairs [S9] → skew ≤ 0.127 × 5.1 ≈ **0.65 ps** on microstrip, negligible vs 200 ps UI at 5 Gbps. USB 2.0 D+/D− ≤ 0.635 mm (25 mil) [S9]. **No TX-to-RX matching required** [S9].
- **Total SS trace length:** design ≤ 50 mm connector-to-IC, hard max 100 mm. (TI allows up to 8 in / 203 mm against the compliance channel [S9], but with 1 m cables both sides, spend the channel budget on cable, not PCB.)
- Solid GND reference under/over every SS pair, no plane splits, no routing over the L5 PWR split boundary on L6 (another reason SS avoids L6), no copper between SS connector pins on any layer.
- Pair-to-pair spacing ≥ 5× trace width edge-to-edge (≈1.4 mm at w=0.28) between SSTX and SSRX of the same port and between ports; if density forces less, interleave a GND-guarded separation and simulate — do not just squeeze.
- Bends: 45° or arc, ≤2 bends per pair preferred; compensate bend skew immediately after the bend, not downstream.
- AC-coupling caps (if the hub IC requires external caps on TX): 0402 or smaller, placed symmetrically in both legs, same orientation, no stub to the cap pads.
- ESD protection at each connector: low-capacitance (≤0.5 pF class) flow-through parts; a stubbed ESD diode is an impedance discontinuity at 2.5 GHz Nyquist.

### 2.5 Via rules

- **Default: no vias in SS pairs.** Route upstream on one outer layer, downstream on the other if that avoids transitions.
- If a transition is unavoidable: both legs transition together, same via count per leg, via pitch = pair pitch (0.45 mm), drill 0.20 mm / pad 0.45 mm class, antipad sized by fab solver (start 0.70 mm), **≥2 GND stitching vias within 1 mm** of the pair vias for return current.
- **Stub control:** a through via used L1→L3 leaves ~1.1 mm of unused barrel. Require **back-drilling or blind vias** so residual stub ≤ 0.5 mm (≈3 ps), or keep the pair on outer layers. State this on the fab drawing — it is a cost item, decide it consciously.
- No via-in-pad on SS connector pads unless filled/capped and the fab confirms impedance impact.

---

## 3. Locking connectors

### 3.1 What exists (5 Gbps, locking)

| Option | Locking | Rate | Temp rating found | Vibration/shock evidence | Notes |
|---|---|---|---|---|---|
| **Newnex U3HLA01C12-010** cable, USB-A → USB-C dual screw-lock, 1 m | Dual screw (USB-IF locking Type-C) | 10 Gbps @1 m (5 Gbps to 5 m) | **−30…+80 °C** | Marketed for vibration/motion, 6M flex cycles [S11] | Straight C; right-angle variant U3HLA01C6D-010 [S12]. OD ~6.2–6.3 mm, static bend radius 7.5×OD ≈ 47 mm |
| **Molex 2057141001** USB-C receptacle, right-angle SMT, screw-hole, 1.6 mm PCB | Screw (verify mating thread vs cable) | USB 3.1 | **−30…+85 °C** | Not stated in source | 10k mating cycles [S13]. **Compatibility with Newnex dual-screw plug must be verified mechanically before layout** — thread/pitch/position are the interface, not the USB-C shell |
| Molex 2171830001 USB-C receptacle, locking | Locking | USB 3.2 | −40…+85 °C (distributor data; one aggregator page also claims +125 °C — **unverified, do not design to it**) | Not stated | Verify against Molex product spec directly [S14] |
| **Amphenol MRU** rugged USB-C, thumb-latch, 4-hole flange, IP67 | Metal thumb latch | USB-C (verify SS rating per P/N) | **−45…+85 °C** | Latch + flange; no g-level in source | Panel-mount style; good where enclosure wall exists [S15] |
| ACCES I/O USB3C-104-HUB4C (reference product) | Latching C, screw-retained in enclosure | 10 Gbps | −40…+85 °C | Enclosure retention [S16] | Existence proof for −40 °C locking-C systems; not a component |
| USB3 Vision **Micro-B screw-lock** cables (e.g. Newnex U3HLA01MCI) | Dual thumbscrew | 5 Gbps | −30…+80 °C | Vision-standard screw lock [S17] | Only if cameras are Micro-B (§4.3) |
| High-retention **Type-A** (ACCES-style latching A) | Latching tab, ~50 N withdrawal | 5 Gbps | −40…+85 °C (in ACCES hubs) | EIA-364-27 shock 30 g/11 ms, EIA-364-28 vibration (Type-A latching, USB3-HUB-7) [S18] | For the Orin end / downstream A ports if a custom carrier is ever made |
| **Glenair SuperSeal MIL-DTL-38999 III-type USB 3.0** | Tri-start thread coupling | 5 Gbps | **−40…+120 °C** | **20 g vibration 10–2000 Hz, 300 g shock**, IP67/68 [S19] | The only family found approaching the temp goal. Panel receptacle + custom cordsets; mass/cost/size penalty; still not +125 °C |
| Amphenol Socapex **USB3CFTV** (38999 III-type, Type-C) | Tri-start thread, anti-decoupling | USB 3.2 Gen 1 (5 Gbps) class | "Extreme temperatures" (no numbers in source) | Shock/vibration resistant, IP68 [S20] | Get the datasheet numbers before claiming anything |

### 3.2 Recommendation

- **Baseline (commercial/industrial):** screw-lock USB-C receptacles on the hub board (Molex 205714-series class, −30…+85 °C, 1.6 mm PCB recommendation matches this stackup [S13]) + Newnex dual-screw-lock A-to-C cables [S11]. Retention bracket/clamp at the Orin Type-A end (Type-A has no lock; do not rely on friction under vibration — clamp the cable shell/overmold to the chassis with a P-clamp within 50 mm of the plug, plus strain-relief loop).
- **If −40…+125 °C is a hard requirement at the connector:** none of the above COTS USB-C options meet it. The path is 38999-style ruggedized USB (Glenair SuperSeal −40…+120 °C [S19] or Amphenol USB3CFTV [S20]) at enclosure bulkheads, with short internal pigtails to the hub/camera — and even then +125 °C is not met by the Glenair rating, and the camera's native port remains the weak link unless the camera is inside the thermal enclosure. Budget mass/cost/lead time accordingly; this is a program decision, not a component swap.

### 3.3 Honest gaps

1. **No locking USB-C cable+receptacle system was found rated −40…+125 °C operating.** Best COTS cable: −30…+80 °C [S11]. Best receptacle: −40…+85 °C class [S14][S15]. System limit is set by the cable and by the Binder M5 parts (§4.4): **−25…+80 °C** as specified. Design the thermal enclosure to keep connectors inside roughly −20…+70 °C, or change connector families (§3.2).
2. **Screw-lock interface compatibility is not standardized across vendors by the USB-C shell alone.** Receptacle threaded-insert position/thread vs Newnex plug screws must be verified with samples/drawings before PCB layout freeze. This is the single highest-risk mechanical TODO in Lane C.
3. Vibration ratings for the screw-lock C parts are marketing-level ("vibration-resistant", flex cycles), not g-level test data [S11]. Only the 38999 family [S19] and ACCES latching-A [S18] publish shock/vibration conditions. If launch vibration must be *qualified* rather than *survived by design*, that pushes toward 38999 or a test campaign on the baseline.
4. Cable jacket/overmold materials (TPE) at lunar-relevant vacuum/UV/dust: no outgassing or UV data found for the Newnex cable. Flag for materials review; do not assume space suitability from industrial ratings.

---

## 4. Wire harness design

### 4.1 Architecture and counts

```
Orin Type-A ──[USB-A→C lock, 1 m]──► Hub H1 upstream (C lock)
                                      ├─[A→C lock, 1 m]─► CAM1
                                      ├─[A→C lock, 1 m]─► CAM2
                                      └─[A→C lock, 1 m]─► CAM3
Orin Type-A ──[USB-A→C lock, 1 m]──► Hub H2 upstream (C lock)
                                      ├─[A→C lock, 1 m]─► CAM4
                                      ├─[A→C lock, 1 m]─► CAM5
                                      └─[A→C lock, 1 m]─► CAM6
Hub sync out ×6 ──[CBL-S-M5-3P-PT-5M0-S, 5 m pigtail]──► CAM1..6 GPIO (M5)
Power feed ×2 ──[4-pin Binder M5, §4.4]──► H1, H2 AUX PWR
```

Wait — downstream direction: hub downstream ports are specified here as **Type-A on the hub board** so that all eight USB cables are the same A-to-C locking part (one spare type). If the hub board instead uses downstream USB-C receptacles, downstream cables become C-to-C dual-screw-lock (also available in the Newnex family; verify P/N/temp before committing). **Decide this at hub-board schematic capture; the harness BOM below assumes A-downstream.** Note the screw-lock then exists only at the camera end of downstream cables and the hub end of upstream cables; every Type-A end gets a chassis P-clamp (§3.2). If locking at *both* ends of every cable is required, downstream must be C-to-C and Orin end needs a clamp or 38999 bulkhead — Type-A simply has no screw lock.

| Item | Qty (flight set) | Spare | Notes |
|---|---|---|---|
| USB-A→C dual screw-lock cable, 1 m (Newnex U3HLA01C12-010 class) | 8 (2 upstream + 6 downstream) | 2 | 10 Gbps @1 m rating gives margin over 5 Gbps need [S11]; specify VBUS/GND conductors ≥22 AWG, prefer 20 AWG (§4.2) — confirm gauge with vendor, it is not in the public listing |
| GPIO sync cable `CBL-S-M5-3P-PT-5M0-S` | 6 | 1 | 5 m shielded pigtail [S21] |
| 4-pin power feed assembly (§4.4) | 2 | 1 | One per hub |
| P-clamps / cable ties / labels | 8+ sets | — | One per Type-A end minimum |
| Sync distribution | on hub board | — | Buffered star, §4.5 |

Bandwidth sanity: each hub aggregates 3 cameras onto one 5 Gbps upstream. Three cameras must share <5 Gbps (practically ~4 Gbps usable); if each camera needs >1.3 Gbps sustained, the topology — not the harness — is the problem. Also confirm which Orin Type-A ports are used: on the AGX Orin dev kit, Type-A next to Ethernet is 10 Gbps, Type-A next to the 40-pin header is 5 Gbps [S22]. Put H1/H2 on the fastest available ports and record the choice in the harness drawing.

### 4.2 USB cable electrical requirements (procurement spec)

- USB 3.2 Gen 1 (5 Gbps) minimum, 90 Ω ±7 Ω SS pairs, shielded, 360° shield termination at both shells.
- Length 1.0 m ±0.05 m, all eight identical.
- VBUS/GND voltage drop (loop, 1 m, copper at 20 °C; add ~0.4 %/°C):

| Conductor | R (Ω/m) | Drop @0.9 A | Drop @1.5 A | Drop @3 A |
|---|---|---|---|---|
| 24 AWG | 0.084 | 0.15 V | 0.25 V | 0.51 V ✗ |
| 22 AWG | 0.053 | 0.10 V | 0.16 V | 0.32 V |
| 20 AWG | 0.033 | 0.06 V | 0.10 V | 0.20 V |

  At 5 V VBUS with a 4.75 V minimum at the camera, a 24 AWG cable at 1.5 A already eats half the budget before connector/contact resistance. **Specify ≥22 AWG power conductors (20 AWG preferred) and verify by measurement on first articles** — if cameras draw ≤0.9 A (USB 3 default), 22 AWG is comfortable. If cameras need more, power them via AUX (§4.4) and treat VBUS as logic-only.
- Bend radius ≥50 mm static (≈7.5×OD [S11]); no bend within 30 mm of either overmold; service loop at each camera so the screw lock can be engaged without side load.
- Label both ends: `H1-UP`, `H1-C1` … `H2-C3`, plus "LOCK — torque per vendor" tag. Screw-lock torque value: obtain from Newnex; do not invent one. Add torque-seal witness mark after installation.

### 4.3 If cameras are Micro-B instead

Swap the 6 downstream cables to USB-A → Micro-B screw-lock (USB3 Vision), e.g. Newnex U3HLA01MCI class, 5 Gbps, −30…+80 °C [S17]. Upstream ×2 stay A-to-C. Everything else unchanged.

### 4.4 4-pin connector TODO — resolved (with a warning)

The 4-pin connector in this system is the XIMEA auxiliary-power interface:

- **Board/panel side: Binder 09 3111 81 04** — M5 male panel-mount, 4 contacts, THT, IP67, screw locking [S23].
- **Cable side: Binder 79 3108 52 04** — M5 female moulded cable connector, 4×0.14 mm², 2 m standard [S24]. XIMEA's mating cable is `CBL-MJ-PWR-2M0` [S25].
- **Pinout** [S25][S26]: pin 1 = GND, pin 2 = AUX PWR, pin 3 = AUX PWR, pin 4 = GND (power/ground doubled).
- **Voltage:** hub (XS-5P-U3-UC-TC class) 12–20 V nominal, recommended brick 15 V/4 A/60 W [S26]; power injector variant 5–24 V [S25]. Design the feed at **15 V nominal** unless the actual hub board spec says otherwise.
- **⚠️ Current limit — the connector, not the brick, is the bottleneck:** Binder rates this M5 contact at **1.0 A** [S23]. Two paralleled AUX pins ⇒ 2.0 A absolute, **derate to ≤1.6 A continuous per hub** (unequal sharing, temperature). At 15 V that is ≤24 W per hub through this connector — far below the 60 W brick XIMEA recommends. Before committing: measure/obtain worst-case hub+3-camera draw. If it exceeds ~20 W per hub, options in order of preference: (a) power cameras separately so the hub feed only carries hub + VBUS logic; (b) dual 4-pin feeds per hub (parallel connectors, current-share by symmetry); (c) redesign the power interface to M8 4-pole (4 A/contact class [S27]) or a 38999 power shell — but then it no longer mates with stock XIMEA gear.
- **⚠️ Temperature:** −25…+80 °C [S23] — same gap as §3.3. Cable fixed-installation rating also −25…+80 °C [S24].
- Cable resistance check: 0.14 mm² ⇒ R ≈ 1.68e-8/0.14e-6 = **0.12 Ω/m per conductor**. 2 m feed, two paralleled pairs ⇒ loop ≈ 2×2×0.12/2 = 0.24 Ω ⇒ drop at 1.6 A ≈ **0.38 V** (2.5 % of 15 V) — acceptable, but include it in the hub input-range check, and keep the feed ≤2 m or upsize conductors in a custom assembly (connector cable entry limits gauge; verify).

*Ambiguity note:* if the "4-pin TODO" referred to a board-level camera power connector instead, XIMEA also uses a 4-pin PicoBlade AUX input (mating Molex 0510210400, pinout GND/PWR_IN/PWR_IN/GND) on some families [S28]. The Binder M5 above is the correct resolution for the hub/harness context; confirm which one the TODO meant.

### 4.5 GPIO sync/trigger harness (×6)

Cable: `CBL-S-M5-3P-PT-5M0-S` — 5.0 m, shielded, M5 female 3-pole (Binder 77 3450 0000 40003-0500 assembly), pigtail far end, for xiQ/xiMU/xiSpec [S21]. Camera-side connector is Binder 09 3105 81 03 (M5 male panel, 3 contacts, IP67, screw lock, 60 V/1 A, −25…+80 °C) [S29].

Pinout at camera [S26]: **pin 1 = GPIO_GND, pin 3 = IN (trigger in), pin 4 = OUT (strobe/status out)**. Note the skipped pin 2 in XIMEA's table — **verify pin numbering and pigtail wire colours by continuity test on a sample before wiring the hub end**; colour code was not in the sources found. Do not power a camera until this is confirmed.

Design rules:

- **Star distribution from the hub board:** one buffered trigger output per camera (series 33–100 Ω at the driver, ESD diode at the terminal), one OUT input per camera with defined pull-up/down per camera I/O spec. Never daisy-chain trigger through cameras unless the camera manual explicitly supports master/slave chaining for this model.
- **Keep all six cables at full 5.0 m, untrimmed**, excess coiled (≥100 mm coil diameter) away from USB cables. Equal length = equal delay: at ~5 ns/m, 5 m ≈ 25 ns; trimming one cable 1 m shorter than the others introduces ~5 ns inter-camera trigger skew for free. If absolute latency matters, budget 25 ns + buffer delay in the sync timing analysis.
- Pigtail termination at hub: screw-terminal block or crimp ferrules into a locking header — **not** soldered flying leads. Shield: terminate to chassis/earth at the hub end only (360° if a shielded terminal is used, else short pigtail <30 mm); leave camera end shield as manufactured. GPIO_GND is a signal return, not a substitute for shield.
- Route GPIO cables separated from USB SS cables where possible (≥50 mm parallel separation or cross at 90°); trigger edges are fast and the M5 cable, while shielded, runs 5 m.
- Label `SYNC-C1` … `SYNC-C6` both ends. Record IN/OUT direction on the drawing — IN is into the camera, OUT is out of the camera; swapping them is the classic bring-up bug.

### 4.6 harness.design format

Yes — known and documented. harness.design uses a **JSON format (v1.3)** in `.harness` files, opened via Open → Local File; the desktop app edits them in place [S30]. Key structure:

- Top level: `"version": 1.3`, optional `lengthUnit`/`gaugeUnit`, and component arrays — `connectors`, `wires`, `cables`, `twistedWires`, `splices`, `bundles`, `branchPoints`, `mates` — plus part-library arrays (`connectorParts`, `cableParts`, `wireParts`, …) [S30].
- Every element has a document-unique string `id`; display IDs (C1, W3…) are computed by the app, not stored. Connectors have `cavities[]` (each with `id`, `signal`) and an optional `shell` cavity for shield [S30].
- Wires connect `source`/`target` ConnectionPoints `{id, handle}`, where handle is a cavity `id` [S30]. Positions are on a 30-unit grid, schematic + layout views [S30].

Modelling guidance for this harness: model each USB cable as a **Cable** component (cores: SSTX±, SSRX±, D±, VBUS, GND + shell/shield), each GPIO cable as a Cable (IN, OUT, GPIO_GND + shield), each power feed as a Cable (AUX×2, GND×2), connectors for Orin ports / hub ports / camera ports / Binder M5s, and Bundles for the physical runs with lengths (1.0 m USB, 5.0 m GPIO, ≤2 m power). Skeleton (illustrative — validate in the app before treating as a deliverable file):

```json
{
  "version": 1.3,
  "lengthUnit": "m",
  "connectors": [
    { "id": "orin_a1", "label": "ORIN-A1",
      "schematicPosition": {"x": 90, "y": 90},
      "cavities": [
        {"id": "a1_vbus", "signal": "VBUS"},
        {"id": "a1_sstxp", "signal": "SSTX+"},
        {"id": "a1_sstxn", "signal": "SSTX-"},
        {"id": "a1_ssrxp", "signal": "SSRX+"},
        {"id": "a1_ssrxn", "signal": "SSRX-"},
        {"id": "a1_dp", "signal": "D+"},
        {"id": "a1_dm", "signal": "D-"},
        {"id": "a1_gnd", "signal": "GND"} ],
      "shell": {"id": "a1_shell"} },
    { "id": "h1_up", "label": "H1-UP (USB-C lock)",
      "schematicPosition": {"x": 630, "y": 90},
      "cavities": [
        {"id": "h1up_vbus", "signal": "VBUS"},
        {"id": "h1up_sstxp", "signal": "SSRX+"},
        {"id": "h1up_sstxn", "signal": "SSRX-"},
        {"id": "h1up_ssrxp", "signal": "SSTX+"},
        {"id": "h1up_ssrxn", "signal": "SSTX-"},
        {"id": "h1up_dp", "signal": "D+"},
        {"id": "h1up_dm", "signal": "D-"},
        {"id": "h1up_gnd", "signal": "GND"} ],
      "shell": {"id": "h1up_shell"} }
  ],
  "cables": [
    { "id": "usb_h1_up", "label": "USB H1-UP 1.0m A-C LOCK" }
  ],
  "bundles": [
    { "id": "b_h1_up", "label": "ORIN->H1 1.0m" }
  ]
}
```

(Cable core definitions, bundle lengths, and part assignments to be completed per the v1.3 reference [S30] when the harness is drawn; the skeleton above is not a validated `.harness` file. Note the deliberate SSTX↔SSRX crossover between host and device ends — get this right in the model or the drawing will lie.)

---

## 5. Verification plan (before flight build)

1. **Stackup:** fab impedance coupon TDR (90 Ω ±10 % L1/L3/L8), cross-section for pressed heights, thermal-cycle coupon if hybrid + wide temp range.
2. **Connector interface:** sample Newnex cable + chosen receptacle; verify screw engagement, torque, retention pull test, 50 mate/unmate cycles, then USB SS eye/link training at 5 Gbps through the full chain (Orin→1 m→hub→1 m→camera) with error counters running ≥1 h per port, all 6 cameras streaming simultaneously (upstream bandwidth check §4.1).
3. **Power:** measure hub+3-camera worst-case draw vs the 1.6 A derated M5 limit (§4.4); measure VBUS at camera under load vs 4.75 V floor.
4. **GPIO:** continuity/colour verification (§4.5), trigger skew measurement across 6 cameras with a fast photodiode/LED target or camera timestamps.
5. **Environment:** thermal soak at the *connector* temperature extremes the enclosure actually guarantees (not −40/+125 by wish), vibration per program spectrum with link-error monitoring — screw locks torqued + witness-marked, Type-A clamps fitted.

## 6. Open TODOs for parent/other lanes

- [ ] Confirm camera model + data connector (Type-C assumed; Micro-B swap in §4.3) and per-camera sustained bandwidth + power draw.
- [ ] Decide hub downstream connector gender/type (A assumed for single cable type; C-to-C if both-end locking required).
- [ ] Verify screw-lock receptacle ↔ Newnex plug mechanical compatibility with samples (highest-risk item).
- [ ] Confirm 4-pin TODO identity (Binder M5 hub power assumed, §4.4) and hub input voltage/current budget vs 1.6 A derate.
- [ ] Program decision: is −40…+125 °C a hard connector requirement (→ 38999 path, §3.2) or an enclosure-controlled environment (→ baseline)?
- [ ] Obtain Newnex screw torque spec + VBUS conductor gauge; obtain Molex product spec for chosen receptacle (do not rely on aggregator temp claims).
- [ ] Materials review: cable jacket/overmold outgassing/UV; RO4003C non-V-0; RO4450F CVCM 0.05 %.

---

## Sources

- [S1] Rogers RO4003C laminates (Dk process 3.38±0.05, design 3.55): https://www.rogerscorp.com/advanced-electronics-solutions/ro4000-series-laminates/ro4003c-laminates
- [S2] Rogers RO4000 laminate datasheet (Df, test methods): https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/data-sheets/ro4000-laminates-with-ticer-tcr-thin-film-resistor-foils.pdf
- [S3] Rogers RO4400 series bondply (RO4450F Dk 3.52±0.05, Df 0.0040, hybrid FR-4 use): https://www.rogerscorp.com/advanced-electronics-solutions/ro4000-series-laminates/ro4400-series-bondply
- [S4] FR-4 Dk 4.2–4.5 @1 GHz, prepreg pressed thickness: https://hillmancurtis.com/fr4-circuit-board-manufacturing/
- [S5] FR-4 Tg170 Dk 4.1–4.35 @1 GHz: https://hillmancurtis.com/fr4-tg170-pcb/
- [S6] RO4450F 4-mil sheet, Dk 3.52: https://www.microwavejournal.com/blogs/1-rog-blog/post/16907-picking-prepregs-for-peak-performance
- [S7] RO4003C standard thicknesses: https://hillmancurtis.com/rogers-4003c-pcb/
- [S8] Rogers low-outgassing data (RO4003C / RO4450F): https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/properties---detailed-characteristics/low-outgassing-characteristics-of-rogers-laminates-approved-for-spacecraft-applications.pdf
- [S9] TI TUSB73x0 board design guidelines (90 Ω ±15 %, 5 mil SS match, 25 mil USB2, 8 in max): https://www.ti.com/jp/lit/ug/sllu149e/sllu149e.pdf?ts=1790620263159
- [S10] IPC-2141A microstrip/stripline formulas, solder-mask effect: https://100nf.com/tools/microstrip-impedance/
- [S11] Newnex U3HLA01C12 dual screw-lock A-to-C cable (−30…+80 °C, 10 Gbps @1–2 m): https://www.industrialcomponent.com/newnex/u3hla01c12/
- [S12] Newnex U3HLA01C6D right-angle variant: https://www.industrialcomponent.com/newnex/u3hla01c6d/
- [S13] Molex 2057141001 USB-C receptacle (−30…+85 °C, 1.60 mm PCB): https://datasheets.ibselectronics.com/205714-1001-Molex-datasheet-158827091.pdf
- [S14] Molex 2171830001 locking USB-C (aggregator data, verify): https://www.findchips.com/detail/2171830001/Molex
- [S15] Amphenol MRU rugged USB-C (−45…+85 °C, IP67, thumb latch): https://cdn.amphenol-cs.com/media/wysiwyg/files/documentation/datasheet/inputoutput/io-rugged-mru-usb-type-c-connector-cable.pdf
- [S16] ACCES I/O USB3C-104-HUB4C locking-C hub (−40…+85 °C): https://accesio.com/product/usb3c-104-hub4c/
- [S17] Newnex U3HLA01MCI A-to-Micro-B screw-lock (5 Gbps, −30…+80 °C): https://www.industrialcomponent.com/newnex/u3hla01mci/
- [S18] ACCES I/O USB3-HUB-7 (latching Type-A 50 N, shock/vibration conditions): https://accesio.com/product/usb3-hub-7/
- [S19] Glenair SuperSeal 38999-type USB 3.0 (−40…+120 °C, 20 g vibe, 300 g shock, 5 Gbps): https://br.mouser.com/pdfdocs/usb-20-and-30-performance-specifications.pdf
- [S20] Amphenol USB3CFTV 38999-type Type-C: https://www.amphenol.com/markets/commercial-aerospace?pagenumber=27
- [S21] XIMEA CBL-S-M5-3P-PT-5M0-S (5 m shielded GPIO pigtail): https://www.ximea.com/accessories/cables/5-0m-i-o-sync-and-trigger-cable-for-xiq-s7-cameras-shielded
- [S22] NVIDIA Jetson AGX Orin dev kit USB port speeds: https://docs.nvidia.com/jetson/agx-orin-devkit/user-guide/howto.html
- [S23] Binder 09 3111 81 04 M5 4-pole panel (1.0 A, −25…+80 °C, IP67): https://www.binder-usa.com/us-en/products/automation-technology/m5/86-8105-1100-00004-m5-male-panel-mount-connector-contacts-4-unshielded-tht-ip67-ul
- [S24] Binder 79 3108 52 04 M5 4-pole cable (4×0.14 mm²): https://www.evg.de/en/79_3108_52_04-binder_m_5_leitung_2m_pur_4x014_kabeldose
- [S25] XIMEA ADPT-PWR-INJ-TC manual (Binder power pinout, 5–24 V): https://www.ximea.com/getattachment/3de79eff-8494-4516-b0be-2ecb43434da5/ADPT-PWR-INJ-TC-DWL_manual.pdf
- [S26] XIMEA XS-5P-U3-UC-TC hub manual (12–20 V, power + GPIO pinouts): https://www.ximea.com/getattachment/bfe7c85c-d7b0-4709-9679-c7266ef0044c/XS-5P-U3-UC-TC-DWL_manual.pdf
- [S27] Binder M8 4-pole panel (4.0 A, −40…+85 °C): https://www.binder-connector.com/en/products/automation-technology/m8/86-6319-1120-00004-m8-male-panel-mount-connector-contacts-4-shieldable-tht-ip67-front-fastened
- [S28] XIMEA PCIe camera manual (4-pin PicoBlade AUX, Molex 0510210400): https://www.ximea.com/getattachment/05933126-a742-4a02-91e6-482b1cc9fa47/xiXXtreme-Sony-Pregius-S-full-speed-HDR-cameras_Technical-manual-DWL_manual.pdf
- [S29] Binder 09 3105 81 03 M5 3-pole panel (−25…+80 °C, IP67): https://www.binder-usa.com/us-en/products/automation-technology/m5/86-8105-1100-00003-m5-male-panel-mount-connector-contacts-3-unshielded-tht-ip67-ul?srsltid=AfmBOorDj2xcK7DnwHqMob3bPSwwofWp7oZ7ev54lCvBb4C-IoznYDir
- [S30] harness.design JSON format reference v1.3: https://docs.harness.design/feature/local-files/json-format
