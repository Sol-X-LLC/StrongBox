#!/bin/bash
# SI 2D cascade and requirement verdicts for a board on construction R4. CALCULATED; nothing built or measured.
# usage: bash sim/openems/rogers-R4/run_r4.sh <design-dir holding the board> <outdir> [label]
# needs: KiCad 10 pcbnew, numpy, scipy, scikit-rf. The board must carry the R4 stackup block (stackup/apply_stackup.py
# --stackup stackup/rogers-R4/STACKUP-ROGERS-R4.json); nets_r4.py refuses to label results otherwise.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; DD="$(cd "$1" && pwd)"; OUT="$2"; LABEL="${3:-}"
B="$DD/T1004625-Orin-Camera-Connection.kicad_pcb"; mkdir -p "$OUT"; export RQ="${RQ:-2.0}"
python3 "$HERE/../rogers-R1/scripts/extract.py" "$B" "$OUT/board.json"
python3 "$HERE/scripts/nets_r4.py" "$B" "$OUT/board.json" "$OUT/nominal" > "$OUT/nominal.log"
PLY=0.164,0.147 NO_CENSUS=1 python3 "$HERE/scripts/nets_r4.py" "$B" "$OUT/board.json" "$OUT/corner_thin" > "$OUT/corner_thin.log"
PLY=0.236,0.223 NO_CENSUS=1 python3 "$HERE/scripts/nets_r4.py" "$B" "$OUT/board.json" "$OUT/corner_thick" > "$OUT/corner_thick.log"
ZVIA=30 NO_CENSUS=1 python3 "$HERE/scripts/nets_r4.py" "$B" "$OUT/board.json" "$OUT/zvia30" > "$OUT/zvia30.log"
ZVIA=60 NO_CENSUS=1 python3 "$HERE/scripts/nets_r4.py" "$B" "$OUT/board.json" "$OUT/zvia60" > "$OUT/zvia60.log"
rm -f "$OUT/board.json"                      # 3 MB intermediate; nets.json carries the board hash
python3 "$HERE/scripts/make_req_r4.py" "$OUT" "$LABEL"
sha256sum "$B" | cut -c1-64 > "$OUT/board.sha256"
