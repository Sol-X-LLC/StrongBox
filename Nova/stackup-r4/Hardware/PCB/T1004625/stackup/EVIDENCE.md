# Evidence pack for the stackup lane (brief items 3, 7, 9): vendors, cost, USB3 loss budget, reliability sources

Accessed 2026-12-27 (UTC). Public pages only; no vendor contact, no quote form, no login. Each figure is tagged:
**FETCHED** (read from the page or from the PDF text saved under `out/evidence/dl/`), **SEARCH-SNIPPET** (seen only in a
search-result summary, page itself not read) or **UNVERIFIED-FROM-MEMORY**. Vendor capability figures are self-claims.
Export classification (EAR 9A515 / ITAR) is unresolved and counsel is owed before any fab or vendor step.

## 1. Fab vendors

Shortlist source: `repo/Hardware/PCB/T1004625/fab-rfq/rfq-pack.md` section B: **PNC, Sierra Circuits, AdvancedPCB** (all US).
The file the finish2 brief names (`~/workspace/t1004625-lunar-pcb-20261225/FAB-VENDORS-20261225.md`) does not exist on this
host, so it was not read. JLCPCB is named in `cost-leadtime.md` as off the shortlist (non-US).

| Item | Sierra Circuits | PNC | AdvancedPCB |
|---|---|---|---|
| Source (all FETCHED) | protoexpress.com/pcb/rigid-pcb-manufacturing-capabilities/ and /products/sierra-standard-product/ | pnconline.com/ , /pcb-fabrication-capabilities , /pcb-manufacturing-tolerances | advancedpcb.com/en-us/resources/pcb-capabilities-and-expanded-capabilities |
| High-Tg FR-4 | "Isola 370HR" listed in all three tiers; "Isola FR408 HR" in the standard tier | "Isola 370HR (High-Tg 180°C)" as the standard production substrate | not named on the page |
| Mid/low loss | "Panasonic Megtron" (grade not given); I-Speed not listed | "MEGTRON6" listed | not named |
| Rogers | "Rogers RO3000, RO4000, 5000, and 6000 Series" (4003C / 4450F not named individually) | "Rogers" listed | not named on this page; a separate promo is Rogers 4350 2-layer only |
| Polyimide | "Arlon 85NT" (advanced tier) | "Polyimide" listed | not named |
| Hybrid builds | Standard tier "No"; advanced and micro tiers "Yes" | "Metal Core/Hybrid PC Boards" listed | not stated |
| Shengyi S1000-2M, ITEQ IT-180A | not listed | not listed | not listed |
| Min trace / space | 4 / 4 mil standard, 3 / 3 advanced, 2 / 2 micro | 3 / 3 mil (capabilities page); min outer line 5 mil standard, 3 mil advanced (tolerances page) | inner 1/2 oz 3.5 / 3.5 mil standard, 2.5 / 2.5 advanced; outer 1 oz 5.5 / 5.5 standard, 4 / 4 advanced |
| Min mechanical drill | 5.9 mil (0.150 mm) | 6 mil standard, 4 mil advanced | 5.9 mil standard, 5 mil advanced |
| Annular ring | 4 mil standard, 3 advanced, 2 micro; the "Sierra standard product" page says 0.006" | not stated | not stated (min pad 15 mil standard, 10 advanced) |
| Max PTH aspect ratio | 10:1 (micro tier up to 20:1) | 12:1 standard (30:1 advanced) | 10:1 standard, 12:1 advanced, 14:1 development |
| Thickness tolerance | ±10 % | ±10 % standard, ±5 % advanced | ±10 % standard, ±7 % advanced, ±5 % development |
| Impedance tolerance | ±10 % standard, ±5 % advanced | ±10 % standard, ±5 % advanced | ±10 % standard, ±5 % advanced |
| Published 8-layer 1.6 mm stackup with prepreg styles | not found (page says impedance tables exist for 8 layers; not in the fetched text) | not found | not found |

