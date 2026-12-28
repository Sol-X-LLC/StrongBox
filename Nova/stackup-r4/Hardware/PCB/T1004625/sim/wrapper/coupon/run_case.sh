#!/bin/bash
# run_case.sh <case dir> <stackup-used.json> [make_fab.py args...]
# kicad-cli fab export -> make_fab.py -> gerber2ems -g -s -p.  Log: <case dir>/run.log
set -e
HERE=$(dirname "$(readlink -f "$0")")
d=$1; su=$(readlink -f "$2"); shift 2
cd "$d"
{
date -u +"START %FT%TZ"
mkdir -p fab
kicad-cli pcb export gerbers --no-protel-ext -o fab/ ./*.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin plot -o fab/ ./*.kicad_pcb || true
python3 "$HERE/make_fab.py" . --stackup "$su" "$@"
source ~/opt/openEMS/venv/bin/activate   # for kicad-cli this is harmless; g2e wrappers also activate it
# openEMS picks its thread count from the visible CPUs (96 in a 4-vCPU sandbox): pin it
TS="taskset -c ${G2E_CPUS:-0-3}"
G2E=${G2E:-gerber2ems}
$TS $G2E -g && date -u +"GEOM_DONE %FT%TZ"
# a copper plane or face that is not on a z mesh line is dropped by openEMS without a message: record it
python3 "$HERE/check_planes.py" . > planes.txt 2>&1 && echo "PLANE_CHECK=OK" || echo "PLANE_CHECK=FAIL (see planes.txt)"
$TS $G2E -s && date -u +"SIM_DONE %FT%TZ"
$TS $G2E -p && date -u +"POST_DONE %FT%TZ"
echo "RC=0"
} > run.log 2>&1 || { echo "RC=FAIL" >> run.log; exit 1; }
