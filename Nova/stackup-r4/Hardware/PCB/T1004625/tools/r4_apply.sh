#!/usr/bin/env bash
# Turn the checked-out design directory into the R4 default, in place. One command, fail closed.
#
#   tools/r4_apply.sh [--outer 'W,G;W,G..'] [--inner 'W,G;..'] [--pre 'CMD'] [--post 'CMD'] [--force] [-- extra r4_widen.py args]
#
# Steps: stackup/STACKUP.json := stackup/rogers-R4/STACKUP-ROGERS-R4.json (R1 stays in stackup/rogers-R1/, the Isola
# 370HR FR-4 set stays in stackup/comparison-370HR/ as NONCOMPLIANT / comparison-only; nothing is deleted) ->
# tools/r4_ladder.py (impedance of every rung) -> stackup/apply_stackup.py (board, project, si-geometry.json) ->
# tools/r4_netclasses.py -> [--pre] -> tools/r4_widen.py -> tools/r4_tune.py -> [--post] -> skew report -> change
# record and picture against the board it started from -> documents (deliverable/r4_docs.py) -> KiCad rule checks.
# --pre / --post run in the design directory with BOARD set (hooks for scripted board steps such as a footprint change).
# Exit 0 only if ERC, DRC, unconnected and schematic parity are all 0. On failure the tree is left as it is: use a
# clean checkout (git stash / git checkout) to go back. Needs KiCad 10.0.x (pcbnew, kicad-cli), python3, numpy.
# Geometry, rule checks and calculation only. Nothing built or measured. Not a release for fabrication. Export
# classification (EAR 9A515 / ITAR) is unresolved, counsel owed, before any fabricator or vendor step.
set -euo pipefail
cd "$(dirname "$0")/.."
S=T1004625-Orin-Camera-Connection
OUTER='0.30,0.17;0.21,0.11;0.15,0.10'; INNER='0.16,0.125'; PRE=''; POST=''; FORCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --outer) OUTER=$2; shift 2 ;;
    --inner) INNER=$2; shift 2 ;;
    --pre) PRE=$2; shift 2 ;;
    --post) POST=$2; shift 2 ;;
    --force) FORCE=1; shift ;;
    --) shift; break ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
R4=stackup/rogers-R4/STACKUP-ROGERS-R4.json
[ -f "$R4" ] || { echo "FAIL: $R4 missing" >&2; exit 1; }
[ -f stackup/rogers-R1/STACKUP-ROGERS.json ] || { echo "FAIL: the R1 comparison file stackup/rogers-R1/STACKUP-ROGERS.json is missing" >&2; exit 1; }
if cmp -s "$R4" stackup/STACKUP.json && [ "$FORCE" = 0 ]; then
  echo "FAIL: stackup/STACKUP.json already is R4: the pairs of this tree were re-drawn before. Start from the R1 board (or --force)." >&2; exit 1
fi
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cp $S.kicad_pcb "$W/before.kicad_pcb"
BEFORE=$(sha256sum $S.kicad_pcb | cut -d' ' -f1)
export BOARD=$PWD/$S.kicad_pcb

echo "== 1. stackup rows"
cp "$R4" stackup/STACKUP.json
python3 tools/r4_ladder.py --outer "$OUTER" --inner "$INNER"
python3 stackup/apply_stackup.py | tail -1
python3 stackup/apply_stackup.py --check > /dev/null || { echo "FAIL: apply_stackup.py --check" >&2; exit 1; }
python3 tools/r4_netclasses.py $S.kicad_pro
python3 -c 'import generate_kicad, design, route' || { echo "FAIL: generator modules do not import with the new si-geometry.json" >&2; exit 1; }

echo "== 2. pairs"
if [ -n "$PRE" ]; then echo "+ $PRE"; bash -c "$PRE"; fi
python3 tools/r4_widen.py $S.kicad_pcb --routes routes.json --report r4-widen-report.json --outer "$OUTER" --inner "$INNER" "$@" \
  | grep -E 'verify|written' || { echo "FAIL: r4_widen.py" >&2; exit 1; }
python3 tools/r4_tune.py $S.kicad_pcb --routes routes.json --report r4-tune-report.json
if [ -n "$POST" ]; then echo "+ $POST"; bash -c "$POST"; fi
python3 tools/skew_report.py | tail -3
python3 deliverable/tree_tools.py title-block $S.kicad_pcb --check > /dev/null || python3 deliverable/tree_tools.py title-block $S.kicad_pcb | tail -1

echo "== 3. change record, documents"
AFTER=$(sha256sum $S.kicad_pcb | cut -d' ' -f1)
python3 deliverable/change_picture.py "$W/before.kicad_pcb" $S.kicad_pcb deliverable/board-change-old-vs-new.svg "$W/counts.txt" > /dev/null
if ! grep -q "$AFTER" deliverable/checks/copper-unchanged.txt; then
  { echo; echo "Board of this package against the previous package board (tools/r4_apply.sh: R4 rows, tools/r4_widen.py, tools/r4_tune.py; deliverable/change_picture.py):"; cat "$W/counts.txt"; } >> deliverable/checks/copper-unchanged.txt
fi
python3 deliverable/r4_docs.py --before "$BEFORE" --outer "$OUTER" --inner "$INNER"
python3 deliverable/gen_stackup_md.py | tail -1

echo "== 4. rule checks (zones refilled, nothing loosened)"
rm -rf "$W/copy" "$W/gate"; cp -r . "$W/copy"; rm -rf "$W/copy/deliverable/package"
bash stackup/checks/kicad_check.sh "$W/copy" "$W/gate" > "$W/gate.txt"; cat "$W/gate.txt" | cut -c1-260
python3 - "$W/gate/summary.json" "$BEFORE" "$AFTER" "$OUTER" "$INNER" <<'P'
import json, sys
s = json.load(open(sys.argv[1]))
ok = not any(s[k] for k in ("drc_violations", "unconnected", "schematic_parity", "erc_violations")) and s["sha256"][0].split()[0] == sys.argv[3]
w = json.load(open("r4-widen-report.json"))
json.dump({"board_before_sha256": sys.argv[2], "board_after_sha256": sys.argv[3], "rows_sha256": json.load(open("stackup/STACKUP.json"))["rows_sha256"],
           "outer_ladder": sys.argv[4], "inner_ladder": sys.argv[5], "kicad": s["kicad"],
           "gate": {k: s[k] for k in ("drc_violations", "unconnected", "schematic_parity", "erc_violations")},
           "coupled_mm": w["coupled_mm"], "target_mm": w["wide_mm"], "compact_mm": w["compact_mm"], "neck_mm": w["neck_mm"],
           "evidence_class": "TOOL (KiCad rule check, board geometry); nothing built or measured"}, open("r4-apply.json", "w"), indent=1)
print("R4-APPLY:", "PASS" if ok else "FAIL", "board", sys.argv[3][:8], "from", sys.argv[2][:8])
sys.exit(0 if ok else 1)
P
