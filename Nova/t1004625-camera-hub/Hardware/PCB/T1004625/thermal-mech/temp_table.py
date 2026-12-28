#!/usr/bin/env python3
"""Per-part 0..+125 C table: temp-table.csv from ../bom.csv, ../bom-stock.csv and refit_electrothermal.json.
CALCULATION on a SIMULATION; nothing built or measured. Standard library only.
usage: temp_table.py [--check]

Two environments, never mixed:
 ambient125  surroundings and every heatsink at +125 C. A heatsink cannot cool a part below its
             surroundings, so the best a part can do is 125 + its own rise.
 cold plate  the board plate is strapped (0.35 W/K) to a sink COLDER than the +125 C surroundings
             (parasitic 0.084 W/K). sink_max_C is the warmest sink that keeps this part 10 K inside its
             rating: Tp = limit - rise - 10; Ts = Tp - (Q + Gp*(125 - Tp))/Gs.
"""
import csv, io, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
AMB, MARGIN = 125.0, 10.0
CASE, KSCALE = "design", 0.5          # hubs 1.0 W, pessimistic copper conductivity

E = json.load(open(HERE / "refit_electrothermal.json"))
T = next(c for c in E["thermal"] if c["case"] == CASE and c["kscale"] == KSCALE and c["dx"] == 0.25 and c["hub_source_mm"] == 5.3)
BAL = E["balance"]
GS, GP, Q = BAL["G_strap_W_K"], BAL["G_parasitic_W_K"], T["heat_W"]

# Junction above the board under the part: P [W] (design case) x theta_jc [K/W].
# Powers follow electrothermal.py tree_loads; theta for the small packages is ASSUMED 20 K/W.
JUNCTION = {"CYUSB3314": (1.0, 1.62), "HD3SS3220": (0.065, 20), "TPS62813": (0.13, 20), "TPS25940": (0.04, 20),
            "TPS2553": (0.005, 20), "LVC244": (0.02, 20)}
# Storage figures used only for the unpowered verdict (C). Others fall back to the operating figure.
STORAGE = {"CYUSB3314": 150, "HD3SS3220": 150, "TPS": 150, "SN74": 150, "TPD": 155, "SMBJ": 150, "MU051CG": 70}

SUBS = {  # mpn substring -> (substitute, rating C, AEC grade, note)
    "CYUSB3314": ("CYUSB3314-88LTXS", "-40..+105", "Automotive-S (grade 2)", "No grade 1 USB 3 hub found. Same QFN-88 size; land and register equivalence not checked"),
    "HD3SS3220": ("HD3SS3212RKSRQ1", "-40..+105", "grade 2", "No grade 1 SuperSpeed mux found. 20-pin part without CC logic: schematic and layout change"),
    "105450-0101": ("MUSBRM1CBQ0", "-40..+105", "none", "No +125 USB-C receptacle found. New footprint, board about 150 x 182 mm"),
    "43045-0412": ("none selected", "", "", "Harwin Datamate family is -55..+125; a 4-way power part was not selected"),
    "43045-2012": ("M80-5102042", "-55..+125", "none", "Harwin, not drop-in"),
    "43045-1412": ("M80-5101042", "-55..+125", "none", "Harwin 10-way candidate, J11 uses 14 ways: pinout must be checked"),
}
NO_SUB = [("MU051CG", "No +125 industrial camera found. Keep it outside the +125 zone"),
          ("U3HLA01C12", "No rated +125 USB cable found; custom ETFE/PTFE assembly, vendor data needed"),
          ("U4S5C02C02", "No rated +125 USB cable found; custom ETFE/PTFE assembly, vendor data needed"),
          ("CBL-S-M5", "No +125 M5 pigtail selected"), ("43025", "Mate follows the header choice"),
          ("09 3105", "No +125 M5 panel connector selected")]
