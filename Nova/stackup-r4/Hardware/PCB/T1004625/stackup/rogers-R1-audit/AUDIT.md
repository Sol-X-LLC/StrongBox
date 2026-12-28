# Independent audit of the Rogers R1 construction (T1004625)

Auditor: lane audit, model claude-fable-5-2, 2026-12-27. The auditor wrote no board file, no stackup row and no simulation code.
Audited object: `STACKUP-ROGERS.json` rows_sha256 `37776ac2fa7e7f9aa32cef0050eac3d958d2da029026a5e61ee4f959c6563144`, copper PR #4 head `bbe288087c05197c31b8a8c768a96b4ca4c94fec` (board sha256 `c9da2fdd...`), decisions D9 and D10.

Nothing here is built or measured. The board is not ready for fabrication. Any fabricator or vendor step waits on export classification (EAR 9A515 / ITAR, unresolved, counsel owed). No vendor was contacted for this audit.

## 1. Verdict in plain words

**R1 is a reasonable working construction for simulation. It is not yet a construction to send to a fabricator for a space board, and it should not be called final.**

- **Buildable on paper: yes, as a commercial Rogers multilayer.** Every thickness is one Rogers publishes, one bondply ply has enough resin for the copper it must fill, and no bondply sits between two plane layers. Rogers itself asks for a technical-service review of this kind of build (more than six metal layers, single plies), so "buildable" still needs Rogers' and a fabricator's answer.
- **Right for a space board: not shown, and against the one public space PCB rule set it fails three rules.** The European space standard for PCB design (ECSS-Q-ST-70-12C Rev.1) requires at least two prepreg sheets between copper layers, 0.100 mm designed dielectric, and a via aspect ratio of 7 or less. R1 has one sheet in all four bondply openings, 0.086 and 0.099 mm, and 8.1. No standard has been imposed on this project, so these are reference failures, not requirement failures. The owner has to say which standard applies.
- **One tolerance was understated.** Rogers publishes RO4450F ply thickness as 0.102 ±0.018 mm. The plan used ±10 %. With Rogers' figure the thin-ply corner is about 0.068 mm over the inner pairs and about 0.081 mm under the outer pairs, which puts the outer-pair impedance at the bottom edge of the 81 to 99 ohm window before any other tolerance is added.
- **Component pads sit on the weaker bond.** With foil-bonded outers every pad, including the connector pads, is held by RO4450F (0.70 N/mm peel, published) instead of by the RO4003C laminate (1.05 N/mm). For a board with a 40 g connector requirement this is a point for the mechanical lane and the fabricator.

## 2. R1 against Rogers' own documents

Sources read first-hand (text extractions made by earlier lanes; hashes in their `SHA256SUMS`): Rogers RO4400 bonding-layer processing guidelines PUB 92-005 rev 010323 (4 pages); RO4000 laminate data sheet PUB 92-004; RO4450F / RO4460G2 bondply data sheet (copy `ro4450f-ds2.pdf`, sha256 `a5926f80...`; download URL not recorded by the lane that fetched it); Rogers outgassing table PUB 92-304 rev 112624; NASA outgassing table row GSC24339.

