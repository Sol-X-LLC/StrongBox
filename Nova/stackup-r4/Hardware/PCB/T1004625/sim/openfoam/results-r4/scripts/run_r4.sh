#!/bin/bash
# R4 thermal matrix driver. usage (from sim/openfoam, OpenFOAM env and solver built): run_r4.sh PYTHON OUTDIR WORKDIR
# OUTDIR holds board.json loads.json cases.json board36.json cases36.json. 3 cases at a time (8 GiB). SIMULATION ONLY.
PY=$1; O=$2; W=$3; H=$(dirname "$(readlink -f "$0")")
mkdir -p "$O/res" "$W"
run() { slot=$1; board=$2; cases=$3; shift 3; "$PY" "$H/run_cases_r4.py" "$O/$board" "$O/loads.json" "$O/$cases" "$W/w$slot" "$O/res" "$@"; }
run 1 board.json cases.json E_design_70 > "$O/w1.log" 2>&1 &  run 2 board.json cases.json E_usb900_70 > "$O/w2.log" 2>&1 &  wait
[ -f "$O/res/E_design_70.json" ] && [ -f "$O/res/E_usb900_70.json" ] || { echo "anchor failed"; echo ANCHOR-FAIL > "$O/DONE"; exit 1; }
ALL=$("$PY" -c "import json,sys;print(' '.join(n for n in json.load(open('$O/cases.json'))['cases'] if not n.startswith('E_') and not n.endswith('h3_0313') and not n.endswith('h3_0625')))")
i=0; A=; B=; C=
for c in $ALL; do case $((i % 3)) in 0) A="$A $c";; 1) B="$B $c";; 2) C="$C $c";; esac; i=$((i+1)); done
run 1 board.json cases.json $A >> "$O/w1.log" 2>&1 &  run 2 board.json cases.json $B >> "$O/w2.log" 2>&1 &  run 3 board.json cases.json $C > "$O/w3.log" 2>&1 &  wait
run 1 board36.json cases36.json >> "$O/w1.log" 2>&1 &  run 2 board.json cases.json m_design_70_h3_0625 >> "$O/w2.log" 2>&1 &  wait
run 1 board.json cases.json m_design_70_h3_0313 >> "$O/w1.log" 2>&1
run 1 board.json cases.json ms_design_70_h3_0313 >> "$O/w1.log" 2>&1
echo DONE > "$O/DONE"
