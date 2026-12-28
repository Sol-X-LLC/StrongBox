#!/usr/bin/env bash
# T1004625 Rev B reproducible build: schematic -> ERC -> netlist -> placed PCB -> DRC -> autoroute -> DRC + SI report.
# Usage: ./build.sh [route_passes] [route_timeout_s]     (needs KiCad 10 kicad-cli + pcbnew python, OpenJDK 25, ~/tools/freerouting.jar)
set -euo pipefail
cd "$(dirname "$0")"
P=T1004625-Orin-Camera-Connection
mkdir -p build
python3 generate_kicad.py sch
kicad-cli sch erc --severity-all --format json -o build/erc.json $P.kicad_sch
kicad-cli sch export netlist --format kicadxml -o build/netlist.xml $P.kicad_sch
python3 generate_kicad.py pcb
cp $P.kicad_pcb build/placed.kicad_pcb
kicad-cli pcb drc --schematic-parity --severity-all --format json -o build/drc-placed.json $P.kicad_pcb || true
python3 route_board.py "${1:-8}" "${2:-5400}"
kicad-cli pcb drc --schematic-parity --severity-all --format json -o build/drc-routed.json $P.kicad_pcb || true
python3 si_report.py
