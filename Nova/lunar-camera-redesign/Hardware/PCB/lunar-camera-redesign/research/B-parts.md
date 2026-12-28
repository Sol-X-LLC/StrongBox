# Lane B: parts research (lunar lander CV subsystem, 6 cameras + 1 AGX Orin, x2)

All URLs retrieved 2026-12-26. Tags:
- **[DS]** datasheet-verified: read in the manufacturer datasheet/PCN text (PDF downloaded and text-extracted).
- **[DS-idx]** manufacturer page/datasheet text seen only via search index or page fetch, not the full PDF. Re-check before freeze.
- **[DIST]** distributor, reseller or third-party only.
- **[UNV]** unverified or engineering judgement.

## 0. Headline findings (read first)

1. **-40..+125 C is not achievable for the system with the parts found.** Best ceilings: serializer UB953A-Q1 +125, deserializers +105, image sensors +105 ambient at best, COTS camera modules +85, AGX Orin Industrial +85 (at its thermal plate). Thermal control (heaters, cold plate, survival mode) is a system requirement, not optional.
2. **onsemi AR0234 (the sensor in most COTS GMSL global-shutter cameras) is end-of-life.** PCN PD27573X, issued 2026-09-05: whole AR0234CS family, last-time-buy **2027-03-05**, last ship 2027-09-05 [DS] https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/9034/PD27573X.pdf . AR0234AT orderable AR0234AT3M28XUEA0-DRBR-E shows obsolete [DS-idx] https://www.onsemi.com/products/sensors/image-sensors/ar0234at . AR0144AT: all three orderables "Last Shipments" [DS-idx] https://www.onsemi.com/products/sensors/image-sensors/ar0144at . **Do not design a new product around AR0234 or AR0144AT.**
3. **Orin storage temperature is -25..+80 C** in DS-10662 v1.5 (max ratings), even though the Industrial module operates -40..+85 [DS]. NVIDIA's industrial qualification does include non-operating cycling -40..105 C (2000 cycles) [DS], but that is test evidence, not a rating. Lunar-night survival therefore needs heaters or a NVIDIA-confirmed waiver.
4. Nothing here is radiation-qualified except the space camera heads, which are slow, heavy or narrow-temperature. Automotive AEC-Q100 says nothing about TID/SEL. No GMSL/FPD-Link radiation data was found in this pass [UNV]. Latch-up protection (per-rail current limit + power cycle) should be a design requirement.

## 1. Cameras

### 1.1 Sensors

| Sensor | Res / fps | Temp | Qual / lifecycle | Tag, source |
|---|---|---|---|---|
| **ST VB56G4A** (order code VB56G4ACGK) mono | 1124x1364, 88 fps; 145 mW @60 fps; CSI-2 2-lane | Tj -40..+125 (ambient not stated in brief) | AEC-Q100 grade 2; ST page says Active | [DS] https://www.st.com/resource/en/data_brief/vb56g4a.pdf ; Active [DS-idx] https://www.st.com/en/imaging-and-photonics-solutions/vb56g4a.html |
| OmniVision OX05B1S (RGB-IR) | 5 MP 2592x1944 | -40..+105 ambient, Tj +125 | automotive; full DS under NDA [UNV] | [DS-idx] https://www.omnivision-group.com/files/product/files/OX05B1S-PB-v1.0-WEB.PDF |
| OmniVision OX05C (mono variant reported) | 5 MP GS HDR | not verified | announced 2025-10; mass production "2026" per third party [UNV] | https://www.ovt.com/press-releases/omnivision-announces-automotive-industrys-first-global-shutter-hdr-sensor-for-in-cabin-driver-and-occupant-monitoring-systems/ |
| onsemi AR0235 | 1920x1200, 120 fps, 252 mW | **Tj -30..+85**: fails requirement | industrial | [DS] https://resources.ampheo.com/static/datasheets/onsemi/ar0235cssm00smka0-cp.pdf (mirror) |
| onsemi AR0234CS | 1920x1200, 120 fps | -40..+85 amb / Tj +105; storage -40..+125 | **EOL, LTB 2027-03-05** | [DS] https://cdn.icstop.com/upload/pdfs/28/b1/28b1a8cec399dea0b36decc5cfa7aba4.pdf |
| onsemi AR0144AT | 1280x800, 60 fps | -40..+105 amb [DIST] | **Last Shipments** | https://en.sunnywale.com/show-75-24418-1.html |

