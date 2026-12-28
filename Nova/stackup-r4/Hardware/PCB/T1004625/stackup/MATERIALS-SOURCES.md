# Materials comparison: sources (accessed 2026-12-27 UTC, public pages only, no login, no vendor contact)

Files: `materials-comparison.csv` (12 materials, 28 columns), `constructions.csv` (Isola 370HR / FR408HR / I-Speed / 185HR
core + prepreg tables, parsed by `../isola_tables.py` from the product-page HTML), raw downloads + extracted text in `dl/`
(sha256 in `dl-sha256.txt`). Builder: `../build_materials_csv.py`. PDF text: `../pdf2txt.py` (pdfplumber).
Evidence class: PUBLISHED datasheet typical values (not guaranteed, not measured by us).

| Material | Source (fetched) | Revision | Hosted by |
|---|---|---|---|
| RO4003C | https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/data-sheets/ro4000-laminates-ro4003c-and-ro4350b---data-sheet.pdf | PUB 92-004, 080322 | manufacturer |
| RO4450F | https://www.epectec.com/downloads/Rogers-RO4400-Series-Data-Sheet.pdf ; fab guide https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/fabrication-information/fabrication-guidelines-ro4400-bonding-layers.pdf | PUB 92-150, 060515 (old) | distributor copy + manufacturer fab guide |
| Rogers outgassing | https://www.rogerscorp.com/-/media/project/rogerscorp/documents/advanced-electronics-solutions/english/properties---detailed-characteristics/low-outgassing-characteristics-of-rogers-laminates-approved-for-spacecraft-applications.pdf | PUB 92-304, 112624 | manufacturer |
| 370HR | https://www.isola-group.com/wp-content/uploads/data-sheets/370hr.pdf (rev C 2021-04-15); https://www.isola-group.com/wp-content/uploads/data-sheets/370hr_2.pdf (2017, has UL MOT 130 C); constructions https://www.isola-group.com/?p=5218 | C | manufacturer |
| 185HR | https://www.isola-group.com/wp-content/uploads/data-sheets/185hr-laminate-and-prepreg.pdf ; https://www.isola-group.com/?p=4727 | D | manufacturer |
| FR408HR | https://www.isola-group.com/wp-content/uploads/data-sheets/fr408hr-laminate-and-prepreg.pdf ; https://www.isola-group.com/?p=5190 | F | manufacturer |
| I-Speed | https://www.isola-group.com/wp-content/uploads/data-sheets/i-speed-laminate-and-prepreg.pdf ; https://www.isola-group.com/?p=5214 | I | manufacturer |
| S1000-2M | https://a-contract.ru/fileadmin/datasheets/base-material/S1000-2M.pdf ; https://www.mclpcb.com/wp-content/uploads/2021/05/Shengyi-S1000-2M-DS.pdf | US sheet rv1 2/17 | distributor copies |
| IT-180A | https://www.mclpcb.com/wp-content/uploads/2021/05/IT-180A-datasheet.pdf | REV 02-11 (old) | distributor copy |
| Megtron 4 R-5725 | https://industrial.panasonic.cn/content/data/EM/PDF/DataS_MEGTRON4_R-5725_en_202410.pdf ; https://a-contract.ru/fileadmin/datasheets/base-material/R5725-Megtron-4.pdf (Jan 2014, No.14012432, has Td, water abs., slash sheet, core constructions) | 202410 / 2014 | manufacturer / distributor copy |
| Megtron 6 R-5775 | https://industrial.panasonic.com/cdbs/www-data/pdf/EMB0000/ast-ind-393576.pdf | 202410 | manufacturer |
| TU-872 SLK | https://www.hemeixinpcb.com/images/TUC-TU-872SLK.pdf | DS1402023A (2012, old) | distributor copy |
| Arlon 85N | https://insulectro.com/wp-content/uploads/2023/08/85N.pdf (v1.7) ; https://www.epectec.com/downloads/ARLON-85N-Data-Sheet.pdf (0901-R2, 2000) | v1.7 / 2000 | distributor copies |
| NASA outgassing | https://data.nasa.gov/docs/legacy/Outgassing_Db/Outgassing_Db_rows.csv (12,859 data rows; ASTM E595, 125 C / 24 h vacuum) | legacy export, as downloaded | NASA |

## Outgassing search (what was searched)
Case-insensitive grep of the NASA CSV for: RO4/RO 4/4450, ISOLA/370HR/FR408/185HR/I-SPEED/P95/P96, MEGTRON/PANASONIC/R-57,
SHENGYI/S1000, ITEQ/IT-180, TU-872/TAIWAN UNION, 85N, FR4/FR-4.
Hits: `RO4003 CU CLAD GLASS REINFORCED HYDROCARBON CERAMIC` GSC24339 TML 0.06 / CVCM 0.00 / WVR 0.02; `RO 4350B` GSC31351
0.11/0.00/0.02; `LAMINATE 85N NON MDA POLYIMIDE` GSC22315 0.78/0.01/0.27; `LAMINATE 85N POLYIMIDE W/O COPPER` GSC19315
0.84/0.01/0.62. RO4450F is not in the NASA CSV; its 0.37/0.05/0.02 comes from Rogers pub 92-304 (table titled "NASA
Outgassing Results 125 C"). No entry for any Isola, Shengyi, ITEQ, Panasonic or TUC product: UNMEASURED. Only generic,
unbranded FR-4 rows exist (TML 0.12-0.42 %, CVCM 0.00-0.02 %, e.g. GSC23727, GSC17818 "FR-4 multi layer PCB w/ solder mask"
0.35/0.01/0.14); they indicate the class, not these products. Screening limits: TML < 1.0 %, CVCM < 0.10 %.

## Values NOT confirmed from a fetched source (also flagged in the CSV)
- RO4003C / RO4450F IPC-4103 slash sheets; Megtron 6 slash sheet, Td (410 C) and water absorption: UNVERIFIED-FROM-MEMORY.
- S1000-2M slash sheets; S1000-2M Dk/Df at 2-5 GHz (graph only, no table): UNVERIFIED.
- RO4450F Dk/Df at 2.5 or 5 GHz: not published (10 GHz only). RO4003C Dk at 2.5/5 GHz: only design Dk 3.55 (8-40 GHz)
  and process Dk 3.38 (10 GHz); Df 0.0021 at 2.5 GHz is published.
- Megtron 4/6 Dk/Df at 2-5 GHz: not in fetched sheets (Megtron 4: 1 GHz and 13 GHz; Megtron 6: 13 GHz only).
- TU-872 SLK z-CTE in ppm/C; UL MOT for all except 370HR (2017 sheet) and TU-872 SLK; T260/T288 for Rogers.
- Arlon 85N: no GHz Dk/Df published; v1.7 table poorly extracted, z-CTE ppm from the 2000 sheet.
- I-Speed T288 cell blank in extraction. Old revisions: IT-180A (2011), TU-872 SLK (2012), RO4450F (2015), S1000-2M (2017).

## Construction facts that matter for the stackup audit
- RO4450F exists in ONE ply thickness, 0.004 in (0.101 mm) pressed between flat surfaces; one ply fills at most 0.0018 in
  (46 um) total copper; RO4003C cores exist only at 0.008/0.012/0.016/0.020/0.032/0.060 in.
- Isola prepreg thicknesses are table values; resin lost into adjacent copper patterns must be subtracted by the user.