Reading for this board (0.2 mm drill, 1.6 mm, 8:1 aspect, 0.11 mm / 4.3 mil minimum track): inside every vendor's
published drill and aspect-ratio limits; the 0.11 mm inner track is at Sierra's standard 4 mil limit and inside
AdvancedPCB's standard inner limit. Isola 370HR is the only high-Tg FR-4 named by two of the three (Sierra, PNC).
No vendor page publishes glass styles or pressed prepreg thicknesses, so construction is UNMEASURED against vendor
stock until a fabricator proposes a stackup.

## 2. Cost (ESTIMATE, not a quote)

Board outline from the board file Edge.Cuts (`gr_rect`, sha256 23ebad30...): **150 x 140 mm = 210 cm2 (32.6 sq in)**.
`fab-rfq/cost-leadtime.md` currently assumes **nothing** for the all-Rogers board: every cost cell is UNMEASURED
("No public price was found for this construction").

Public figures found (all FETCHED; all from one offshore fabricator's blog, FOB Shenzhen, so they are a price *ratio*
source, not a US AS9100 price):

| Source | Figure |
|---|---|
| atlaspcb.com/blog/multilayer-pcb-cost-breakdown-2026 (2026-07-15) | 8-layer FR-4, ENIG: $0.18-0.35 per cm2 at 5-10 pcs; $0.060-0.100 per cm2 at 500 pcs. 100 x 80 mm 8-layer: $28-35 at 1-5 pcs, $18-22 at 10, $7-9 at 100 |
| same | High-Tg (Tg 180) +20-30 % over Tg 150 FR-4; impedance ±10 % +5-10 %; ±5 % a further +10-15 %; tight tolerance on Rogers +100-200 % |
| same | Per affected layer: Megtron 4 +60-80 %, Megtron 6 +100-150 %, RO4350B +300-500 %. 8-layer with Rogers on 2 layers: +80-120 % over all-FR-4. 10-layer all-Rogers: +350-500 % |
| atlaspcb.com/blog/rf-pcb-cost-breakdown-rogers-ptfe-hybrid-pricing (2026-06-17) | Laminate per 18 x 24 in panel: FR-4 $15-25, RO4350B $250-400. Multiples vs FR-4: pure Rogers 4-layer 8.0x, all-Rogers 6-layer 10-12x, hybrid 6-layer 5-6x |
| atlaspcb.com/blog/rf-pcb-cost-breakdown-rogers-high-frequency-laminate-pricing (2026-06-24) | RO4350B panel $180-280 (7-12x FR-4 Tg170) |
| advancedpcb.com/en-us/99-each-rf-special (shortlisted US vendor) | $99 each, min 3, Rogers 4350 0.031", **2 layers only**, max 25 sq in, no controlled impedance. Shows US Rogers pricing level for the simplest case only |
| advancedpcb.com $66 special (SEARCH-SNIPPET) | 4-layer FR-4 up to 30 sq in, $66 each, min 4. No 6- or 8-layer public price |

No public price exists for an 8-layer all-RO4003C/RO4450F board, and no US price for an 8-layer high-Tg board of this
size. RO4003C and RO4450F prices are not published separately; the RO4350B figures are used as the nearest proxy
(assumption). The offshore-to-US-AS9100 multiplier is an assumption (3-8x), not sourced.

**Estimate, per bare board, 150 x 140 mm, 8 layers, 1.6 mm, ENIG, ±10 % impedance:**

| Build | Qty 5-10 (offshore basis) | Qty 100 (offshore basis) | Reasoning |
|---|---|---|---|
| High-Tg FR-4 (370HR class) | $50-110 | $18-35 | 210 cm2 x $0.18-0.35, x1.25 high-Tg, x1.08 impedance; qty 100 scaled from the 100 x 80 mm table ($7-9 for 80 cm2 = $0.09-0.11 per cm2) x 210 x 1.35 |
| Hybrid (Rogers outer 2 dielectrics, FR-4 inside) | $90-240 | $35-80 | +80-120 % over all-FR-4 |
| All-Rogers RO4003C/RO4450F | $230-660 | $80-210 | +350-500 % (10-layer all-Rogers figure) to 10-12x (6-layer figure) |