| # | Question | What Rogers publishes | R1 | Audit finding |
|---|---|---|---|---|
| 1 | Foil-bonded outers | "The bondply can be used in core and foil bonded multilayer boards." CU4000 or CU4000 LoPro sheeted copper "is recommended for use in foil bonded designs". LoPro adds about 0.009 mm (92-005 p.1) | foil-bonded, foil type left open | Allowed. The foil type is not chosen: with LoPro the outer dielectric is about 0.108 mm and the outer pairs rise about 2 ohm (plan lane: 89.2 at 0.110). The stackup row should name the foil or carry both cases |
| 2 | One ply over 0.5 oz copper | One RO4450F ply fills "up to 0.0018 in of total copper thickness whether the copper is on one side or split between both sides"; applies to the whole layer including vent patterns and plating bars; "bonding pressures approaching 750 PSI may be required ... when using single prepreg plies" (p.2) | inner openings face 0.018 + 0.018 = 0.036 mm; outer openings 0.018 mm | Inside the published fill limit (78 % of it on the inner openings). Needs the high-pressure cycle. No margin for 1 oz inner copper: R1 is a 0.5 oz-only construction and should say so as a rule |
| 3 | More than six metal layers | "contact your local technical services representative when bonding designs with (1) more than six metal layers, (2) copper layers 35 microns or thicker, (3) plane layers on opposing sides of bondply, or (4) when bonding to FR-4 cores" (p.2) | 8 metal layers; items 2, 3, 4 do not apply (checked row by row: each bondply faces one signal or foil layer and one plane) | Item 1 applies. This is an instruction to ask, not a prohibition. The review is owed and cannot be done now (no vendor contact). In5 carries power copper: if its copper fill is high it behaves as a plane facing the In4 plane, which would trigger item 3 as well. The copper fraction of In5 must be read from the board, not assumed |
| 4 | RO4450F, RO4450T, RO4460G2 | RO4450F and RO4460G2: one thickness, 0.004 in (0.101 mm) per ply. RO4450T: 0.064, 0.076, 0.089, 0.101, 0.127, 0.152 mm, "multiple glass styles and resin contents ... more flexibility in stack up designs" (p.1-2). RO4460G2: Dk 6.15, Tg 170 °C (bondply data sheet p.2) | RO4450F only | RO4460G2 is not a candidate: its Dk is 6.15 and its Tg 170 °C. RO4450T is the only way to get a two-sheet opening near 0.1 to 0.13 mm; it is not the bondply the owner named, so it needs an owner decision. Its electrical values were not read for this audit: UNMEASURED here |
| 5 | Pressed thickness | 0.101 mm "when pressed between opposing flat surfaces. The actual thickness each ply will add ... is dependent upon the weight and distribution of copper". Supplied thickness 0.0040 ±0.0007 in (0.102 ±0.018 mm) (data sheet p.1). Glass style 1080, resin content 74 % (p.2) | rows 0.099 and 0.086 mm from "0.101 minus copper volume", copper fractions 0.25 / 0.90 assumed, range 0.083 to 0.101 | The subtraction is done correctly (checked: 0.101 - 0.75 × 0.018 - 0.10 × 0.018 = 0.0857). **The range is too narrow: it varies the fill only and leaves out Rogers' ±0.018 mm.** Audit arithmetic: inner openings 0.068 to 0.104 mm, outer 0.081 to 0.117 mm. The copper fractions are still assumed. The stackup file's `t_range_mm` should be widened and the impedance corners rerun |
| 6 | Thermal expansion and vias | z expansion 46 ppm/°C (RO4003C) and 50 ppm/°C (RO4450F), -55 to 288 °C; Tg above 280 °C for both; "high reliability plated through-hole" is a feature claim, not a number | 0.20 mm drill in 1.62 mm: aspect 8.1 | The laminate side is good: no glass transition inside any operating or soldering excursion. The via geometry is the weak point, not the material. The earlier fatigue numbers (thermal-prep lane) rest on copper constants that lane marked "recalled, UNVERIFIED" and on a laminate stiffness Rogers does not publish, and there is no required cycle count: UNMEASURED |
| 7 | Moisture | RO4003C 0.06 % (ASTM D570); RO4450F 0.04 % (D24/23) | not stated in the stackup file | Low. A pre-assembly bake still belongs in the fab notes. No limit exists: report only |
| 8 | Outgassing | RO4003C total mass loss 0.06 %, condensable 0.00 %; RO4450F 0.37 %, 0.05 %; RO4450T 0.21 %, 0.01 % (PUB 92-304). Screen: 1.0 % and 0.10 % | RO4003C + RO4450F | RO4003C also has a NASA row (GSC24339, 0.06 / 0.00). RO4450F passes the screen on Rogers' own data only and uses half of the condensable allowance: no independent row. Solder mask and legend ink are not chosen: UNMEASURED |
| 9 | Shelf life | bondply keeps its properties 6 months from shipment, stored 10 to 32 °C, not frozen, not under vacuum (p.1) | not stated | A procurement and lead-time point for the fab notes |
| 10 | Long-term stability | "Prolonged exposure in an oxidative environment may cause changes to the dielectric properties of hydrocarbon based materials. The rate of change increases at higher temperatures" (p.4) | not stated | Not a concern in vacuum; a concern for ground operation and test at high plate temperatures in air. Rogers gives no continuous-use temperature in these files. Tg above 280 °C must not be read as "may run at 125 °C for life": UNMEASURED |
| 11 | Flammability | RO4003C: UL 94 "N/A". RO4450F: V-0 | RO4003C cores are most of the thickness | Matters only if a flammability requirement exists (crewed vehicles, some launch-site rules). None stated. Risk to list, no verdict |
| 12 | Peel strength | RO4003C 1.05 N/mm (1 oz foil, after solder float); RO4450F 0.70 N/mm (35 µm foil, after thermal stress) | all outer pads on RO4450F | See section 1, last point. A core-cap build (R3) puts the pads on RO4003C |
| 13 | Dielectric constant basis | RO4003C: process 3.38 ±0.05, design 3.55 (8 to 40 GHz, falls with thinner cores). RO4450F: 3.52 ±0.05 at 10 GHz, no design value and nothing below 10 GHz in the data sheet | core 3.55 (design), bondply 3.52 (process) | Mixed basis, stated openly in the file, and the 2.5 GHz bondply value is correctly marked UNMEASURED. Acceptable for simulation if the 3.38 sensitivity is carried |

