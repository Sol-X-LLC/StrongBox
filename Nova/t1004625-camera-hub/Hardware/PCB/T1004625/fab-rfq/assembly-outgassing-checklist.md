# T1004625 assembly and outgassing checklist

Nothing has been built, so no item is done. Status is **NOT DONE** (action) or **UNMEASURED** (value or test result). **PROPOSED** means a buyer criterion not verified against the standard's text (paywalled). Web sources accessed 2026-12-26.

E595 screening level: TML <= 1.0 %, CVCM <= 0.10 % (test at 125 C, 24 h). Source: Rogers outgassing document [R] https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/properties---detailed-characteristics/low-outgassing-characteristics-of-rogers-laminates-approved-for-spacecraft-applications.pdf

## A. Before assembly
| # | Item | Status |
|---|---|---|
| A1 | Design release: frozen BOM, ERC/DRC clean, fab data (none available now) | NOT DONE |
| A2 | EAR/ITAR classification before any data leaves US persons | NOT DONE |
| A3 | MSL rating and peak reflow temperature recorded per moisture-sensitive part (hub QFN, mux WQFN-30, other ICs) from datasheet or bag label | UNMEASURED |
| A4 | Floor life, humidity indicator card check and bake per J-STD-033 (PROPOSED; bake time/temperature from the standard and part label) | NOT DONE |
| A5 | Bare-board moisture bake before reflow, profile agreed with fab for RO4003C/RO4450F | NOT DONE |
| A6 | Pure-tin screen of all terminations and hardware; >= 3 % Pb or written disclosure (https://nepp.nasa.gov/whisker/background/index.htm) | NOT DONE |
| A7 | Component lot/date codes and authorised-source evidence recorded | NOT DONE |
| A8 | Incoming bare-board documents: CoC, TDR, microsection, electrical test | NOT DONE |
| A9 | ESD-controlled handling | NOT DONE |

## B. Assembly (BGA / QFN)
| # | Item | Status |
|---|---|---|
| B1 | Footprints and paste apertures checked against current datasheet drawings (88-QFN change is per dispatch brief, unverified on branch) | NOT DONE |
| B2 | QFN thermal-pad via fill/cap and windowed paste design | NOT DONE |
| B3 | Stencil thickness and aperture review | NOT DONE |
| B4 | Reflow profile measured with thermocouples on the real assembly, within every part's limit | UNMEASURED |
| B5 | First-article inspection before the rest of the lot | NOT DONE |
| B6 | 100 % X-ray of BGA/QFN, images by serial and refdes | NOT DONE |
| B7 | BGA void <= 25 % of ball image area (PROPOSED) | UNMEASURED |
| B8 | QFN centre-pad voiding <= 50 % of wettable area (PROPOSED) | UNMEASURED |
| B9 | AOI; J-STD-001 / IPC-A-610 Class 3 (plus space addendum if ordered) | NOT DONE |
| B10 | USB-C receptacle solder, shell tabs and alignment inspection | NOT DONE |
| B11 | Rework log; no repair without written approval | NOT DONE |

## C. Cleaning and ionic test
| # | Item | Status |
|---|---|---|
| C1 | Flux chemistry, wash process and compatibility with parts (unsealed parts, connectors) defined | NOT DONE |
| C2 | Cleaning under low-standoff QFN/BGA verified | UNMEASURED |
| C3 | Residue objective evidence (ion chromatography or SIR) plus process-control ROSE; limits PROPOSED by assembler. ROSE alone not accepted (PROPOSED; secondary support: https://iconnect007.com/article/125837/chapter-1-excerpt-the-printed-circuit-assemblers-guide-to-process-validation/125840/smt, search snippet) | UNMEASURED |
| C4 | Dry bake after wash, before coating | NOT DONE |

## D. Conformal coating and masking
| # | Item | Status |
|---|---|---|
| D1 | Coating selected with E595 data (NASA entry or test report URL); none selected | NOT DONE |
| D2 | Masking drawing: all USB-C mating interfaces (J1-J8), power and sync connectors, test points, mounting holes, thermal interfaces, sensors | NOT DONE |
| D3 | Effect of coating on 90 ohm pairs assessed; same coating state on coupon or re-simulated | UNMEASURED |
| D4 | Thickness, coverage (UV) and cure records; cure completed per data sheet | UNMEASURED |
| D5 | No coating inside connectors after demask | NOT DONE |

## E. E595 screening per item
Rogers values verified in [R] (laminate material data, not a test of this finished board).

| # | Item | TML % | CVCM % | WVR % | Status |
|---|---|---|---|---|---|
| E1 | RO4003C laminate | 0.06 | 0.00 | 0.02 | Source value verified [R]; lot evidence NOT DONE |
| E2 | RO4450F bondply | 0.37 | 0.05 | 0.02 | Source value verified [R]; lot evidence NOT DONE |
| E3 | Solder mask and legend ink | - | - | - | UNMEASURED |
| E4 | Conformal coat (as cured) | - | - | - | UNMEASURED |
| E5 | Staking, underfill, adhesives, threadlocker, torque-seal | - | - | - | UNMEASURED |
| E6 | Thermal pad / TIM / gap filler | - | - | - | UNMEASURED |
| E7 | Film heaters (hub and camera), their adhesive and leads | - | - | - | UNMEASURED |
| E8 | USB cables (jacket, overmold), Newnex parts: no outgassing data found on branch | - | - | - | UNMEASURED |
| E9 | Sync and power cables, heat-shrink, sleeving, ties, P-clamp cushions | - | - | - | UNMEASURED |
| E10 | Connector insulators (USB-C, J9, J10, Orin-side) | - | - | - | UNMEASURED |
| E11 | Labels and marking | - | - | - | UNMEASURED |
| E12 | MLI and its tapes | - | - | - | UNMEASURED |
| E13 | Component bodies of concern (polymer capacitors, inductors) reviewed | - | - | - | UNMEASURED |
| E14 | Assembled-unit vacuum bakeout: temperature/duration from programme, within lowest part rating | - | - | - | NOT DONE |

## F. Mechanical, torque witness and close-out
| # | Item | Status |
|---|---|---|
| F1 | Screw-lock thread fit, receptacle to cable plug, on samples | UNMEASURED |
| F2 | Screw-lock torque value obtained from cable/connector maker (do not invent one) | UNMEASURED |
| F3 | Calibrated torque driver; value, tool ID and operator recorded per connector and mounting screw | NOT DONE |
| F4 | Torque-seal witness marks applied (E595-screened material) and photographed | NOT DONE |
| F5 | J9 current-per-contact limit issue (6 A/contact, open per dispatch brief) closed and temperature rise measured | UNMEASURED |
| F6 | Electrical test, USB 3 link/error test on all ports, programming | NOT DONE |
| F7 | Thermal cycle, vibration and thermal-vacuum tests per programme requirement (not defined) | NOT DONE |
| F8 | Lot traveller, CoC, TDR, microsection, X-ray and serial traceability filed | NOT DONE |
| F9 | Clean, ESD-safe, dry-packed with desiccant and humidity card | NOT DONE |
