#!/usr/bin/env python3
"""Generate bom.csv, the only T1004625 bill of materials.

usage: generate_bom.py [--check] [--schematic-only]
  --check: fail if bom.csv is stale; --schematic-only: skip the board cross-check (a variant schematic
  whose board is not drawn yet; never for a release BOM)

Inputs:
  *.kicad_sch   every board part (refs, value, footprint, MPN, DNP)
  *.kicad_pcb   cross-check only: same refs and values as the schematic
  harness.json  off-board cables and mating connectors
  bom-datasheets.csv  datasheet document, page and storage range per MPN, as read
  bom-mpn.csv   MPNs for parts the schematic gives only a value (keyed by value
                and footprint), with the page each ordering code was read from.
                A row whose note names PCB-REQUEST may match no board part.
  bom-stock.csv dated distributor stock, lifecycle and lead time, keyed by MPN
                (DigiKey unless its source column says otherwise)
  OFF_BOARD     below: items that are in neither (cameras, thermal, hardware)
Series evidence for bom-mpn.csv (read 2026-12-26): value, voltage and tolerance
of each code from the Findchips or jlcsearch (LCSC data) page in its row; Murata
GCM/GRT are the makers' automotive AEC-Q200 ranges; Panasonic ERJ-2RK/3EK/6EN/2GE
are AEC-Q200 per na.industrial.panasonic.com series page 57490; ERJ-PA2D per
DigiKey.
Ratings come from RATINGS below, keyed by MPN; an MPN without an entry is
written as UNVERIFIED, never guessed. Standard library only.
"""
import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "T1004625-Orin-Camera-Connection"
NO_MPN = "value only: MPN not selected"
COLUMNS = ["section", "qty", "refs", "value", "manufacturer", "mpn", "footprint",
           "dnp", "status", "temp_c", "grade", "notes",
           "stock", "lifecycle", "lead_weeks", "stock_as_of", "grade1_coverage",
           "datasheet_doc", "datasheet_page", "storage_c"]
# Footprint libraries that are copper or holes, not purchased parts.
NOT_PURCHASED = ("TestPoint:", "MountingHole:", "Fiducial:")

# Ratings as read on 2026-12-26 from the datasheets and distributor pages cited in
# fab-rfq/bom-sourcing.md and parts-decisions.md. "grade" is the AEC claim found.
TI, MOLEX = "Texas Instruments", "Molex"
RATINGS = {
    "CYUSB3314-88LTXS": ("Infineon", "-40..+105", "AEC-Q100 grade S", "Fails +125C operating; replaces -88LTXI (pin and strap diff clean)"),
    "HD3SS3220IRNHR": (TI, "-40..+85", "none", "Fails +125C operating; no -Q1 version found"),
    "HD3SS3212IRKSR": (TI, "-40..+85", "none", "Fails +125C operating; -Q1 version (HD3SS3212-Q1, -40..+105) has 2 dB worse typical return loss at 2.5 GHz"),
    "TUSB321AIRWBR": (TI, "-40..+85", "none", "Fails +125C operating; no -Q1 version found"),
    "TPS25940AQRVCRQ1": (TI, "-40..+125", "AEC-Q100 grade 1", ""),
    "TPS62813QWRWYRQ1": (TI, "-40..+125", "AEC-Q100 grade 1", ""),
    "TPS2553QDBVRQ1": (TI, "-40..+125", "AEC-Q100 grade 1", ""),
    "SN74LVC1G02BDBVRQ1": (TI, "-40..+125", "AEC-Q100 grade 1", ""),
    "SN74LVC244AQPWRQ1": (TI, "-40..+125", "AEC-Q100, grade not stated", ""),
    "TPD4E02B04QDQARQ1": (TI, "-40..+125", "AEC-Q101", ""),
    "TPD4E05U06QDQARQ1": (TI, "-40..+125", "AEC-Q101", ""),
    "TPD1E10B06QDPYRQ1": (TI, "-40..+125", "AEC-Q101", ""),
    "KEMET T598D157M010ATE045": ("KEMET", "-55..+125", "AEC-Q200", ""),
    "Murata XRCGE26M000FXA2AR0": ("Murata", "-40..+125", "AEC-Q200", ""),
    "Coilcraft XEL4030-471MEB": ("Coilcraft", "-40..+125", "AEC-Q200 grade 1", "Datasheet 1321-1; land matches the fitted footprint"),
    "Murata BLM21PG221SN1D": ("Murata", "-55..+125", "none", "2 A at 85C, 1.25 A at 125C (Murata product page)"),
    "SMBJ6.0A": ("Bourns", "-55..+150", "AEC-Q101", "Rating is for Bourns SMBJ6.0A-Q; order that code"),
    "MUSBRM1CBQ0": ("Amphenol", "-40..+105", "none", "Screw lock; no g rating published; fails +125C"),
    "Molex 105450-0101": (MOLEX, "-30..+85", "none", "No screw lock"),
    "Molex 43045-0412": (MOLEX, "-40..+105", "none", "Fails +125C"),
    "Molex 43045-1412": (MOLEX, "-40..+105", "none", "Fails +125C"),
    "Molex 43045-2012": (MOLEX, "-40..+105", "none", "Fails +125C"),
    "U3HLA01C12-010": ("Newnex", "-30..+80 (reseller figure)", "none", ""),
    "U4S5C02C02-010": ("Newnex", "UNVERIFIED", "none", "Vendor confirmation required"),
    "CBL-S-M5-3P-PT-5M0-S": ("Ximea", "-25..+80 (connector class)", "none", ""),
}
# Schematic MPN strings that start with the maker's name.
MAKERS = ("Molex", "KEMET", "Murata", "Coilcraft", "NDK", "Amphenol")

