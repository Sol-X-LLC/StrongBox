#!/bin/bash
# usage: kicad_check.sh <design-dir> <outdir> ; KiCad 10.0.9 rule checks, zones refilled, no rule edits. TOOL evidence.
set -u; DD=$1; OUT=$2; mkdir -p $OUT; cd $DD; S=T1004625-Orin-Camera-Connection
kicad-cli version > $OUT/kicad-version.txt
sha256sum $S.kicad_pcb $S.kicad_pro $S.kicad_sch $(ls *.kicad_dru 2>/dev/null) > $OUT/sha256.txt
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --format json -o $OUT/drc.json $S.kicad_pcb > $OUT/drc.log 2>&1; echo "drc_rc=$?" >> $OUT/drc.log
kicad-cli sch erc --severity-all --format json -o $OUT/erc.json $S.kicad_sch > $OUT/erc.log 2>&1; echo "erc_rc=$?" >> $OUT/erc.log
python3 - $OUT <<'P'
import json,sys,collections
o=sys.argv[1]; d=json.load(open(o+'/drc.json')); e=json.load(open(o+'/erc.json'))
ev=sum(len(s.get('violations',[])) for s in e.get('sheets',[]))
r=dict(kicad=open(o+'/kicad-version.txt').read().strip(), drc_violations=len(d.get('violations',[])), unconnected=len(d.get('unconnected_items',[])),
       schematic_parity=len(d.get('schematic_parity',[])), erc_violations=ev,
       drc_types=dict(collections.Counter(v['type'] for v in d.get('violations',[]))), sha256=open(o+'/sha256.txt').read().split('\n')[:3])
json.dump(r,open(o+'/summary.json','w'),indent=1); print(json.dumps(r))
P
