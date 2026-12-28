#!/bin/bash
# Slice one differential pair out of any head of the board and (optionally) solve it.
# usage: run_board_section.sh <board.kicad_pcb> <one net of the pair> <stackup json> <work dir> [stage] [excluded refs]
#   <board.kicad_pcb>  any head of the board (its .kicad_pro must sit beside it); it is copied, never edited
#   <one net>          e.g. J1_RX1_N  (the wrapper finds the partner by _P/_N suffix)
#   <stackup json>     STACKUP.json / si-geometry.json / stackup-used.json (converted by coupon/stackup_json.py)
#   stage              slice | geom (default) | all        geom stops after the mesh so the cell count can be read
#   excluded refs      comma list of pass-through parts on the pair (ESD diode ...), default D101
# env: G2E (default g2e), G2E_CPUS (default 0-3), SIM_JSON_EXTRA (json merged into simulation.json,
#      default thick copper + dielectric loss fitted at 2.5 GHz, 8 GHz stop, 25 um mesh)
# Evidence class of everything this writes: SIMULATED.  Nothing is built or measured.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
BOARD=$(readlink -f "$1"); NET=$2; STACK=$(readlink -f "$3"); WORK=$4; STAGE=${5:-geom}; EXCL=${6:-D101}
G2E=${G2E:-g2e}; CPUS=${G2E_CPUS:-0-3}; SIW=${SIW:-$HOME/venv-siw/bin/si-wrapper}
export PATH=$HOME/bin:$PATH
EXTRA=${SIM_JSON_EXTRA:-'{"copper_3d":true,"loss":{"dielectric":true,"ref_frequency":2.5e9},"frequency":{"start":1e8,"stop":8e9},"grid":{"optimal":25,"diagonal":25},"sim_length":3}'}
mkdir -p "$WORK"; sha256sum "$BOARD" | tee "$WORK/board.sha256"
python3 "$HERE/prep_board_copy.py" "$BOARD" "$WORK"
cd "$WORK"; rm -rf cfg slices
echo "{\"netclass\":\"\",\"nets\":[\"$NET\"]}" > init.json
"$SIW" settings -i init.json -o cfg 2>&1 | tail -2
CFG=$(ls cfg/*.json | head -1); NAME=$(basename "$CFG" .json)
python3 - "$CFG" "$EXCL" <<'P'
import json, sys
d = json.load(open(sys.argv[1])); d["excluded_pads"] = [x for x in sys.argv[2].split(",") if x]
json.dump(d, open(sys.argv[1], "w"), indent=1)
P
"$SIW" slice -f "$CFG" 2>&1 | tail -4
cd "slices/$NAME"; mkdir -p fab
kicad-cli pcb export gerbers --no-protel-ext -o fab/ ./*.kicad_pcb > /dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin plot -o fab/ ./*.kicad_pcb > /dev/null
kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin -o "fab/$NAME-pos.csv" ./*.kicad_pcb > /dev/null
python3 "$HERE/coupon/stackup_json.py" "$STACK" fab/stackup.json
python3 - "$EXTRA" <<'P'
import json, sys
d = json.load(open("simulation.json"))
for p in d["ports"]: p["impedance"] = 45
d.update(json.loads(sys.argv[1])); json.dump(d, open("simulation.json", "w"), indent=1)
print(len(d["ports"]), "ports;", sum(1 for p in d["ports"] if p["excite"]), "excited; pairs", d.get("differential_pairs"))
P
[ "$STAGE" = slice ] && exit 0
[ -f "$HOME/opt/openEMS/venv/bin/activate" ] && source "$HOME/opt/openEMS/venv/bin/activate"
{ date -u +"START %FT%TZ"
  taskset -c "$CPUS" "$G2E" --vertical && taskset -c "$CPUS" "$G2E" -g && date -u +"GEOM_DONE %FT%TZ"; } > geom.log 2>&1
grep -E "Grid line|Minimal cell|cells" geom.log | tail -6 || true
python3 "$HERE/coupon/check_planes.py" . || { echo "copper layer off the z grid: patch 0001 missing?"; exit 1; }
[ "$STAGE" = geom ] && exit 0
{ date -u +"START %FT%TZ"
  taskset -c "$CPUS" "$G2E" -s && date -u +"SIM_DONE %FT%TZ"
  taskset -c "$CPUS" "$G2E" -p && date -u +"POST_DONE %FT%TZ"; echo RC=$?; } > run.log 2>&1
python3 "$HERE/mixed_mode.py" one . --freqs 1e9 2.5e9 5e9 > section_results.txt || true