# (qty, refs, value, manufacturer, mpn, temp_c, grade, status, notes)
TBD = "SPEC-TBD"
OFF_BOARD = [
    (1, "J9-MATE", "Micro-Fit receptacle 2x2 for J9 (W15 board end)", "Molex", "43025-0400", "-40..+105", "none",
     "verify mate", "Plus 43030 terminals"),
    (1, "J10-MATE", "Micro-Fit receptacle 2x10 for J10 (sync pigtails)", "Molex", "43025-2000", "-40..+105", "none",
     "verify mate", "Plus 43030 terminals, 26 AWG"),
    (1, "J11-MATE", "Micro-Fit receptacle 2x7 for J11 (W16 board end)", "Molex", "43025-1400", "-40..+105", "none",
     "verify mate", "Plus 43030 terminals, 26 AWG"),
    (6, "CAM1-CAM6", "5 MP USB3 camera", "Ximea", "MU051CG-SY", "0..50 operating; -25..+70 storage", "none",
     "SELECTED (task prompt)", "Fails -40 and +125"),
    (2, "HEATER-HUB", "Polyimide film heater, dual circuit", "", "", "zone rating with margin", "none", TBD,
     "Separate heater feed, not J9; independent cutout"),
    (12, "HEATER-CAM", "Polyimide film heater, dual circuit, 6 camera zones", "", "", "zone rating with margin", "none", TBD,
     "Outgassing screen"),
    (8, "SENSOR-TEMP", "Zone temperature sensor", "", "", "-40..+125 required", "UNVERIFIED", TBD,
     "Not on the board schematic"),
    (1, "SUPERVISOR", "Thermal interlock / power inhibit", "", "", "-40..+125 required", "UNVERIFIED", TBD,
     "Not on the board schematic"),
    (1, "COLDPLATE", "Aluminium cold plate / enclosure, gap pads, thermal strap", "", "", "n/a", "none", TBD,
     "See thermal-mech/; sink temperature is a programme input"),
    (1, "MLI", "MLI blanket and low-conductivity mounts", "", "", "n/a", "none", TBD, "Outgassing screen"),
    (1, "HARDWARE", "Mounting screws, P-clamps, strain relief, labels (lot)", "", "", "n/a", "none", TBD,
     "Clamp every cable near its plug"),
]


# Part changes asked for on 2026-12-26 (parts-decisions.md): refs -> MPN. Any ref
# that does not carry its MPN in the schematic is listed as "not-applied".
PORTS = range(1, 9)
SWAPS = [
    ("U1 U2", "CYUSB3314-88LTXS"),
    ("U3 U4", "TPS25940AQRVCRQ1"),
    ("U5 U6 U7 U8", "TPS62813QWRWYRQ1"),
    ("L101 L102 L201 L202", "XEL4030-471"),
    ("UP3 UP4 UP5 UP6 UP7 UP8", "TPS2553QDBVRQ1"),
    ("UG3 UG4 UG5 UG6 UG7 UG8", "SN74LVC1G02BDBVRQ1"),
    ("US1 US2", "SN74LVC244AQPWRQ1"),
    ("C3011 C4011 C5011 C6011 C7011 C8011", "T598D157M010ATE045"),
    ("Y1 Y2", "XRCGE26M000FXA2AR0"),
    (" ".join(f"J{n}" for n in PORTS), "MUSBRM1CBQ0"),
    (" ".join(f"D{n}0{k}" for n in PORTS for k in (1, 2)), "TPD4E02B04QDQARQ1"),
    (" ".join(f"D{n}03" for n in PORTS), "TPD4E05U06QDQARQ1"),
    (" ".join(f"D{n}04" for n in PORTS), "TPD1E10B06QDPYRQ1"),
]


