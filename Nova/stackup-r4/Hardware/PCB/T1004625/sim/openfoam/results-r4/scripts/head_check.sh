#!/bin/bash
# Re-solve the two coupled anchors and the key plate cases on a later board revision (same parts, moved tracks).
# usage (from sim/openfoam, OpenFOAM env): head_check.sh PYTHON board.kicad_pcb RUNDIR OUTDIR WORKDIR
# RUNDIR is the main run (cases.json). SIMULATION ONLY.
set -e
PY=$1; PCB=$2; R=$3; O=$4; W=$5; H=$(dirname "$(readlink -f "$0")"); T=$(readlink -f "$H/../../../..")
mkdir -p "$O/res" "$W"
$PY "$T/thermal-mech/pcbread.py" "$PCB" "$O/board.json" >/dev/null
PYTHONPATH=$T/thermal-mech $PY "$H/../../scripts/loads_from_board.py" "$T/thermal-mech" "$PCB" "$O/loads.json"
run() { s=$1; shift; "$PY" "$H/run_cases_r4.py" "$O/board.json" "$O/loads.json" "$R/cases.json" "$W/h$s" "$O/res" "$@"; }
run 1 E_design_70 a_design_0 a_design_70 a_design_85 s22_design_70 mux_design_70 &
run 2 E_usb900_70 a_usb900_5V_70 &
wait
