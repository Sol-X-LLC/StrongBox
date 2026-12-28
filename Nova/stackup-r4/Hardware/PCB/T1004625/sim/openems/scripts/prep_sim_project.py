#!/usr/bin/env python3
"""Make a simulation COPY of the board project for antmicro si-wrapper.

si-wrapper only accepts nets whose net class is named like '90Ohm-<name>-diff'
(regex ^\\d+Ohm-(\\w|\\d|-)* , 'diff' marks pairs).  The product board uses
USB3_SS_90R / USB2_HS_90R, so the copy gets renamed classes.  The product board
and project files are never modified (pure text/JSON copy, no pcbnew needed).

usage: prep_sim_project.py <board.kicad_pcb> <outdir> [--stackup STACKUP.json]
With --stackup the (stackup ...) dielectric/copper numbers of the COPY are replaced
by the per-layer values of the lane-stackup STACKUP.json (simulation input only).
"""
import sys, json, shutil, hashlib, re, pathlib, argparse
RENAME = {"USB3_SS_90R": "90Ohm-USB3-diff", "USB2_HS_90R": "90Ohm-USB2-diff"}
ap = argparse.ArgumentParser(); ap.add_argument("pcb"); ap.add_argument("out"); ap.add_argument("--stackup")
a = ap.parse_args()
pcb = pathlib.Path(a.pcb); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
sha = hashlib.sha256(pcb.read_bytes()).hexdigest()
txt = pcb.read_text()
label = "as-in-board"
if a.stackup:
    st = json.load(open(a.stackup)); label = st.get("name", "override") + " [" + st.get("status", "?") + "]"
    i = txt.index("(stackup"); depth = 0; j = i
    while True:
        if txt[j] == "(": depth += 1
        elif txt[j] == ")":
            depth -= 1
            if depth == 0: break
        j += 1
    rows = []
    for L in st["layers"]:
        n, t = L["name"], L["type"]
        if t == "soldermask":
            rows.append(f'(layer "{n}" (type "{"Top" if n.startswith("F") else "Bottom"} Solder Mask") (thickness {L["t_mm"]}) (epsilon_r {L["er"]}) (loss_tangent {L["df"]}))')
        elif t == "copper":
            rows.append(f'(layer "{n}" (type "copper") (thickness {L["t_mm"]}))')
        else:
            rows.append(f'(layer "{n}" (type "{t}") (thickness {L["t_mm"]}) (material "{L["material"]}") (epsilon_r {L["er"]}) (loss_tangent {L["df"]}))')
    new = "(stackup\n\t\t\t" + "\n\t\t\t".join(rows) + '\n\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints yes)\n\t\t)'
    txt = txt[:i] + new + txt[j + 1:]
(out / pcb.name).write_text(txt)
pro = json.loads(pcb.with_suffix(".kicad_pro").read_text())
ns = pro["net_settings"]
for c in ns["classes"]:
    c["name"] = RENAME.get(c["name"], c["name"])
for p in ns.get("netclass_patterns") or []:
    p["netclass"] = RENAME.get(p["netclass"], p["netclass"])
(out / pcb.with_suffix(".kicad_pro").name).write_text(json.dumps(pro, indent=2))
json.dump({"source_board": pcb.name, "source_board_sha256": sha, "stackup": label, "netclass_rename": RENAME},
          open(out / "SIM-PROJECT.json", "w"), indent=1)
print("sim project copy in", out, "board sha256", sha, "stackup", label)
