#!/bin/sh
# Independent cross-check: re-run the repo's track-exact DC network + pyamg finite-volume model
# (thermal-mech/electrothermal.py, prior enclosure lane) on the CURRENT board in a scratch copy, with
#   - the stale-board assert removed (refit_enclosure.json is only used for enclosure area/mass),
#   - a 900 mA/port case added,
#   - the phantom GND "port" removed (see loads_from_board.py),
#   - per-part heat, Joule point list and per-net/per-port drops dumped as JSON.
# Nothing in thermal-mech/ is modified. usage: reference_rerun.sh <repo T1004625 dir> <scratch dir>
set -eu
T=$(realpath "$1"); W=$2
rm -rf "$W" && cp -r "$T/thermal-mech" "$W" && cd "$W"
python3 - <<'PY'
s = open("electrothermal.py").read()
s = s.replace('ENC = json.load(open("refit_enclosure.json")); assert ENC["board_sha256"] == B["sha256"]', 'ENC = json.load(open("refit_enclosure.json"))')
s = s.replace('CASES["bound"]["cam"] = SW_LIMIT\n', 'CASES["bound"]["cam"] = SW_LIMIT\nCASES["usb900"] = dict(hub=1.0, cam=0.9, vconn=0.02)\n')
a = 'if j and sw: ports[net] = (sw[0], j[0])'; assert a in s
s = s.replace(a, 'if j and sw and net != "GND": ports[net] = (sw[0], j[0])')
s = s.replace('def run(*a, **k):', 'json.dump({c: dict(heat=dict(h), joule=[[float(x), float(y), l, float(p)] for x, y, l, p in j]) for c, (h, j) in HEAT.items()}, open("ref_heat_joule.json", "w"))\njson.dump(res["electrical"], open("ref_electrical.json", "w"), indent=1, default=float)\ndef run(*a, **k):')
open("electrothermal.py", "w").write(s)
PY
python3 electrothermal.py "$T/T1004625-Orin-Camera-Connection.kicad_pcb" > ref_run.log 2>&1
echo REF-DONE >> ref_run.log
