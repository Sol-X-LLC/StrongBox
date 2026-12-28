#!/bin/bash
# fab/review outputs into <board>/out/
G=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$G")
for b in camera_interface_board camera_head; do
  P=$R/$b; O=$P/out; rm -rf $O/gerbers $O/gerbers.zip; mkdir -p $O/gerbers
  if [ $b = camera_interface_board ]; then L=F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu; else L=F.Cu,In1.Cu,In2.Cu,B.Cu; fi
  kicad-cli pcb export gerbers -o $O/gerbers/ -l $L,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts $P/$b.kicad_pcb >/dev/null
  kicad-cli pcb export drill -o $O/gerbers/ --excellon-separate-th --generate-map --map-format gerberx2 $P/$b.kicad_pcb >/dev/null
  (cd $O/gerbers && python3 -c "import zipfile,os;z=zipfile.ZipFile('../gerbers.zip','w',zipfile.ZIP_DEFLATED);[z.write(f) for f in sorted(os.listdir('.'))]") && rm -rf $O/gerbers
  kicad-cli sch export pdf -o $O/$b-schematic.pdf $P/$b.kicad_sch >/dev/null
  kicad-cli pcb render --side top --width 1800 --height 1400 -o $O/$b-top.png $P/$b.kicad_pcb >/dev/null || echo render-fail
  kicad-cli pcb render --side bottom --width 1800 --height 1400 -o $O/$b-bottom.png $P/$b.kicad_pcb >/dev/null || echo render-fail
  kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet -l F.Cu,Edge.Cuts -o $O/$b-F_Cu.svg $P/$b.kicad_pcb >/dev/null
  ls -la $O; 
done