AR0234CSSM00SUKA0-CP (mono): DigiKey status Last Time Buy, "unable to accept backorders" [DIST]; stock snapshots 556-856 pcs and about USD 33 (qty 1) on locale pages [DIST] https://www.digikey.com/en/products/detail/onsemi/AR0234CSSM00SUKA0-CP/15860697

### 1.2 Ready modules (all +85 C or lower)

| Module | Operating / storage C | Power | Mass | Connector | Price | Tag, source |
|---|---|---|---|---|---|---|
| Leopard LI-AR0234-GMSL2-xxxH (AR0234AT, mono, IP67) | -40..85 / -40..125 | not given | 45 g | FAKRA Z | - | [DS] https://leopardimaging.com/wp-content/uploads/2024/03/LI-AR0234-GMSL2-xxxH_Datasheet.pdf ; **sensor obsolete** |
| Leopard LI-AR0234CS-YUV-GMSL2 (color, ISP) | -40..85 / -40..85 | 1.2 W | ~50 g | FAKRA Z | - | [DS-idx] https://leopardimaging.com/wp-content/uploads/pdf/LI-AR0234CS-YUV-GMSL2_Datasheet.pdf ; **EOL sensor** |
| Leopard LI-AR0234CS-GMSL2-OWL | **-20..50** / -20..50 | 0.84 W | ~37 g | FAKRA Z | - | [DS] https://leopardimaging.com/wp-content/uploads/2023/12/LI-AR0234CS-GMSL2-OWL_Datasheet.pdf ; reject |
| D3 Velocity PRO AR0234 (D3CMC74N-089-084-S, IP67) | -40..85 / not listed | - | - | FAKRA Z | USD 599, 6-8 wk | [DS-idx] https://www.d3embedded.com/product/ar0234-medium-fov-gmsl2-sealed/ ; EOL sensor |
| e-con STURDeCAM25 (AR0234) | **-30..70** | 1.5 W | 77.67 g (board) | FAKRA | from USD 129 volume | [DS-idx] https://www.e-consystems.com/camera-modules/gmsl2-ar0234-global-shutter-camera.asp ; EOL sensor |
| e-con STURDeCAM57 (OX05B1S, RGB-IR, IP67) | -40..85 / not found | not found | not found | GMSL2 (FPD-Link IV option) | not found | [DS-idx] https://www.e-consystems.com/blog/camera/applications/top-5-features-global-shutter-rgb-ir-camera-its-key-applications/ ; best COTS dev/EM stand-in |

### 1.3 Space-flight camera heads (reference / fallback)

| Camera | Sensor / rate | Op / non-op C | Power | Mass | I/F | Tag, source |
|---|---|---|---|---|---|---|
| MSSS LCAM (lander vision) | 2592x2048 GS, 12 fps | -30..40 / -50..70 (protoflight -40..55) | 4 W idle, 5.5 W | 880 g | Channel Link, Micro-D | [DS] https://www.msss.com/files/LCAM.pdf |
| MSSS ECAM-P50/N50 | 5 MP GS, 2.5 fps | -30..40 / -50..70 | 1.25 / 3.25 W | not captured | SpaceWire | [DS] http://www.msss.com/files/ECAM-P50_N50.pdf |
| 3D PLUS CASPEX 3DCM734/739 | CMV4000 2048x2048 GS, 7 fps (12-bit) / 16 fps | -40..70 | up to 6 W peak | 62 +/-2 g | LVDS; TID >10 krad(Si) stated, latch-up protection built in | [DS] https://www.3d-plus.com/app/uploads/2023/04/3DDS-0734.pdf |

Prices for space heads are not public. None meets +125 C; their ratings are narrower than automotive parts, so "space camera" does not mean wider temperature.

### 1.4 Camera recommendation
Custom head: **VB56G4A + serializer**, own PCB, lens and housing. Data rate about 1124x1364x10 bit x 60 fps = 0.92 Gb/s per camera [UNV, calculated, no blanking], well inside FPD-Link III 4.16G or GMSL2 3G. Open risks: no verified Jetson/L4T driver for VB56G4A, no verified serializer pairing, 24% QE at 940 nm, full datasheet and storage temperature not seen. Fallback if 5 MP is needed: OX05C mono (availability to confirm). Buy-and-hold AR0234 is possible only with a lifetime buy before 2027-03-05.

