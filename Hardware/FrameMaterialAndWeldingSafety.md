# StrongBox Frame — Material, Welding Safety, and Impact Thickness

Date: 2026-12-19
Status: working notes, not a released design. Wall thickness is NOT yet
selected; it depends on impact-survival analysis (see §5).

## 1. Material selection

- Frame material is **304 / 304L stainless steel** (corrected 2026-12-19;
  an earlier "403" mention was a slip — 403 is martensitic, crack-prone
  when welded without preheat/PWHT, and is not a structural-tube grade).
- Reason for 304: **cryogenic temperatures**. 304 is austenitic and
  retains toughness to liquid-nitrogen temperature and below, with no
  ductile-to-brittle transition like carbon steel. Relevant to lunar
  night (~-173 °C) and any cryogenic exposure.
- Prefer **304L** (low carbon) for welded construction to reduce
  sensitization risk in the heat-affected zone.
- Cryo note: 304 can form strain-induced martensite when cold-worked or
  impacted at low temperature, slightly raising magnetic permeability
  and locally affecting toughness. Usually not a design driver unless
  magnetics are nearby; noted for the 100 mph impact case.

## 2. Section size and sourcing

- Target section ~10 cm × 10 cm. **4 in × 4 in tube (101.6 mm) is
  effectively exact**; 6 in × 6 in is an acceptable fallback but heavier.
- Candidate suppliers (checked 2026-12-19, prices indicative, verify live):
  - OnlineMetals: 4" × 0.188" wall 304 welded square tube, custom cut,
    ~$110 for 1 ft, 9.85 lb/ft; 4" × 0.25" wall also listed.
  - Zoro/Grainger: 6" × 6" 304 square tube, 0.18" wall, 6 ft,
    ~$1,231, material certificate included, ASTM A554.
  - McMaster-Carr: wide 304 square/rectangular tube range, fast
    shipping, premium price; useful for spec/CAD confirmation.
  - Metal Supermarkets: 304 square tube cut to size, walk-in stores.
  - Ryerson / Alro / TW Metals: service centers for certified material
    and traceability (MTRs) if flight hardware requires it.
- Mass warning: 4" × 0.188" tube is ~14.7 kg/m; 4" × 0.25" is
  ~19.4 kg/m (13.0 lb/ft); 6" × 0.25" is ~29.7 kg/m (19.94 lb/ft).
  A few metres of section can consume the entire mass budget of a
  27 kg-class vehicle. Section choice and member count/length must be
  reconciled with the mass budget before purchase.

## 3. Welding 304/304L — process notes

- Filler: **308L**.
- Process: TIG preferred for control on tube walls.
- Keep heat input low; control interpass temperature to avoid
  sensitization (chromium carbide precipitation in the HAZ).
- **Back-purge** the inside of the tube with argon to prevent root
  oxidation ("sugaring").
- Clean the metal thoroughly before welding; dedicate brushes/tools to
  stainless to avoid carbon-steel contamination.
- Practice on scrap of the same section/wall before welding flight or
  test-article structure.

## 4. Welding safety

- **Fume hazard: hexavalent chromium (Cr(VI))** in stainless welding
  fume is the principal health risk. Use local exhaust ventilation
  and/or a respirator under the hood; do not rely on general room
  ventilation alone.
- PPE: welding helmet with correct shade, gloves, fire-resistant
  jacket/clothing, eye protection for grinding/cutting.
- Fire: clear flammables from the work area, keep a fire extinguisher
  within reach, fire watch after welding (hot slag/spatter can ignite
  material later).
- Electrical: inspect leads/ground clamp, dry conditions, insulated
  gloves; TIG high-frequency start precautions per machine manual.
- Hot metal: treat all welded parts as hot until verified cool; mark
  or guard cooling workpieces.
- Cutting/grinding: face shield over safety glasses, hearing
  protection, guard in place, watch for stainless work-hardening and
  disc loading.
- Gas cylinders (argon): secure upright, caps on when moving, leak
  check connections; argon is an asphyxiant in confined spaces.
- This section is general guidance, not a substitute for the welder
  manufacturer's instructions, SDS review, or applicable OSHA rules.

## 5. Impact case and wall-thickness question (open)

Design context (2026-12-19): two solid rocket motors fire high in the
descent and slow the vehicle to ~100 mph (44.7 m/s) impact. Frame wall
thickness is to be chosen based on surviving that impact.

First-order numbers (27 kg vehicle, 44.7 m/s):

- Kinetic energy at impact: ~27.0 kJ.
- Average deceleration vs crush/stopping distance:
  - 0.05 m: ~2,037 g, ~539 kN average force
  - 0.10 m: ~1,018 g, ~270 kN
  - 0.20 m: ~509 g, ~135 kN
  - 0.30 m: ~339 g, ~90 kN