Order of magnitude: all-Rogers costs roughly **4.5x to 12x** the high-Tg FR-4 board; the saving from leaving Rogers is
of the order of **$200-500 per board at qty 5-10 and $60-180 at qty 100** on the offshore basis. At a US
AS9100/ITAR-registered fabricator, expect each absolute figure to be several times higher (assumed 3-8x, so high-Tg
FR-4 prototypes in the low hundreds of dollars each and all-Rogers in the low thousands); the ratio is the more
trustworthy number. NRE, coupons, Class 3 and test adders are not included. Label: ESTIMATE; RFQ needed for a real number.

## 3. USB 3.x Gen 1 (5 Gbps) loss budget

| Source | Figure |
|---|---|
| Glenair application note AN0001, section 4.2, citing USB-IF "USB 3.1 Channel Loss Budgets" (FETCHED, text in `dl/glenair.txt`) | Link budget "-20dB max at 2.5GHz for USB 3.1 Gen 1". Original (2008) split: "a 10dB allowance for PCB routing on the host side (... typically 10 inches maximum trace length), 7.5dB for the cable assembly (... typically 3meters of cable) and 2.5dB allocation for the PCB routing on the device side (... 2 to 3 inch trace length)" |
| Intel, H. Heck, "SuperSpeed USB Design Guidelines" (SSUSB DevCon; FETCHED, `dl/heck.txt`) | "Insertion loss: 6dB to 20dB"; "Cable loss: -7.5dB (Spec max)"; "Loss from common mode choke (CMC) + ESD Diode reduces max route length by ~1”" |
| TI SLLA656 (Nov 2024), Table 2-1 "Example FR4 Trace Loss At 5GBps" (FETCHED) | 1 in 0.5 dB, 2 in 1.0 dB, 4 in 2.0 dB, 6 in 2.9 dB, 12 in 5.9 dB at 2.5 GHz: about **0.5 dB per inch on FR-4** |
| Infineon AN91378 (HX3 hub hardware guidelines) p.16 (SEARCH-SNIPPET, PDF not read) | SuperSpeed lines "up to 11 inch"; HX3 tested driving 4.5 to 11 in on standard 4-layer FR4 |
| USB 3.2 specification section 6 (the primary source) | not fetched: UNVERIFIED. The 10 / 7.5 / 2.5 dB split above is from the secondary source |
| NVIDIA Jetson AGX Orin Design Guide DG-10653-001, USB 3.2 routing table | not retrieved (download gated / mouser copy timed out): UNMEASURED. A forum post reports the Orin NX guide v1.3 asks 85 ohm differential for USB 3.2, not 90 (SEARCH-SNIPPET, user report); check the AGX Orin table before freezing 90 ohm on the Orin-facing pairs |

Reading: the tightest allocation is the device side, 2.5 dB at 2.5 GHz. At 0.5 dB per inch, standard FR-4 gives about
5 inches (127 mm) of trace inside 2.5 dB before vias, ESD parts and AC capacitors; the host side (10 dB) gives about
20 inches. Tens of mm of trace on FR-4 costs roughly 0.2-1 dB. On this evidence Rogers is not needed for loss.

## 4. Reliability sources

