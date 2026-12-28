#!/bin/bash
# usage: queue.sh <project_dir> <logfile> case1.json [case2.json ...]   (runs sequentially; start two queues for 2-way parallel)
here=$(cd "$(dirname "$0")" && pwd); proj=$1; log=$2; shift 2
for c in "$@"; do
  echo "$(date -u +%H:%M:%S) START $c" >> "$log"
  bash "$here/run_case.sh" "$proj" "$c" ${TUNE_ARGS:-} >> "$log" 2>&1
  echo "$(date -u +%H:%M:%S) END $c rc=$?" >> "$log"
done
echo "QUEUE_DONE" >> "$log"
