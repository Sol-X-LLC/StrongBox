# Edge grips and support posts (design concept; simulation and calculation only)

Nothing here is built or measured. CAD: `grips.py`, `refit_enclosure.py`, `supports.json`, STEP
`T1004625-hub-enclosure-150x140.step`. Screen: `../impact-electronics/grips_study.py` + `grips_study_spec.json` ->
`grips_study.json`. Board SHA-256 `23ebad30...`. Export classification (EAR 9A515 / ITAR) is undetermined and must be
named by a qualified reviewer before any fab or vendor step. None was taken.

## 1. Parts (15 grip positions in 14 clamps, 10 floor posts)

| part | material | geometry |
|---|---|---|
| ledge | 6061, integral with the cold-plate base | contact strip 0.75 to 1.35 mm in from the board edge, 5 mm long; merges into the floor/wall below z = 3.6 |
| pads (2 per grip) | unfilled PEEK film 0.25 mm, bonded | under and over the board edge; the only thing touching the board |
| clamp toe + leaf + root | 17-7PH CH900, one machined part | toe 0.6 x 5 mm; leaf 0.8 mm thick, 4 mm wide, 12.5 mm free, along the edge at z = 18.5 |
| yoke (right edge, y = 114 and 135) | same | one leaf, two toes, screw midway |
| screw | M2 x 6, A286 or Ti, thread insert, vacuum-rated locking | one per clamp, into a seat cut in the wall above the port apertures |
| wall boss | 6061 | 1 mm outward boss at each seat; envelope 208 x 152 x 31.1 mm |
| shim | 17-7 foil, 0.05 mm steps | under the root block, sets preload to 25 N |
| post (10) | unfilled PEEK, 3 mm diameter, floor to board | tip bonded to the board underside with 3M Scotch-Weld 2216 Gray |