def not_applied(parts):
    rows = []
    for refs, mpn in SWAPS:
        missing = [r for r in refs.split()
                   if r not in parts or mpn not in parts[r]["mpn"] + " " + parts[r]["value"]]
        if missing:
            now = sorted({parts[r]["mpn"] or parts[r]["value"] for r in missing if r in parts})
            rows.append(["not-applied", len(missing), " ".join(missing), "asked: " + mpn, "", "", "", "",
                         "NOT APPLIED", "", "", "board has: " + (", ".join(now) or "nothing at these refs")])
    return rows


# ---------------------------------------------------------------- s-expressions
def parse(text):
    stack = [[]]
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif tok[0] == '"':
            stack[-1].append(re.sub(r"\\(.)", r"\1", tok[1:-1]))
        else:
            stack[-1].append(tok)
    return stack[0][0]


def kids(node, tag):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def props(node):
    return {p[1]: p[2] for p in kids(node, "property")}


def flag(node, tag, default="no"):
    found = kids(node, tag)
    return (found[0][1] if found else default) == "yes"


def schematic_parts(path):
    parts = {}
    for sym in kids(parse(path.read_text()), "symbol"):
        p = props(sym)
        ref = p.get("Reference", "")
        if not kids(sym, "lib_id") or ref.startswith("#"):
            continue
        if not flag(sym, "in_bom", "yes") or p.get("Footprint", "").startswith(NOT_PURCHASED):
            continue
        parts[ref] = dict(value=p.get("Value", ""), fp=p.get("Footprint", ""),
                          mpn=p.get("MPN", "").strip(), dnp=flag(sym, "dnp"))
    return parts


def pcb_values(path):
    out = {}
    for fp in kids(parse(path.read_text()), "footprint"):
        p = props(fp)
        out[p.get("Reference", "")] = p.get("Value", "")
    return out


# ---------------------------------------------------------------- rows
def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def rating(mpn):
    return RATINGS.get(mpn, ("", "UNVERIFIED", "UNVERIFIED", ""))


def mapping():
    with open(HERE / "bom-mpn.csv", newline="") as f:
        return {(r["value"], r["footprint"]): r for r in csv.DictReader(f)}


def board_rows(parts):
    table, used = mapping(), set()
    groups = {}
    for ref, p in parts.items():
        # Connector values are functional labels (one MPN, different labels).
        value = "" if ref.startswith("J") and p["mpn"] else p["value"]
        groups.setdefault((value, p["mpn"], p["fp"], p["dnp"]), []).append(ref)
    rows = []
    for (value, mpn, fp, dnp), refs in groups.items():
        refs.sort(key=natural)
        value = value or " / ".join(parts[r]["value"] for r in refs)
        if mpn:
            mfr, temp, grade, note = rating(mpn)
            mfr = mfr or next((m for m in MAKERS if mpn.startswith(m + " ")), "")
            status = "MPN" if mpn in RATINGS else "MPN, rating UNVERIFIED"
        else:
            mfr, temp, grade, note = "", "UNVERIFIED", "UNVERIFIED", ""
            status = NO_MPN
            key = (value, fp.split(":")[-1])
            m = table.get(key)
            if m:
                used.add(key)
                note = m["note"]
                if m["mpn"]:
                    mpn, mfr, temp, grade = m["mpn"], m["manufacturer"], m["temp_c"], m["grade"]
                    status = "MPN from bom-mpn.csv"
                    note = "; ".join(x for x in (m["rating"], note) if x)
        rows.append(["board", len(refs), " ".join(refs), value, mfr, mpn, fp,
                     "DNP" if dnp else "", status, temp, grade, note])
    stray = sorted(k for k in set(table) - used if "PCB-REQUEST" not in table[k]["note"])
    if stray:
        sys.exit(f"bom-mpn.csv rows that match no board part: {stray}")
    return sorted(rows, key=lambda r: natural(r[2]))


