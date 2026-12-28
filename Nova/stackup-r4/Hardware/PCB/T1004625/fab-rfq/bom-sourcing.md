# T1004625 BOM sourcing evidence (budgetary, 2026-12-26)

> 2026-12-27: U1/U2 are now CYUSB3314-88LTXS (88-QFN, -40..+105 C ambient, AEC-Q100 Automotive-S, Infineon datasheet 002-11899 Rev *E; same LT88B land, pin-by-pin and pin-strap comparison against 001-73643 Rev *W shows no difference). Text below that names -88LTXI or a +85 C hub limit is the earlier reading, kept as a dated record. Stock for the new code: `bom-stock.csv`. No supplier was contacted.

Base: branch `bom.csv` at 5a7036b. **`bom.csv` was not edited.** **STALE-BOM** marks a line where the replacement design differs from `bom.csv`; those changes come from the dispatch brief and are **not on this branch (unverified)**. Stock, price and lead time are point-in-time and must be re-checked before any order.

## STALE-BOM summary
| Line | bom.csv | Replacement design (per dispatch brief) |
|---|---|---|
| U1-U2 | CYUSB3314-BVXI (BGA) | CYUSB3314-88LTXI (88-QFN). **HIGH RISK obsolescence:** HX3 datasheet Rev *W removed the BVXI BGA |
| new | none | HD3SS3220 x8 |
| U5-U10 | TPS2553-Q1 | TPS2553-Q1 with SN74LVC1G02 NOR (polarity fix). The "-Q1" string given for the gate is not a TI part number; see Part A |
| J10 | Datamate 20-pos, no MPN | Harwin M80-5102042 |
| R-CC | 56k / 5.1k x16 | Likely removed (HD3SS3220 provides Rp/Rd); confirm at capture |
| J9 | 76829-0004 | Part unchanged; 6 A/contact limit issue open |

## Part A: semiconductor, connector and crystal lines

Access date for every URL: **2026-12-26**. Prices are USD list prices unless marked. Budgetary only; an RFQ is still required. Nothing was contacted, carted or submitted.