**Plated-through-hole fatigue model (IPC-TR-579, Sept 1988, Engelmaier).**
- Fatigue-life equation, FETCHED from Brillhart, Hu, Teng, "Experimental and Numerical Assessment of Plated Via Reliability"
  (IPC technical paper S12-3, 2002; `dl/brillhart.txt`; glyph order was scrambled in extraction, constants are legible) and
  consistent with the Wikipedia "Physics of failure" rendering:
  `Nf^-0.6 * Df^0.75 + 0.9 * (Su/ECu) * [exp(Df)/0.36]^(0.1785*log10(1e5/Nf)) = delta_eps`
  with Df = copper ductility (fracture strain), Su = ultimate tensile strength, ECu = Young's modulus, solved iteratively for Nf.
  The paper adds: "life prediction between 50 to 200% is reasonable".
- Method, FETCHED from DfR Solutions, G. Sharon, "Temperature Cycling and Fatigue in Electronics" (`dl/dfr.txt`): three steps
  (barrel stress, strain range, iterative life); "perfectly elastic deformation when below yield strength ... and a linear
  stress-strain relationship"; effective strain uses "quality index (KQ~0 to 10) and strain distribution factor (Kd~2.5-5.0)";
  validity range: "200,000 PTHs ... 1986 to 1988 with hole diameters ranging from 250 µm to 500 µm, board thicknesses from
  0.75 mm to 2.25 mm and plating thicknesses from 20 µm to 32 µm". **A 0.2 mm drill is below the validated 0.25 mm lower bound.**
