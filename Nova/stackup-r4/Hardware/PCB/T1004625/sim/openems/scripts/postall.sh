#!/bin/bash
# usage: postall.sh <run_root> <repo_T1004625_dir> <STACKUP.final.json> <results_out>   (args 2 and 3 are unused: the stackup is read from each run's board copy)
# post-process every finished slice and build line tables, crosstalk, channel cascades for both stackups
set -e
here=$(cd "$(dirname "$0")" && pwd); run=$1; brd=$2; fin=$3; out=$4
source ~/opt/openEMS/venv/bin/activate
mkdir -p "$out/channels"
for tag in rogers final r3 r3rogers; do
  [ -f "$run/$tag/SIM-PROJECT.json" ] || continue
  sha=$(python3 -c "import json;print(json.load(open('$run/$tag/SIM-PROJECT.json'))['source_board_sha256'])")
  pcb=$(ls $run/$tag/*.kicad_pcb | head -1)
  case $tag in
    rogers) name="RO4003C/RO4450F 1.600 mm, superseded routing 2bca242";;
    final)  name="Isola 370HR FR-4 1.588 mm (NONCOMPLIANT stackup, comparison-only), superseded routing 2bca242";;
    r3)     name="Isola 370HR FR-4 1.588 mm (NONCOMPLIANT stackup, comparison-only), r3 routing 6174776";;
    r3rogers) name="RO4003C/RO4450F 1.600 mm rows as drawn (provisional), r3 routing 6174776";;
  esac
  for d in $run/$tag/slices/*_Diff; do
    [ -f "$d/ems/results/data_se.s4p" ] || continue
    case=$(basename "$d" _Diff)
    python "$here/slice_post.py" "$d" "$out/slices_$tag" "$case" --board-sha "$sha" --stackup "$name" > /dev/null
    mkdir -p "$out/slices_$tag/config"; cp "$d/simulation.json" "$out/slices_$tag/config/$case.simulation.json"; cp "$d/netinfo.json" "$out/slices_$tag/config/$case.netinfo.json"
    cp "$d/fab/stackup.json" "$out/slices_$tag/config/$case.stackup.json"
    python "$here/mesh_check.py" "$d" "$out/slices_$tag/config/$case.meshcheck.json" > /dev/null || echo "MESH CHECK FAILED $tag $case"
    grep -v "Warning" "$d/g2e.log" | grep -v "^\[@" > "$out/slices_$tag/config/$case.g2e.log" || true
    for im in "$d"/ems/geometry/F_Cu.png; do [ -f "$im" ] && cp "$im" "$out/slices_$tag/config/$case.F_Cu.png"; done
    echo "posted $tag $case"
  done
  python "$here/lines.py" "$pcb" "$out/lines_$tag.json" --hmin 0.001 --conv > "$out/lines_$tag.txt"
  python "$here/board_geom.py" "$pcb" "$out/geometry_$tag.json" --label "$name" > /dev/null
  python "$here/xtalk.py" "$pcb" "$out" "$tag" --board-sha "$sha" > /dev/null
  python "$here/channel.py" "$pcb" "$out/slices_$tag" "$out/channels" "$tag" --board-sha "$sha" > /dev/null
  echo "done $tag"
done
# mesh-sensitivity runs (same slice on another mesh): <run_root>/conv, r3coarse (coarser), r3fine (finer)
for cd in conv:coarse r3coarse:coarse r3fine:fine; do
  dir=${cd%%:*}; suf=${cd##*:}
  [ -f "$run/$dir/SIM-PROJECT.json" ] || continue
  sha=$(python3 -c "import json;print(json.load(open('$run/$dir/SIM-PROJECT.json'))['source_board_sha256'])")
  for d in $run/$dir/slices/*_Diff; do
    [ -f "$d/ems/results/data_se.s4p" ] || continue
    case=$(basename "$d" _Diff)
    python "$here/slice_post.py" "$d" "$out/convergence" "${case}_$suf" --board-sha "$sha" --stackup "$suf-mesh rerun" > /dev/null
    cp "$d/simulation.json" "$out/convergence/${case}_$suf.simulation.json"
    python "$here/mesh_check.py" "$d" "$out/convergence/${case}_$suf.meshcheck.json" > /dev/null || echo "MESH CHECK FAILED $dir $case"
    grep -v "Warning" "$d/g2e.log" | grep -v "^\[@" > "$out/convergence/${case}_$suf.g2e.log" || true
    echo "posted $dir $case"
  done
done
