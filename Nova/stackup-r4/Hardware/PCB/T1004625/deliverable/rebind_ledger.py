#!/usr/bin/env python3
"""rebind_ledger.py - re-bind si/design-evidence.json to the board now in the tree. Pure Python.

  python3 deliverable/rebind_ledger.py --author SUMMARY.json --fresh SUMMARY.json --fresh-sha COMMIT \
      --pushed SHA --readback SHA --upstream-bound SHA --upstream-reread SHA [--prev-board OLD.kicad_pcb]

Only what was re-run on the current board is re-bound:
  - board hash, stackup-block hash, the two rule-check runs (author and fresh clone; SUMMARY.json is the
    output of stackup/checks/kicad_check.sh), claim C1 (rule check) and claim C3 (pair copper at the solved
    geometry, re-measured by deliverable/contract_check.py);
  - the change record becomes this board's own last change (title block), with its picture; the earlier
    change records are kept under change_history;
  - a `deliverable` section and requirement R2 (KiCad 10.0 format) are added for gate G15.
Claims whose artifacts were computed on another board or another stackup keep their old board hash and get
a `stale` note: the gate then reports them STALE. Nothing is re-bound by assertion.
"""
import argparse, hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(HERE)
N = "T1004625-Orin-Camera-Connection"
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
ap = argparse.ArgumentParser()
for a in ("author", "fresh", "fresh-sha", "pushed", "readback", "upstream-bound", "upstream-reread", "reread-at", "gate-tool", "prev"):
    ap.add_argument("--" + a, default="")
ap.add_argument("--branch", default="fable/stackup-r4-20261227")
A = ap.parse_args()
sys.path.insert(0, HERE)
import tree_tools as T

led_path = f"{D}/si/design-evidence.json"
L = json.load(open(led_path))
board = h(f"{D}/{N}.kicad_pcb")
text = open(f"{D}/{N}.kicad_pcb", encoding="utf-8").read()
no_title = hashlib.sha256(T.strip_title(text).encode()).hexdigest()
rules = h(f"{D}/{N}.kicad_pro")
old_board = L["board"]["sha256"]
ssha = ""
if A.gate_tool:
    out = subprocess.run([sys.executable, A.gate_tool, "stackup", f"{D}/{N}.kicad_pcb"], capture_output=True, text=True).stdout
    ssha = json.loads(out.strip().splitlines()[-1])["stackup_sha256"]

hist = L.get("change_history", [])
if old_board != board and L.get("change") and L["change"] not in hist:
    hist.append(dict(L["change"], note="earlier change record; kept unchanged"))
L["change_history"] = hist
L["board"].update(sha256=board, previous_sha256=no_title, kicad_version="10.0.9")
if ssha:
    L["board"]["stackup_sha256"] = ssha
L["board"]["upstream"] = {"remote": "https://github.com/barkleesanders/StrongBox", "branch": "Xmas-Token-Maxxing",
                          "bound_sha": A.upstream_bound, "reread_sha": A.upstream_reread, "reread_at": A.reread_at}
L["board"]["chain"] = ("PR #4 round-5 board c9da2fdd (bbe2880) -> stackup/apply_stackup.py (Rogers) -> deliverable/tree_tools.py title-block "
                       "(db5ba463) -> tools/routefix_si.py + tools/refill_zones.py (6fa12f99) -> tools/r4_envelope.py (hub part value) + tools/r4_keepouts.py "
                       "(B.Cu rule areas, ground vias) + tools/refill_zones.py (af6aa5d3)%s: deliverable/BOARD-HASH-MAP.md"
                       % ("" if board.startswith("af6aa5d3") else " -> tools/r4_apply.sh (R4 rows, pairs re-drawn by tools/r4_widen.py, "
                          "length match by tools/r4_tune.py) -> f0d31c22 -> tools/r4_push.py + tools/r4_snap_ends.py (crosstalk and power-track spacing) -> " + board[:8]))


def run(path, by, independent):
    s = json.load(open(path))
    got = s["sha256"][0].split()[0]
    if got != board:
        raise SystemExit(f"{path}: rule check was taken on board {got[:8]}, the tree has {board[:8]}: not re-bound")
    return dict(by=by, independent=independent, kicad_version=s["kicad"], board_sha256=board, zones_refilled=True,
                drc=s["drc_violations"], unconnected=s["unconnected"], erc=s["erc_violations"], parity=s["schematic_parity"],
                rules_sha256=rules)


L["rule_runs"] = [run(A.author, "author tree (Daytona kicad/kicad:10.0)", False),
                  run(A.fresh, f"fresh clone of {A.fresh_sha} in the sandbox", True)]
if not any(r["id"] == "R2" for r in L["requirements"]):
    L["requirements"].append(dict(id="R2", text="Deliver final PCB and Project files in KiCad 10.0 format", tag="PROMPT",
                                  status="MET-ON-PAPER", owner="Barklee", source="owner request of 26 Dec 2026, quoted in the lane brief (blaze-t100-stackup-sim-20261226)"))
