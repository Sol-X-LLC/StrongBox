# Lane 1 Rev B (88-QFN) vs board at bc3d4b9/7434b2a — reconciliation (2026-12-25)

This directory is a **self-contained alternate** (KiCad 10.0.9 project + deterministic generator + reports), committed on top of 7434b2a without editing the parent-directory board, which another lane routed concurrently (bc3d4b9, 7434b2a landed while this lane ran from db81172). Nothing in `../` was changed. The owner/coordinator picks one board, or merges the part decisions below into the cleaner-routed parent board.

| Item | Parent board (bc3d4b9/7434b2a) | This alternate (lane1-revb-qfn) | Verdict + evidence |
|---|---|---|---|
| ERC | 0 / 0 | 0 (`--severity-all`) | tie |
| DRC violations | 0 | 1693 (499 clearance, 199 each hole_clearance/drill_out_of_range/track_width/via_diameter, 398 silk warnings; 199/499 per type look capped = lower bounds) | **parent wins**. Here: netclass via 0.45/0.20 vs board min 0.5/0.3 (a generator inconsistency; a diagnostic rerun with min via 0.45/drill 0.2 removes via_diameter + drill_out_of_range) + real autorouter clearance geometry |
| Unconnected | 141 | 182 | parent wins |
| Vias | (routed, >0) | 609 | both non-zero |
| SS pairs routed | 32 of 64 unrouted, 18 over skew | 13 of 56 have copper on both legs, 36 over 0.127 mm skew, 0 coupled at designed pitch | parent wins |
| Hub package | CYUSB3314-BVXI 100-BGA (ballmap Rev *U) | **CYUSB3314-88LTXI 88-QFN** | **this alternate**: datasheet 001-73643 Rev *W (2026-08-13, p.48-49) removes BVXI + the BGA; both lanes found this. 89/89 QFN pins verified (build-reports/pincheck.md) |
| SS geometry | 0.14/0.11 mm (89.9 Ω 2D, 90.5 openEMS 0.37, 89.3 atlc) | F.Cu/B.Cu 0.30/0.17 mm = 90.8 Ω masked (fd2d; openEMS 0.0.35 + atlc 4.6.1 within ~1.5 %) | both solved ~90 Ω on their own layer choice; this alternate keeps SS on outer layers (F↔B via, no stub) |
| CC / mux | HD3SS3220 ×8 | HD3SS3220 ×8 | agree |
| Port switch | TPS2552 (~1.0 A, commercial), EN# = OR(PWREN#, ID#) | **TPS2553-Q1** (Grade 1, RILIM 64.9 k → 360–459 mA), EN = NOR(PWREN#, ID#) | Lane 2 committed selection kept (brief: lane 2 wins absent datasheet evidence); polarity solved by NOR |
| eFuse / bucks | TPS259251 / AP63201 (−40…85 °C) | **TPS25940-Q1 / TPS62813-Q1** (Grade 1) | Lane 2 kept (wider temperature) |
| J9 | Micro-Fit 43045-0412 | **Mega-Fit 76829-0004** | Lane 2 kept; 7.5 A case fails 6 A/contact (4.5 A ×1.4 = 6.30 A) → 76829-0006 if required |
| J10 / J17 | Micro-Fit 43045-2012 / 43045-1412 | **Harwin M80-5102042 / M80-5101042** | Lane 2 family kept; bom.csv's M80-5001442 is a 14-pos R/A part (corrected) |
| Outline | 150 × 140 mm | 120 × 90 mm | — |

**Fab-ready: NO for both.** This alternate fails DRC (above), has 182 unconnected and uncoupled SS pairs; the USB-C screw-lock receptacle PN is unverified; no fab solver/coupon.