def harness_rows(doc, parts):
    """Cables, and the mating halves of harness connectors (not the board parts)."""
    rows = []
    cable_parts = {p["id"]: p for p in doc["cableParts"]}
    for pid, n in Counter(c["partId"] for c in doc["cables"]).items():
        p = cable_parts[pid]
        refs = " ".join(sorted((c["id"] for c in doc["cables"] if c["partId"] == pid), key=natural))
        _, temp, grade, note = rating(p["partNumber"])
        rows.append(["cable", n, refs, p["description"], p["manufacturer"], p["partNumber"],
                     "", "", "harness.json", temp, grade, note])
    conn_parts = {p["id"]: p for p in doc["connectorParts"]}
    off = [c for c in doc["connectors"] if c["id"] not in parts]
    for pid, n in Counter(c.get("partId") for c in off).items():
        p = conn_parts[pid]
        refs = " ".join(c["id"] for c in off if c.get("partId") == pid)
        rows.append(["connector (off-board end)", n, refs, p["description"], p["manufacturer"],
                     p["partNumber"], "", "", "harness.json", "UNVERIFIED", "UNVERIFIED",
                     "Some are on equipment already bought (camera, Orin); check before ordering"])
    return rows


def coverage(temp, grade):
    """Grade 1 = -40..+125 C. Only the range and AEC claim already in the row are used."""
    if "required" in temp:  # a requirement for an unselected part, not a rating
        return "UNVERIFIED"
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", temp)
    if not m:
        return "n/a" if temp == "n/a" else "UNVERIFIED"
    if int(m[1]) > -40 or int(m[2]) < 125:
        return "NO"
    return "range+AEC" if grade.startswith("AEC") else "range only (no AEC)"


def add_stock(rows):
    with open(HERE / "bom-stock.csv", newline="") as f:
        stock = {r["mpn"]: r for r in csv.DictReader(f)}
    # document, page and storage range as read (bom-datasheets.csv); a part without a row is flagged, never guessed
    with open(HERE / "bom-datasheets.csv", newline="") as f:
        sheets = {r["mpn"]: r for r in csv.DictReader(f)}
    for r in rows:
        key = re.sub(r"^(Murata|Coilcraft|KEMET|Molex) ", "", r[5])
        s = stock.get(key)
        r += [s["stock"], s["lifecycle"], s["lead_weeks"], s["as_of"]] if s else ["not checked" if r[5] else "", "", "", ""]
        r.append("" if r[0] == "not-applied" else coverage(r[9], r[10]))
        d = sheets.get(r[5])
        r += [d["datasheet_doc"], d["datasheet_page"], d["storage_c"]] if d else \
             (["UNMEASURED", "UNMEASURED", "UNMEASURED"] if r[0] == "board" else ["", "", ""])
    return rows


def build():
    parts = schematic_parts(HERE / f"{NAME}.kicad_sch")
    board = pcb_values(HERE / f"{NAME}.kicad_pcb")
    errors = [f"{r}: in schematic, not on PCB" for r in sorted(set(parts) - set(board), key=natural)]
    errors += [f"{r}: value schematic {parts[r]['value']!r} != PCB {board[r]!r}"
               for r in sorted(set(parts) & set(board), key=natural) if parts[r]["value"] != board[r]]
    doc = json.loads((HERE / "harness.json").read_text())
    errors += [f"harness connector {c['id']} is not a schematic ref" for c in doc["connectors"]
               if re.fullmatch(r"J\d+", c["id"]) and c["id"] not in parts]
    if errors and "--schematic-only" in sys.argv:    # variant schematic ahead of the board (not for release)
        errors = []
    if errors:
        sys.exit("BOM not written:\n  " + "\n  ".join(errors))
    rows = board_rows(parts) + harness_rows(doc, parts)
    rows += [["off-board", q, refs, value, mfr, mpn, "", "", status, temp, grade, notes]
             for q, refs, value, mfr, mpn, temp, grade, status, notes in OFF_BOARD]
    rows += not_applied(parts)
    return add_stock(rows), parts


def main():
    rows, parts = build()
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows(rows)
    out = HERE / "bom.csv"
    if "--check" in sys.argv:
        if not out.exists() or out.read_text() != buf.getvalue():
            sys.exit("bom.csv is stale: run generate_bom.py")
    else:
        out.write_text(buf.getvalue())
    board = [r for r in rows if r[0] == "board"]
    no_mpn = sum(r[1] for r in board if r[8] == NO_MPN)
    unrated = sorted({r[5] for r in board if r[5] and r[9] == "UNVERIFIED"})
    print(f"bom.csv: {len(rows)} lines; board {len(board)} lines / {len(parts)} parts, "
          f"{no_mpn} parts without MPN, {len(unrated)} MPNs without rating {unrated}")
    for r in rows:
        if r[0] == "not-applied":
            print(f"  NOT APPLIED {r[3][7:]}: {r[1]} refs")


if __name__ == "__main__":
    main()