## 2. Serializer / deserializer silicon

### 2.1 FPD-Link (TI)

| Orderable P/N | Role | Temp C | AEC | Package | Supply / current | Status | Tag, source |
|---|---|---|---|---|---|---|---|
| **DS90UB953ATRHBRQ1** (T&R small: ...TRHBTQ1) | serializer, FPD III 4.16G | **-40..+125** | grade 1 | VQFN-32 RHB 5x5 | 1.8 V rails; 160 typ / 225 max mA | Active | [DS] https://www.ti.com/lit/ds/symlink/ds90ub953a-q1.pdf |
| DS90UB953TRHBRQ1 | serializer | -40..105 | grade 2 | VQFN-32 | 160/225 mA | Active | [DS] https://www.ti.com/lit/ds/symlink/ds90ub953-q1.pdf |
| DS90UB971RHBRQ1 | serializer, FPD IV 7.55G, pin-compatible with 953A | -40..+115 | automotive | VQFN-32 | not in public DS | Active | [DS] https://www.ti.com/lit/ds/symlink/ds90ub971-q1.pdf |
| **DS90UB960WRTDRQ1** (small reel ...WRTDTQ1) | quad deserializer, 2x CSI-2 | -40..105 | grade 2 | VQFN-64 9x9 | VDD11 165-310, VDD18 295-340, VDDIO 2-3 mA (4 inputs, 1.664G CSI) | Active; USD 22 (Octopart) [DIST] | [DS] https://www.ti.com/lit/ds/symlink/ds90ub960-q1.pdf |
| **DS90UB954TRGZRQ1** | dual deserializer | -40..105 | grade 2 | VQFN-48 RGZ | 473 typ / 564 max mW (2 inputs, VDD_SEL low) | Active | [DS] https://www.ti.com/lit/ds/symlink/ds90ub954-q1.pdf |
| DS90UB9702TRURRQ1 | quad FPD IV deserializer | -40..105 | grade 2 | VQFNP-88 | not captured | Active | [DS] https://www.ti.com/lit/ds/symlink/ds90ub9702-q1.pdf |

Note: UB953A datasheet has temperature-ramp limits on staying locked without re-initialisation (ramp-down table) [DS]; firmware must handle relock over large swings.

### 2.2 GMSL (ADI)

| Orderable P/N | Role | Temp C | AEC | Package | Supply / current | Status | Tag, source |
|---|---|---|---|---|---|---|---|
| MAX96717GTJ/VY+ | serializer 3/6G | -40..105 | grade 2 | TQFN-32 SW | VDD18 1.7-1.9, VDD 0.95-1.26, VDDIO 1.7-3.6 V; current not captured | stock not checked | [DS-idx] https://www.analog.com/media/en/technical-documentation/data-sheets/max96717.pdf (ADI download timed out) |
| MAX96724GTN/VY+ (T&R +T) | quad deserializer | -40..105 amb, Tj 125 | automotive | TQFN-56 SW 8x8 | VTERM 1.2 (37-70 mA), VDD18 (280-325 mA), VDD 1.0/1.2 (up to ~725 mA); row read from C-PHY table | +T **out of stock** at DigiKey (USD 40.74); non-T shows stock on another DigiKey page [DIST] | [DS] https://files.seeedstudio.com/wiki/reComputer-Jetson/J501/max96724.pdf ; https://www.digikey.com/en/products/detail/analog-devices-inc-maxim-integrated/MAX96724GTN-VY-T/21412074 |
| MAX96712GTB/V+ | quad deserializer (used on Orin carriers) | not verified here | - | TQFN-64 | - | - | [DIST] https://www.ovaga.com/products/detail/max96712gtb-v- |
| MAX96792A (MAX96792AGTM/VY+) / MAX96793 | GMSL3 deser / ser | -40..105 | grade 2 (96793) | 48-lead | - | USD 32.49 1ku (deser) | [DS-idx] https://analog.com/en/parametricsearch/2435 ; https://analog.com/media/en/technical-documentation/data-sheets/max96793.pdf |

