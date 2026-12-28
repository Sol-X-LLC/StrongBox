#!/bin/bash
# usage: run_mux_models.sh <design dir> <outdir> <S4P file or ""> ; the 2D cascade of run_r4.sh for each multiplexer model.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; R4="$HERE/../.."; DD="$(cd "$1" && pwd)"; OUT="$2"; S4P="${3:-}"
B="$DD/T1004625-Orin-Camera-Connection.kicad_pcb"; mkdir -p "$OUT"; export RQ="${RQ:-2.0}"
python3 "$R4/../rogers-R1/scripts/extract.py" "$B" "$OUT/board.json"
MODELS="hd3ss3220 hd3ss3212_fit hd3ss3212q1_fit"; [ -n "$S4P" ] && MODELS="$MODELS hd3ss3212_s4p"
one() { m=$1; O="$OUT/$m"; mkdir -p "$O"; export MUXMODEL=$m MUX_S4P="$S4P"
  python3 "$HERE/nets_r4_mux.py" "$B" "$OUT/board.json" "$O/nominal" > "$O/nominal.log"
  PLY=0.164,0.147 NO_CENSUS=1 python3 "$HERE/nets_r4_mux.py" "$B" "$OUT/board.json" "$O/corner_thin" > "$O/corner_thin.log"
  PLY=0.236,0.223 NO_CENSUS=1 python3 "$HERE/nets_r4_mux.py" "$B" "$OUT/board.json" "$O/corner_thick" > "$O/corner_thick.log"
  ZVIA=30 NO_CENSUS=1 python3 "$HERE/nets_r4_mux.py" "$B" "$OUT/board.json" "$O/zvia30" > "$O/zvia30.log"
  ZVIA=60 NO_CENSUS=1 python3 "$HERE/nets_r4_mux.py" "$B" "$OUT/board.json" "$O/zvia60" > "$O/zvia60.log"
  python3 "$R4/scripts/make_req_r4.py" "$O" "mux-model-$m" > "$O/make_req.log" 2>&1 || echo "make_req failed for $m"
  sha256sum "$B" | cut -c1-64 > "$O/board.sha256"; echo "done $m"; }
for m in $MODELS; do one $m & done; wait
rm -f "$OUT/board.json"
