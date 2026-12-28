#!/usr/bin/env bash
# Regenerate the board from design.py + routes.json and write the measured reports (KiCad 10.0.9).
set -euo pipefail
cd "$(dirname "$0")/.."
P=T1004625-Orin-Camera-Connection
python3 generate_kicad.py
kicad-cli pcb drc --severity-all --schematic-parity --format json -o /tmp/rel-drc.json $P.kicad_pcb
kicad-cli sch erc --severity-all --format json -o /tmp/rel-erc.json $P.kicad_sch
python3 tools/unrouted_report.py /tmp/rel-drc.json /tmp/rel-erc.json
python3 tools/verify_netlist.py "$PWD"
python3 tools/tree_tools.py format-check "$PWD"