## 3. R1 against space PCB practice

No PCB standard is imposed on this project (OWN-PRD E-7 says no environment requirement exists). The only public space design-rule set the audit could read first-hand is **ECSS-Q-ST-70-12C Rev.1, 30 April 2025** (downloaded from ecss.nl, sha256 `d82ebf2c...`). It is European; a US programme would more likely impose IPC-6012 with its space addendum or a NASA centre specification, which the audit could not read (paid documents). The ECSS text notes that two reinforcement sheets are "also specified for laminates for class 3/A in accordance with IPC-6012 Appendix A".

| ECSS clause | Rule | R1 | Result against this reference |
|---|---|---|---|
| 7.1.3 | "A minimum of two sheets of prepreg shall be used for insulation between two layers" | one sheet in each of the 4 bondply openings | FAIL |
| 7.1.3 | designed insulation distance between layers "should" be at least 0.100 mm (Table 137) | 0.099, 0.086, 0.086, 0.099 mm | FAIL (by 0.001 and 0.014 mm) |
| 7.1.3 | as-manufactured distance "shall" be at least 0.070 mm (projected peak to peak, non-HDI) | nominal 0.086; thin-ply corner about 0.068 before copper roughness | PASS nominal, FAIL at the corner: MARGINAL |
| 7.3.5 | via aspect ratio (designed thickness / drill) "shall be ≤ 7" | 1.62 / 0.20 = 8.1 | FAIL. 0.25 mm drill gives 6.5 |
| 12.4 | RF PCB layer count "should be ≤ 8" | 8 | PASS |
| 12.1, Table 61 | RO 4003 is listed among example RF materials | RO4003C cores | named as a known material; RO4450F is not in the table |
| outgassing | recovered mass loss < 1.0 %, condensable < 0.1 % on the manufactured PCB | laminate and bondply pass on vendor data; mask unknown | UNMEASURED for the finished board |

