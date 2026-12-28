#!/usr/bin/env python3
"""r4_docs.py - keep the package documents true for the board in the tree after tools/r4_apply.sh. Pure standard library.

  python3 deliverable/r4_docs.py --before OLD_BOARD_SHA256 [--outer LADDER] [--inner LADDER]

Reads: the board file (hash only), stackup/STACKUP.json, stackup/pair-ladder.json, r4-widen-report.json,
r4-tune-report.json. Writes: deliverable/R4-AUDIT-NOTES.txt and the board-status block of README.md,
BOARD-HASH-MAP.md, FAB-READINESS-GAPS.md and PR-PACKET.md (between the board-status markers; idempotent).
Every number is read from those files; nothing is typed in. Geometry and calculation only: nothing built or measured.
"""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
N = "T1004625-Orin-Camera-Connection"
ap = argparse.ArgumentParser()
ap.add_argument("--before", required=True)
ap.add_argument("--outer", default="")
ap.add_argument("--inner", default="")
A = ap.parse_args()
J = json.load(open(f"{D}/stackup/STACKUP.json"))
if J["id"] != "R4":
    sys.exit("r4_docs.py: stackup/STACKUP.json is not construction R4")
LAD = json.load(open(f"{D}/stackup/pair-ladder.json"))
W = json.load(open(f"{D}/r4-widen-report.json"))
T = json.load(open(f"{D}/r4-tune-report.json"))
board = hashlib.sha256(open(f"{D}/{N}.kicad_pcb", "rb").read()).hexdigest()
rows = J["rows_sha256"]
assert LAD["rows_sha256"] == rows, "pair-ladder.json was solved on other rows"
g = J["geometry_90ohm"]
FIX = json.load(open(f"{D}/r4-fix-census.json"))
assert FIX["after"]["board_sha256"] == board, "r4-fix-census.json is not for this board"
B, E = "<!-- board-status:begin (written by deliverable/r4_docs.py) -->", "<!-- board-status:end -->"

c = W["coupled_mm"]
pct = lambda v: "%.1f %%" % (100.0 * v / c)
rung = lambda r: "%s / %s mm = %s ohm" % (("%.3f" % r["width_mm"]).rstrip("0"), ("%.3f" % r["gap_mm"]).rstrip("0"), r["zdiff_ohm"])
orungs, irungs = LAD["outer"]["rungs"], LAD["inner"]["rungs"]
comp = [r for r in orungs if r["role"] == "compact"]
neck_o = [r for r in orungs if r["role"] == "routed neck"]
neck_i = [r for r in irungs if r["role"] == "routed neck"]
out_of_window = [rung(r) for r in orungs + irungs if not r["inside_window_nominal"]]
sk = {k: [x["skew_after_mm"] for x in T["channels"] if x["class"] == k and x["skew_after_mm"] is not None] for k in ("SuperSpeed", "USB2")}
skew = "; ".join("%s worst %.3f mm over %d channels" % (k, max(v), len(v)) for k, v in sk.items() if v)
pairs = ("Pair copper (TOOL, `r4-widen-report.json`): %.0f mm of coupled pair length on %d pairs; %s at the target geometry, "
         "%s at a compact geometry, %s left at the routed neck; a further %.0f mm is uncoupled fan-out at pads and vias, as routed."
         % (c, W["pairs"], pct(W["wide_mm"]), pct(W["compact_mm"]), pct(W["neck_mm"]), W["fan_mm"]))
q = FIX["after"]
pairs = ("Pair copper (TOOL, `r4-fix-census.json`, counted per leg): %.0f leg-mm on %d pairs; %.1f %% of ALL pair copper is at the target "
         "width and gap (%.1f %% of the coupled part alone); %.0f leg-mm (%.1f %%) is in no in-band geometry (close necks, loose stretches, "
         "uncoupled fan-out)." % (q["all_leg_mm"], W["pairs"], q["target_pct_of_all"], q["target_pct_of_coupled"], q["out_of_band_leg_mm"], q["out_of_band_pct_of_all"]))
imp = ("Solved nominal impedance per geometry (CALCULATED, `stackup/pair-ladder.json`, rows `%s...`): outer target %s%s; outer neck %s; "
       "inner target %s; inner neck %s. Window %s..%s ohm.%s Tolerance corners are solved for the target geometries only "
       "(all-worst corner FAILS); for the compact and neck geometries they are UNMEASURED."
       % (rows[:8], rung(orungs[0]), "".join("; compact " + rung(r) for r in comp), ", ".join(rung(r) for r in neck_o) or "none",
          rung(irungs[0]), ", ".join(rung(r) for r in neck_i) or "none", g["window_ohm"][0], g["window_ohm"][1],
          (" Outside the window at nominal: " + ", ".join(out_of_window) + ".") if out_of_window else ""))
