#!/bin/bash
# 2D cascade of the composed board on the two-press rows (construction R4B), TI HD3SS3212 S-parameter file on the six
# downstream ports. CALCULATED; nothing built or measured.
# usage: run_r4b.sh <design dir> <outdir> <HD3SS3212 S4P file>
#   as-built/   upstream ports 1, 2 with the HD3SS3220 behavioural model (what the board file carries)
#   customer/   upstream ports without a multiplexer (identity in the cascade), the ruled topology; simulation only
# needs: KiCad 10 pcbnew, numpy, scipy, scikit-rf. Ply corners are the R4B ranges: outer 0.164 / 0.236 mm, In2-In3 0.1415 / 0.2175 mm.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; R4="$HERE/.."; DD="$(cd "$1" && pwd)"; OUT="$2"; S4P="$3"
B="$DD/T1004625-Orin-Camera-Connection.kicad_pcb"; mkdir -p "$OUT"; export RQ="${RQ:-2.0}"
export GEOM=0.28,0.19,0.135,0.15 STACKUP_JSON=stackup/rogers-R4/STACKUP-ROGERS-R4B.json MUXMODEL=hd3ss3212_s4p MUX_S4P="$S4P" MUX_PORTS=3,4,5,6,7,8
N="$R4/mux-swap/scripts/nets_r4_mux.py"
python3 "$R4/../rogers-R1/scripts/extract.py" "$B" "$OUT/board.json"
one() { O="$OUT/$1"; mkdir -p "$O"; export MUX_NONE="$2"
  python3 "$N" "$B" "$OUT/board.json" "$O/nominal" > "$O/nominal.log"
  PLY=0.164,0.1415 NO_CENSUS=1 python3 "$N" "$B" "$OUT/board.json" "$O/corner_thin" > "$O/corner_thin.log"
  PLY=0.236,0.2175 NO_CENSUS=1 python3 "$N" "$B" "$OUT/board.json" "$O/corner_thick" > "$O/corner_thick.log"
  ZVIA=30 NO_CENSUS=1 python3 "$N" "$B" "$OUT/board.json" "$O/zvia30" > "$O/zvia30.log"
  ZVIA=60 NO_CENSUS=1 python3 "$N" "$B" "$OUT/board.json" "$O/zvia60" > "$O/zvia60.log"
  python3 "$R4/scripts/make_req_r4.py" "$O" "R4B-$1" > "$O/make_req.log" 2>&1 || echo "make_req failed for $1"
  sha256sum "$B" | cut -c1-64 > "$O/board.sha256"; echo "done $1"; }
one as-built "" & one customer "1,2" & wait
rm -f "$OUT/board.json"
