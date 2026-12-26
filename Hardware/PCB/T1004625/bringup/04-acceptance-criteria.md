# T1004625 acceptance criteria (AC-nn)

Baseline: commit `5a7036b`. Preliminary board, not fab-ready. **Nothing has been built or measured**, so no row here is a PASS.
The PRD is not accessible. "Requirement" below means what the branch files state as a goal or task-given figure; it is not a verified PRD text. Criteria marked **A** are ASSUMPTIONS to be approved.

Status values: **NOT MET** = the branch evidence already shows failure; **NOT IMPLEMENTED** = absent from the captured schematic/PCB; **UNMEASURED** = can only be settled on hardware; **UNKNOWN** = the requirement itself is undefined.

Tags: PTE = `power-thermal-environment.md`; LB/LC/LD = `lane-b`/`lane-c`/`lane-d` files; SIM-SI = `lane-sims-impact.md`; NOTES = `Notes.md`.

## 1. Known requirements

| ID | Requirement (source) | Acceptance criterion | Verify by | Status at 5a7036b |
|---|---|---|---|---|
| AC-01 | 6 cameras over 2 hubs, 3 per hub (NOTES) | 6/6 enumerate at 5000 Mb/s on the correct hub over every boot cycle (A: cycle counts in USB-06..08) | USB-02..08 | NOT IMPLEMENTED: no camera VBUS source, J9/regulators not connected (BU gaps G1, G2) |
| AC-02 | "7.0 ± 0.5 A" budget, rail and meaning unresolved (PTE §3.1) | Reading (i), actual camera load at 5 V: input ≤1.65 A worst, so ×1.4 = 2.31 A against 6.5 A. Reading (ii), 900 mA on each used port: 5.70 A, ×1.4 = 7.98 A against 7.5 A maximum | BU-09 | **UNKNOWN**. (i) passes on paper only, current UNMEASURED. (ii) **NOT MET** by construction |
| AC-03 | 1.4× derating (PTE §3.1, LB §4) | Every supply, switch, fuse and contact rating ≥1.4× its worst load | BU-06, BU-07, BU-09 | Paper only. Port switch 0.35 A against 0.274 A required. Hub eFuse margin to three port limits is 0.095 A (BU-06) |
| AC-04 | SuperSpeed differential impedance 90 Ω (LC §2: ±10 %; SI sims use 81-99 Ω) | TDR 81-99 Ω on coupon and board | USB-20 | **NOT MET** as routed: 108.8 Ω bare, 103.8 Ω masked, simulated (SIM-SI) |
| AC-05 | −40..+125 °C (design goal, PTE §5.1) | Operate and survive across the whole range | TV-01..17 cannot demonstrate it | **NOT MET** with the frozen parts. Camera 0..50 °C operating, −25..+70 °C storage; hub −40..+85 °C; A-to-C cable −30..+80 °C; M5 cable −25..+80 °C; C-to-C UNVERIFIED |
| AC-06 | Operation in vacuum, heat removed by conduction (PTE §5.3, sims/thermal) | Board ≤70 °C (A) and hub TJ ≤100 °C (A) at the programme's sink temperature, correlated model residual ≤10 % (A) | TV-06..10 | NOT MET as routed for a 25 °C sink: simulated board 87 °C against 85 °C rating (4 holes, no vias). Sink UNKNOWN |
| AC-07 | Full-frame streaming rate (camera 48 fps, LB §2) | Zero lost frames at the required mode for 1 h per port (LC §5) | USB-15..18 | Required mode **UNKNOWN**. 48 fps with 3 cameras per hub is **NOT MET** by arithmetic: payload bound 32.7 / 26.1 / 21.8 fps at 8/10/12-bit |
| AC-08 | Both plug orientations (implied by USB-C, PTE §3.4) | SuperSpeed in all orientations | BU-10, BU-11, USB-05 | NOT IMPLEMENTED: no CC network, no mux |
| AC-09 | Per-port protection (PTE §3.3) | Short on one port leaves the other five streaming | BU-07 | NOT IMPLEMENTED |
| AC-10 | VBUS at camera 4.5-5.5 V (LB §2) | ≥4.75 V steady (LC §5); never below 4.5 V in transients | BU-08 | UNMEASURED; no path on the captured board |
| AC-11 | GPIO sync to six cameras (LC §4.5, PTE §2) | Buffer + cable differential skew ≤10 ns (design allocation, PTE §2). Exposure skew: no limit defined | BU-12, BU-13 | NOT IMPLEMENTED (buffers, J17). Exposure limit UNKNOWN |
| AC-12 | Locking connections (LC §3, PTE §1) | Every cable end retained; torque per vendor; no link error from retention under the programme vibration spectrum | Inspection; vibration test (not planned here) | Type-A ends have no lock (P-clamp only). Vibration spectrum UNKNOWN, UNMEASURED |
| AC-13 | 40 g (task figure; no source in the StrongBox repo, LD §5) | Define first: quasi-static design load or shock | Not planned here | **UNKNOWN**. 40 g cannot describe the 100 mph impact: it needs ≥2.55 m of stroke (sims/impact/NOTES.md) |
| AC-14 | Link error health | ≤18 errors per link per hour (A, BER 1e-12); zero resets or downgrades | USB-19 | UNMEASURED |
| AC-15 | Rail quality (LB §1.3) | 3.3 V 3.0-3.6 V; 1.2 V 1.14-1.26 V; AVDD ripple ≤20 mVpp; ramp 0.2-50 V/ms | BU-04 | UNMEASURED; regulators not connected |

## 2. Release gates, in order

| Gate | Condition |
|---|---|
| G-A, before fab | Design gaps in `01`-`03` closed; ERC and DRC clean; land patterns and netlist reviewed (BU-01) |
| G-B, before cameras are connected | BU-02..07 pass; M5 pinout verified by continuity |
| G-C, before chamber | AC-01, 07, 10 characterised at room ambient; TV-02..04 complete |
| G-D, before any environment claim | AC-05 requirement decision made by its owner; TV correlation complete. Vibration and impact need separate plans |

## 3. What this design cannot claim today

- It does not meet −40..+125 °C.
- It does not meet 90 Ω as routed.
- It cannot be powered as captured.
- It is not redundant: one board, one 5 V input, one sync header (NOTES).

## PRD-dependent unknowns

- Rail and meaning of 7.0 ± 0.5 A.
- Whether −40..+125 °C applies to operation or survival, external or local.
- Required fps, bit depth, ROI and allowed frame loss.
- Exposure sync tolerance and trigger rate.
- Meaning of 40 g; vibration spectrum; mass limit.
- Sink temperature and conductance; vacuum duration.
- Redundancy and fault-recovery expectations.
