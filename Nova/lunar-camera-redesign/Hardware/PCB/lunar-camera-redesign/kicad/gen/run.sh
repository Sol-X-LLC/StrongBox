#!/bin/bash
# usage: run.sh <step>   (gen | place | route | finish | check | repair)  [board]
set -e
G=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$G")
BOARDS=${2:-"camera_interface_board camera_head"}
export PYTHONPATH=$G
for b in $BOARDS; do
  P=$R/$b; mkdir -p $P/out
  case $1 in
    gen) ;;
    place) kicad-cli sch export netlist --format kicadsexpr -o $P/out/$b.net $P/$b.kicad_sch >/dev/null
           python3 $G/build_pcb.py place $P $b ;;
    route) cd /tmp && timeout ${RT:-1500} xvfb-run -a java -jar $G/../../freerouting.jar -de $P/out/$b.dsn -do $P/out/$b.ses -mp ${MP:-40} -mt 1 > $P/out/freerouting.log 2>&1 || true
           tail -5 $P/out/freerouting.log; ls -la $P/out/$b.ses ;;
    finish) python3 $G/build_pcb.py finish $P $b ;;
    repair) # close autorouter leftovers (run after `finish` then `check`; then `check` again). CIB only.
           timeout 500 python3 $G/repair.py $P/$b.kicad_pcb $P/out/drc.json
           for n in $(seq 40); do
             kicad-cli pcb drc --severity-all --format json -o $P/out/drc.json $P/$b.kicad_pcb >/dev/null
             python3 $G/strip_dangling.py $P/$b.kicad_pcb $P/out/drc.json || break
           done ;;
    check) kicad-cli sch erc --severity-all --format json -o $P/out/erc.json $P/$b.kicad_sch
           kicad-cli pcb drc --schematic-parity --severity-all --format json -o $P/out/drc.json $P/$b.kicad_pcb
           python3 $G/summ.py $P/out ;;
  esac
done
[ "$1" = gen ] && python3 $G/gen_sch.py $R $G/widths.json || true
