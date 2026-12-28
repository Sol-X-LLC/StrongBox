#!/bin/sh
# Accept the model, then prove the checker rejects three planted errors. Run from sysml/.
#   tools/check.sh /absolute/dir/holding/the/unzipped/jupyter-sysml-kernel/sysml
# The library path must be absolute: a relative one fails to load. Java 21.
K=${1:?absolute path of the kernel sysml dir}; T=$(mktemp -d); rc=0
sed '0,/requirement si_04 : SI_04;/s//requirement si_04 : SI_99;/' T1004625.sysml > "$T/planted_type.sysml"
sed '0,/allocate Specification/s//allocate Specificaton/' T1004625.sysml > "$T/planted_ref.sysml"
sed "0,/requirement def <'SI-01'> SI_01 {/s//requirement def <'SI-01'> SI_01 /" T1004625.sysml > "$T/planted_syntax.sysml"
cp T1004625.sysml "$T/"
for f in T1004625 planted_type planted_ref planted_syntax; do
  [ $f != T1004625 ] && cmp -s T1004625.sysml "$T/$f.sysml" && { echo "NOT PLANTED $f"; rc=1; }
  java -cp "$K/jupyter-sysml-kernel-0.64.0-all.jar" tools/Check.java "$K/sysml.library" "$T/$f.sysml" > "$T/$f.log" 2>&1; x=$?
  echo "== $f.sysml sha256=$(sha256sum "$T/$f.sysml" | cut -c1-64) exit=$x"
  grep -v '^Reading\|^log4j' "$T/$f.log" | sed "s#$T/##" | head -6
  if [ $f = T1004625 ]; then [ $x = 0 ] || rc=1; else [ $x = 2 ] || rc=1; fi
done
rm -rf "$T"; [ $rc = 0 ] && echo "RESULT: model accepted, 3 planted errors rejected" || echo "RESULT: FAILED"; exit $rc