No AEC grade 1 GMSL2 part was found. MAX96711/96715 (legacy GMSL1) reach +115 [DS-idx]; not recommended.

### 2.3 Which family (parts view only; lane A decides)
FPD-Link III gives the only +125 serializer, which sits in the hottest and least controllable place (camera head). Deserializers are +105 in both families. FPD III 4.16G covers this data rate with margin. GMSL2 has the larger Orin carrier/camera ecosystem (better for breadboarding). UB960 + UB954 = exactly 6 inputs, or 2x UB960 with 2 spares; 2x MAX96724 = 8 inputs.

### 2.4 USB3 and GigE (brief)
No camera or hub meeting the range was verified in this pass. USB3/GigE industrial cameras found (Basler ace 2, LUCID Triton/Phoenix) were not temperature-verified; typical catalogue ratings are far narrower than automotive [UNV]. Basler also lists GMSL ace 2 models https://www.baslerweb.com/en/shop/a2a2448-90mgc . Hub/switch silicon for USB/Ethernet was not researched here.

## 3. Connectors and cable

| Item | P/N / family | Rating | Notes | Tag, source |
|---|---|---|---|---|
| Quad mini-coax PCB plug | Rosenberger HFM **AMS29B-40MZ5-Y** (right angle, with housing; AMS29D = other coding) | -40..105; USCAR/ISO 20860-2 vib/shock; >=25 mating cycles | mates HFM quad cable jack of same coding (cable-side P/N not verified) | [DS] https://rfmw.com/datasheets/rosenberger/AMS29B-40MZ5-Y.pdf |
| Single coax PCB plug | Rosenberger FAKRA **59S2AQ-40MT5-Z_1** | -40..125 on the -Y datasheet (footnoted *); distributors list 105 for -Z | resolve footnote before relying on 125 | [DS-idx] https://products.rosenberger.com/_ocassets/db/59S2AQ-40MT5-Y_1.pdf ; [DIST] https://www.trustedparts.com/en/part/rosenberger-north-america/59S2AQ-40MT5-Z_1 |
| Power/control | Micro-D MIL-DTL-83513 (Glenair) | -55..125 (catalog up to 150), 3 A, 50 g shock / 20 g vib | jackscrew lock; flight use on LCAM; exact dash numbers not selected | [DS-idx] https://www.glenair.com/micro-d/pdf/l/mil-dtl-83513-information.pdf , https://www.glenair.com/catalogs/micro-d.pdf |
| Compact signal | Nano-D MIL-DTL-32139 | -55..125, 1 A, 100 g shock / 20 g vib, 200 cycles | | [DS-idx] https://www.glenair.com/qwikconnect/pdf/2013-october.pdf |
| Board/wire alternative | Harwin Gecko G125 (e.g. G125-MV15005L1P) | -65..150, 2.8 A single / 2 A all contacts | 1.25 mm; choose screw-lok variants and matching female | [DS-idx] https://www.harwin.com/products/G125-MV15005L1P |

**Cable**

| Cable | Temp C | Mass | Comment | Tag, source |
|---|---|---|---|---|
| Huber+Suhner RG_316_/U (item 22510079), FEP jacket, 2.5 mm, 50 ohm | rated 200; low end -55 [UNV] | ~10 g/m (RG316 generic, other vendor) | preferred lab/flight-like choice; high loss (~2 dB/m at 3 GHz by Pasternack table), keep runs short and budget against SerDes channel limit | [DS-idx] https://www.hubersuhner.com/en/shop/product/cables/coaxial-cables/flexible/22510079/rg316-50-ohm-3-ghz-200-c-2-5-mm-fep-jacket ; mass [DIST] https://www.pasternack.cn/images/ProductPDF/RG316-U-BULK.pdf |
| Leoni Dacar 302 | -40..105 | not found | PVC jacket: poor vacuum outgassing choice [UNV] | [DS] https://powerfulsignal.com/content/leoni-dacar-302-coax-cable-spec-sheet.pdf |
| Gore space cables (family) | -200..200 | not found for a coax P/N | flight path; quote needed | [DS-idx] https://www.gore.com/sites/default/files/resources/pdf/2025-09/gore-acs-space-cables-assemblies-brochure-us.pdf |

