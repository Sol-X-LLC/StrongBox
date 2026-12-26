#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
python3 route_board.py "${1:-6}" "${2:-5400}"
kicad-cli pcb drc --schematic-parity --severity-all --format json -o build/drc-routed.json T1004625-Orin-Camera-Connection.kicad_pcb
python3 si_report.py
echo ROUTE_DONE
