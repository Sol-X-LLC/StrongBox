#!/bin/bash
# Documented antmicro flow: coupon PCB -> si-wrapper slice -> KiCad fab export -> gerber2ems (openEMS).
# Usage: run_gerber2ems.sh case w_mm gap_mm mesh_um outroot
set -e
case=$1; w=$2; gap=$3; mesh=$4; root=$5; here=$(cd "$(dirname "$0")" && pwd)
. /work/venv/bin/activate
export LD_LIBRARY_PATH=/work/opt/openEMS/lib
d=$root/$case-${mesh}um; rm -rf "$d"
python "$here/make_coupon.py" "$d" $w $gap
cd "$d"
echo '{"netclass": "", "nets": ["SS_P","SS_N"]}' > init.json
si-wrapper settings -i init.json -o cfg
si-wrapper slice -f cfg/*.json
cd slices/SS_Diff
mkdir -p fab
kicad-cli pcb export gerbers --no-protel-ext -o fab/ SS_Diff.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th -o fab/ SS_Diff.kicad_pcb >/dev/null
kicad-cli pcb export pos --format csv --units mm --use-drill-file-origin -o fab/coupon-top-pos.csv SS_Diff.kicad_pcb >/dev/null
python "$here/g2e_config.py" $w $mesh
gerber2ems -a