CAMERA_RISE = 5.0                     # ASSUMED: about 1 W into a 5 K/W bracket
FIXED = {  # rows whose bom.csv range is text: (op max, storage max, rise, basis)
    "MU051CG-SY": (50.0, 70.0, CAMERA_RISE, "Ximea: ambient 0..50 operating, -25..+70 storage; rise ASSUMED"),
    "Binder": (80.0, 80.0, 0.0, "operating -25..+80 (ratings.csv)"),
    "CUSTOM-SYNC": (None, None, 0.0, "specification -40..+125 only; no part"),
}


def pick(table, text, default=None):
    return next((v for k, v in table.items() if k in text), default)


def op_range(temp):
    m = re.match(r"(-?\d+)\.\.\+?(\d+)", temp)
    return (float(m[1]), float(m[2])) if m else (None, None)


def sink_max(limit, rise):
    tp = limit - rise - MARGIN
    return tp, tp - (Q + GP * (AMB - tp)) / GS


def build():
    stock = {r["mpn"]: r for r in csv.DictReader(open(ROOT / "bom-stock.csv", newline=""))}
    rows = []
    for r in csv.DictReader(open(ROOT / "bom.csv", newline="")):
        if r["section"] == "not-applied":
            continue
        refs, mpn = r["refs"].split(), r["mpn"]
        text = f"{mpn} {r['value']}"
        on_board = r["section"] == "board"
        lo, hi = (None, None) if "required" in r["temp_c"] else op_range(r["temp_c"])   # a requirement is not a rating
        storage = pick(STORAGE, mpn)
        rise, basis = 0.0, "bom.csv rating"
        if on_board:
            rise = max((T["part_rise_K"][x] for x in refs if x in T["part_rise_K"]), default=T["board_max_rise_K"])
        fixed = pick(FIXED, mpn)
        if fixed:
            hi, storage, rise, basis = fixed
            lo = None if hi is None else 0.0 if "MU051CG" in mpn else -25.0
            if hi is not None:
                part["rated_C"] = f"{lo:.0f}..+{hi:.0f}"
        p, th = pick(JUNCTION, mpn, (0.0, 0.0))
        dj = p * th
        item = mpn or r["value"]
        part = dict(section=r["section"], refs=r["refs"] if len(refs) <= 4 else f"{' '.join(refs[:4])} (+{len(refs) - 4})",
                    qty=r["qty"], part=item[:60], rated_C=r["temp_c"], storage_max_C="" if storage is None else f"{storage:.0f}")
        heat_item = re.match(r"(HEATER|COLDPLATE|MLI|HARDWARE)", r["refs"])
        if heat_item:
            continue
        if hi is None:
            part.update(meets_0_125="UNVERIFIED", local_rise_K=f"{rise:.1f}" if on_board else "", junction_over_board_K="",
                        temp_at_ambient125_C=f"{AMB + rise + dj:.0f}", at_ambient125="UNVERIFIED: no rating on record",
                        sink_max_C="", heatsink_plan="get a rating before relying on it", unpowered_125="UNVERIFIED")
        else:
            temp = AMB + rise + dj
            meets = "yes" if lo <= 0 and hi >= AMB else "NO"
            ok = hi >= temp
            tp, ts = sink_max(hi, rise)
            if ok:
                plan, verdict = "none needed", "within rating (margin %.0f K)" % (hi - temp)
                sink = ""
            else:
                verdict = "NO heatsink can save it: would sit at %.0f C, rated %.0f" % (temp, hi)
                sink = f"{ts:.0f}"
                if on_board:
                    plan = f"gap pad/bosses to cold plate <= {tp:.0f} C, plate to sink <= {ts:.0f} C"
                elif "MU051CG" in mpn:
                    plan = f"own bracket to a sink <= {hi - MARGIN - rise:.0f} C inside an enclosure; not possible in 125 C surroundings"
                    sink = f"{hi - MARGIN - rise:.0f}"
                else:
                    plan, sink = f"cannot be heatsinked: keep its surroundings <= {hi - MARGIN:.0f} C", ""
            unp = storage if storage is not None else hi
            part.update(meets_0_125=meets, local_rise_K=f"{rise:.1f}" if on_board or rise else "",
                        junction_over_board_K=f"{dj:.1f}" if dj else "", temp_at_ambient125_C=f"{temp:.0f}",
                        at_ambient125=verdict, sink_max_C=sink, heatsink_plan=plan,
                        unpowered_125="ok" if unp >= AMB else f"NOT met (max {unp:.0f})")
        sub = pick(SUBS, mpn)
        if sub:
            s = stock.get(sub[0], {})
            part.update(substitute=sub[0], substitute_rating=sub[1], substitute_aec=sub[2],
                        substitute_stock=s.get("stock", ""), stock_as_of=s.get("as_of", ""), substitute_note=sub[3])
        else:
            note = next((n for k, n in NO_SUB if k in text), "")
            part.update(substitute="", substitute_rating="", substitute_aec="", substitute_stock="", stock_as_of="", substitute_note=note)
        part["basis"] = basis
        rows.append(part)
    return rows


