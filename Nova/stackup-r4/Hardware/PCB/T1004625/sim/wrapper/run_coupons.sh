#!/bin/bash
# One command per stackup: generate the four coupons, solve them, write results.csv + plots.
#   bash run_coupons.sh <si-geometry.json | STACKUP.json> <out dir> [variant ...]
# variants (default: thick thick-diel2p5 sheet-loss2p5):
#   stock          unpatched gerber2ems (expected to FAIL on this stackup: plane dropped, SDD21 about -50 dB)
#   zfix           patch 0001 only: zero-thickness PEC copper, lossless  (what upstream intends to compute)
#   thick          + patch 0004: copper at stackup thickness, lossless   -> Zdiff, eeff
#   thick-diel2p5  thick + dielectric loss exact at 2.5 GHz               -> dielectric loss per cm
#   thick-diel5    thick + dielectric loss exact at 5 GHz
#   sheet-loss2p5  zero-thickness conducting sheet + dielectric loss at 2.5 GHz -> conductor+dielectric loss
#   sheet-loss5    same, dielectric exact at 5 GHz
#   thick-fine     thick on a 17.5 um mesh (default 25 um): mesh-convergence check, about 3x the run time
#   thick-coarse   thick on a 35 um mesh
# Needs install.sh done and ~/bin on PATH.  ~1.5 to 5 min per variant on 4 vCPU.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
export PATH=$HOME/bin:$PATH
geo=$(readlink -f "$1"); out=$2; shift 2
variants=${*:-thick thick-diel2p5 sheet-loss2p5}
mkdir -p "$out"
python3 "$HERE/coupon/make_sim_coupon.py" --geometry "$geo" --out "$out/base"
for v in $variants; do
  args=()
  case $v in
    thick-fine)    cmd=g2e; extra='{"copper_3d":true}'; args=(--optimal 17.5 --inter-layers 6);;
    thick-coarse)  cmd=g2e; extra='{"copper_3d":true}'; args=(--optimal 35);;
    stock)         cmd=g2e-stock; extra='{}';;
    zfix)          cmd=g2e; extra='{}';;
    thick)         cmd=g2e; extra='{"copper_3d":true}';;
    thick-diel2p5) cmd=g2e; extra='{"copper_3d":true,"loss":{"dielectric":true,"ref_frequency":2.5e9}}';;
    thick-diel5)   cmd=g2e; extra='{"copper_3d":true,"loss":{"dielectric":true,"ref_frequency":5e9}}';;
    sheet-loss2p5) cmd=g2e; extra='{"loss":{"dielectric":true,"conductor":true,"ref_frequency":2.5e9}}';;
    sheet-loss5)   cmd=g2e; extra='{"loss":{"dielectric":true,"conductor":true,"ref_frequency":5e9}}';;
    *) echo "unknown variant $v"; exit 2;;
  esac
  "$HERE/coupon/run_variant.sh" "$out/base" "$v" "$cmd" "${args[@]}" --extra "$extra"
  cat "$out/base-$v/results.csv" 2>/dev/null || echo "$v: no results (see $out/base-$v/*/run.log)"
done
