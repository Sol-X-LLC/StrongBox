# Fabrication and assembly notes, construction R4 (proposal)

WORKING construction, no fabricator confirmation; Rogers technical-service review owed. Simulation and calculation only:
nothing built or measured; not fabrication-ready. The tolerances below are proposals (ASSUMED capability). Export
classification (EAR 9A515 / ITAR) is unresolved and counsel review is owed before any fabricator or vendor step.

Update 2026-12-27: the default board (sha256 f0d31c22...) now carries the R4 rows and pairs re-drawn by tools/r4_apply.sh, so notes 1-3 apply to it. Of 3483 mm of coupled pair copper, 76.6 % is at the target widths, 21.7 % is on compact pairs that solve 88.9 to 96.3 ohm nominal (stackup/pair-ladder.json; their tolerance corners are not solved), and 1.6 % (57 mm) is still the earlier 0.14 / 0.11 mm pair (100.7 ohm). Per-pair lengths: r4-widen-report.json. The fabricator must not treat the compact stretches as errors, and may not widen them without reporting it.

1. Impedance 90 ohm +/-10 % differential on F.Cu, In2.Cu and B.Cu, TDR on coupon.
2. Pressed dielectric F-In1 and In6-B 0.200 +/-0.015 mm; In2-In3 0.187 +/-0.015 mm.
3. Finished line width 0.300 +/-0.010 mm outer, 0.160 +/-0.008 mm inner. Finished outer copper 0.038..0.048 mm.
   Solder mask over pair conductors 0.010..0.025 mm, never absent. The fabricator may adjust pair width by up to
   +/-0.020 mm to centre the coupon and must report it.
4. Full solder fill of the four shell slots of J1-J8 and of the J9-J11 pins (outer pads sit on RO4450F).
5. B.Cu rule areas R4_LAND_*: no parts, solder mask kept (mux and hub pedestal lands, floor-post lands).
