#!/usr/bin/env python3
"""Produce the gerber2ems fab/ inputs for one si-wrapper slice directory.

usage: make_fab.py <slice_dir>
Writes fab/*.gbr (drill/place origin = slice lower-left, set by si-wrapper),
fab/*-PTH.drl, fab/*-pos.csv (Simulation_Port positions), fab/stackup.json
(from the slice board's (stackup) block: thickness, epsilon_r, loss_tangent).
Runs under KiCad 10 python (pcbnew) + kicad-cli.
"""
import sys, json, subprocess, pathlib, re, pcbnew
d = pathlib.Path(sys.argv[1]).resolve(); fab = d / "fab"; fab.mkdir(exist_ok=True)
pcb = next(d.glob("*.kicad_pcb")); name = pcb.stem
def run(*c):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); sys.exit(r.returncode)
b = pcbnew.LoadBoard(str(pcb))
cu = [b.GetLayerName(l) for l in b.GetEnabledLayers().CuStack()]
run("kicad-cli", "pcb", "export", "gerbers", "--no-protel-ext", "--use-drill-file-origin",
    "-l", ",".join(cu + ["Edge.Cuts"]), "-o", str(fab) + "/", str(pcb))
run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot",
    "--excellon-separate-th", "--excellon-units", "mm", "-o", str(fab) + "/", str(pcb))
# position file: Simulation_Port footprints are board_only, so write it from pcbnew
org = b.GetDesignSettings().GetAuxOrigin()
rows = ["Ref,Val,Package,PosX,PosY,Rot,Side"]
for fp in b.GetFootprints():
    r = fp.GetReference()
    if not r.startswith("SP"): continue
    p = fp.GetPosition()
    x = pcbnew.ToMM(p.x - org.x); y = -pcbnew.ToMM(p.y - org.y)
    rows.append(f'"{r}","Simulation_Port","Simulation_Port",{x:.6f},{y:.6f},{fp.GetOrientationDegrees():.6f},{"bottom" if fp.IsFlipped() else "top"}')
(fab / f"{name}-top-pos.csv").write_text("\n".join(rows) + "\n")
# stackup.json from the (stackup) block
txt = pcb.read_text(); i = txt.index("(stackup"); layers = []
j = min(k for k in (txt.find("(copper_finish", i), txt.find("(dielectric_constraints", i), txt.find("(pad_to_mask_clearance", i)) if k > 0)
for m in re.finditer(r'\(layer "([^"]+)"(.*?)(?=\(layer "|$)', txt[i:j], re.S):
    n, body = m.group(1), m.group(2)
    typ = re.search(r'\(type "([^"]+)"\)', body).group(1)
    g = lambda k: (re.search(r'\(%s "?([^")]+)"?\)' % k, body) or [None, None])[1]
    th = g("thickness")
    if th is None: continue
    kind = "copper" if typ == "copper" else ("core" if typ == "core" else ("prepreg" if typ == "prepreg" else "soldermask"))
    if kind == "soldermask": continue   # gerber2ems models copper + laminate only
    layers.append({"name": n, "type": kind, "color": None, "thickness": float(th), "material": g("material"),
                   "epsilon": float(g("epsilon_r")) if g("epsilon_r") else None,
                   "lossTangent": float(g("loss_tangent")) if g("loss_tangent") else None})
json.dump({"layers": layers, "format_version": "1.0"}, open(fab / "stackup.json", "w"), indent=1)
print(name, "fab ready:", len(rows) - 1, "ports,", len(layers), "stackup rows")
