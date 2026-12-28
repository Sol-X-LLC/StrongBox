#!/usr/bin/env python3
"""Build ratings-citations.csv from the data sheet PDFs (kept outside the repo).

Each quoted line is read from the named page of the PDF; a pattern that does not match stops the run.
usage: cite.py <pdf-dir> <results-r4-dir> <out-dir>      (needs pdftotext)
"""
import csv, hashlib, os, re, subprocess, sys

PDF, RES, OUT = sys.argv[1:4]
TI = "https://www.ti.com/lit/ds/symlink/%s.pdf"
WB = "https://web.archive.org/web/%sid_/%s"
S = "https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/"
PIM = "https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/"


def quote(pdf, page, pats):
    """Return the lines of one PDF page that match each pattern, whitespace collapsed."""
    text = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), f"{PDF}/{pdf}", "-"],
                          check=True, capture_output=True, text=True).stdout.splitlines()
    out = []
    for p in pats:
        hit = [" ".join(l.split()) for l in text if re.search(p, l)]
        if not hit:
            sys.exit(f"NO MATCH {pdf} p{page} {p!r}")
        out.append(hit[0])
    return " | ".join(out)


SPEC = {}   # mpn -> dict


def add(mpn, lo, hi, kind, pdf, url, doc, page, pats, note="", live="", extra=()):
    q = quote(pdf, page, pats)
    pages = [str(page)]
    for pg, ps in extra:
        q += f" || p{pg}: " + quote(pdf, pg, ps)
        pages.append(str(pg))
    SPEC[mpn] = dict(lo=lo, hi=hi, kind=kind, url=url, doc=doc, page=" ".join(pages), quote=q, status="CITED",
                     sha=hashlib.sha256(open(f"{PDF}/{pdf}", "rb").read()).hexdigest(), note=note)


INF = "https://www.infineon.com/assets/row/public/documents/30/49/infineon-ez-usb-tmhx3-automotive-usb-3-datasheet-en.pdf"
add("CYUSB3314-88LTXS", -40, 105, "Ta (conflicting: see note)", "hubauto.pdf", INF, "Infineon 002-11899 Rev. *H (2024-12-18)", 41,
    [r"Operating temperature .*105"],
    "CONFLICT in the same sheet: p41 Table 8 and the p44 grade-S code give -40..+105 C (QFN); p45 Table 13 gives TA -40..85 C "
    "and TJ -40..125 C. Rev. *E (the revision bom.csv cites) has the same p45 table. TJC 88-QFN is 6.9 K/W on p45.",
    extra=[(44, [r"S = Automotive grade-S"]), (45, [r"^\s*TA\s+Operating ambient", r"^\s*TJ\s+Operating junction"])])
add("HD3SS3220IRNHR", -40, 85, "Ta", "hd3ss3220.pdf", TI % "hd3ss3220", "TI SLLSES1E (rev. July 2025)", 5,
    [r"TA\s+Operating free-air.*HD3SS3220I\)"])
add("TPS25940AQRVCRQ1", -40, 125, "Tj", "tps25940-q1.pdf", TI % "tps25940-q1", "TI SLVSDJ0E", 5, [r"TJ\s+Operating junction temperature"])
add("TPS62813QWRWYRQ1", -40, 150, "Tj", "tps62813-q1.pdf", TI % "tps62813-q1", "TI SLVSDU1K", 5, [r"TJ\s+Operating junction temperature"],
    "bom.csv and the model used 125 C; the sheet's recommended TJ is 150 C. 125 C is kept for the verdict (stricter).")
add("TPS2553QDBVRQ1", -40, 125, "Tj", "tps2553-q1.pdf", TI % "tps2553-q1", "TI SLVSBD0B", 4,
    [r"Operating virtual junction\s+IOUT", r"temperature \(1\)\s+IOUT"], "125 C applies up to 1.2 A output; 105 C above 1.2 A.")
add("SN74LVC1G02BDBVRQ1", -40, 125, "Ta", "sn74lvc1g02-q1.pdf", TI % "sn74lvc1g02b-q1", "TI SLVSLN9 (May 2026)", 4,
    [r"TA\s+Operating free-air temperature"], extra=[(16, [r"SN74LVC1G02BDBVRQ1"])])
add("SN74LVC244AQPWRQ1", -40, 125, "Ta", "sn74lvc244a-q1.pdf", TI % "sn74lvc244a-q1", "TI SCAS790D (rev. February 2026)", 6,
    [r"temperature\s+All other packages"])