Outgassing (screen limit TML <= 1.0 %, CVCM <= 0.10 %): PEEK Victrex 450G TML 0.16 %, CVCM 0.00 %
([Goodfellow, quoting NASA GSFC data; secondary](https://www.goodfellow.com/eu/resources/polyetheretherketone-processing-crystallinity/));
2216 Gray TML 0.77 %, CVCM 0.04 % ([3M data sheet](https://multimedia.3m.com/mws/media/153955O/3m-tm-scotch-weld-tm-epoxy-adhesive-2216-b-a.pdf),
NASA 1124 method). The pad adhesive is not selected. The NASA outgassing database was not reached.

## 2. Preload, tolerance, engagement, thermal expansion (calculated, `grips.sheet()`)

- The ledge is the datum; the leaf only preloads. While the preload exceeds the dynamic force the board stays on the
  ledge, so the dynamic stiffness is the ledge path (calculated 34,800 N/mm), not the leaf (48 N/mm; yoke 161).
- Preload 25 N: leaf deflection 0.52 mm (yoke 0.155), bending stress 732 MPa against CH900 yield of about 1,590 MPa
  (handbook, recalled). Peak simulated 3-sigma support force 17.8 N, so the preload margin is 1.4.
- Contact stress 8.3 MPa on 3 mm2. Toe buckling 334 N.
- Z stack (board +/-0.16, pads 0.05, seat 0.05, toe 0.05, ledge 0.03 mm): preload spread 16 N if fitted unshimmed,
  4 N shimmed to the measured board. **Shimming is required**, or the margin is gone.
- Ledge faces and screw-boss faces are machined in one setup, ledges 0 to +0.05 mm proud.
- Engagement: the contact strip lies wholly on the board (0.75 to 1.35 mm from the edge), so board outline tolerance
  does not change it. Wall against board, -40 to +125 C from 22 C: -0.035 to +0.059 mm. The strip stays on the board.
- Preload change with temperature: -0.3 to +0.5 N.

## 3. Clearances (CAD, `refit_enclosure.json`; no solid interference)

| check | smallest | where |
|---|---|---|
| grip to the 19.4 x 8.5 mm screw-lock overmold | **0.32 mm** | left grip and all right-edge grips |
| grip to port openings | leaf 5.05 mm above the 21 x 10.5 apertures; toes and ledges are inside the wall | right and left walls |
| grip to component envelopes | **0.09 mm** to C8011 courtyard (grip at bottom x = 130); 0.21 mm to R3001; 0.42 mm to J10 | envelope is courtyard x assumed height |
| post to nearest B-side pad | 0.76 mm (J10 and J11 through-hole tails) | posts at (36,130), (102,135) |
| vias under a post | up to 4 (post at (132,36)) | insulating post; tenting not verified |

The overmold check assumes it can seat against the receptacle mouth and is centred 1.65 mm above the board. The
Molex mouth sits 0.43 mm **inside** the board edge, so an overmold that seats fully would overlap the board itself.
That is a board finding (lane PCB-REQUEST.md), not something a grip can fix.

## 4. Vibration screen with compliant grips (simulation; 0.16 g2/Hz, Q = 10, first-mode estimate; 40 g quasi-static z)

Random 3-sigma deflection / Steinberg allowable, point screw supports, grips 10,000 N/mm, posts 3,000 N/mm.
Before = 25 screws + 15 grips; after = the same plus 10 posts.

| case | before, rigid grips | before, compliant | after |
|---|---|---|---|
| nominal, L 6 mm, C 1.75 | 0.91 | 1.03 | 0.39 |
| L 10 mm, C 1.75 | 1.17 | 1.33 | 0.50 |
| L 10 mm, C 2.25 | 1.51 | 1.71 | 0.64 |
| E = 14 GPa, L 10, C 2.25 | 1.95 | 2.18 | **0.96** |
| +10 g per hub, L 10, C 2.25 | 1.93 | 2.04 | 0.66 |
| E = 14 GPa and +10 g, L 10, C 2.25 | 2.47 | 2.61 | 0.98 |

After, nominal: first mode 1,139 Hz; 40 g deflection 0.010 mm (before 0.026); peak support force 15 N.
E = 14 GPa, L 10, C 2.25 across checks: washer screws 0.77; mesh h = 3 mm 0.90, h = 1.25 mm 1.00; grips
35,000 / 3,000 / 1,000 N/mm: 0.96 / 0.97 / 0.99; posts 5,000 N/mm: 0.95.

**Where it does not pass**

| fault or knockdown | ratio |
|---|---|
| posts at 1,000 N/mm (E = 14, L 10, C 2.25) | 1.013 |
| posts debonded or omitted (L 10, C 2.25) | 1.71 |
| grip preload lost, leaf only (L 10, C 2.25) | 3.07 |

The worst case has 0 to 4 % margin, which is inside the mesh and model uncertainty. Call it "screen met on paper",
not margin.

## 5. Constants: what was checked

Checked against [T. Irvine, "Extending Steinberg's Fatigue Analysis of Electronics Equipment", rev C, 2013](https://www.vibrationdata.com/tutorials2/electronic_rd_n.pdf),
which reproduces Steinberg's formula and tables. This is a secondary source; Steinberg's book was not read.

- Z = 0.00022 B / (C h r sqrt(L)), inches; 3-sigma limit for about 20 million reversals.
- C = 1.75 surface-mounted BGA; C = 2.25 surface-mounted leadless **ceramic** chip carrier. A plastic QFN is not in the
  table, so C = 2.25 for the 88-QFN hub is a conservative proxy (assumed).
- r = 1 at board centre.
- **B in the source is the board edge length parallel to the part**, not the support spacing. This project uses the
  median support spacing (18.4 mm), which is stricter. With B = 150 mm every ratio above is about 8 times smaller.
  The project screen was kept. It also means adding a support can raise the ratio by lowering B.
- L is the part length. The fitted 88-QFN hub is 10 mm, so the L 10 rows are the relevant ones, not L 6.

## 6. Not modelled / owed

Vibration and shock test; in-plane (x, y) loading (hand estimate 3.4 N per screw at 40 g for 218 g, grips not
credited); base-plate and lid flexibility and the chassis mounting; contact nonlinearity and rattle; bonded-post
thermal-cycle life (in-plane mismatch loads the bond); rework with bonded posts; 2216 strength above about 80 C;
measured board modulus, flatness and masses (a warped board changes preload); a machining drawing. Post positions are
from a greedy search, not an optimum. Shock: no 100 mph claim.
