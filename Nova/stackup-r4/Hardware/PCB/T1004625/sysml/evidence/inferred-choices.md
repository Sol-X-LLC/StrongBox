# T1004625 — inferred Blaze choices (deepsearch, 2026-12-26)

Copy of an earlier inferred-decisions note. Rows not used by any requirement here may be omitted.

owner directed making the choices Blaze would make. These are INFERRED, not Blaze-confirmed.
Guardrails unchanged: no merge PR #4/#5, no message Blaze, no vendor/order without owner exact approval.
All performance figures simulation/calculation; design not fab-ready.

| Decision | Inferred choice | Confidence | Alternatives | Reversibility |
|---|---|---:|---|---|
| Architecture | USB board is preliminary/backup; primary remains 12x IMX568 MIPI + 2 Orin per StrongBox README | 80% | USB replaces primary (descope) | High in docs; low if fabbed as ICD |
| Temperature | -40..+125C = component-selection/survival target outside conditioned enclosure; powered board plate -40..~+70C, system cameras 0..50C, unpowered -25..+60C whole assembly (board-only -40..+85C) | 80-90% | Literal powered +125C (not achievable, hub +85/camera +50) | High wording; low after BOM/fab |
| Lunar night | Single lunar day; shutdown at sunset, no 354h heater baseline (13.65-day mission) | 85% | Night hibernation option | Low if later required |
| Input voltage | "+-4 VDC" = 12V ±4V (8-16V), matching Blaze own 12V barrel + 12->5V buck schematic; reverse/transient protection | 70% | 5V±4%, nominal 4V boost, bipolar ±4V | Medium; DNP 5V bypass hedge |
| Port current | 900mA/port individually limited (6 ports=5.4A fits 6A buck); total budget capped, eFuse/copper rework if all at limit | 90% | Keep 0.36A (camera 0.196A, non-compliant) | Medium |
| Board size | Keep ~150x140mm; 30x30 impossible (8 USB-C + 2 hubs), likely camera module/keep-out | 85% | Split/mezzanine, two 3-cam boards | Medium-low once enclosure ICD |
| Locking | Positive retention now: structure-anchored cushioned clamps both ends + staking; screw-lock 150x182 only flight variant if harness not owned | 65-90% retention | Screw-lock now (+30% area, camera end still unlocked) | High if provisions now |
| FPS | Full 5MP modes: 20fps x3 simultaneous Mono8, 48fps single, reduced-pixel 60fps descent mode; 3x48 arithmetic-impossible on 5Gbps | 85-95% | 60fps all cams reduced res; MIPI 79fps primary | High software; low bandwidth arch |
| Mounting | Accept 25 M3 + 15 edge grips preliminary, bolted conductive plate, spans ≤80mm, 3.4mm holes | 80% | Screws only (fails vibe screen) | Medium |

## Applied reversible defaults
- Decision baseline adopted for verification-audit + integrator requirement table.
- FPS mode table, clamp retention, conditioned-enclosure thermal language, 12V±4/900mA direction recorded as chosen next engineering step where board rework cannot land cleanly this run.
- No merge, order, vendor contact, or Blaze message made.