for m, f, d in (("TPD4E02B04QDQARQ1", "tpd4e02b04-q1", "TI SLVSDZ2A"), ("TPD4E05U06QDQARQ1", "tpd4e05u06-q1", "TI SLVSCO7C"),
                ("TPD1E10B06QDPYRQ1", "tpd1e10b06-q1", "TI SLVSDN7B")):
    add(m, -40, 125, "Ta", f + ".pdf", TI % f, d, 4, [r"TA\s+Operating free-air temperature"])
add("SMBJ6.0A", -55, 150, "Tj", "bourns.pdf", "https://www.bourns.com/docs/Product-Datasheets/SMBJ-Q.pdf", "Bourns SMBJ-Q series", 1,
    [r"Operating Temperature Range\s+TJ"], "Rating is for the -Q ordering code (bom.csv: order SMBJ6.0A-Q).")
add("Coilcraft XEL4030-471MEB", -40, 125, "Ta", "coilcraft.pdf", "https://www.coilcraft.com/pdfs/xel4030.pdf",
    "Coilcraft Document 1321-1 (rev. 02/19/26)", 1, [r"Ambient temperature .40.C to \+125"])
add("KEMET T598D157M010ATE045", -55, 125, "Tc (category temperature)", "kemet.pdf", "https://content.kemet.com/datasheets/KEM_T2073_T59X.pdf",
    "KEMET T2073_T59X (2025-11)", 6, [r"T597 and T598 the qualification plan"], "Voltage derating above the rated temperature is not evaluated here.",
    extra=[(3, [r"Operating Temperature\s+.55"])])
USBC = WB % ("20240704053509", "https://tools.molex.com/pdm_docs/ps/PS-105448-001.pdf")
add("Molex 105450-0101", -30, 85, "operating (ambient/terminal not stated)", "usbc.pdf", USBC,
    "Molex PS-105448-001 (series list on p1 includes 105450)", 1, [r"Operating:", r"Series number:.*105450"],
    "Web archive copy of the Molex URL (the live server did not answer).")
MF = WB % ("20250727054823", "https://tools.molex.com/pdm_docs/ps/PS-43045-001.pdf")
for m in ("Molex 43045-0412", "Molex 43045-1412", "Molex 43045-2012"):
    add(m, -40, 105, "operating, includes 30 K contact rise", "mf.pdf", MF, "Molex PS-43045 rev. P4 (2021-06-03)", 9,
        [r"Minimum temperature \(operating", r"Header\s+125", r"Operating temperature values include"],
        "Web archive copy. The table gives 125 or 105 C by header variant; 105 C is used (stricter). p9 also gives a rated field "
        "temperature of 65 C for 10 years (EIA-364-1000), not evaluated here.")
PAN = "https://industrial.panasonic.com/cdbs/www-data/pdf/"
ERJ_NOTE = "Series data sheet; category temperature is bounded by case temperature (footnote on the same page)."
for m in ("ERJ2RKF1001X ERJ2RKF1002X ERJ2RKF1003X ERJ2RKF1962X ERJ2RKF2000X ERJ2RKF2002X ERJ2RKF2003X ERJ2RKF2202X "
          "ERJ2RKF4422X ERJ2RKF4701X ERJ2RKF6041X ERJ2RKF6492X ERJ2RKF6802X ERJ2RKF68R0X ERJ2RKF6981X ERJ2RKF8872X "
          "ERJ2RKF9092X ERJ3EKF1004V ERJ6ENF1501V").split():
    add(m, -55, 155, "Tc (category)", "pan-304.pdf", PAN + "RDA0000/AOA0000C304.pdf", "Panasonic AOA0000C304 (Oct. 2021)", 3,
        [r"ERJ2RK", r"ERJ3EK", r"ERJ6EN", r"-55 to .155"], ERJ_NOTE)
add("ERJ2GE0R00X", -55, 155, "Tc (category)", "pan-301.pdf", PAN + "RDA0000/AOA0000C301.pdf", "Panasonic AOA0000C301 (Oct. 2021)", 2,
    [r"ERJ2G\s+50 m", r"-55 to .155"], ERJ_NOTE)
add("ERJ-PA2D8873X", -55, 155, "Tc (category)", "pan-331.pdf", PAN + "RDO0000/AOA0000C331.pdf", "Panasonic AOA0000C331", 2,
    [r"ERJPA2", r"55 to .155"], "p5 runs the ERJPA2 environmental tests at +125 C; 125 C still leaves more than 45 K here.")
add("Murata BLM21PG221SN1D", -55, 125, "Ta (operating)", "blm.pdf",
    WB % ("2025", "https://www.murata.com/en-sg/products/productdata/8796738977822/ENFA0005.pdf"), "Murata JENF243A_0005AE-01", 1,
    [r"Operating temperature range", r"BLM21PG221SN1D"], "Web archive copy of the Murata URL.")
