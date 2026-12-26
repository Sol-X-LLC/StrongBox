"""Add a GND via within 1 mm of each SuperSpeed signal via where one fits.
usage: add_return_vias.py <dir with generator + routes.json>; run prune_drc.py afterwards."""
import json, math, os, sys
d = sys.argv[1]; os.chdir(d); sys.path.insert(0, d)
saved = open("routes.json").read()          # route.py deletes routes.json when imported
import pcbnew, route as R
open("routes.json", "w").write(saved)
import generate_kicad as G, design as D
board = pcbnew.LoadBoard(G.build("routes.json", quiet=True))
rt = R.Router(board)
r = json.loads(saved)
w = rt.world
for layer, net, x1, y1, x2, y2, width in r["tracks"]:
    layers = {"F.Cu": (0,), "B.Cu": (1,)}.get(layer, (0, 1))   # an inner track blocks a through via
    w.add(R.Item(net, layers, seg=((R.T(x1), R.T(y1)), (R.T(x2), R.T(y2))), r=R.T(width) / 2))
vias = [(v[0], R.T(v[1]), R.T(v[2])) for v in r["vias"]]
for net, x, y in vias:
    w.add(R.Item(net, (0, 1), seg=((x, y), (x, y)), r=R.VIA / 2))
ss = {n for _, a, b in D.SS_PAIRS for n in (a, b)}
gnd = [(x, y) for net, x, y in vias if net == "GND"]
added = 0
for net, x, y in vias:
    if net not in ss or any(math.dist((x, y), g) <= 1.0 for g in gnd):
        continue
    for rad in (0.55, 0.65, 0.75, 0.85, 0.95):
        for k in range(24):
            p = (round(x + rad * math.cos(k * math.pi / 12), 3), round(y + rad * math.sin(k * math.pi / 12), 3))
            clear_of_vias = all(math.dist(p, (vx, vy)) >= R.VIA + R.CLR for _, vx, vy in vias)
            if clear_of_vias and w.clear_via(p, ("?",)) and rt.pad_free(p):
                r["vias"].append(["GND", G.mm(p[0]), G.mm(p[1]), G.mm(R.VIA), G.mm(R.DRILL)])
                vias.append(("GND", *p)); gnd.append(p)
                w.add(R.Item("GND", (0, 1), seg=(p, p), r=R.VIA / 2))
                added += 1
                break
        else:
            continue
        break
json.dump(r, open("routes.json", "w"), separators=(",", ":"))
print("return vias added", added)