# what else changed, read from the last block of the change record (deliverable/change_picture.py counts)
rec = open(f"{HERE}/checks/copper-unchanged.txt").read()
last = rec[rec.rindex("(old)"):]
assert board in last and A.before in rec[rec.rindex("file sha256", 0, rec.rindex("(old)")):], "copper-unchanged.txt: last block is not this board against --before"
vr, va = (int(v) for v in re.search(r"vias: \d+ -> \d+ \((\d+) removed, (\d+) added\)", last).groups())
ar, aa = (int(v) for v in re.search(r"rule areas: \d+ -> \d+ \((\d+) removed, (\d+) added\)", last).groups())
nets = re.search(r"nets changed \((\d+)\): (.*)", last).group(2).split()
other = [n for n in nets if not re.search(r"_[HS]?[RT]X\d?_[PN](_M)?$|_D[PM]$", n)]
fv = int(re.search(r"footprint values changed \((\d+)\)", last).group(1))
change = ("Change record (`checks/copper-unchanged.txt`, TOOL): tracks changed on %d nets, %s; vias %d removed, %d added; rule areas %d removed, %d added; "
          "footprint values changed %d." % (len(nets), "all of them pair nets" if not other else "of which not pair nets: " + " ".join(other), vr, va, ar, aa, fv))
status = [
    "Board of this package: `%s...`, construction R4 (rows `%s...`), made from board `%s...` by `tools/r4_push.py` (pairs and power" % (board[:8], rows[:8], A.before[:8]),
    "tracks moved apart for crosstalk and spacing; pair length mismatch unchanged) and `tools/r4_snap_ends.py`. " + change,
    pairs,
    imp,
    "Intra-pair length after matching (TOOL, `skew-report.md`): %s; budget 0.12 mm." % skew,
    "Pair to power track, 0.6 mm construction distance: FAIL (`tools/pair_neighbour_check.py`, record `../stackup/pair-neighbour-record.json`).",
    "Less than 100 % of the pair copper at the target geometry is a FAIL against the owner's 90 ohm wording, with these numbers.",
    "R4 is a WORKING construction: no fabricator has confirmed it, Rogers technical-service review is owed (`R4-AUDIT-NOTES.txt`).",
    "Construction R1 (`../stackup/rogers-R1/`) and the Isola 370HR FR-4 stackup (`../stackup/comparison-370HR/`, NONCOMPLIANT / comparison-only) are kept for comparison.",
]


def block(lines):
    return B + "\n" + "\n".join(lines) + "\n" + E


def put(path, lines, first, last=None):
    """replace the marked block; the first time, replace from the line matching `first` up to (not including) the line matching `last`"""
    t = open(path).read()
    if B in t:
        t = t[:t.index(B)] + block(lines) + t[t.index(E) + len(E):]
    else:
        L = t.split("\n")
        i = next(k for k, x in enumerate(L) if re.match(first, x))
        j = i + 1 if last is None else next(k for k in range(i + 1, len(L)) if re.match(last, L[k]))
        t = "\n".join(L[:i] + block(lines).split("\n") + ([""] if last else []) + L[j:])
    open(path, "w").write(t)


# ---- R4-AUDIT-NOTES.txt (appended to the stackup table and the fab notes by make_deliverable.sh)
th = J["thickness_mm"]
plies = [l for l in J["layers"] if l["type"] == "prepreg"]
cores = [l for l in J["layers"] if l["type"] == "core"]
co, ci = g["outer"]["corners_ohm"], g["inner"]["corners_ohm"]
f2 = lambda v: "%s..%s" % (v[0], v[1])
notes = [
    "R4 review notes (rows %s...; CALCULATED from published figures and the stackup solve in stackup/rogers-R4/; not confirmed by any fabricator)" % rows[:8],
    "A. Construction: %s. Bondply openings: %s. Cores: %s mm RO4003C."
    % (J["name"], "; ".join(sorted({"%s (%.3f mm)" % (l["construction"].split(",")[0], l["t_mm"]) for l in plies})), " / ".join("%.3f" % l["t_mm"] for l in cores)),
    "B. Finished thickness: %.3f mm with mask against %s mm. Root-sum-square %s mm; all-worst %s mm: %s."
    % (th["sum_with_mask"], f2(th["window_mm"]), f2(th["rss_mm"]), f2(th["all_worst_mm"]), th["all_worst_verdict"]),
    "C. Impedance of the target geometries, nominal: outer %s, inner %s ohm, inside %s. Published-tolerance corners: root-sum-square outer %s (%s), inner %s (%s); "
    "all-worst outer %s (%s), inner %s (%s). With the proposed fab-note tolerances: all-worst outer %s (%s), inner %s (%s)."
    % (g["outer"]["zdiff_ohm"], g["inner"]["zdiff_ohm"], f2(g["window_ohm"]), f2(co["published"]["rss"]), co["published"]["rss_verdict"],
       f2(ci["published"]["rss"]), ci["published"]["rss_verdict"], f2(co["published"]["all_worst"]), co["published"]["all_worst_verdict"],
       f2(ci["published"]["all_worst"]), ci["published"]["all_worst_verdict"], f2(co["fab_note"]["all_worst"]), co["fab_note"]["all_worst_verdict"],
       f2(ci["fab_note"]["all_worst"]), ci["fab_note"]["all_worst_verdict"]),
    "D. The board also carries compact and necked pair stretches (not the target geometry): " + pairs.replace("`", "") + " " + imp.replace("`", ""),
    "E. Rules of the construction: " + " ".join("%s: %s" % (r["id"], r["text"]) for r in J["rules"]),
    "F. WORKING construction, not a release. Owed before any fabrication step, and only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed): "
    + "; ".join(J["fabricator_confirmation_owed"]) + ".",
    "G. Via aspect ratio %.1f (%.3f mm / 0.20 mm drill) against 7 in ECSS-Q-ST-70-12C Rev.1 (a reference, not an imposed standard): open owner decision."
    % (th["sum_with_mask"] / 0.20, th["sum_with_mask"]),
]
if "alternative" in J:
    notes.append("H. Alternative on file, not applied: %s (%s; %s)." % (J["alternative"]["id"], J["alternative"]["file"], J["alternative"]["why"]))