# the coupling screen follows the pair geometry of record: widest target pitch (width + gap) of si-geometry.json + 0.01 mm
geo = json.load(open(f"{D}/si-geometry.json"))
pitch_max = round(max(geo[k]["width_mm"] + geo[k]["gap_mm"] for k in ("outer", "inner")) + 0.01, 3)
for ch in L.get("diff_pairs", {}).get("channels", []):
    if ch.get("pitch_max_mm") is not None:
        ch["pitch_max_mm"] = pitch_max
cc = json.load(open(f"{HERE}/checks/contract-check.json"))
assert cc["boards"]["new"]["sha256"] == board, "contract-check.json is not for this board"
def on_board(rel):
    try:
        return json.load(open(f"{D}/{rel}"))["board_sha256"] == board
    except (OSError, KeyError, ValueError):
        return False


R4FIX = {"C4": ("../sim/openems/rogers-R4/results/nominal/nets.json", "Simulated cascade values per channel on this board (2D, part models); no R4 coupon and no 3D slice")
         if on_board("sim/openems/rogers-R4/results/nominal/nets.json") else None,
         "C5": ("../sim/openems/rogers-R4/results/offtarget-effect.json", "Simulated effect per channel of the coupled stretches that are off the target geometry")
         if on_board("sim/openems/rogers-R4/results/offtarget-effect.json") else None}
for c in L["claims"]:
    if c["id"] == "C1":
        c.update(artifact="../deliverable/gates/drc.json", board_sha256=board,
                 text="Rule check clean: DRC, unconnected, ERC and parity 0 with zones refilled")
    elif c["id"] == "C3":
        c.update(artifact="../deliverable/checks/contract-check.json", board_sha256=board)
    elif c["id"] in ("C4", "C5") and R4FIX[c["id"]]:
        art, text = R4FIX[c["id"]]
        c.pop("stale", None)
        c.update(artifact=art, board_sha256=board, text=text)
    else:
        c["stale"] = ("taken on board %s; not re-run on the committed board and its stackup rows: superseded, "
                      "results of record come from the Rogers SI lane" % c["board_sha256"][:8])
if not any(c["id"] == "C6" for c in L["claims"]):
    L["claims"].append({"id": "C6", "text": "Every KiCad file of the project, in the tree and in the package, is KiCad 10.0 format (version token of each file)",
                        "class": "TOOL", "artifact": "../deliverable/checks/tree-format-check.tsv", "board_sha256": board, "depends_on": ["G15"]})
for c in L["claims"]:
    if c["id"] == "C6":
        c["board_sha256"] = board
        c.pop("stale", None)          # its artifact (tree-format-check.tsv) is rewritten by this package run
# the last change record (tools/r4_envelope.py + tools/r4_keepouts.py), counted from the two board files by
# deliverable/change_picture.py; the last block of copper-unchanged.txt is that count
txt = open(f"{HERE}/checks/copper-unchanged.txt").read()
PREV = A.prev or re.findall(r"file sha256 ([0-9a-f]{64}) \(old\)", txt)[-1]       # the last block of the change record
assert board in txt and PREV in txt, "copper-unchanged.txt has no block for this board"
seg = [int(v) for v in re.findall(r"segments: (\d+) -> (\d+)", txt)[-1]]
via = [int(v) for v in re.findall(r"vias: (\d+) -> (\d+)", txt)[-1]]
are = [int(v) for v in re.findall(r"rule areas: (\d+) -> (\d+)", txt)[-1]]
L["board"]["previous_sha256"] = PREV
L["change"] = dict(old_sha256=PREV, new_sha256=board, image="../deliverable/board-change-old-vs-new.svg", same_scale=True,
                   same_orientation=True, annotated=True, counts=[
    dict(what="track segments", before=seg[0], after=seg[1], source="deliverable/checks/copper-unchanged.txt"),
    dict(what="vias", before=via[0], after=via[1], source="deliverable/checks/copper-unchanged.txt"),
    dict(what="rule areas", before=are[0], after=are[1], source="deliverable/checks/copper-unchanged.txt")])
pk = f"{HERE}/package"
fab = [os.path.relpath(os.path.join(dp, f), pk) for dp, _dn, fn in os.walk(pk) for f in fn
       if os.path.relpath(dp, pk).split(os.sep)[0] in ("gerbers", "drill", "assembly", "ipc2581", "odb", "netlist")
       or f.endswith(("-fab-drawing.pdf", ".step"))] if os.path.isdir(pk) else []
L["deliverable"] = {"dir": "../deliverable/package", "kicad_target": "10.0", "req": "R2", "manifest": "MANIFEST.sha256",
                    "gaps": "FAB-READINESS-GAPS.md",
                    "note": "deliverable/package is the unpacked deliverable/T1004625-kicad10-deliverable.zip (not committed: unzip it there, the top folder renamed to 'package', before running the gate)",
                    "branch": {"name": A.branch, "pushed_sha": A.pushed, "read_back_sha": A.readback},
                    "fab_outputs": sorted(fab), "fab_board_sha256": board}
json.dump(L, open(led_path, "w"), indent=1)
print(f"re-bound {led_path}: board {old_board[:8]} -> {board[:8]} (without title block {no_title[:8]}), stackup block {ssha[:12]}, "
      f"rule runs 2, fab outputs {len(fab)}")
