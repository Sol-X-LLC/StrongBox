# T1004625 RFQ pack: BUDGETARY / DFM request (DRAFT, NOT SENT)

**Internal cover notes (delete everything above "RFQ TEXT" before sending)**

- Do not send until Barklee approves. No vendor has been contacted.
- Do the export classification (section A) first.
- Send only the text under **RFQ TEXT**, after filling the [BARKLEE: ...] fields.
- All web sources accessed 2026-12-26. Branch data: `Xmas-Token-Maxxing` at 5a7036b.
- Branch discrepancies to resolve: (1) stackup total 1.600 mm (generator, D4 0.202) vs 1.602 mm (lane-c, D4 0.204); (2) branch docs specify 90 ohm +-10 %, while this RFQ requires +-5 %; (3) as-routed geometry misses 90 ohm; (4) outline is 60 x 45 mm on branch, about 120 x 90 mm per dispatch brief (unverified), 150 x 140 mm in an unmerged design study; (5) that study's geometry file says 0.14/0.11 mm while its progress log last says 0.15/0.127 mm, so it is not settled.
- **PROPOSED** means a buyer criterion that was not verified against the standard's own text (IPC texts are paywalled).

## A. Export control (read before sharing)
- **EAR/ITAR classification of this design is UNDETERMINED.** Classify it (jurisdiction first: ITAR USML, including a Category XV spacecraft review; then EAR ECCN, including a 9x515 review) before sharing any technical data with a non-US person or entity. Neither category has been verified against the regulation text.
- Releasing technical data to a foreign person inside the US counts as an export: ITAR 22 CFR 120.50 (https://www.law.cornell.edu/cfr/text/22/120.50); EAR 15 CFR 734.13 (https://www.law.cornell.edu/cfr/text/15/734.13).
- **The repository is already PUBLIC.** EAR treats technology made public without restriction as "published" and outside the EAR (15 CFR 734.7, https://www.law.cornell.edu/cfr/text/15/734.7). That does not settle ITAR jurisdiction or classify unpublished data such as future fab files. Include the public posting in the classification review.

## B. Vendor shortlist (reused; no new vendor search)
Vendor self-claims from one web fetch each. None is verified against a certificate registry. Confirm all in the responses.

| Vendor | AS9100D | ITAR | BGA/QFN X-ray | Rogers | Impedance | E595 | Source |
|---|---|---|---|---|---|---|---|
| PNC | claimed | "ITAR registered" claimed | "automated X-ray testing" under BGA; QFN not stated | Rogers laminates claimed | not stated on page | not stated | https://www.pnconline.com/ |
| Sierra Circuits | claimed | claimed | "BGA X-ray"; QFN not stated on this page | not stated on this page | "+-5%" claimed (general, not this stackup) | not stated | https://www.protoexpress.com/industries/military-grade-pcb/ |
| AdvancedPCB | claimed (assembly page) | "ITAR Registered" | "3D BGA X-ray"; QFN not stated | not stated on pages fetched | standard +-10%; advanced about +-5 to 8%; some development tables below +-5% | not stated | https://advancedpcb.com/en-us/solutions/pcb-assembly/ and https://advancedpcb.com/en-us/resources/pcb-capabilities-and-expanded-capabilities |

---

# RFQ TEXT

**Subject:** Budgetary / DFM quote request: T1004625 camera hub PCB, 8-layer Rogers, fab and assembly, qty 5 / 10 / 25

**From:** [BARKLEE: NAME] | [BARKLEE: ORGANIZATION] | [BARKLEE: EMAIL / PHONE]
**Ship to:** [BARKLEE: DELIVERY ADDRESS]
**Reply by:** [BARKLEE: DATE]

## 1. Status of this design (please read)
The design is **preliminary and not fab-ready**. This is a request for a **budgetary price and DFM feedback only**, not a purchase order and not authority to build.
- **Gerbers, drill files and ODB++/IPC-2581 are not yet available.**
- The routed geometry does not meet the 90 ohm target.
- Board outline and component set are changing.

Files still owed to you before a firm quote:
1. Gerber X2, or ODB++, or IPC-2581
2. Excellon drill files (PTH and NPTH; blind/back-drill definition if used)
3. IPC-D-356 netlist
4. Fabrication drawing, frozen stackup and impedance table, coupon definition
5. Frozen BOM with manufacturer part numbers and approved alternates
6. Centroid / pick-and-place file, paste layers, assembly drawings (top and bottom)
7. Board STEP model
8. Conformal coating masking / keep-out drawing
9. Electrical test and programming requirements
10. ERC/DRC-clean design release

## 2. Board summary (planning values)
- 8 layers, 1.600 mm nominal, Rogers RO4003C cores with RO4450F bondply.
- Outline: **not frozen.** Plan on about 120 x 90 mm and tell us how price changes up to 150 x 140 mm.
- Fine-pitch and hidden joints: two USB 3 hub ICs (planned 88-pin QFN, 10 x 10 mm), eight WQFN-30 USB-C mux devices, other QFN/BGA-class parts to be confirmed.
- USB 3 (5 Gbps) differential pairs, 90 ohm.

## 3. Baseline stackup (please confirm or propose changes)

| Layer | Material | Thickness (mm) | Use |
|---|---|---|---|
| L1 | Cu | 0.035 | Signal, components |
| D1 | RO4003C core | 0.203 | |
| L2 | Cu | 0.018 | GND |
| D2 | RO4450F x1 | 0.102 | |
| L3 | Cu | 0.018 | Signal (stripline) |
| D3 | RO4003C core | 0.305 | |
| L4 | Cu | 0.018 | GND |
| D4 | RO4450F x2 | 0.202 (see note) | |
| L5 | Cu | 0.018 | Power |
| D5 | RO4003C core | 0.305 | |
| L6 | Cu | 0.018 | Low-speed signal |
| D6 | RO4450F x1 | 0.102 | |
| L7 | Cu | 0.018 | GND |
| D7 | RO4003C core | 0.203 | |
| L8 | Cu | 0.035 | Signal, components |

- Total: dielectric 1.422 + copper 0.178 = **1.600 mm**, excluding solder mask.
- Note: our design notes also table D4 as 0.204 mm, which gives **1.602 mm**. State the pressed thickness you will deliver, its tolerance, and whether it includes plating and mask.
- Design Dk: RO4003C 3.55, RO4450F 3.52.

**Alternative for your review (not the baseline, not released):** an unmerged design study solved a different, foil-laminated 1.600 mm stackup: 0.035 Cu / 0.102 RO4450F / 0.018 / 0.305 RO4003C / 0.018 / 0.101 RO4450F / 0.018 / 0.406 RO4003C / 0.018 / 0.101 RO4450F / 0.018 / 0.305 RO4003C / 0.018 / 0.102 RO4450F / 0.035. Outer pairs there are 0.14 mm wide with 0.11 mm gap (simulated 90.1 to 91.1 ohm; unmeasured). Please state whether you can build foil-laminated outers on RO4450F, and the cost difference.

## 4. Controlled impedance
- **Requirement: 90 ohm differential +-5 % (85.5 to 94.5 ohm)**, verified by TDR on a coupon on every production panel, with the report shipped with the lot.
- State whether you can guarantee +-5 % on this stackup. If not, **quote +-7 % and +-10 % alternatives** and state the price difference.
- You may propose trace width/gap changes from your field solver; we must approve them in writing before fabrication.
- Coupon to represent each impedance layer used (L1, L3, L8), with the same mask and finish as the board.
- Current geometry is **not** compliant: routed 0.28 mm width / 0.27 mm gap simulates at 108.8 ohm bare / 103.8 ohm masked. The candidate 0.28 / 0.17 simulates at 94.6 ohm masked, also just outside +-5 %. All values are simulations.

## 5. Quality class and standards
Quote **Option 1** and **Option 2** separately.
- **Option 1:** IPC-6012 Class 3 (current revision, state it); IPC-A-600 Class 3; J-STD-001 Class 3; IPC-A-610 Class 3.
- **Option 2:** Option 1 plus the space and military avionics addenda: **IPC-6012FS** (February 2024, addendum to IPC-6012F, supersedes 6012ES: https://www.ipc.org/TOC/IPC-6012FS_TOC.pdf) and the J-STD-001 space addendum (state revision; NASA lists J-STD-001FS: https://sma.nasa.gov/sma-disciplines/workmanship).
- On "Class 3A": IPC-6012C defines space/military avionics deviations in its Appendix A, "commonly referred to as Class 3/A" (section 1.3.1.2; TOC preview https://www.electronics.org/TOC/IPC-6012C.pdf). For later revisions those requirements are in the separate addendum (DS, ES, now FS). If you quote "3A", name the document and revision you mean.
- State whether you consider IPC-6018 (high-frequency boards) applicable to any part of this build.
- Certifications: state AS9100D and ITAR registration status and attach current certificates.

## 6. Surface finish and solder
- Preferred: **ENEPIG** or **ENIG**. Quote both.
- Alternative: SnPb finish/assembly. Tin whisker rationale: NASA advises avoiding pure tin and treats tin-lead with at least 3 % Pb as generally acceptable (https://nepp.nasa.gov/whisker/background/index.htm). State planarity suitability for fine-pitch QFN if proposing SnPb HASL.
- No pure-tin finishes (boards, component terminations, hardware) without written disclosure and approval. State your plating verification method.
- State solder alloy (Sn63Pb37 or lead-free) and price for each.

## 7. Inspection and X-ray acceptance
- 100 % AOI; **100 % X-ray of every BGA and QFN/bottom-terminated part on every board**, with images saved by serial number and reference designator.
- **PROPOSED criteria (confirm or propose your standard with clause and revision):**
  - BGA balls: reject if total void area exceeds 25 % of the ball's X-ray image area. No bridging, opens or head-in-pillow.
  - QFN/BTC centre pad: reject if total voiding exceeds 50 % of the wettable pad area; report measured percentage. Also quote a 25 % limit as an option. Perimeter lands: wetted, no bridging.
- Basis, for transparency: an industry presentation quotes J-STD-001's then-current BGA limit as 25 % and proposes 30 % (https://www.electronics.org/system/files/technical_resource/E2%26S15_02.pdf). A 50 % centre-pad limit was a proposal not yet voted on (https://circuitsassembly.com/ca/features-itemid-fix/415-test-and-inspection/31866-test-and-inspection-bernard-1909.html). IPC-7095 (BGA) and IPC-7093 (BTC) text was not reviewed.
- Ionic cleanliness and residue control per your J-STD-001 objective evidence; state method and limits (**PROPOSED:** ROSE alone is not sufficient evidence).

## 8. Low-outgassing materials, mask and coating
- Screening requirement for every non-metallic material you add (mask, legend, coating, staking, underfill, adhesives, labels, thermal pads): **ASTM E595 TML <= 1.0 % and CVCM <= 0.10 %**. These are the usual low-outgassing screening levels, tested at 125 C for 24 h (Rogers document citing ASTM E595: https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/properties---detailed-characteristics/low-outgassing-characteristics-of-rogers-laminates-approved-for-spacecraft-applications.pdf). NASA data search: https://etd.gsfc.nasa.gov/capabilities/outgassing-database/
- Solder mask: propose a low-outgas LPI mask; give product name and E595 data.
- Conformal coating: propose product(s) with E595 data (NASA database entry or test report), thickness, cure and rework method. No coating is pre-selected.
- Coating masking: all connector mating areas, test points, mounting/thermal interfaces per drawing (owed).

## 9. Quantities and response fields
Quote **5, 10 and 25** assembled boards. For each quantity and option, fill in:

| Field | 5 | 10 | 25 |
|---|---|---|---|
| Bare board unit price | | | |
| Assembly unit price (labour) | | | |
| Parts (turnkey) per board; also quote consigned | | | |
| Fabrication NRE / tooling | | | |
| Assembly NRE / programming | | | |
| Stencil(s) | | | |
| TDR coupon and report | | | |
| X-ray (per board) and images | | | |
| Microsection and report | | | |
| Conformal coat (per board) and coating NRE | | | |
| Class 3 to addendum (Option 2) adder | | | |
| +-5 % adder; +-7 % and +-10 % prices | | | |
| ENEPIG / ENIG / SnPb difference | | | |
| Fab lead time; assembly lead time; material lead time (RO4003C, RO4450F) | | | |

Also give: next price breaks, minimum lot charge, expedite options, quote validity, payment terms, attrition quantities for consigned parts.

## 10. Required deliverables with each lot
1. Certificate of Conformance naming standards, class and revisions
2. TDR impedance report (per panel/coupon)
3. Microsection report with images (keep coupons/mounts)
4. X-ray images and results by serial number
5. Lot traceability: laminate, bondply, mask, finish, solder, coating and component date/lot codes, tied to board serials
6. Material certifications and E595 data for added materials
7. Electrical test report (bare board and any agreed assembly test)
8. Nonconformance and rework record; no repair without written approval

## 11. Questions for your DFM reply
- Can you build the baseline stackup with RO4450F in stock? Suggested changes?
- USB pairs that change layers need back-drill or blind vias (residual stub <= 0.5 mm, PROPOSED). Price impact?
- Via fill/cap for QFN thermal pads and any via-in-pad?
- Your counterfeit-part control process for turnkey procurement?
- Will any part of fabrication, assembly, test or data handling be done outside the US or by non-US persons? (Must be "no" unless classification allows it.)
