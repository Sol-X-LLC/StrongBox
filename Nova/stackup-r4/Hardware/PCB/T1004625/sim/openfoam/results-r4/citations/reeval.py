#!/usr/bin/env python3
"""Re-judge the R4 thermal rows against the cited ratings. No solve: uses the committed solved temperatures.

usage: reeval.py <results-r4-dir> <citations-dir>
Writes parts-cited.csv (per part, design load) and verdicts-cited.csv (every verdicts.csv row, before and after).
"""
import collections, csv, re, sys

RES, OUT = sys.argv[1:3]
C = {r["mpn"]: r for r in csv.DictReader(open(f"{OUT}/ratings-citations.csv"))}
HUBMPN, HUB_LOW = "CYUSB3314-88LTXS", 85     # the lower of the two ambient limits the hub sheet states
MODEL_MAX = {m: int(r["model_max_C"]) for m, r in C.items()}


def cited_max(mpn):
    """Verdict limit: the stricter of the cited and the modelled maximum."""
    return min(int(C[mpn]["rating_max_C"]), MODEL_MAX[mpn])


P = collections.defaultdict(list)
for r in csv.DictReader(open(f"{RES}/part_temps.csv")):
    P[r["case"]].append(r)


def judge(case):
    """-> (over under the higher hub reading, over only under the lower reading, uncited refs)."""
    over, hubonly, uncited = [], [], []
    for r in P[case]:
        m, T = r["mpn"], float(r["mesh_corrected_C"])
        if T > cited_max(m) or T < int(C[m]["rating_min_C"]):
            over.append(r["ref"])
        elif m == HUBMPN and T > HUB_LOW:
            hubonly.append(r["ref"])
        if C[m]["status"] != "CITED":
            uncited.append(r["ref"])
    return over, hubonly, uncited


def verdict(over, hubonly, uncited):
    return "FAIL" if over else "UNMEASURED" if (hubonly or uncited) else "PASS"


with open(f"{OUT}/parts-cited.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("case ref mpn temp_C rating_max_C kind verdict margin_K why rows_sha256 board_sha256".split())
    for case in ("a_design_0", "a_design_70", "a_design_85"):
        for r in P[case]:
            m, T = r["mpn"], float(r["mesh_corrected_C"])
            lim = cited_max(m)
            why = ""
            if C[m]["status"] != "CITED":
                v, why = "UNMEASURED", "part data sheet not obtained"
            elif T > lim or T < int(C[m]["rating_min_C"]):
                v = "FAIL"
            elif m == HUBMPN and T > HUB_LOW:
                v, why = "UNMEASURED", "sheet states TA 85 (p45) and operating 105 (p41); temperature is between them"
            else:
                v = "PASS"
            w.writerow([case, r["ref"], m, T, lim, C[m]["kind"], v, round(lim - T, 2), why, r["rows_sha256"], r["board_sha256"]])

# thermal rows whose only blocker was an unquoted rating -> the solved case that carries each
CASE = {"THM-03-P0": "a_design_0", "THM-03-P70": "a_design_70"}
missing_xtal = "Murata data sheet page for XRCGE26M000FXA2AR0 (Y1, Y2)"
hubpage = "Infineon statement of which ambient limit applies to CYUSB3314-88LTXS (002-11899 p41 105 C vs p45 Table 13 85 C)"
out = []
for v in csv.DictReader(open(f"{RES}/verdicts.csv")):
    i = v["id"] if "id" in v else v[next(iter(v))]
    before = v["verdict"]
    after, why, num = before, "not a rating-citation row: unchanged", v["number"]
    if i in CASE:
        over, hubonly, unc = judge(CASE[i])
        after = verdict(over, hubonly, unc)
        worst = min(P[CASE[i]], key=lambda r: cited_max(r["mpn"]) - float(r["mesh_corrected_C"]))
        num = (f"{len(over)} parts outside cited rating; least margin {worst['ref']} "
               f"{cited_max(worst['mpn']) - float(worst['mesh_corrected_C']):.1f} K")
        miss = ([missing_xtal] if unc else []) + ([hubpage + f"; {' '.join(hubonly)} exceed 85 C"] if hubonly else [])
        why = "missing: " + " AND ".join(miss) if miss else "all ratings cited"
    elif before == "UNMEASURED" and i.startswith(("THM-15", "THM-03-P70-PMAX")):
        why = "still unmeasured: hub ambient limit conflicts in its sheet; crystal data sheet not obtained"
        if any(x in i for x in ("STRAP", "MUX", "ENV", "36H")):
            why += "; the modelled change is not designed or not on the board"
    elif before == "FAIL":
        why = "cited ratings support the FAIL or the row does not depend on a part rating"
    assume, target = "", ""
    if after == "FAIL" and ("P85" in i or "900mA" in i):
        assume = "A-THERM-1: FAIL against a case the owner does not treat as a hard requirement"
    m = re.match(r"([\d.]+) C zero margin", v["number"])
    if i.startswith("THM-15") and m:
        assume = "A-THERM-1: target plate 63 C with 10 K margin (all-in-rating limit about 73 C)"
        lim = float(m[1])
        target = (f"{'meets' if lim - 10 >= 63 else 'short of'} 63 C: {lim - 10:.1f} C with 10 K margin if the hubs take 105 C"
                  f"{' (marginal)' if 0 <= lim - 73 < 0.5 else ''}; with the hub sheet's 85 C ambient the hubs cap it at about 54 C (as designed, no strap)")
    out.append([i, before, after, num, v["unit"], v["limit"], why, assume, target, v.get("rows_sha256", ""), v.get("board_sha256", "")])
with open(f"{OUT}/verdicts-cited.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("id verdict_before verdict_after number unit limit reason assumption against_63C_target rows_sha256 board_sha256".split())
    w.writerows(out)

for k, col in (("before", 1), ("after", 2)):
    print(k, dict(collections.Counter(r[col] for r in out)))
for case in ("a_design_0", "a_design_70", "a_design_85"):
    o, h, u = judge(case)
    print(case, "parts", len(P[case]), "over", len(o), "hub-conflict", len(h), "uncited", len(u))
# warmest plate under each hub reading (rise over plate taken from the 70 C case)
for hub in (105, HUB_LOW):
    lim, who = min(((hub if r["mpn"] == HUBMPN else cited_max(r["mpn"])) - (float(r["mesh_corrected_C"]) - 70), r["ref"]) for r in P["a_design_70"])
    print(f"plate limit with hub ambient {hub}: {lim:.1f} C set by {who} (before the whole-board mesh change)")
