# Outside-review findings checked against the project files

**Calculation only. Nothing was built or measured. Working construction, no fabricator contacted or confirming. Not ready for
fabrication.**

Inputs: stackup rows sha256 `37776ac2...`, board sha256 `db5ba463...` (commit d7bcd52). Numbers: `results/aws_geom.json`
(`scripts/aws_geom.py`, two 2D solvers, within 0.15 % of each other). Routed widths: `../../../stackup/rogers-R1/census.json`.

| # | Finding | Decision | Evidence |
|---|---|---|---|
| 1 | 0.30/0.17 mm outer pairs on 0.101 mm RO4450F give about 66 ohm, so the outer pairs must be re-routed | **Number confirmed (66.0 ohm), premise REJECTED**: the board has no 0.30 mm pair copper. Outer pairs are 0.14 mm wide, mostly 0.11 mm gap | aws_geom.json; census.json |
| 2 | 0.20/0.20 mm gives 83.2 ohm; do not use | **ADOPTED** (83.6 ohm nominal here; corners 73.9 to 93.8) | aws_geom.json |
| 3 | Start at about 0.16/0.17 mm | **Not adopted as a fix**: nominal 90.3 ohm, but corners 80.7 to 101.2 ohm still leave 81 to 99. It is a candidate if the fabricator's pressed thickness is known; the routed 0.14/0.11 gives 86.4 ohm (77.5 to 98.2) | aws_geom.json |
| 4 | 1.420 mm of dielectric leaves 0.200 mm for copper and mask, closing only with about 18 um inner copper | **Sum confirmed as supplied (1.420 mm); ADOPTED as a constraint, not a defect**: pressed it is 1.386 mm, the total is 1.620 mm with 0.5 oz inner copper, which the construction already requires (rule R1-CU) | aws_geom.json `thickness` |
| 5 | 1 oz copper on both faces of a ply exceeds the 0.046 mm fill limit | **ADOPTED**: 0.070 mm against 0.046 mm; the construction uses 0.036 mm | stackup rows; bondply guideline PUB 92-005 p.2 |
| 6 | More than six metal layers needs the laminate vendor's technical review | **ADOPTED** as an open item; no vendor was contacted | PUB 92-005 p.2 |
| 7 | Laminate and bondply outgassing pass; mask, staking, coating and connectors are open | **ADOPTED** as stated, with the limit that the bondply figure (0.37 / 0.05 %) is vendor data only, so it stays UNMEASURED under the project acceptance list; no solver applies | acceptance list THM-12 |
| 8 | The review's "critical" rating of via yield is overstated | **UNMEASURED**: no solver here computes yield. Via aspect 8.1 remains above the 7 of the reference standard | acceptance list STK-15 |
| 9 | The construction is not releasable as it is | **ADOPTED** (already the project position), but not for reason 1 | REQUIREMENTS.md |
