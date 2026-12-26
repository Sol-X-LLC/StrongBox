#!/usr/bin/env python3
"""Remove whatever copper in routes.json KiCad DRC rejects, plus dead-end stubs, until DRC reports no violation.
Removal only; it never adds copper. usage: finalize_routes.py   (run from anywhere; needs pcbnew and kicad-cli)"""
import collections, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import pcbnew
import generate_kicad as G

OUT = os.environ.get("T1004625_SCRATCH", "/tmp/t1004625_fin")
PATH = os.path.join(HERE, "routes.json")


def build_drc():
    subprocess.run([sys.executable, "-c", "import generate_kicad as G; G.build('routes.json', quiet=True)"], check=True,
                   env=dict(os.environ, T1004625_OUT=OUT), cwd=HERE)
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", f"{OUT}/drc.json",
                    f"{OUT}/{G.NAME}.kicad_pcb"], check=True, stdout=subprocess.DEVNULL)
    return json.load(open(f"{OUT}/drc.json")), pcbnew.LoadBoard(f"{OUT}/{G.NAME}.kicad_pcb")


def seg_pt(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def prune_stubs(r, board):
    """drop tracks with a free end, and vias joining fewer than two things, until nothing changes"""
    planes = {n for n, *_ in G.plane_rects()}
    pads = collections.defaultdict(list)
    for f in board.GetFootprints():
        for p in f.Pads():
            pads[p.GetNetname()].append(p)
    total = 0
    while True:
        by_net = collections.defaultdict(list)
        for i, t in enumerate(r["tracks"]):
            by_net[t[1]].append(i)
        vias = collections.defaultdict(list)
        for v in r["vias"]:
            vias[v[0]].append(v)

        def pad_at(net, layer, q):
            return any(p.IsOnLayer(getattr(pcbnew, layer.replace(".", "_"))) and p.HitTest(pcbnew.VECTOR2I(*q)) for p in pads[net])
        dead = set()
        for net, idx in by_net.items():
            for i in idx:
                layer, _, x1, y1, x2, y2, w = r["tracks"][i]
                for q in ((x1, y1), (x2, y2)):
                    if pad_at(net, layer, q) or any(math.dist(q, (v[1], v[2])) < v[3] / 2 for v in vias[net]):
                        continue
                    if any(j != i and j not in dead and r["tracks"][j][0] == layer and
                           seg_pt(r["tracks"][j][2:4], r["tracks"][j][4:6], q) < 2000 for j in idx):
                        continue
                    dead.add(i)
                    break
        lonely = set()
        for k, v in enumerate(r["vias"]):
            net, x, y, d = v[0], v[1], v[2], v[3]
            if net in planes:
                continue
            layers = {r["tracks"][i][0] for i in by_net.get(net, ()) if i not in dead and
                      seg_pt(r["tracks"][i][2:4], r["tracks"][i][4:6], (x, y)) < d / 2}
            layers |= {l for l in ("F.Cu", "B.Cu") if pad_at(net, l, (x, y))}
            if len(layers) < 2:
                lonely.add(k)
        if not dead and not lonely:
            return total
        total += len(dead) + len(lonely)
        r["tracks"] = [t for i, t in enumerate(r["tracks"]) if i not in dead]
        r["vias"] = [v for k, v in enumerate(r["vias"]) if k not in lonely]


def main():
    for rnd in range(12):
        rep, board = build_drc()
        r = json.load(open(PATH))
        print(f"finalize {rnd}: violations {len(rep['violations'])} unconnected {len(rep['unconnected_items'])} "
              f"{dict(collections.Counter(v['type'] for v in rep['violations']))}", flush=True)
        cu = {}
        for t in board.GetTracks():
            a, b = t.GetStart(), t.GetEnd()
            key = ("via", t.GetNetname(), a.x, a.y) if t.GetClass() == "PCB_VIA" else \
                ("track", t.GetNetname(), board.GetLayerName(t.GetLayer()), a.x, a.y, b.x, b.y)
            cu[t.m_Uuid.AsString()] = key
        kill = set()
        for v in rep["violations"]:
            hits = [cu[i["uuid"]] for i in v["items"] if i["uuid"] in cu]
            if not hits or any(h in kill for h in hits):
                continue
            # sacrifice a via or short non-ground piece before a long one
            hits.sort(key=lambda h: (h[1] == "GND" and h[0] != "via", h[0] != "via",
                                     math.dist(h[3:5], h[5:7]) if h[0] == "track" else 0))
            kill.add(hits[0])
        before = len(r["tracks"]) + len(r["vias"])
        r["tracks"] = [t for t in r["tracks"] if ("track", t[1], t[0], t[2], t[3], t[4], t[5]) not in kill
                       and ("track", t[1], t[0], t[4], t[5], t[2], t[3]) not in kill]
        r["vias"] = [v for v in r["vias"] if ("via", v[0], v[1], v[2]) not in kill]
        n = prune_stubs(r, board)
        print(f"   removed {before - len(r['tracks']) - len(r['vias'])} items ({n} stubs)", flush=True)
        if before == len(r["tracks"]) + len(r["vias"]):
            break
        json.dump(r, open(PATH, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
