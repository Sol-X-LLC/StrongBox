#!/bin/sh
# usage: run.sh  (runs all *.cir here in the Daytona sandbox, fetches .dat/.log)
set -e
export DT_STATE_DIR=dt-sims
D=$HOME/tools/daytona-lane/dt; n=$(basename "$PWD")
tar czf /tmp/$n.tgz *.cir
$D put /tmp/$n.tgz /tmp/$n.tgz >/dev/null
$D --cwd /tmp exec "rm -rf $n; mkdir $n && cd $n && tar xzf ../$n.tgz && for f in *.cir; do ngspice -b \$f > \${f%.cir}.log 2>&1; done; tar czf ../${n}o.tgz \$(ls *.dat *.log)" >/dev/null
$D get /tmp/${n}o.tgz /tmp/${n}o.tgz >/dev/null
tar xzf /tmp/${n}o.tgz
