#!/usr/bin/env bash
# Finishing pass after route.py: close leftovers, DRC-clean, length-match, check. usage (from the design dir): tools/finish_routes.sh <routes.json>
set -u
cd "$(dirname "$0")/.."
cp "$1" routes.json
python3 tools/complete_nets.py > /tmp/fin.log 2>&1; grep "^closed [0-9]" /tmp/fin.log
python3 tools/fix_testpoints.py | tail -1
python3 tools/finalize_routes.py | grep finalize
python3 tools/complete_nets.py | tail -8
python3 tools/finalize_routes.py | grep finalize | tail -2
cp routes.json routes.pre-tune.json
python3 tools/tune_skew.py | tail -1
python3 tools/finalize_routes.py | grep finalize
python3 tools/complete_nets.py | tail -4
python3 tools/finalize_routes.py | grep finalize | tail -2
tools/release_check.sh
