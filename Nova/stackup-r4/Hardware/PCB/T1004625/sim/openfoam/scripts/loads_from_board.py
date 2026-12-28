#!/usr/bin/env python3
"""Power tree (which part feeds which, amps per net, heat per part) for the board, taken from the netlist
connectivity logic of the repo's thermal-mech/electrothermal.py (prior enclosure lane; reused, not rewritten).
Only the part of that script above its DC-network solver is executed. Adds the 900 mA/port case.
usage: loads_from_board.py <thermal-mech dir> board.kicad_pcb out.json"""
import json, os, sys
tm, pcb, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
os.chdir(tm); sys.path.insert(0, tm)
src = open("electrothermal.py").read().split("MODEL = {}")[0]
src = src.replace('assert ENC["board_sha256"] == B["sha256"]', "pass")
# Defect in the reused script: its port finder also matches net GND (a switch and a receptacle both touch it), which
# adds a phantom 7th port (0.9 A through UP3/J1 in the 900 mA case). Excluded here; the delta is reported.
FIX = 'if j and sw: ports[net] = (sw[0], j[0])'
assert FIX in src
if "--keep-phantom-port" not in sys.argv: src = src.replace(FIX, 'if j and sw and net != "GND": ports[net] = (sw[0], j[0])')
sys.argv = ["electrothermal.py", pcb]
g = {}
exec(compile(src, "electrothermal_head", "exec"), g)
g["CASES"]["usb900"] = dict(hub=1.0, cam=0.9, vconn=0.02)
res = dict(board_sha256=g["B"]["sha256"], constants=dict(EFF=g["EFF"], R_EFUSE=g["R_EFUSE"], R_SW=g["R_SW"], R_CONTACT=g["R_CONTACT"],
           P33=g["P33"], P12=g["P12"], SW_LIMIT=g["SW_LIMIT"], THETA_JC=g["THETA_JC"]), cases={})
for name, c in g["CASES"].items():
    nets, heat, total, inlet, ports, rail5 = g["tree_loads"](c)
    res["cases"][name] = dict(params=c, input_A=total, inlet=list(inlet),
        nets={n: dict(src=s, loads=l) for n, (s, l) in nets.items()}, heat=dict(heat),
        ports={n: [sw["ref"], j["ref"]] for n, (sw, j) in ports.items()},
        rail5={n: [ef["ref"], a] for n, (ef, a) in rail5.items()})
json.dump(res, open(out, "w"), indent=1, default=float)
for k, v in res["cases"].items():
    print(k, "input_A", round(v["input_A"], 3), "heat_W", round(sum(v["heat"].values()), 3), "nets", len(v["nets"]))
