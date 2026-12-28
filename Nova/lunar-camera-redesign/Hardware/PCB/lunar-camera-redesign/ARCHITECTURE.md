# Architecture (frozen 2026-12-26)

Scope per subsystem (x2 per vehicle): 6 camera heads -> 6 coax -> one Camera Interface Board (CIB) -> CSI-2 -> Jetson AGX Orin Industrial.

1. Link: FPD-Link III over one 50 ohm coax per camera (video, control, sync, power). Serializer DS90UB953A-Q1 (-40..+125, in the camera head, the least thermally controlled place).
   Why not lane A's GMSL2 (scored 90 vs 85): its lead was bandwidth margin and NVIDIA reference drivers; at the derived 1920x1200 @ 10-20 Hz (lane R) bandwidth is not binding, and no AEC grade 1 GMSL2 part was found (lane B). Flip condition: Jetson driver effort or a SerDes radiation test favouring ADI.
2. Deserializers: THREE DS90UB954-Q1 duals (not one quad + one dual). Fault containment: any single deserializer loss leaves 4 of 6 cameras (lane R's assumed minimum). Each to its own CSI-2 port.
3. Camera power: coax power (PoC) with per-channel protected switch (MAX20089 or per-channel equivalent; latch-up current limit and power cycle). Input eFuse on the CIB.
4. Sync: one trigger source fanned to the three deserializers, forwarded over the back channel to serializer GPIO; no separate sync cables. Source: Orin GPIO with a footprint option for an external/buffered trigger.
5. Compute: AGX Orin Industrial on a carrier. CIB is a mezzanine; for bench use it should mate the devkit camera connector IF the pinout can be verified from NVIDIA_AGX_INFO docs in Documentation (otherwise a clearly-labelled placeholder connector).
6. CIB input rail: 12 V regulated [ASSUMED]. No USB anywhere, so no 90 ohm: coax launches 50 ohm single-ended, CSI-2 100 ohm differential, FPD coax trace 50 ohm.
7. Camera head: small PCB with DS90UB953A, PoC filter, regulators, locking coax connector, and a sensor interface connector. Sensor NOT frozen: AR0234 is EOL; VB56G4A (1124x1364, fails R4 1920x1200) is the temperature-grade candidate; 5 MP OX05C-class meets R4 but availability/datasheet unverified.
8. Mechanics: 2.4 mm board, >=12 mounting points (lane R Steinberg screen), Orin module bolted to chassis separately.
9. Day-only surface life, polar site [ASSUMED]; heaters needed (Orin storage -25 C).
Inputs: lanes/A-architecture.md, lanes/B-parts.md, lanes/R-requirements.md.

## As built (differences from the freeze above)
- Per-camera switches are 6 x TPS1H000-Q1, not MAX20089 (pin data not obtainable).
- PoC rail is the protected 12 V input; 3 x LMR33630 (one per deserializer); LM74700 + N-FET input.
- 20 mounts on a 190 x 140 mm board.
