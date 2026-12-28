#!/usr/bin/env bash
# post-route: import SES into placed board, refill, DRC with parity, SI report (T1004625, attempt 2)
set -uo pipefail
cd ~/gen
cp build/placed.kicad_pcb T1004625-Orin-Camera-Connection.kicad_pcb
python3 route_board.py --import-only "${1:-build/board.ses}" || { echo IMPORT_FAIL; exit 3; }
kicad-cli pcb drc --schematic-parity --severity-all --format json -o build/drc-routed.json T1004625-Orin-Camera-Connection.kicad_pcb
kicad-cli pcb drc --schematic-parity --severity-all --format report -o build/drc-routed.rpt T1004625-Orin-Camera-Connection.kicad_pcb
kicad-cli sch erc --severity-all --format json -o build/erc-final.json T1004625-Orin-Camera-Connection.kicad_sch
python3 si_report.py
python3 fill_notes.py Notes.tmpl.md build/drc-routed.json build/si-route-report.json build/erc-final.json build/Notes.md
echo FINISH_DONE
