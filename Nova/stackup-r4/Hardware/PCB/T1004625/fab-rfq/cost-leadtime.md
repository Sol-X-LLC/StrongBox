# T1004625 budgetary cost and lead time: ESTIMATE - RFQ required

> 2026-12-27: U1/U2 are now CYUSB3314-88LTXS (88-QFN, -40..+105 C ambient, AEC-Q100 Automotive-S, Infineon datasheet 002-11899 Rev *E; same LT88B land, pin-by-pin and pin-strap comparison against 001-73643 Rev *W shows no difference). Text below that names -88LTXI or a +85 C hub limit is the earlier reading, kept as a dated record. Stock for the new code: `bom-stock.csv`. No supplier was contacted.

No quote has been requested. **No public price was found for this construction** (8-layer RO4003C/RO4450F, controlled impedance, Class 3, US AS9100D/ITAR assembly), so those cells are UNMEASURED. No totals are computed. Sources accessed 2026-12-26.

## ESTIMATE - RFQ required

| Cost item | Qty 5 | Qty 10 | Qty 25 | Why |
|---|---|---|---|---|
| Bare board fabrication | UNMEASURED | UNMEASURED | UNMEASURED | No public price for this stackup; outline not frozen |
| Assembly labour | UNMEASURED | UNMEASURED | UNMEASURED | Joint and part counts not frozen; shortlist pages publish no prices |
| Components | UNMEASURED | UNMEASURED | UNMEASURED | No full roll-up: many lines are SPEC-TBD or quote-only; per-part prices are in bom-sourcing.md |
| Fab NRE / tooling | UNMEASURED | UNMEASURED | UNMEASURED | Quote-only |
| Assembly NRE / programming | UNMEASURED | UNMEASURED | UNMEASURED | Quote-only |
| Stencil | UNMEASURED | UNMEASURED | UNMEASURED | Reference R1 is a different class of supplier |
| TDR coupon and report | UNMEASURED | UNMEASURED | UNMEASURED | No public figure found |
| BGA/QFN X-ray with images | UNMEASURED | UNMEASURED | UNMEASURED | Reference R2 is a different class of service |
| Microsection and report | UNMEASURED | UNMEASURED | UNMEASURED | Reference R4 is not a PCB acceptance service |
| Conformal coat | UNMEASURED | UNMEASURED | UNMEASURED | Reference R3 is acrylic with no E595 evidence |
| Class 3 addendum / +-5 % adders | UNMEASURED | UNMEASURED | UNMEASURED | Quote-only |
| Fab lead time | UNMEASURED | UNMEASURED | UNMEASURED | Material stock unknown |
| Assembly lead time | UNMEASURED | UNMEASURED | UNMEASURED | Part lead times partly known (below); camera and several lines unknown |
| RO4003C / RO4450F material lead time | UNMEASURED | UNMEASURED | UNMEASURED | Not published |

## Component schedule risks (sourced in bom-sourcing.md, 2026-12-26; point-in-time)
| Part | Per board | DigiKey stock | DigiKey date / lead time | Elsewhere |
|---|---|---|---|---|
| CYUSB3314-88LTXI | 2 | 0 | 168 expected 2027-03-16; 26 wk | Avnet 1176, Rochester 452 (via aggregator) |
| TPS25940LQRVCRQ1 (latch-off eFuse) | 2 | 0 | 2027-07-08; 26 wk | auto-retry variant: DigiKey 13,396 |
| TPS62813QWRWYRQ1 | 4 | 0 | 2027-07-08; 26 wk | LCSC 2,986 at a higher price |
| TPS2553QDBVRQ1 | 6 | 0 | 2027-01-04; 26 wk | LCSC 5,726 |
| M80-5102042 (J10) | 1 | 0 | 8 expected 2027-02-02; 20 wk | Newark 0 (via aggregator) |

## Public reference figures (NOT estimates for this board; do not add into a budget as if quoted)
JLCPCB is a non-US supplier and is not on the shortlist. Its figures are context only. Do not send it design data (classification undetermined).

| Ref | Figure (USD unless noted) | Applies to | Source and page date |
|---|---|---|---|
| R1 | Stencil fee: Economic 1.53; Standard 8.21 single-side, 16.42 double-side. Setup: Economic 8.18; Standard 25.56 single, 51.12 double | JLCPCB PCBA service tiers | https://jlcpcb.com/help/article/pcb-assembly-price (updated 2026-10-22) |
| R2 | X-ray per component: 1.64 (1-10 pieces) down to 0.082 (3,001-99,999) | Same JLCPCB PCBA service; no Class 3 void report implied | same page |
| R3 | Cleaning 0.16/pc; engineering 6.42 single / 9.64 double-side; coating 0.0048 per cm2 (sides counted separately) | JLCPCB acrylic coating spray | https://jlcpcb.com/help/article/conformal-coating-spray-service (updated 2026-09-09) |
| R4 | About GBP 60 per sample without preparation; about GBP 120 with resin embedding | Open University lab microsectioning, general samples | https://emsuite.stem.open.ac.uk/services/microsectioning (undated) |

## Vendor-advertised turn times (marketing; not for this build)
| Vendor | Claim | Source |
|---|---|---|
| Sierra Circuits | standard boards from 2 days; turnkey assembly from 5 days | https://www.protoexpress.com/industries/military-grade-pcb/ |
| AdvancedPCB | assembly 3, 5 or 10 day turns after fab and parts are complete; prototypes often 5-10 business days | https://advancedpcb.com/en-us/solutions/pcb-assembly/ |
| PNC | none found on the page fetched | https://www.pnconline.com/ |

## Cost drivers to settle before the RFQ
Board outline (60 x 45 mm on branch; about 120 x 90 mm per dispatch brief, unverified; 150 x 140 mm in the unmerged design notes); impedance tolerance (+-5 / 7 / 10 %); space addendum or base Class 3; back-drill or blind vias; foil-laminated alternative stackup; SnPb or ENIG/ENEPIG.
