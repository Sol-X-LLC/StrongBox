#!/usr/bin/env python3
"""Write the gerber2ems inputs that neither si-wrapper nor kicad-cli produce for a coupon:
  fab/stackup.json          from the stackup used by make_sim_coupon.py (or any si-geometry / STACKUP.json)
  fab/<case>-pos.csv        Simulation_Port rows SP1..SP4 at the four trace ends (lumped ports)
  fab/<case>-PTH.drl        empty excellon if kicad-cli wrote none (gerber2ems aborts without a *-PTH.drl)
  simulation.json           4 lumped ports to the nearest GND plane, one differential pair, grid, frequency
usage: make_fab.py <case dir> --stackup <stackup-used.json> [--z0 45] [--fstop 1e10] [--optimal 25] [--all-excite]
Port order (0-based index in simulation.json): 0 = P near, 1 = P far, 2 = N near, 3 = N far."""
import argparse, glob, json, os

ap = argparse.ArgumentParser()
ap.add_argument("case_dir"); ap.add_argument("--stackup", required=True)
ap.add_argument("--z0", type=float, default=45.0, help="per-port impedance; SDD is then referenced to 2*z0")
ap.add_argument("--fstart", type=float, default=1e8); ap.add_argument("--fstop", type=float, default=1e10)
ap.add_argument("--optimal", type=float, default=25.0, help="grid.optimal/diagonal in um")
ap.add_argument("--inter-layers", type=int, default=4)
ap.add_argument("--sim-length", type=float, default=6.0)
ap.add_argument("--all-excite", action="store_true", help="excite all 4 ports (4 FDTD runs) instead of near P and N")
ap.add_argument("--extra", default="{}", help="json merged into simulation.json (e.g. the loss block of the patch)")
a = ap.parse_args()

d = a.case_dir
meta = json.load(open(os.path.join(d, "coupon.json")))
case = meta["case"]
os.makedirs(os.path.join(d, "fab"), exist_ok=True)
su = json.load(open(a.stackup))
layers = []
n = 0
metals = []
for lay in su["layers"]:
    if lay["type"] == "copper":
        metals.append(lay["name"])
        layers.append({"name": lay["name"], "type": "copper", "color": None, "thickness": lay["t_mm"], "material": None,
                       "epsilon": None, "lossTangent": None})
    else:
        n += 1
        layers.append({"name": f"dielectric {n}", "type": lay["type"], "color": None, "thickness": lay["t_mm"],
                       "material": lay.get("material"), "epsilon": lay["er"], "lossTangent": lay["df"]})
json.dump({"layers": layers, "format_version": "1.0"}, open(os.path.join(d, "fab", "stackup.json"), "w"), indent=1)

li = metals.index(meta["layer"])
# nearest reference plane: microstrip F.Cu -> In1 (1); In2 stripline -> thinner side
if li == 0:
    plane = 1
else:
    diel = [l for l in su["layers"] if l["type"] != "copper"]
    plane = li - 1 if diel[li - 1]["t_mm"] <= diel[li]["t_mm"] else li + 1
w_um = meta["w_mm"] * 1000
rows = ["Ref,Val,Package,PosX,PosY,Rot,Side"]
ports = []
k = 0
for net in ("CPN_P", "CPN_N"):
    for end, (x, y) in enumerate(meta["ends_mm"][net]):
        k += 1
        rows.append(f'"SP{k}","Simulation_Port","Simulation_Port",{x:.6f},{y:.6f},0.000000,top')
        ports.append({"number": k, "type": "lumped", "width": w_um, "impedance": a.z0, "layer": li, "plane": plane,
                      "excite": bool(a.all_excite or end == 0)})
open(os.path.join(d, "fab", case + "-pos.csv"), "w").write("\n".join(rows) + "\n")
if not glob.glob(os.path.join(d, "fab", "*-PTH.drl")):
    open(os.path.join(d, "fab", case + "-PTH.drl"), "w").write("M48\nMETRIC\n%\nM30\n")
sim = {"format_version": "1.4", "frequency": {"start": a.fstart, "stop": a.fstop}, "sim_length": a.sim_length,
       "pixel_size": 5,
       "grid": {"inter_layers": a.inter_layers, "optimal": a.optimal, "diagonal": a.optimal, "perpendicular": 200, "max": 500,
                "margin": {"xy": 1500, "z": 2000, "from_trace": True}},
       "ports": ports,
       "differential_pairs": [{"start_p": 0, "stop_p": 1, "start_n": 2, "stop_n": 3, "name": case,
                               "nets": ["CPN_P", "CPN_N"]}],
       "trace_under_test": case}
sim.update(json.loads(a.extra))
json.dump(sim, open(os.path.join(d, "simulation.json"), "w"), indent=1)
print(case, "layer", li, "plane", plane, "ports", len(ports))