RG316 with HFM/FAKRA crimp compatibility is not verified. HFM caps the coax path at 105 C.

## 4. Power parts

| Function | P/N | Temp | Notes | Tag, source |
|---|---|---|---|---|
| Input reverse/ideal diode + disconnect | **LM74800QDRRRQ1** + external back-to-back FETs | grade 1, -40..125 | 3-65 V, -65 V reverse | [DS-idx] https://www.ti.com/lit/ds/symlink/lm7480-q1.pdf |
| eFuse (if bus <=18 V) | **TPS25940LQRVCRQ1** (A/L variant to choose) | grade 1, -40..125 amb | 2.7-18 V, 0.6-5.3 A; Active. Too small for the Orin rail alone | [DS-idx] https://www.ti.com/lit/ds/symlink/tps25940-q1.pdf |
| (rejected) | TPS26625DRCR | -40..125 | industrial, not Q1; 0.88 A | [DS-idx] https://www.ti.com/product/TPS2662 |
| Buck (logic, SerDes, PoC source) | **LM61460AASQRJRRQ1** | grade 1, Tj -40..150 | 3-36 V, 6 A, Active | [DS-idx] https://www.ti.com/lit/ds/symlink/lm61460-q1.pdf |
| PoC protector switch, 4 ch | **MAX20089ATPA/VY+** (ASIL) or non-ASIL MAX20087/8 variant | -40..125 amb | 600 mA/ch, 3-15 V camera rail, I2C current readback (useful for latch-up monitor); 2 pcs for 6 cameras; TQFN-20 SW | [DS] https://docs.rs-online.com/b1ca/A700000007028214.pdf ; [DS-idx] https://www.analog.com/media/en/technical-documentation/data-sheets/max20086-max20089.pdf |
| PoC inductor | TDK **ADL3225VM** series | -55..155 incl. self-heating, AEC-Q200 | exact value per SerDes PoC network; the older ADL3225V is only -40..105 | [DS-idx] https://product.tdk.com/system/files/dam/doc/product/inductor/inductor/smd/catalog/inductor_automotive_decoupling_adl3225vm_en.pdf |
| PoC network guidance | TI FPD-Link IV PoC app note | 125 C solutions listed | | [DS-idx] https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/5140.PoC_5F00_AppNote_5F00_97x.pdf |
| Supervisor | **TPS3703-Q1** (e.g. TPS3703A7100DSERQ1; pick threshold per rail) | grade 1 | window OV/UV; multi-rail option TPS389006-Q1 (grade 1) | [DS-idx] https://www.ti.com/product/TPS3703-Q1 |

Input bus voltage is unknown [ASSUMED 12-28 V class]; it decides eFuse choice. Orin SYS_VIN_HV is 7-20 V, up to 5.4 A [DS], so a 28 V bus needs an Orin pre-regulator (not sized here). No rad-hard power parts were researched.

## 5. Jetson AGX Orin and carriers

- Module: **Jetson AGX Orin Industrial 900-13701-0080-000**. Operating -40..85 C at thermal transfer plate (commercial modules -25..80, reject). Storage -25..80 C. 100 x 87 x 16 mm, 15-75 W, VIN 7-20 V [DS] https://media.digikey.com/pdf/Data%20Sheets/Seeed%20Technology/Jetson_AGX_Orin_Series_Data_Sheet_DS-10662-001_v1.5.pdf
- Shock/vibration (Industrial): operational 50 g 11 ms, 5 G vibration; non-operational 140 g 2 ms, 3 G [DS-idx] https://developer.nvidia.com/embedded/faq . The lander impact case must be checked against these; isolation likely needed.
- Lifecycle: available through July 2033 [DS-idx] https://developer.nvidia.com/embedded/lifecycle . Price about USD 3,747 at one reseller [DIST] https://qscompute.com/products/jetson-edge-ai/nvidia-jetson-agx-orin-industrial-900-13701-0080-000
- Carrier connector: Molex Mirror Mezz 699-pin **203456-0003** (2034560003). Source is an NVIDIA forum post and Molex/Mouser listings; the v1.7 design guide only says to use NVIDIA's Supported Components List [UNV until checked there]. https://forums.developer.nvidia.com/t/jetson-agx-orin-699-pin-connector/223994 . Family rating -55..105 C, 1 A/contact [DIST] https://www.digikey.com/en/product-highlight/m/molex/mirror-mezz-connectors . Design guide: carrier footprint is mirrored; 4x M3 screws at 4.5 in-lbf [DS] https://raspipcb.com/wp-content/uploads/2025/01/jetson-agx-orin-design-guide_DG-10653-001v1.7.pdf

