#!/bin/bash
# usage (from Hardware/PCB/T1004625, openEMS venv active, board.json from extract.py): run2d.sh <board.json> <outdir>
# All 2D channel cases at two roughness values: 1.0 um and 2.0 um (the value the stackup report assumes). CALCULATED.
set -eo pipefail
S=sim/openems/rogers-R1/scripts; B=T1004625-Orin-Camera-Connection.kicad_pcb; j=$1; o=$2
for rq in 1.0 2.0; do
  export RQ=$rq
  python $S/nets.py $B $j $o/rq$rq/nets > /dev/null &
  PLY=0.081,0.064 NO_CENSUS=1 python $S/nets.py $B $j $o/rq$rq/corner_thin > /dev/null &
  PLY=0.117,0.104 NO_CENSUS=1 python $S/nets.py $B $j $o/rq$rq/corner_thick > /dev/null &
  wait
  PLY=0.108,0.086 NO_CENSUS=1 python $S/nets.py $B $j $o/rq$rq/corner_lopro > /dev/null &
  ZVIA=30 NO_CENSUS=1 python $S/nets.py $B $j $o/rq$rq/zvia30 > /dev/null &
  ZVIA=60 NO_CENSUS=1 python $S/nets.py $B $j $o/rq$rq/zvia60 > /dev/null &
  wait
  echo DONE rq$rq
done
