#!/usr/bin/env bash
# regen_tree.sh - regenerate the T1004625 KiCad files from their sources and compare with the tree.
#
#   deliverable/regen_tree.sh --check   (default) exit 0 only if (a) the tree's board, project, schematic,
#                                       symbol library and library tables are byte-for-byte what the
#                                       sources regenerate and (b) every KiCad file in the tree is already
#                                       in the running KiCad 10 format (tree_tools.py format-check).
#   deliverable/regen_tree.sh --write   same, but first copies the regenerated schematic, symbol library,
#                                       project and library tables into the tree. The BOARD is never
#                                       overwritten: its bytes come from the routing head plus the two
#                                       text steps below, and a board that does not replay is reported.
#
# Chain (each step scripted and idempotent, so it can be re-run on a newer routing head):
#   1. generate_kicad.py      design.py + routes.json + T1004625.pretty -> schematic, symbol library (saved
#                             by kicad-cli 10.0.x), project, board (pcbnew, zones filled)
#   2. stackup/apply_stackup.py      stackup block, thickness, STACKUP property (text transform)
#   3. deliverable/tree_tools.py title-block    board title block (text transform)
# On a board that was NOT produced by step 1 (for example a newer hand-finished routing head), run steps
# 2 and 3 directly on that board; this script then reports the board as different, which is the truth.
# Needs KiCad 10.0.x (python3 pcbnew + kicad-cli), e.g. docker image kicad/kicad:10.0.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; SRC="$(dirname "$HERE")"
P=T1004625-Orin-Camera-Connection
MODE="${1:---check}"
case "$MODE" in --check|--write) ;; *) echo "usage: $0 [--check|--write]" >&2; exit 2 ;; esac
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
( cd "$SRC" && T1004625_OUT="$W" python3 generate_kicad.py )
python3 "$SRC/stackup/apply_stackup.py" --board "$W/$P.kicad_pcb" --pro "$W/$P.kicad_pro" \
  --stackup "$SRC/stackup/STACKUP.json" --geometry '' > "$W/apply.log"
python3 "$HERE/tree_tools.py" title-block "$W/$P.kicad_pcb" >> "$W/apply.log"
FILES="$P.kicad_pcb $P.kicad_pro $P.kicad_sch T1004625.kicad_sym sym-lib-table fp-lib-table"
bad=0
for f in $FILES; do
  if cmp -s "$W/$f" "$SRC/$f"; then echo "replay: SAME    $f $(sha256sum "$SRC/$f" | cut -c1-16)"
  elif [ "$MODE" = --write ] && [ "$f" != "$P.kicad_pcb" ]; then cp "$W/$f" "$SRC/$f"; echo "replay: WRITTEN $f $(sha256sum "$SRC/$f" | cut -c1-16)"
  else echo "replay: DIFFERENT $f tree $(sha256sum "$SRC/$f" | cut -c1-16) regenerated $(sha256sum "$W/$f" | cut -c1-16) ($(diff "$W/$f" "$SRC/$f" | grep -c '^[<>]') differing lines)"; bad=1
    [ -n "${KEEP_REGEN:-}" ] && { mkdir -p "$KEEP_REGEN"; cp "$W/$f" "$KEEP_REGEN/"; }; fi
done
diff -r "$W/T1004625.pretty" "$SRC/T1004625.pretty" > /dev/null && echo "replay: SAME    T1004625.pretty" || { echo "replay: DIFFERENT T1004625.pretty"; bad=1; }
python3 "$HERE/tree_tools.py" format-check "$SRC" || bad=1
[ "$bad" = 0 ] && echo "REGEN-TREE: PASS (tree == regenerated, all KiCad files in the running KiCad format)" \
  || { echo "REGEN-TREE: FAIL"; exit 1; }
