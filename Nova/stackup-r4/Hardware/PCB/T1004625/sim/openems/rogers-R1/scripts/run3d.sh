#!/bin/bash
# usage: run3d.sh <sim project dir> <case.json> [stage geom|all] [optimal_um]
# si-wrapper slice -> fab/ -> gerber2ems (patches 0001 z-grid, 0002 loss, 0004 thick copper) with a z-grid check.
# env: CPUS (taskset list, default: every core of the host; the sandbox quota still caps the solve; do not pin several solves to the same few cores); SIMLEN (run length in excitation lengths, default from si-wrapper = 5).  Evidence class: SIMULATED.
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd); base=$here/../../scripts; wrap=$here/../../../wrapper
proj=$1; cfg=$(readlink -f "$2"); stage=${3:-all}; opt=${4:-50}
source ~/opt/openEMS/venv/bin/activate
cd "$proj"; si-wrapper slice -f "$cfg" 2>&1 | tail -3
name=$(python3 -c "import json,re;n=json.load(open('$cfg'))['designated_nets'][0];print(re.sub(r'_P(_M)?$',lambda m:'_Diff'+(m.group(1) or ''),n))")
[ -d "slices/$name" ] || name=$(ls -t slices | head -1)
cd "slices/$name"
python "$base/make_fab.py" .
python "$base/tune_sim.py" . --excite start --optimal "$opt"
python - <<'P'
import json, os
d = json.load(open("simulation.json"))
d.update(copper_3d=True, loss={"dielectric": True, "ref_frequency": 2.5e9})
if os.environ.get("SIMLEN"):
    d["sim_length"] = float(os.environ["SIMLEN"])
json.dump(d, open("simulation.json", "w"), indent=2)
P
T="taskset -c ${CPUS:-0-$(( $(nproc --all) - 1 ))}"
start=$(date +%s)
{ $T gerber2ems --vertical && $T gerber2ems -g; } > g2e.log 2>&1 || { echo "GEOMETRY FAILED"; tail -20 g2e.log; exit 1; }
python "$wrap/coupon/check_planes.py" . > planes.txt || { echo "PLANE_CHECK=FAIL"; grep "OFF GRID" planes.txt | head; exit 2; }
echo "PLANE_CHECK=OK $(grep -ci 'number of cells' g2e.log) $(grep -i 'number of cells' g2e.log | tail -1)"
[ "$stage" = geom ] && exit 0
$T gerber2ems -s >> g2e.log 2>&1 && $T gerber2ems -p >> g2e.log 2>&1 || { echo "SOLVE FAILED"; tail -20 g2e.log; exit 1; }
echo "RUNTIME_S=$(( $(date +%s) - start ))" | tee -a g2e.log