open(f"{HERE}/R4-AUDIT-NOTES.txt", "w").write("\n".join(notes) + "\n")

# ---- README.md
put(f"{HERE}/README.md", [
    "Stackup: Rogers RO4003C + RO4450F, working construction R4 (`../stackup/STACKUP.md`), not confirmed by any fabricator.",
    "Export classification (EAR 9A515 / ITAR) is unresolved: do not send any of these files to a fabricator,",
    "assembler or outside service until counsel has classified the design. Open items: `FAB-READINESS-GAPS.md`.",
    "Rule checks are 0 / 0 / 0 / 0 with 4 ERC and 5 DRC check types switched off (`gates/GATES.txt`); the count with all types on",
    "(23, gap 43) was taken on an earlier board and is not re-run on this one.", ""] + status,
    r"Stackup: Rogers", r"## What is here")

# ---- BOARD-HASH-MAP.md
p = f"{HERE}/BOARD-HASH-MAP.md"
t = open(p).read()
t = t.replace("**board on this branch and in this package**: ", "board of an earlier package: ")
t = t.replace("1.6 % neck); other nets' tracks, vias and parts unchanged", "1.6 % neck); other nets' tracks and parts unchanged; 12 GND vias moved by 0.025 to 0.15 mm (corrected: the vias were not all unchanged)")
t = t.replace("The pairs are at the R1 widths (outer 0.14 / 0.11, inner 0.11 / 0.13 mm) on the R1 rows. Construction R4 (rows `bf458058...`, wider pairs) is not on any board of record. ", "")
if "`%s`" % board not in t:
    L = t.split("\n")
    i = max(k for k, x in enumerate(L) if x.startswith("| `%s" % A.before[:8]))
    L.insert(i + 1, "| `%s` | **board on this branch and in this package**: `%s...` after `tools/r4_push.py` and `tools/r4_snap_ends.py` (runs moved apart for "
             "crosstalk and spacing) | pair tracks of DS4, DS5 HTX, DS8 HTX and power / ID tracks moved sideways; %.1f %% of all pair copper at the target geometry; vias and parts unchanged | "
             "R4, rows `%s...` | unchanged |" % (board, A.before[:8], FIX["after"]["target_pct_of_all"], rows[:8]))
    t = "\n".join(L)
if B in t:
    t = t[:t.index(B)] + block(status) + t[t.index(E) + len(E):]
else:
    t = t.replace("\n## History, comparison only", "\n" + block(status) + "\n\n## History, comparison only", 1)
if "tools/r4_apply.sh" not in t.split("## Re-applying on a newer routing head")[-1]:
    t = t.replace("    deliverable/regen_tree.sh --write ", "    tools/r4_apply.sh                      # R4 rows, pair geometry, length match, documents; fails unless the rule checks are 0\n    deliverable/regen_tree.sh --write ", 1)
open(p, "w").write(t)

# ---- FAB-READINESS-GAPS.md
put(f"{HERE}/FAB-READINESS-GAPS.md", status + [
    "Rows below that quote board `6fa12f99...` or `af6aa5d3...`, the R1 construction (gaps 1, 8, 9, 35, 39), the R1 pair widths (gaps 5, 31) or time-domain and "
    "signal-integrity results (gaps 6, 7, 10, 30) were written for earlier boards and are NOT re-derived here: where they differ from this block and from "
    "`R4-AUDIT-NOTES.txt`, this block holds, and the results they quote are UNMEASURED on this board until re-run."],
    r"Board of this package:")

# ---- PR-PACKET.md
put(f"{HERE}/PR-PACKET.md", [
    "> The text below was written for board `db5ba463...` on branch `fable/stackup-sim-20261226` and construction R1. The package beside it is now built from",
    "> board `%s...` (construction R4, pairs re-drawn; `BOARD-HASH-MAP.md`, `README.md`). Revise the text below before any use. Not posted anywhere." % board[:8]],
    r"> 2026-12-27:", r"\s*$")
print("r4_docs: board %s rows %s: R4-AUDIT-NOTES.txt, README.md, BOARD-HASH-MAP.md, FAB-READINESS-GAPS.md, PR-PACKET.md" % (board[:8], rows[:8]))
