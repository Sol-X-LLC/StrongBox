#!/bin/bash
# kc.sh <dir-with-T1004625> <outdir>
cd $1; O=$2; mkdir -p $O; N=T1004625-Orin-Camera-Connection
kicad-cli version > $O/version.txt
cp $N.kicad_pcb /tmp/pcb.bak; cp $N.kicad_pro /tmp/pro.bak
kicad-cli sch erc --severity-all --format json -o $O/erc.json $N.kicad_sch
kicad-cli pcb drc --schematic-parity --severity-all --format json -o $O/drc.json $N.kicad_pcb
kicad-cli pcb drc --schematic-parity --refill-zones --severity-all --format json -o $O/drc_refill.json $N.kicad_pcb
cp /tmp/pcb.bak $N.kicad_pcb; cp /tmp/pro.bak $N.kicad_pro
python3 /tmp/skew.py $N.kicad_pcb $O/skew.json > $O/skew.txt 2>&1
python3 /tmp/vbus_r.py $N.kicad_pcb $O/vbus_r.json > $O/vbus_r.txt 2>&1
python3 tools/verify_netlist.py $PWD > $O/verify.txt 2>&1