def plate_after_swaps():
    """Warmest sink if hubs, muxes and receptacles are the +105 substitutes."""
    pr = T["part_rise_K"]
    limits = {"hub": (105, T["hub_rise_K"]), "mux": (105, max(pr[f"UM{i}"] for i in range(1, 9))),
              "USB-C": (105, max(pr[f"J{i}"] for i in range(1, 9))), "Micro-Fit": (105, max(pr[f"J{i}"] for i in (9, 10, 11)))}
    out = {k: sink_max(*v) for k, v in limits.items()}
    return min(out.items(), key=lambda kv: kv[1][1])


def main():
    rows = build()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader(); w.writerows(rows)
    out = HERE / "temp-table.csv"
    if "--check" in sys.argv:
        if not out.exists() or out.read_text() != buf.getvalue():
            sys.exit("temp-table.csv is stale")
    else:
        out.write_text(buf.getvalue())
    md = ["# T1004625 per-part temperature table, 0..+125 C (generated by temp_table.py)", "",
          f"Board SHA-256 {E['board_sha256'][:8]}. CALCULATION on a SIMULATION; nothing built or measured. Full columns (storage, junction,",
          "substitute notes) in `temp-table.csv`; how to read it in `TEMPERATURE.md`.", "",
          "| Refs | Part | Rated C | 0..+125 | Part C if surroundings 125 | Warmest sink C | Heatsink plan | Substitute (rating, stock, as of) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        sub = f"{r['substitute']} ({r['substitute_rating']}, {r['substitute_stock'] or '-'}, {r['stock_as_of'] or '-'})" if r["substitute"] else ""
        mark = "" if r["at_ambient125"].startswith("within") else " (no heatsink saves it)" if r["at_ambient125"].startswith("NO") else ""
        md.append("| " + " | ".join(str(x).replace("|", "/") for x in (r["refs"], r["part"], r["rated_C"], r["meets_0_125"],
                  r["temp_at_ambient125_C"] + mark, r["sink_max_C"], r["heatsink_plan"], sub)) + " |")
    md_text = "\n".join(md) + "\n"
    mdp = HERE / "TEMPERATURE-TABLE.md"
    if "--check" in sys.argv:
        if not mdp.exists() or mdp.read_text() != md_text:
            sys.exit("TEMPERATURE-TABLE.md is stale")
    else:
        mdp.write_text(md_text)
    n = lambda pred: (sum(1 for r in rows if pred(r)), sum(int(r["qty"]) for r in rows if pred(r)))
    for v in ("yes", "NO", "UNVERIFIED"):
        print(v, "lines/parts:", n(lambda r: r["meets_0_125"] == v))
    print("within rating at ambient 125:", n(lambda r: r["at_ambient125"].startswith("within")))
    print("no heatsink can save at ambient 125:", n(lambda r: r["at_ambient125"].startswith("NO")))
    print("board sha", E["board_sha256"][:8], "Q", Q, "after +105 swaps governing:", plate_after_swaps())
    for lim in (85, 105):
        print("limit", lim, "hub", sink_max(lim, T["hub_rise_K"]))


if __name__ == "__main__":
    main()
