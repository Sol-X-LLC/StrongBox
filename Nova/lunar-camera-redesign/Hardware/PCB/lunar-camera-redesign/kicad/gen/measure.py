"""Shortest routed path lengths for the FPD-Link nets (connector -> AC cap -> SerDes pin), PoC stubs excluded."""
import heapq, json, math, os, sys
import pcbnew
from pcbnew import ToMM


def path(bd, net, a, b):
    """a, b = (ref, pad number) on `net`; returns mm along copper or None."""
    adj = {}
    def link(u, v, d):
        adj.setdefault(u, []).append((v, d)); adj.setdefault(v, []).append((u, d))
    key = lambda p, l: (round(ToMM(p.x), 3), round(ToMM(p.y), 3), l)
    nodes = []
    for t in bd.GetTracks():
        if t.GetNetname() != net:
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            ls = [l for l in bd.GetEnabledLayers().CuStack()]
            for l in ls:
                link(key(t.GetPosition(), l), ("via", key(t.GetPosition(), 0)), 0)
                nodes.append(key(t.GetPosition(), l))
        else:
            u, v = key(t.GetStart(), t.GetLayer()), key(t.GetEnd(), t.GetLayer())
            link(u, v, ToMM(t.GetLength())); nodes += [u, v]
    for name, (ref, num) in (("A", a), ("B", b)):
        pad = [p for p in bd.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
        for n in set(nodes):
            if pad.IsOnLayer(n[2]) and pad.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(n[0]), pcbnew.FromMM(n[1]))):
                link(name, n, 0)
    q, seen = [(0.0, 0, "A")], set()
    i = 0
    while q:
        d, _, u = heapq.heappop(q)
        if u == "B":
            return round(d, 2)
        if u in seen:
            continue
        seen.add(u)
        for v, w in adj.get(u, []):
            i += 1
            heapq.heappush(q, (d + w, i, v))
    return None


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from design import BOARDS
    root = sys.argv[1]
    for name, fn in BOARDS.items():
        d = fn()
        bd = pcbnew.LoadBoard(os.path.join(root, name, name + ".kicad_pcb"))
        nets = {}
        for p in d.parts:
            for num, n in p["nets"].items():
                nets.setdefault(n, []).append((p["ref"], num, p["sym"]))
        out = {}
        links = [(n, v) for n, v in nets.items() if (n.startswith("COAX") and "_" not in n) or n in ("DOUTP", "DOUTN")
                 or (n.startswith("DES") and "_RIN" in n)]
        for n, v in sorted(links):
            start = [x for x in v if x[2] == ("COAX" if n.startswith("COAX") else "C")]
            end = [x for x in v if x[2] == ("C" if n.startswith("COAX") else ("UB953A" if name == "camera_head" else "UB954"))]
            if n.startswith("COAX"):
                end = [x for x in v if x[2] == "C"]
            out[n] = path(bd, n, start[0][:2], end[0][:2])
        json.dump(out, open(os.path.join(root, name, "out", "fpd_path_mm.json"), "w"), indent=1)
        print(name, out)