Existing GMSL carriers (breadboard only; none verified for flight):

| Board | Deserializers | Temp | Source |
|---|---|---|---|
| Leopard LI-AGO-CB-GMSL2 (8 cam, FAKRA, 12-19 V, ~144 g) | 2x MAX96712 | **TBD** | [DS] https://leopardimaging.com/wp-content/uploads/2025/08/LI-AGO-CB-GMSL2_Datasheet.pdf |
| Leopard LI-AGO-BOX-GM2B (boxed, 2x quad mini-FAKRA) | - | -25..65 | [DS-idx] https://leopardimaging.com/wp-content/uploads/2025/10/LI-AGO-BOX-GM2B_Datasheet.pdf |
| Connect Tech Forge/Rogue + GMSL2 camera platform | - | not checked | [DS-idx] https://connecttech.com/product/gmsl2-plus-camera-platform-for-nvidia-jetson-agx-orin-jetson-thor-t5000 |
| Forecr RAIBOARD-AGX (railway-rugged, no GMSL verified) | - | not checked | https://hs.forecr.io/hubfs/DATASHEETS/RAIBOARD-AGX.pdf |

No FPD-Link carrier for AGX Orin module was verified; a custom carrier is expected.

## 6. Recommended BOM shortlist (per subsystem; x2 for redundancy)

| Qty | Function | Part | Temp ceiling / floor | Status / risk |
|---|---|---|---|---|
| 1 | Compute | NVIDIA AGX Orin Industrial 900-13701-0080-000 | -40..85 (plate); storage -25..80 | to 2033; heaters needed |
| 1 | Module connector | Molex 203456-0003 | -55..105 [DIST] | confirm in NVIDIA component list |
| 6 | Sensor | ST VB56G4ACGK | Tj -40..125, grade 2 | Active; driver and ambient limits open |
| 6 | Serializer | TI DS90UB953ATRHBRQ1 | -40..125, grade 1 | Active |
| 1 | Deserializer (4 ch) | TI DS90UB960WRTDRQ1 | -40..105 | Active |
| 1 | Deserializer (2 ch) | TI DS90UB954TRGZRQ1 | -40..105 | Active; or a second UB960 for spares |
| 2 | PoC protector | ADI MAX20089ATPA/VY+ | -40..125 | stock not checked |
| set | PoC inductors | TDK ADL3225VM | -55..155 | values TBD |
| 1 | Input protection | LM74800QDRRRQ1 + FETs | -40..125 | bus voltage TBD |
| n | Buck | LM61460AASQRJRRQ1 | Tj 150 | |
| n | Supervisor | TPS3703-Q1 variants | -40..125 | |
| 6 | Camera coax | HFM quad AMS29B-40MZ5-Y at carrier (2 pcs), or FAKRA 59S2AQ x6 | -40..105 (FAKRA maybe 125) | retention/vibration test needed |
| 6 runs | Coax | RG316 class / Gore space coax | to 200 | ~10 g/m; connector compatibility open |
| - | Power/control harness | Micro-D MIL-DTL-83513 (or Nano-D) | -55..125 | dash numbers TBD |

GMSL alternative (if lane A picks GMSL): MAX96717GTJ/VY+ x6, MAX96724GTN/VY+ x2, both -40..105. COTS breadboard: STURDeCAM57 or Leopard/D3 AR0234 modules on a LI-AGO-CB-GMSL2, bench only.

## 7. Open items
- VB56G4A: full datasheet, storage temperature, price/stock, L4T driver, operation through UB953A.
- Orin: written NVIDIA position on storage/survival below -25 C; connector in Supported Components List.
- Radiation (TID/SEL) for every active part; none verified.
- Outgassing (ASTM E595) for lens adhesive, connectors, cable jackets; COTS lenses are unrated here.
- Lens selection and camera housing were not researched.
- Stock/lifecycle checked only where stated; "Active" from TI datasheet addenda reflects the addendum date, not live stock.