- Axial squash load of 4" × 4" 304 tube at 215 MPa yield
  (upper bound; buckling and bending reduce real capacity):
  - 0.125" wall: ~269 kN, 6.72 lb/ft
  - 0.188" wall: ~398 kN, 9.94 lb/ft
  - 0.250" wall: ~520 kN, 13.0 lb/ft
  - 0.375" wall: ~754 kN, 18.86 lb/ft
- 6" × 6" for comparison: 0.188" wall ~606 kN squash, 15.16 lb/ft;
  0.250" wall ~798 kN, 19.94 lb/ft.

Cautions before selecting thickness:

- Squash load is not impact capacity. Corner/edge impact loads the
  section in bending; local buckling, joint/weld strength, and load
  path through the frame will govern.
- Survival criterion (Blaze, 2026-12-19): **the frame bends only
  slightly and doesn't leak too much CO2.** That makes this a
  leak-tightness / limited-permanent-deformation criterion, not just
  no-rupture: weld quality, joint design, and any CO2 containment role
  of the HSS govern alongside section strength. Still to quantify:
  allowable CO2 leak rate (e.g. % inventory per day).
  Quantified by Blaze 2026-12-19: **CO2 pressure ~3-5 psi** (low;
  pressure stress is negligible next to impact stress, and leak
  driving pressure is small) and **"slight" = ~3-10 mm permanent
  bend**, small enough that escaping CO2 could freeze and plug a
  crack leak (dry-ice self-sealing; depends on local temperature —
  CO2 sublimes at -78.5 °C at 1 atm, so lunar-night / shadowed
  conditions favour plugging, warm sunlit conditions may not).
- Regolith compliance provides stopping distance; the 333 ft drop
  case already scoped for sanity-checking the 0.25" 304L HSS section
  and load path should be reconciled with the 100 mph lunar case
  (different gravity, soil, and velocity).
- Next step: define survival criterion and impact attitude cases,
  then hand-calc + FEA (explicit dynamics) per candidate wall
  (0.125 / 0.188 / 0.25 in), including welds and joints, before
  buying material.

## 6. Open items

- [ ] Quantify max CO2 leak rate (bend 3-10 mm and 3-5 psi now specified); test dry-ice crack-plugging assumption at temperature
- [ ] Impact attitude cases (face / edge / corner) and soil model
- [ ] Wall thickness selection (analysis-driven)
- [ ] Member lengths/count and mass reconciliation
- [ ] Certified material (MTR) requirement decision
- [ ] Weld procedure + welder qualification for test article

## 7. CO2 inventory estimate — 14-day mission (2026-12-19)

Mission duration: 14 days (Blaze, 2026-12-19). Estimate is parametric
because greenhouse free volume and canopy area are not yet fixed.

Assumptions: CO2 at ~4 psi gauge (~1.27 atm abs), 20 °C,
density ~2.18 g/L.

- **Initial fill** (pure CO2 at pressure): ~22 g per 10 L of free
  volume; 27 L (27U-class) ~59 g; 50 L ~109 g; 100 L ~218 g.
  If CO2 is only an enrichment fraction of the atmosphere, fill mass
  scales down by that fraction.
- **Plant uptake** (photosynthesis, continuous light):
  - 0.09 m² canopy at 20 µmol/m²/s: ~6.8 g/day, ~96 g / 14 days
  - 0.5 m² canopy at 20 µmol/m²/s: ~38 g/day, ~532 g / 14 days
  - 1.0 m² canopy at 30 µmol/m²/s (aggressive upper bound):
    ~114 g/day, ~1.6 kg / 14 days
- **Leakage dominates if unplugged.** Orifice estimate at 4 psi
  differential: a 0.001 mm² hole leaks ~18 g/day; 0.01 mm²
  ~180 g/day; 0.1 mm² ~1.8 kg/day. No practical inventory covers a
  sustained unplugged crack leak — dry-ice self-sealing, isolation
  valving, or accepting pressure decay must bound this term. Budget
  leakage as a chosen allowance (e.g. 5-10% of inventory/day), not
  as an open-ended makeup flow.

**Maximum practical estimate:** fill (~0.1 kg) + aggressive plant
uptake (~0.5-1.6 kg) + leak allowance at 10% inventory/day
(~0.1-0.2 kg) + margin => **~1-2 kg CO2 for the greenhouse** covers
14 days with generous margin; a single 2.5 lb (1.13 kg) bottle is
adequate for canopy up to ~0.5 m², two bottles for the aggressive
1 m² case. This is separate from the dedicated 2.5 lb thruster
bottle, which is not manifolded with the greenhouse supply.
