#!/bin/bash
# usage: queue3d.sh <log> "<tag> <case> <optimal_um> <simlen>" ...   (env OPENEMS_THREADS; leave CPUS unset so solves are not pinned to the same cores; run from anywhere)
# Each job gets its own copy of the sim project ~/rg/run_a as ~/rg/q/<tag>.
here=$(cd "$(dirname "$0")" && pwd); log=$1; shift
for j in "$@"; do
  read -r tag case opt len <<< "$j"
  mkdir -p ~/rg/q; rm -rf ~/rg/q/$tag; cp -r ~/rg/run_a ~/rg/q/$tag; rm -rf ~/rg/q/$tag/slices
  echo "$(date -u +%H:%M:%S) START $tag $case $opt $len" >> "$log"
  SIMLEN=$len bash "$here/run3d.sh" ~/rg/q/$tag "$here/../cases/$case.json" all "$opt" >> "$log" 2>&1
  echo "$(date -u +%H:%M:%S) END $tag rc=$?" >> "$log"
done
echo QUEUE_DONE >> "$log"
