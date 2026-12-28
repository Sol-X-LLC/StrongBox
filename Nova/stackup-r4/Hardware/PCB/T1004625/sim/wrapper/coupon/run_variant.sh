#!/bin/bash
# run_variant.sh <base coupon dir> <variant name> <gerber2ems command> [make_fab.py args...]
# Copies the generated coupon boards into <base>-<variant>/, solves all four, then writes loss/Z rows to results.csv
HERE=$(dirname "$(readlink -f "$0")")
base=$(readlink -f "$1"); var=$2; export G2E=$3; shift 3
out=${base}-${var}; mkdir -p "$out"
for c in ms_L10 ms_L20 sl_L10 sl_L20; do
  mkdir -p "$out/$c"; cp "$base/$c/$c.kicad_pcb" "$base/$c/$c.kicad_pro" "$base/$c/coupon.json" "$out/$c/"
  "$HERE/run_case.sh" "$out/$c" "$base/stackup-used.json" "$@" || echo "$c FAILED" >> "$out/FAILED"
done
source ~/opt/openEMS/venv/bin/activate
for k in ms sl; do
  python "$HERE/../mixed_mode.py" pair "$out/${k}_L10" "$out/${k}_L20" --dl-mm 10 --freqs 1e9 2.5e9 5e9 8e9 \
    --csv "$out/results.csv" --npz "$out/${k}_pair.npz" --tag "$(basename "$out")/$k" > "$out/${k}_pair.json" 2>&1
done
date -u +"VARIANT_DONE %FT%TZ" > "$out/DONE"
