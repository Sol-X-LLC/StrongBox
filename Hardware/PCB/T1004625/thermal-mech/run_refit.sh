#!/bin/sh
# Rerun enclosure/STEP, electro-thermal and 40 g on the current board. Needs: python3 with cadquery numpy
# scipy pyamg matplotlib, and ccx (apt calculix-ccx). usage: thermal-mech/run_refit.sh [board.kicad_pcb]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
pcb=$(realpath "${1:-$here/../T1004625-Orin-Camera-Connection.kicad_pcb}")
cd "$here"
python3 refit_enclosure.py "$pcb" > refit_enclosure.log
python3 electrothermal.py "$pcb" > refit_electrothermal.log
python3 survival.py "$pcb" > survival.log
cd "$here/../impact-electronics"
PYTHONPATH=.:../thermal-mech python3 refit40g.py "$pcb" > refit40g.log
python3 shock.py >> refit40g.log
rm -rf work40g
echo REFIT-OK
