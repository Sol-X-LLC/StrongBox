"""Remove copper that fails DRC from routes.json until no copper error remains.
usage: prune.py <dir with generator + routes.json>"""
import json, os, subprocess, sys, collections
d = sys.argv[1]; os.chdir(d); sys.path.insert(0, d)
import pcbnew, design as D
N = "T1004625-Orin-Camera-Connection"
pairnet = {n: name for name, p, q in D.SS_PAIRS for n in (p, q)}
BAD = {"shorting_items", "clearance", "tracks_crossing", "items_not_allowed", "solder_mask_bridge", "hole_clearance",
       "hole_to_hole", "copper_edge_clearance", "track_width", "via_diameter", "annular_width", "via_dangling",
       "track_dangling", "drill_out_of_range"}
dropped_pairs, removed = set(), 0
for it in range(12):
    env = dict(os.environ, T1004625_OUT=d)
    subprocess.run([sys.executable, "-c", "import generate_kicad as G; G.build('routes.json', quiet=True)"], check=True, env=env)
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", "drc.json", N + ".kicad_pcb"], check=True, stdout=subprocess.DEVNULL)
    rep = json.load(open("drc.json"))
    board = pcbnew.LoadBoard(N + ".kicad_pcb")
    cu = {}
    for t in board.GetTracks():
        a, b = t.GetStart(), t.GetEnd()
        if t.GetClass() == "PCB_VIA":
            cu[t.m_Uuid.AsString()] = ("via", t.GetNetname(), (a.x, a.y))
        else:
            cu[t.m_Uuid.AsString()] = ("track", t.GetNetname(), (board.GetLayerName(t.GetLayer()), a.x, a.y, b.x, b.y))
    kill_t, kill_v, pairs = set(), set(), set()
    for v in rep["violations"]:
        if v["type"] not in BAD:
            continue
        hits = [cu[i["uuid"]] for i in v["items"] if i["uuid"] in cu]
        if not hits:
            continue
        # prefer to sacrifice non-pair copper; one item per violation is enough
        hits.sort(key=lambda h: (h[1] in pairnet, h[0] == "via"))
        kind, net, key = hits[0]
        if net in pairnet:
            pairs.add(pairnet[net])
        else:
            (kill_v if kind == "via" else kill_t).add((net, key))
    print(f"prune pass {it}: violations {len(rep['violations'])}, removing pairs {len(pairs)} tracks {len(kill_t)} vias {len(kill_v)}", flush=True)
    if not (pairs or kill_t or kill_v):
        break
    r = json.load(open("routes.json"))
    nt, nv = len(r["tracks"]), len(r["vias"])
    r["tracks"] = [t for t in r["tracks"] if pairnet.get(t[1]) not in pairs and (t[1], (t[0], t[2], t[3], t[4], t[5])) not in kill_t]
    r["vias"] = [v for v in r["vias"] if pairnet.get(v[0]) not in pairs and (v[0], (v[1], v[2])) not in kill_v]
    removed += nt - len(r["tracks"]) + nv - len(r["vias"])
    dropped_pairs |= pairs
    for p in r["pairs"]:
        if p["pair"] in pairs:
            p.update(ok=False, why="removed: failed KiCad DRC")
    assert nt - len(r["tracks"]) + nv - len(r["vias"]) > 0, "nothing matched"
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))
r = json.load(open("routes.json"))
ok = [p for p in r["pairs"] if p["ok"]]
print("PRUNED items", removed, "pairs dropped by DRC", sorted(dropped_pairs))
print("PAIRS routed", len(ok), "of", len(r["pairs"]), "vias", len(r["vias"]), "tracks", len(r["tracks"]))
print("PAIRSKEW max", max((p.get("skew", 0) for p in ok), default=0), "over 0.12mm:", sorted(p["pair"] for p in ok if p.get("skew", 0) > 0.12))
print("UNROUTED_PAIRS", sorted(p["pair"] for p in r["pairs"] if not p["ok"]))