- Stress and strain equations (the paper's Equations 8-10 are images, not extractable): UNVERIFIED-FROM-MEMORY:
  `sigma = (aE - aCu)*dT*AE*EE*ECu / (AE*EE + ACu*ECu)` for sigma <= Sy;
  `sigma = [(aE - aCu)*dT + Sy*(ECu - E'Cu)/(ECu*E'Cu)] * AE*EE*E'Cu / (AE*EE + ACu*E'Cu)` for sigma > Sy;
  `AE = pi/4*[(h+d)^2 - d^2]`, `ACu = pi/4*[d^2 - (d-2t)^2]`;
  `d_eps = sigma/ECu` (elastic) or `Sy/ECu + (sigma - Sy)/E'Cu` (plastic); `d_eps_eff = d_eps * Kd * (10/KQ)`.
- Copper properties used in published models (FETCHED): Brillhart: E 124 GPa, CTE 17 ppm/C, yield 0.25 GPa, tangent modulus
  1.17 GPa; FR-4 z-CTE 70 ppm/C below 140 C and 300 above. MDPI Materials 10(4):382 (2017): E 130 GPa, CTE 17 ppm/C,
  yield 280 MPa. Typical Df 0.15-0.30 and Su 280-345 MPa for acid copper: UNVERIFIED-FROM-MEMORY.

**Published PTH cycling data (FETCHED).**
- Knadle and Jadhav, "Proof is in the PTH", IEEE ECTC 2005 (`dl/proofpth.txt`): life curves for 0.010" vias in 0.120" boards
  (12:1), CITC 23 C to T(high); a low-loss resin lasted "only one or two hundred cycles tested at 23 to 150C"; up to "8x"
  difference in cycles to fail between three acid-copper chemistries at the same 0.8 mil thickness; above Tg "laminate Z-axis
  CTE approaches 200-400 ppm/C, compared to 15 ppm/C for copper"; assembly reflows are "by far the most" damaging exposure.
  Numbers are read from log-scale figures, so no table value for -40/+125 C is quoted here.
- MDPI Materials 10(4):382: FR-4, 1.5 mm, 6 layers, 0.05 mm plating, -60 to +100 C, hole diameters 0.5-1.5 mm: first damage
  near 500 cycles, experimental Nf 494-794 (10 % resistance rise). Larger holes than this board.
- No fetched source gives measured cycles for 0.2 mm drill, 1.6 mm, high-Tg FR-4, -40/+125 C: UNMEASURED; needs coupons
  (IPC-TM-650 2.6.7.2 thermal shock or 2.6.26 IST; method numbers UNVERIFIED-FROM-MEMORY).

**Space PCB requirements: ECSS-Q-ST-70-60C Rev.1 DIR1 (30 Oct 2024; FETCHED, `dl/ecss7060.txt`).**
- Clause 5.1: PCBs are qualified "for a maximum operational temperature of 85 °C"; Q9 on 5.1b: "operational use ... below
  -55 °C and/or above +85 °C ... is subject to project specific qualification". **+125 C operation is outside generic ECSS qualification.**
- Clause 9.8.4 thermal cycling: rate not above 10 C/min, dwell at least 15 min, minimum between -55 and -70 C, maximum
  between +130 and +145 C, range at least 200 C, 200 cycles (HDI variant: -55/+100 C, 500 cycles).
- Clause 9.4.7 outgassing per ECSS-Q-ST-70-02: RML <= 1 %, CVCM <= 0.1 %.
- Clause 9.4.8: Td by TGA (IPC-TM-650 2.4.24.6), T288 by TMA (2.4.24.1), Tg by DSC (2.4.25c), z-CTE by TMA (2.4.24c).
- Qualified technology lists in the document are polyimide (rigid, rigid-flex, sequential); epoxy is treated as a
  separate, segregated material family. A minimum Tg number was not found in the text searched.

**NASA.** Outgassing screen (GSFC outgassing database user guide, FETCHED): "maximum total mass loss (TML) of 1.0 percent and
maximum collected volatile condensable material (CVCM) of 0.10 percent", ASTM E595, 125 C, 24 h, vacuum. NASA workmanship
page (FETCHED) lists IPC-6012 with the "Space and Military Avionics Applications Addendum to IPC-6012D" and NASA-STD-8739.1/.4/.5/.6.
NASA note that most flight laminates are polyimide-glass and epoxy laminates have Tg 150-170 C, z-CTE 50-70 ppm/C: SEARCH-SNIPPET.
Database entries for RO4003C, RO4450F, 370HR, FR408HR: not retrieved (database records did not load): UNMEASURED here.

**Solder mask.** Taiyo PSR-4100WL (HD) datasheet (OSH Park copy, FETCHED, `dl/psr4100.txt`): outgassing "TML = 0.87%",
"CVCM = 0.03%" against the NASA 1 % / 0.10 % limits. That is a white legend/mask ink, not the PSR-4000 green masks; no
PSR-4000 TML/CVCM, Tg or CTE was retrieved (Taiyo PDF did not return its text): UNMEASURED. Taiyo PSR-4000 HT1 Tg
150-155 C and IJSR-4000 JM03G TML 1.08 % / CVCM 0.10 % (a marginal fail on TML): SEARCH-SNIPPET.

**ENIG.** IPC-4552 thickness: nickel 3-6 um, gold minimum 1.58 uin (0.04 um) with a 3.94 uin maximum in Rev A: SEARCH-SNIPPET
(sources disagree by revision; read IPC-4552B before specifying). No temperature limit for ENIG was found; ENIG behaviour
over -40/+125 C cycling (nickel brittleness, black pad) is UNMEASURED here.

**Lunar environment.** Diviner (LRO): equatorial surface about 387-400 K at noon (about +114 to +127 C) and about 95-100 K
before sunrise (about -178 to -173 C); permanently shadowed polar regions near -246 C; lunar night about 354 hours:
SEARCH-SNIPPET (diviner.ucla.edu/science, science.nasa.gov). The -40 C lower design limit therefore assumes survival
heating or an enclosure through lunar night; an unheated board would go far below any laminate qualification range here.

## Gaps
- USB 3.2 spec section 6 and the Jetson AGX Orin design guide USB table were not read first-hand.
- TR-579 stress equations are from memory; buy/read IPC-TR-579 or verify against the Sherlock theory manual before quoting a life number.
- No US price point for any 8-layer build; no public RO4003C/RO4450F multilayer price anywhere.
- NASA outgassing database values for the laminates, PSR-4000 mask data and ENIG temperature data not retrieved.
- FAB-VENDORS-20261225.md missing on this host.
