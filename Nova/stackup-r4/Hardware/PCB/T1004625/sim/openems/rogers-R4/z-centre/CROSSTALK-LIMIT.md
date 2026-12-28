# Crosstalk limit for the pair-to-pair rows: what the sources say

Calculation and document reading only.

## Result
No sourced **board-level** pair-to-pair crosstalk limit in dB was found in the documents listed below. The earlier -34 dB figure has no source. The nearest sourced figure is a mask for a mated connector, and it is stricter.

| Source | Quote | Applies to |
|---|---|---|
| USB Type-C Cable and Connector Specification, Release 1.4, 3.7.2.1.3, p. 85 (**informative**) | "The DDNEXT/DDFEXT limits are defined by the following vertices: (100 MHz, -37 dB), (5 GHz, -37 dB), (10 GHz, -32 dB), and (15 GHz, -25 dB)." | mated connector, SuperSpeed pair to pair |
| same, 3.7.2.1.4 (informative) | "(100 MHz, -35 dB), (5 GHz, -35 dB), and (7.5 GHz, -30 dB)" | mated connector, D+/D- to SuperSpeed |
| same, 3.7.2.2.3 (normative) | "INEXT <= -40 dB to 12.5GHz" | **integrated** crosstalk of a cable assembly; a weighted integral, not comparable with a per-frequency figure |
| TI HD3SS3220 data sheet SLLSES1E, 9.1.3 | "the spacing between the signal pairs must be a minimum of 5 times the width of the trace" and "maintain a minimum keep-out area of 30mils to any other signal" | layout rule, geometric |
| TI SPRAAR7, 3.4 | "ensure that each differential pair is not routed within 30 mils of another differential pair after package escape and before connector termination" | layout rule, geometric |

Links: https://www.ti.com/lit/ds/symlink/hd3ss3220.pdf , https://www.ti.com/lit/pdf/spraar7 . The Type-C specification is published by USB-IF at https://usb.org (a Release 1.4 copy was read; later releases may differ).

## Channel-budget view
A flat coupling of -34 / -37 / -40 dB puts 20 / 14 / 10 mV on a victim for a 1 V peak-to-peak aggressor (ASSUMED swing). The 2D cascade's ISI-only eye estimate is 108 to 118 mV (ESTIMATE). A derived limit would need a receiver eye mask and a jitter budget, which this design does not yet own, so no derived limit is claimed.

## Re-judged rows
Working limit adopted: **-37 dB to 5 GHz** (borrowed from the connector mask; tighter than before).

| Row | Figure | -34 dB | -37 dB |
|---|---|---|---|
| 2D SuperSpeed DS8 | -37.3 | PASS | PASS (0.3 dB margin) |
| 2D SuperSpeed DS5 | -38.0 | PASS | PASS |
| 2D USB 2.0 DS4/DS5 (to 0.48 GHz) | -39.9 | PASS | PASS |
| 3D J1 SuperSpeed, before this change | -40.6 | PASS | PASS |
| 3D J1 SuperSpeed, after this change | -40.2 | PASS | PASS |
| 27 breakout couples, worst (earlier audit) | -41.5 | PASS | PASS |

The geometric TI rule is **not met**: the closest long parallel runs have an edge gap of 0.33 mm against 0.76 mm (30 mils). FAIL against that layout guidance. The 2D crosstalk model solves both pairs at the target geometry, so it does not see the widened escape legs.
