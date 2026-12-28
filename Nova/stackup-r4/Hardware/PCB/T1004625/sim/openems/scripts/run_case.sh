#!/bin/bash
# usage: run_case.sh <project_dir> <case.json> [tune_sim args...]
# slice with si-wrapper, build fab/, tune simulation.json, run gerber2ems (geometry, FDTD, postprocess)
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd); proj=$1; cfg=$(readlink -f "$2"); shift 2
source ~/opt/openEMS/venv/bin/activate
cd "$proj"; before=$(ls slices 2>/dev/null || true)
si-wrapper slice -f "$cfg" 2>&1 | tail -3
name=$(python3 -c "import json,re,sys;n=json.load(open('$cfg'))['designated_nets'][0];print(re.sub(r'((_P)|(_?\+)|(_N)|(_?\-))\$','_Diff',n))")
[ -d "slices/$name" ] || name=$(python3 -c "import json;print(json.load(open('$cfg'))['designated_nets'][0])")
cd "slices/$name"
python "$here/make_fab.py" .
python "$here/tune_sim.py" . "$@"
start=$(date +%s)
export OPENEMS_THREADS=4
gerber2ems -a > g2e.log 2>&1 || { echo "gerber2ems FAILED"; tail -20 g2e.log; exit 1; }
echo "RUNTIME_S=$(( $(date +%s) - start ))" | tee -a g2e.log
