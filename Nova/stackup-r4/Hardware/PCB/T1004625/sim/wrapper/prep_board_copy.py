#!/usr/bin/env python3
"""Make a SIMULATION-ONLY copy of a KiCad board whose net-class names the antmicro si-wrapper will accept.

si-wrapper only slices nets whose net class matches ^\\d+Ohm-(\\w|\\d|-)* and treats a class as differential only
when its name contains "diff".  T1004625 uses USB3_SS_90R / USB2_HS_90R.  This copies <board>.kicad_pcb/.kicad_pro
to <out>/ and renames the classes in the COPY's project file only (net class names live in .kicad_pro in KiCad 10).
The deliverable board is never touched.  Idempotent: re-running on a newer board head just re-copies.
usage: prep_board_copy.py <board.kicad_pcb> <out dir> [--map OLD=NEW ...] [--pair P_NET N_NET ...]
  --pair writes <out>/net_configs/<name>.json directly, for pairs the wrapper cannot pair by suffix (USB2 _DP/_DM)."""
import argparse, json, os, shutil

DEFAULT = {"USB3_SS_90R": "90Ohm-USB3-diff", "USB2_HS_90R": "90Ohm-USB2-diff"}
ap = argparse.ArgumentParser()
ap.add_argument("board"); ap.add_argument("out")
ap.add_argument("--map", nargs="*", default=[]); ap.add_argument("--pair", nargs=2, action="append", default=[])
ap.add_argument("--offset", type=float, default=1.0, help="board_offset (mm) around the nets for --pair configs")
a = ap.parse_args()
m = dict(DEFAULT); m.update(dict(x.split("=", 1) for x in a.map))
os.makedirs(a.out, exist_ok=True)
stem = os.path.splitext(os.path.basename(a.board))[0]
shutil.copy(a.board, os.path.join(a.out, stem + ".kicad_pcb"))
pro = json.load(open(os.path.splitext(a.board)[0] + ".kicad_pro"))
ns = pro["net_settings"]
n = 0
for c in ns.get("classes", []):
    if c.get("name") in m:
        c["name"] = m[c["name"]]; n += 1
for p in ns.get("netclass_patterns") or []:
    p["netclass"] = m.get(p["netclass"], p["netclass"])
for k, v in list((ns.get("netclass_assignments") or {}).items()):
    ns["netclass_assignments"][k] = [m.get(x, x) for x in v] if isinstance(v, list) else m.get(v, v)
json.dump(pro, open(os.path.join(a.out, stem + ".kicad_pro"), "w"), indent=2)
for pn, nn in a.pair:
    os.makedirs(os.path.join(a.out, "net_configs"), exist_ok=True)
    cfg = {"designated_nets": [pn, nn], "board_offset": {k: a.offset for k in ("top", "bottom", "left", "right")},
           "included_pads": [], "excluded_pads": [], "hidden_pads": {"designated_net": True, "other_nets": True}}
    json.dump(cfg, open(os.path.join(a.out, "net_configs", pn.replace("/", "_") + "_pair.json"), "w"), indent=2)
print(f"copied {stem} to {a.out}; renamed {n} net classes: {m}")
