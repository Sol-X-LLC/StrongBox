#!/bin/bash
# Re-derive the committed tables from the committed run files, then plant a wrong board hash and require rejection.
# usage (from anywhere inside the repo): gate_tables.sh PYTHON SOLVED_BOARD.kicad_pcb
set -e
PY=$1; PCB=$2; H=$(dirname "$(readlink -f "$0")"); R=$(readlink -f "$H/.."); T=$(readlink -f "$H/../../../..")
W=$(mktemp -d); mkdir -p "$W/res" "$W/out"
$PY "$T/thermal-mech/pcbread.py" "$PCB" "$W/board.json" >/dev/null
cp "$R/cases.json" "$R/cases36.json" "$R/loads.json" "$W/"; cp "$R"/runs/*.json "$W/res/"
cd "$R/.."
S=$T/stackup/rogers-R4/STACKUP-ROGERS-R4.json
$PY "$H/summarize_r4.py" "$W" "$T/bom.csv" "$S" "$W/out" >/dev/null
for f in "$R"/*.csv "$R/REQUIREMENTS.md" "$R/summary.json"; do
  n=$(basename "$f"); [ "$n" = head_board_delta.csv ] && continue; cmp "$W/out/$n" "$f"; done
sed -i 's/f0d31c2277ca827f/0000000000000000/' "$W/res/a_design_70.json"
if $PY "$H/summarize_r4.py" "$W" "$T/bom.csv" "$S" "$W/out2" >"$W/plant.log" 2>&1; then echo "planted wrong board hash ACCEPTED"; exit 1; fi
grep -q AssertionError "$W/plant.log"
echo "tables reproduce; planted wrong board hash rejected"