A secondary source (a fabricator's web page; the standard itself was not read) gives 0.090 mm as the default minimum dielectric in IPC-6012 Class 3 when the drawing does not state one, and says a later revision lowers it. R1's 0.086 mm rows would need the minimum stated on the drawing. Unverified: treat as a question for the fabricator, not a finding.

**What this means.** Single 0.1 mm bondply openings are normal in commercial RF multilayers. Space rule sets ask for two sheets because one sheet gives a single glass layer and no second barrier against a resin void or contamination path between a plane and a trace. R1 trades that margin for keeping the routing. That trade is the owner's to make, with the fabricator and whichever standard the mission imposes; the coordinator's decision D9 made it implicitly ("cheapest, no re-route"). It should be recorded as an open owner decision, not as settled.

## 4. Alternatives R1 should be compared against

Thickness figures marked "audit arithmetic" are sums of Rogers' published thicknesses minus the same fill model the plan lane used. None of the new alternatives has been solved for impedance: UNMEASURED.

| Build | What it is | Two sheets per opening | Keeps RO4003C + RO4450F | Routing impact | Main cost |
|---|---|---|---|---|---|
| **R1** (working) | 3 cores 0.305 / 0.406 / 0.305, 4 single RO4450F plies, foil outers, one press | no | yes | none | fails the three ECSS reference rules; In5 unusable for pairs; pads on bondply |
| R2 (plan lane) | 2 cores 0.406, 6 plies, two press cycles | no (single plies remain next to F.Cu, In2, In5, B.Cu) | yes | none | second press cycle; does not fix the single-sheet point |
| R3 (plan lane) | core-cap: 4 cores, bondply 1 + 2 + 1 between them | no (two single openings) | yes | outer pairs re-routed (plan lane: 101 ohm as routed) | pads on RO4003C (better peel); plane-to-plane bondply in the centre |
| **R4 (new, audit)** | 3 cores 0.203, **two RO4450F plies in every opening**, foil outers, one press. Audit arithmetic: 2 × 0.200 + 2 × 0.187 + 3 × 0.203 = 1.383 mm dielectric, 1.617 mm finished | **yes** | yes | **all pairs re-routed**: outer microstrip sits about 0.200 mm above ground (the plan lane solved 0.203 mm at 101 ohm as routed, 0.209 mm width for 90); In2 needs a wider trace as well | the only all-RO4450F build that meets the two-sheet and 0.100 mm rules; wider pairs may not fit the connector breakouts; fill limit met (2 plies per 0.036 mm copper) |
| **R5 (new, audit)** | 3 cores 0.305, **two RO4450T 0.064 mm plies** in every opening. Audit arithmetic: about 0.126 mm outer, 0.113 mm inner openings, about 1.63 mm finished | yes | **no: RO4450T is not the named bondply** | probably a width trim, possibly none: by straight-line extension of the plan lane's sensitivities the routed pairs land near 94 to 99 ohm (not a solve) | needs an owner waiver of "RO4450F"; RO4450T electrical values not read; lower outgassing than RO4450F on Rogers' table (0.21 / 0.01) |
| R1 + 0.25 mm drill | R1 with larger via drill | no | yes | via pads and clearances re-checked on every via | fixes only the aspect-ratio rule |

Recommended comparison order: R1 (keeps routing, fails the reference rules), R5 (keeps most routing, needs a material waiver), R4 (meets everything named, needs a full re-route).

## 5. Findings for other lanes (contract impact)

| # | Finding | Who must act | What to change |
|---|---|---|---|
| A1 | RO4450F ply tolerance is ±0.018 mm, not ±10 % | stackup | widen `t_range_mm` (inner about 0.068 to 0.104, outer about 0.081 to 0.117) and rerun impedance corners and the thickness worst case |
| A2 | ECSS reference failures (two sheets, 0.100 mm, aspect 7) are recorded nowhere | stackup (fabricator-confirmation list), board (gap list, fab notes), sysml (three open requirement rows with "standard not imposed") | add them as open owner decisions; do not call the construction "final" without that note |
| A3 | "status: final" would describe the rows, not the construction | stackup | keep the `evidence_class` wording "WORKING ... no fabricator has confirmed it" when the status changes |
| A4 | Foil type open (CU4000 or LoPro, +0.009 mm) | stackup, board | name it in the row and the fab notes, or carry both cases |
| A5 | In5 copper fraction assumed 0.25 | stackup | read it from the board; if high, flag Rogers' "plane layers on opposing sides of bondply" item |
| A6 | 0.5 oz inner copper is a hard limit of a single-ply build | board | fab note: inner layers 0.5 oz only |
| A7 | Outer pads on RO4450F (0.70 N/mm) | board (gap list), mechanical lane of the other run | list as a risk for the 40 g connector requirement |
| A8 | Tg is not a continuous-use limit; oxidation note | thermal | do not write "laminate margin 155 K" as a life claim |
| A9 | Via fatigue numbers rest on unverified constants and no cycle requirement | thermal | verdict UNMEASURED; ratio to 370HR allowed |

## 6. Acceptance criteria

`ACCEPTANCE.md` in this directory is the copy of the criteria published to the sibling lanes at 05:18 UTC on 2026-12-27 (sha256 in `SHA256SUMS`).

## 7. Audit of sibling-lane verdicts

See `VERDICT-AUDIT.md` (written after the lanes report).