CAPS = {"GCM033C71A104KE02D": ("GCM033C71A104KE02", 2, "20251007045644", S + "GCM033C71A104KE02-01A.pdf"),
        "GCM033R71A103KA03D": ("GCM033R71A103KA03", 1, "2025", S + "GCM033R71A103KA03-01.pdf"),
        "GCM033R71E102KA03D": ("GCM033R71E102KA03", 1, "2025", S + "GCM033R71E102KA03-01.pdf"),
        "GCM1555C1H100JA16D": ("GCM1555C1H100JA16", 1, "2025", S + "GCM1555C1H100JA16-01A.pdf"),
        "GCM1555C1H6R0DA16D": ("GCM1555C1H6R0DA16", 1, "2025", S + "GCM1555C1H6R0DA16-01.pdf"),
        "GCM155C71A105KE38D": ("GCM155C71A105KE38", 2, "20251210132337", PIM + "GCM155C71A105KE38-01A-EN_PDF_CERAMICCAPACITORSMD"),
        "GCM155R71C104KA55D": ("GCM155R71C104KA55", 1, "20240228180458", S + "GCM155R71C104KA55-01.pdf"),
        "GCM155R71E104KE02D": ("GCM155R71E104KE02", 1, "20251105212701", S + "GCM155R71E104KE02-01.pdf"),
        "GCM155R71E223KA55D": ("GCM155R71E223KA55", 1, "20230617223432", S + "GCM155R71E223KA55-01A.pdf"),
        "GCM155R71H103KA55D": ("GCM155R71H103KA55", 1, "2025", S + "GCM155R71H103KA55-01.pdf"),
        "GCM188R71H103KA37D": ("GCM188R71H103KA37", 1, "2025", S + "GCM188R71H103KA37-01.pdf"),
        "GCM188R71H104KA57D": ("GCM188R71H104KA57", 1, "20230305202923", S + "GCM188R71H104KA57-01.pdf"),
        "GCM21BR71A106KE22L": ("GCM21BR71A106KE22", 1, "20240815185152", S + "GCM21BR71A106KE22-01.pdf"),
        "GRT21BC71E106KE13L": ("GRT21BC71E106KE13", 2, "20261011025002", PIM + "GRT21BC71E106KE13-01A-EN_PDF_CERAMICCAPACITORSMD"),
        "GRT21BD71A226ME13L": ("GRT21BD71A226ME13", 2, "2025", S + "GRT21BD71A226ME13-01A.pdf")}
for mpn, (stem, page, ts, url) in CAPS.items():
    add(mpn, -55, 125, "operating (capacitor temperature)", f"cap-{stem}.pdf", WB % (ts, url), f"Murata reference sheet {stem}", page,
        [r"-55 to 125"], "Web archive copy of the Murata URL.")
SPEC["Murata XRCGE26M000FXA2AR0"] = dict(
    lo=-40, hi=125, kind="not cited", url="https://www.murata.com/en-eu/news/timingdevice/crystalu/2023/0619", doc="", page="",
    quote="(series announcement, not a data sheet) Operating temperature range -40 C to 125 C", sha="", status="NOT-FOUND",
    note="Missing: the Murata data sheet / reference specification for XRCGE26M000FXA2AR0 (rating page). "
         "The product server refused automated reads.")

parts = list(csv.DictReader(open(f"{RES}/part_temps.csv")))
refs, model = {}, {}
for r in parts:
    refs.setdefault(r["mpn"], set()).add(r["ref"])
    model[r["mpn"]] = (int(r["rated_min_C"]), int(r["rated_max_C"]))
if set(refs) != set(SPEC):
    sys.exit(f"MPN mismatch: missing {set(refs) - set(SPEC)} extra {set(SPEC) - set(refs)}")
os.makedirs(OUT, exist_ok=True)
with open(f"{OUT}/ratings-citations.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("part mpn qty rating_min_C rating_max_C kind model_min_C model_max_C compared_against source_url doc_rev page quoted_text pdf_sha256 status note".split())
    for mpn in sorted(SPEC):
        s = SPEC[mpn]
        rs = sorted(refs[mpn], key=lambda x: (re.sub(r"\d", "", x), int(re.sub(r"\D", "", x))))
        w.writerow([" ".join(rs), mpn, len(rs), s["lo"], s["hi"], s["kind"], *model[mpn],
                    "solved board temperature under the part (mesh corrected)", s["url"], s["doc"], s["page"], s["quote"], s["sha"],
                    s["status"], s["note"]])
print(len(SPEC), "MPNs;", sum(s["status"] == "CITED" for s in SPEC.values()), "CITED")