Evidence labels:
- **F** = page or JSON fetched with curl or WebFetch. WebFetch values are read through a summarising model, so re-check them before ordering.
- **S** = search snippet only (weaker evidence).
- **STALE-BOM** = the part differs from branch bom.csv (per dispatch brief, unverified on branch).
- **Ambient** temperature unless noted.
- **DK** DigiKey, **LC** LCSC, **NW** Newark, **RO** Rochester, **AV** Avnet (NW/RO/AV/Heilind figures come via Findchips, not the distributor's own page).
- "q1 / q25" is unit price. LCSC breaks are 1/10/30, so LCSC q25 is the 10+ price.

### Table

| Ref (qty) | Orderable MPN (bom.csv string orderable?) | Mfr lifecycle | Stock; q1 / q25; lead time | Temp; AEC-Q100 Grade 1 | Second source (drop-in) |
|---|---|---|---|---|---|
| U1-U2 (2), bom.csv | CYUSB3314-BVXI (orderable string, but removed from datasheet Rev *W) | Infineon page says "active and preferred" [I2]; Rev *W (2026-08-13) removed it from ordering table [DS]. **Treat as obsolescence risk** | DK: "no longer carried", unavailable [D-BV] (F, page showed a different MPN field, so weak). LC: 0 [L-BV]. RO/AV: no BVXI line found [FC]. Price UNMEASURED (LC list price implausibly low, not used) | -40..+85, TJ -40..+125; none | NONE |
| U1-U2 (2), replacement **STALE-BOM** | **CYUSB3314-88LTXI** (tray; T&R = CYUSB3314-88LTXIT) | "active and preferred" [I1]; listed in Rev *W ordering table [DS] | **DK: 0**, 168 expected 2027-03-16; 7.99 / 6.17 (10+ tier); 26 wk [D-HX]. AV: 1176; 3.70 / 3.51 (16+) [FC]. RO: 452; min 25, 4.16 [FC]. LC: 0; 5.45 / 5.32 [L-HX]. LC -T reel: 34; 5.08 / 4.35 | -40..+85, TJ -40..+125; **none** (datasheet has no automotive/AEC text) | NONE (no pin-compatible non-Infineon part identified) |
| U3-U4 (2) | "TPS25940-Q1" is a family. Latch-off (BOM preference): **TPS25940LQRVCRQ1**; auto-retry: TPS25940AQRVCRQ1 | ACTIVE [T-EF] | Latch-off: **DK 0**, 2,976 expected 2027-07-08; 3.42 / 2.35; 26 wk [D-EFL]. LC 1; 3.63 / 3.11 [L-EFL]. RO 48, min 25, 1.43 [FC]. Auto-retry: DK 13,396; 3.42 / 2.35; 26 wk [D-EFA]. LC 2,336; 1.87 / 1.76 [L-EFA] | -40..+125; **Grade 1 yes** [T-EF] | NONE |
| U5-U10 (6) **STALE-BOM** (same TPS2553-Q1 family as bom.csv; the circuit around it changed: polarity fix adds a NOR gate) | "TPS2553-Q1" is a family: **TPS2553QDBVRQ1** (SOT-23-6, active-high enable) | ACTIVE [T-SW] | **DK 0**, 3,000 expected 2027-01-04; 1.71 / 1.14; 26 wk [D-SW]. LC 5,726; 1.80 / 1.56 [L-SW] | -40..+125; **Grade 1 yes** [T-SW] | NONE drop-in (DK "substitutes" AP22653/MIC20xx not verified pin-compatible or Q100) [D-SW] |
| Inverter/NOR, new (qty per design) **STALE-BOM** | **"SN74LVC1G02-Q1" is NOT a TI product** (ti.com page 404). Real part: SN74LVC1G02B-Q1, orderable **SN74LVC1G02BDCKRQ1** (SC70-5) or SN74LVC1G02BDBVRQ1 (SOT-23-5) | ACTIVE [T-NOR] | Stock, price, lead time **UNMEASURED** (DK guessed URL 404; no Findchips/LC listing found; TI store shows no price and login-gated inventory) | -40..+125; **Grade 1 yes** [DS-NOR] | Nexperia 74LVC1G02GW-Q100H, Grade 1 (S) [N-NOR]; LC 3,380; 0.107 (5+) [L-NOR]. Verify pinout against the DCK package before use |
| U11-U14 (4) | "TPS62813-Q1" is a family: **TPS62813QWRWYRQ1** (adjustable) | ACTIVE [T-BK] | **DK 0**, 2,900 expected 2027-07-08 and 100 on 2027-10-07; 3.53 / 2.44; 26 wk [D-BK]. LC 2,986; **12.84 / 12.28** [L-BK] | -40..+125; **Grade 1 yes** [T-BK] | NONE |
| U15-U18 (4) | "SN74LVC244A-Q1" is a family: **SN74LVC244AQPWRQ1** (TSSOP-20) | ACTIVE [T-BUF] | DK 4,601; 0.87 / 0.558; 26 wk [D-BUF]. RO 1 (min 100) [FC] | -40..+125. DK lists AEC-Q100 [D-BUF]; TI datasheet Rev D says only "Qualified for Automotive Applications", **no grade stated** [DS-BUF] | Nexperia 74LVC244APW-Q100 (TSSOP-20, -40..+125, S) [N-BUF]; RO 2,241, min 100, 0.296 [FC]. Grade not confirmed |
| Mux x8, new **STALE-BOM** | **HD3SS3220IRNHR** (I = -40..+85). Do NOT order HD3SS3220RNHR: that is 0..70 [D-MUXC] | ACTIVE [T-MUX] | DK 3,556; 4.92 / 3.44; 26 wk [D-MUX]. LC 2,490; 1.57 / 1.32 [L-MUX] | -40..+85 [DS-MUX]; **none** (no -Q1 page, ti.com 404) | NONE |
| J1-J8 (8) | **SPEC-TBD** (bom.csv has no MPN). Candidate only, not selected: Molex 205714 class, 2057141001 | Candidate: DK "Active" [D-USB] | Candidate: DK 6,075; 2.67 / 2.13; 27 wk [D-USB]. NW 134; 2.75 / 2.45 for 205714-1001 [FC] | Candidate -30..+85 [D-USB]; no AEC claim found | NONE established |
| J9 (1) | **76829-0004** (Molex also writes 768290004) | Active per Molex Japan catalogue (S) [MX]; no PCN check | NW 721; 2.78 / 2.29 [FC]. Heilind 14 (min 75, 1.35) [FC]. DK UNMEASURED; lead time UNMEASURED | +105 max (S) [MX]; -40 minimum UNMEASURED this pass; AEC-Q100 n/a (connector) | NONE cross-vendor |
| J9-MATE (1) | **SPEC-TBD** in bom.csv. Candidate: housing **171692-0104** (= 1716920104) + 14 AWG terminal **172063-0311** | Lifecycle UNMEASURED | Housing: NW 3,574; 0.809 / 0.606; Heilind 35,522; 0.340 [FC]. Terminal: NW 25,009; 0.77 / 0.609 [FC]. Lead time: housing 11-14 wk (S, DK regional) [MH]; terminal UNMEASURED | Terminal -40..+105 (S) [MT] | NONE |
| J10 (1) | bom.csv string is a description, not an MPN. Replacement **M80-5102042** **STALE-BOM** | On sale, DK "Active" [D-J10] | **DK 0**, 8 expected 2027-02-02; 19.47 (q1), 16.01 (16+); **20 wk** [D-J10]. NW 0; 18.95 / 15.94 [FC] | -55..+125 [H10]; AEC n/a. Current "dependent on mating contact" [H10]; DK lists **2.2 A**, bom.csv says 3 A | NONE (Harwin proprietary) |
| J17 + ORIN-GPIO (2) | **SPEC-TBD**. Candidates: **M80-5101042** (5+5, jackscrews + board-mount studs, same style as J10) or M80-5001042 (jackscrews, no board mount). Whether the Orin-side item is a Datamate at all is not defined | On sale (Harwin pages) [H17] | M80-5101042: NW 478; 14.26 / 11.98. M80-5001042: NW 5,723; 11.14 / 9.21 [FC]. Lead time UNMEASURED | -55..+125 [H17] | NONE |
| Y1-Y2 (2) | **SPEC-TBD** (no MPN). Need: 26 MHz, +-150 ppm, parallel resonant fundamental, drive < 200 uW [DS] | n/a | UNMEASURED | BOM asks -40..+125, AEC-Q200 | n/a |
| D-TVS (1) | **SPEC-TBD** (no MPN) | n/a | UNMEASURED | BOM spec -40..+125 | n/a |
| D-ESD (lot) | **SPEC-TBD** (no MPN) | n/a | UNMEASURED | BOM spec -40..+125 | n/a |
| SUPERVISOR (1) | **SPEC-TBD** (no MPN) | n/a | UNMEASURED | BOM asks Grade 1 | n/a |

### Notes

### HX3 lifecycle
- Current public datasheet fetched from Infineon is 001-73643 **Rev *W**. Its revision history (2026-08-13) says Table 13 removed CYUSB3302/3304/3312/3314/3326/3328 BGA ordering codes, including CYUSB3314-BVXI and -BVXC, and removed the 100-ball BGA pinout, thermal data and package drawing [DS].
- CYUSB3314-88LTXI and -88LTXIT remain in the ordering table [DS].
- The Infineon product pages for **both** BVXI and 88LTXI still say "active and preferred" [I1][I2]. This contradicts the datasheet for BVXI. The stock widgets on those pages did not load.
- **No PCN or product discontinuance notice for BVXI was found** (search only, not exhaustive) [PCN-S].
- Sibling CYUSB3314-BVXC shows "Obsolete, no longer manufactured" on DigiKey AT [D-BVXC]; a search snippet gave a last-time-buy date of 2026-10-31.
- -88LTXI does not fix the temperature gap: it is also -40..+85 ambient.
- Alternates that are **not drop-in**: TI TUSB8041-Q1 (USB 3.0, automotive, but only -40..+85, different package) [T-HUB].

### M80-5102042 versus "Datamate 20-pos jackscrew"
**It matches.** Harwin describes it as a Datamate J-Tek male plug, double row, vertical, 3.3 mm through-board tails, 20 contacts (10+10), internally threaded jackscrews and 3.5 mm board-mount studs, supplied with slotted nuts M80-2130000B, gold contacts, PPS, -55..+125 [H10].
- It is the board-side **male** half. The mating cable half is still not selected. Harwin's matings list includes M80-4002042, M80-4602005, M80-4862005, M80-FC22068F2-0150L and others [H10]. Choose from that list by wire gauge; the contact rating follows that choice.
- Stock is thin (DK and NW both 0).

### J9
The 6 A/contact issue is a design limit and was not re-analysed here. Molex pages quote about 23 A/circuit at family/part level (S) [MX], which depends on wire gauge and circuit count. The temperature-rise test noted in bom.csv is still owed.

### STALE-BOM list (bom.csv not edited)
U1-U2 (88LTXI); U5-U10 (same switch family; enable polarity fix) and the new NOR gate; new HD3SS3220 x8 (R-CC row is affected: an earlier unmerged design study states the HD3SS3220 provides Rp/Rd itself (TI SLLSES1E 6.3.1-6.3.2), so discrete resistors would be wrong; not re-verified here); J10 (M80-5102042).

### Gaps
- Mouser returned an access-denied page to curl; no Mouser figure was obtained. Farnell and Newark direct fetches were blocked or timed out. Nexperia returned 403.
- TI.com stock and price: not obtainable (login-gated / empty price fields).
- DigiKey blocked curl (403) but answered WebFetch.
- LC prices are from a China-based distributor; confirm traceability and authorisation before using it for flight or qualification builds.
- Findchips "Futuretech" broker stock was deliberately ignored.

### Sources (all accessed 2026-12-26)

- [DS] https://www.infineon.com/assets/row/public/documents/30/49/infineon-hx3-usb-3-0-hub-consumer-industrial-datasheet-en.pdf (F)
- [I1] https://www.infineon.com/part/CYUSB3314-88LTXI (F)
- [I2] https://www.infineon.com/part/CYUSB3314-BVXI (F)
- [PCN-S] https://www.mouser.com/PCN/Infineon_cPD_093_25.pdf (S; covers other change, not discontinuance)
- [D-HX] https://www.digikey.com/en/products/detail/infineon-technologies/CYUSB3314-88LTXI/4833719
- [D-BV] https://www.digikey.com/en/products/detail/infineon-technologies/CYUSB3314-BVXI/4833718
- [D-BVXC] https://www.digikey.at/en/products/detail/infineon-technologies/CYUSB3314-BVXC/5761500
- [L-*] LCSC JSON: https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=CODE with L-BV C2947535, L-HX C2959393 (reel C2952397), L-EFL C2155825, L-EFA C2155806, L-SW C130055, L-BK C2867446, L-MUX C701817, L-NOR C548195 (F)
- [FC] https://www.findchips.com/search/MPN for each MPN quoted (F, aggregator)
- [T-EF] https://www.ti.com/product/TPS25940-Q1 (F)
- [D-EFL] https://www.digikey.com/en/products/detail/texas-instruments/TPS25940LQRVCRQ1/9555501
- [D-EFA] https://www.digikey.com/en/products/detail/texas-instruments/TPS25940AQRVCRQ1/6100244
- [T-SW] https://www.ti.com/product/TPS2553-Q1 (F)
- [D-SW] https://www.digikey.com/en/products/detail/texas-instruments/TPS2553QDBVRQ1/3775437
- [T-NOR] https://www.ti.com/product/SN74LVC1G02B-Q1 (F)
- [DS-NOR] https://www.ti.com/lit/ds/symlink/sn74lvc1g02b-q1.pdf (F)
- [N-NOR] https://www.nexperia.com/group/74lvc1g02-q100 (S)
- [T-BK] https://www.ti.com/product/TPS62813-Q1 (F)
- [D-BK] https://www.digikey.com/en/products/detail/texas-instruments/TPS62813QWRWYRQ1/10716117
- [T-BUF] https://www.ti.com/product/SN74LVC244A-Q1 (F)
- [DS-BUF] https://www.ti.com/lit/ds/symlink/sn74lvc244a-q1.pdf (F)
- [D-BUF] https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC244AQPWRQ1/1592192
- [N-BUF] https://www.nexperia.com/group/74lvc244a-q100-74lvch244a-q100 (S)
- [T-MUX] https://www.ti.com/product/HD3SS3220 (F)
- [DS-MUX] https://www.ti.com/lit/ds/symlink/hd3ss3220.pdf (F)
- [D-MUX] https://www.digikey.com/en/products/detail/texas-instruments/HD3SS3220IRNHR/5813846
- [D-MUXC] https://www.digikey.com/en/products/detail/texas-instruments/HD3SS3220RNHR/5813847
- [T-HUB] https://www.ti.com/product/TUSB8041-Q1 (F)
- [D-USB] https://www.digikey.com/en/products/detail/molex/2057141001/10718534
- [MX] https://www.molex.com/en-us/products/part-detail/768290004 (S; direct fetch failed)
- [MH] https://www.digikey.co.uk/en/products/detail/molex/1716920104/4515272 (S)
- [MT] https://uk.farnell.com/molex/172063-0311/contact-socket-14awg-crimp/dp/2383189 (S)
- [H10] https://www.harwin.com/products/M80-5102042 (F)
- [H17] https://www.harwin.com/products/M80-5101042 and https://www.harwin.com/products/M80-5001042 (F)
- [D-J10] https://www.digikey.com/en/products/detail/harwin-inc/M80-5102042/2264000

## Part B: cameras, cables, passives, thermal and mechanical lines

All web facts accessed 2026-12-26. [Sn] refers to the Sources list. "snippet" means search-result summary only, which is weaker than a fetched page. UNMEASURED means no fetched source gives the value. Branch: Xmas-Token-Maxxing, head 5a7036b. No vendor was contacted and no form or cart was used.

### Table

| BOM ref (qty) | Orderable MPN | Mfr / seller | Stock | Price (USD) | Lead time | Lifecycle | Temp rating (C) | Grade | Second source |
|---|---|---|---|---|---|---|---|---|---|
| CAM1-6 (6) | MU051CG-SY [S1] | Ximea; direct quote only on page [S1] | Count UNMEASURED; page metadata says schema.org OutOfStock [S1] | UNMEASURED (no list price [S1]) | UNMEASURED | "Active" [S1] | Operating 0..+50 on housing; storage -25..+70 in spec table but -30..+70 in environment text [S1]. FAILS -40/+125 | none claimed | NONE (MU051MG-SY is mono, not equivalent [S1]) |
| W01-W02 (2) | U3HLA01C12-010 [S2] | Newnex drawing [S2]; DigiKey marketplace [S3]; NTC [S4]; Industrial Component [S5] | DigiKey 59 [S3]; NTC flagged InStock, no count [S4]; Industrial Component backorder [S5] | DigiKey 148.00 @1, 143.56 @5, 140.60 @10 [S3]; NTC 148.00 [S4]; IC 149.00 [S5] | DigiKey ships ~2 days from Newnex [S3]; IC 6-8 weeks, "ships by Feb 16, 2027" [S5] | "Active" [S3] | Operating -30..+80 (resellers only [S4][S5]; not on drawing [S2]); storage UNMEASURED | none claimed | Same MPN at three sellers. Alternate part (not drop-in without review): U3S1A01C12-010, non-high-flex, DigiKey 417 stock, 35.00 @1, Active, temp UNMEASURED [S6] |
| W03-W08 (6) | U4S5C02C02-010 [S7] | Newnex [S7][S8]; NTC [S9] | Count UNMEASURED; NTC flagged InStock [S9]. DigiKey search: no result for this MPN [S10] | NTC 44.99; 3% off 5-9, 5% off 10+ [S9] | UNMEASURED | UNMEASURED | **UNMEASURED**: none on drawing [S7], Newnex catalog [S8], NTC [S9] | none claimed | NONE verified for both-ends locking. U4S5C01C02-010 locks ONE end only [S8] (DigiKey 11 stock, 49.00 @1, ~2 days, Active, temp UNMEASURED [S11]) |
| W09-W14 (6) | CBL-S-M5-3P-PT-5M0-S [S12] | Ximea; quote only [S12] | Count UNMEASURED; page metadata says schema.org OutOfStock [S12] | UNMEASURED | UNMEASURED | "Active" [S12] | UNMEASURED on Ximea page; BOM's -25..+80 matches Binder M5 assembly: fixed -25..+80, moving -5..+80 [S14] | none claimed | Candidate, not verified as equivalent: Binder 77 3550 0000 40003-0500 shielded 5 m [S14]; American Cable Assemblies 49.76, "In Stock" (no count), stock items ship 1-2 days [S15]. See note 1 |
| W15 (1) | SPEC-TBD (CUSTOM-PWR-14AWG-1M) | Custom | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: insulation >=105 | none | NONE |
| W16 (1) | SPEC-TBD (CUSTOM-SYNC-TRUNK-1M) | Custom | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: insulation -40..+125 | none | NONE |
| C-BULK-DS (6) | SPEC-TBD (150 uF effective per DS port) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -40..+125 | Required: AEC-Q200 class | NONE |
| C-MLCC (lot) | SPEC-TBD (X7R/C0G; KEMET class named, no MPN) | TBD (KEMET class) | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -55..+125 | Required: AEC-Q200 | NONE |
| L-BUCK (4) | SPEC-TBD | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -40..+125 | Required: AEC-Q200 class | NONE |
| R-CC (16) **STALE-BOM** (likely removed by HD3SS3220; see Part A) | SPEC-TBD (56k Rp x8, 5.1k Rd x8) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -55..+125 | Required: AEC-Q200 class | NONE |
| R-SYNC (lot) | SPEC-TBD (47R / 100R / 1M) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -55..+125 | Required: AEC-Q200 class | NONE |
| HEATER-HUB (2) | SPEC-TBD (polyimide, dual circuit; cutout <=80C) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: zone rating with margin | none; outgassing screen UNMEASURED | NONE |
| HEATER-CAM (12) | SPEC-TBD (polyimide, dual circuit; cutout <=55C per zone) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: zone rating with margin | none; outgassing screen required | NONE |
| SENSOR-TEMP (8) | SPEC-TBD | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | Required: -40..+125 | Required: Grade 1 | NONE |
| COLDPLATE (1) | SPEC-TBD (Al plate, gap pads, strap) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | BOM n/a; sink temperature/conductance undefined | none; TIM outgassing screen required | NONE |
| MLI (1) | SPEC-TBD (blanket + low-conductivity mounts) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | BOM n/a; requirement UNMEASURED | none; outgassing screen required | NONE |
| PCLAMP (lot) | SPEC-TBD (P-clamps, strain relief, labels) | TBD | UNMEASURED | UNMEASURED | UNMEASURED | UNMEASURED | BOM n/a; requirement UNMEASURED | none | NONE |

### Notes

1. **Ximea sync cable shield conflict.** The Ximea page is for the shielded cable but gives its Binder equivalent as "shielded: Binder 77 3450 0000 40003-0500" [S12]. Binder lists 77 3450 as UNSHIELDED, out of stock, 10-week factory lead time [S13]. The shielded Binder part is 77 3550 [S14]. Do not order 77 3450 as a substitute. Ask Ximea (RFQ, not done here) which assembly ships, then check shield continuity and wire colours on a sample. The sources give no pin colours.
2. **A-to-C bend radius conflict.** The Newnex drawing (rev A, 6/2/2023) says minimum bend radius 12 x OD, OD 6.30 mm, so 75.6 mm (calculated) [S2]. `lane-c-si-stackup-harness.md` says 7.5 x OD, about 47 mm. Enclosure and clamp routing should use the drawing value until resolved.
3. **A-to-C ratings.** The drawing shows Rp 56k in the cable, M2x0.4-6g screws, 1000 +/-20 mm, 6,000,000 flex cycles [S2]. IC gives max power 5 V / 3 A at 1 m [S5]. VBUS/GND wire gauge is on neither, so the BOM ">=22 AWG" check remains open.
4. **C-to-C drawing** (rev A, 10/9/2025): TPE jacket, 4.6 mm OD, M2x0.4-6g screws, PD 60 W (20 V / 3 A), UL VW-1, 1000 +/-20 mm; no temperature, wire gauge or bend radius [S7]. A search snippet of the Newnex USB4 page gives -10..+70 operating for a DIFFERENT family [S16]; it is not evidence for this part.
5. **Screw interface for J1-J8 (Part A).** Both drawings show M2x0.4 screws with 15.0 mm dimensioned at the Type-C end [S2][S7]. Check the receptacle drawing against this. Cable and receptacle fit is not verified.
6. **Camera price.** An eBay seller snippet showed 1,125 for "MU051CG-SY-TC" (different suffix) and a conflicting 750 [S17]. Neither is usable for budgeting.
7. **Ximea OutOfStock flags** are page metadata on quote-only pages. They may be a site default and are not a measured stock level.
8. **DigiKey.** U3HLA01C12-010 figures come from a fetched DigiKey search-result page [S3]. An extended search did not surface that listing, so recheck before purchase. One earlier DigiKey request returned HTTP 429.
9. **Branch and brief context** (per dispatch brief, unverified on branch): the replacement design adds HD3SS3220 x8, changes hubs and J10, and has an open J9 current limit. None changes an MPN in this table. R-CC quantity and the passive lines may need re-derivation at capture.
10. **Radiation, outgassing and vacuum data** for the camera and cables: none found on the fetched pages. UNMEASURED.

### Sources (accessed 2026-12-26)

- S1 https://www.ximea.com/products/miniature-compact/ximu-smallest-industrial-usb-cameras/sony-imx568-usb3-color-ximu-smallest-camera
- S2 https://newnex.com/documents/U3HLA01C12-010.PDF
- S3 https://www.digikey.com/en/products/result?keywords=U3HLA01C12-010
- S4 https://www.ntcdistributing.com/usb-c/high-flex-usb-3-2-a-to-c-cable-with-dual-screw-locking-1m-2m-3-m-5-m/?sku=U3HLA01C12-010
- S5 https://www.industrialcomponent.com/newnex/u3hla01c12/
- S6 https://www.digikey.com/en/products/detail/newnex/U3S1A01C12-010/16179385
- S7 https://newnex.com/documents/drawings/U4S5C02C02-010.PDF
- S8 https://newnex.com/usb-type-c-cables.php
- S9 https://www.ntcdistributing.com/usb-3-1-type-c/c-to-c/usb-3-1-gen-2-c-male-with-dual-screw-locking-to-c-male-with-dual-screw-locking-cable/?sku=U4S5C02C02-010
- S10 https://www.digikey.com/en/products/result?keywords=U4S5C02C02-010
- S11 https://www.digikey.com/en/products/detail/newnex/U4S5C01C02-010/16910657
- S12 https://www.ximea.com/accessories/cables/5-0m-i-o-sync-and-trigger-cable-for-xiq-s7-cameras-shielded
- S13 https://www.binder-usa.com/us-en/products/automation-technology/m5/77-3450-0000-40003-0500-m5-female-cable-connector-3-unshielded-moulded-on-the-cable-ip67-ul-m5x05-pur-black-3-x-014-mm2-5-m
- S14 https://www.binder-connector.com/en/products/automation-technology/m5/77-3550-0000-40003-0500-m5-female-cable-connector-contacts-3-shielded-moulded-on-cable-ip67-m5x05-pur-black-3-x-014-mm2-5-m
- S15 https://americancableassemblies.com/binder-77-3550-0000-40003-0500-m5-female-cable-connector-contacts-3-shielded-moulded-on-the-cable-ip67-m5x0-5-pur-black-3-x-0-14-mm-5-m/
- S16 https://newnex.com/usb4-40g-cable.php (search snippet only)
- S17 https://www.ebay.com/usr/opto-sales (search snippet only)
