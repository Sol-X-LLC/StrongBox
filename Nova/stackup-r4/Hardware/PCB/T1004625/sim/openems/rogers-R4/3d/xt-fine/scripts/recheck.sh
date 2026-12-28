#!/usr/bin/env bash
# recheck.sh <board.kicad_pcb>: rebuild the crosstalk window from another board and say IDENTICAL or DIFFERENT.
# Needs KiCad's python (pcbnew) and numpy; no openEMS. Exit 0 IDENTICAL, 1 DIFFERENT, 2 could not tell.
# IDENTICAL means the solver inputs would be the same (both meshes, both excitations), so the result still binds.
set -u
here=$(cd "$(dirname "$0")" && pwd); board=${1:?usage: recheck.sh board.kicad_pcb}
python3 -c 'import pcbnew, numpy' 2>/dev/null || { echo "UNKNOWN: this python has no pcbnew/numpy (run it in the kicad/kicad:10.0 image)"; exit 2; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for mesh in coarse fine; do
  PYTHONPATH="$here/stub" python3 -B "$here/build_cases.py" "$board" "$here/stack.json" "$tmp" $mesh XT >"$tmp/build.log" 2>&1 || { tail -3 "$tmp/build.log"; echo "UNKNOWN: window could not be rebuilt"; exit 2; }
done
( cd "$tmp" && sha256sum */leg.xml && for f in */leg.xml; do echo "$f $(cat "$f")"; done ) | grep -v '  ' | LC_ALL=C sort > "$tmp/now.txt"
[ "$(wc -l < "$tmp/now.txt")" = 4 ] || { echo "UNKNOWN: expected 4 inputs"; exit 2; }
if diff <(LC_ALL=C sort "$here/xt-window.fingerprint") "$tmp/now.txt" >/dev/null; then echo IDENTICAL; exit 0; fi
echo DIFFERENT; diff <(LC_ALL=C sort "$here/xt-window.fingerprint") "$tmp/now.txt" | sed -n '1,8p'; exit 1
