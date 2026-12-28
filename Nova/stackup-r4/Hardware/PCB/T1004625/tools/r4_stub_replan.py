#!/usr/bin/env python3
"""Stub-free re-plan of layer-changing SuperSpeed pairs: the inner-layer run of each listed pair is replaced by a
run on the bottom layer between the same two via pairs, so every pair via is used over its whole barrel.
The copper that was in the way is moved first. Every object is addressed by net, reference, layer and position
(never by file order), and a step whose object is not found stops the run.

usage: r4_stub_replan.py BOARD r4_stub_replan.json [--only PAIR[,PAIR]] [--no-fill]

JSON: {"steps": [...], "pairs": {NAME: {"remove_layer": "In2.Cu", "layer": "B.Cu", "start_pads": REF (optional),
        "sections": [{"w": mm, "g": mm, "pts": [[x, y], ...], "layer": L (optional), "vias": {"P": [x, y], "N": [x, y]}}, ...],
        "steps": [...]}}}
A pair's centre line runs from its hub-side via pair (or, with start_pads, from the pads of that part, whose old
escape tracks and vias are removed) to its far via pair; sections follow each other; a section on another layer
than the one before starts with a through via per leg at "vias".
Steps: {"op": "del_track", "net", "layer", "a": [x, y], "b": [x, y]}
       {"op": "add_track", "net", "layer", "w", "pts": [[x, y], ...]}
       {"op": "move_via", "net", "at": [x, y], "to": [x, y]}   {"op": "add_via", "net", "at"}   {"op": "del_via", "net", "at"}
       {"op": "move_fp", "ref", "pads": {"1": [x, y], "2": [x, y]}}   (new pad centres; part keeps its side)
"""
import json, math, sys
import pcbnew

TOL = 0.006
M = pcbnew.ToMM
V = lambda p: pcbnew.VECTOR2I(pcbnew.FromMM(float(p[0])), pcbnew.FromMM(float(p[1])))
xy = lambda v: (M(v.x), M(v.y))
near = lambda a, c, tol=TOL: math.dist(a, c) <= tol


def unit(a):
    n = math.hypot(*a); return (a[0] / n, a[1] / n)


def offset(pts, d):
    """mitred offset of a polyline, +d = left of travel in board coordinates (y down)"""
    n = []
    for p, q in zip(pts, pts[1:]):
        u = unit((q[0] - p[0], q[1] - p[1])); n.append((-u[1], u[0]))
    out = [(pts[0][0] + d * n[0][0], pts[0][1] + d * n[0][1])]
    for i in range(1, len(pts) - 1):
        a, c = n[i - 1], n[i]; k = 1 + a[0] * c[0] + a[1] * c[1]
        out.append((pts[i][0] + d * (a[0] + c[0]) / k, pts[i][1] + d * (a[1] + c[1]) / k))
    out.append((pts[-1][0] + d * n[-1][0], pts[-1][1] + d * n[-1][1]))
    return out


class Board:
    def __init__(self, path):
        self.b = pcbnew.LoadBoard(path); self.log = []; self.keep = []   # removed items stay referenced (binding safety)

    def remove(self, item):
        self.keep.append(item); self.b.Remove(item)

    def tracks(self, net=None, layer=None):
        out = []
        for t in self.b.GetTracks():
            if t.GetClass() == "PCB_VIA": continue
            if net and t.GetNetname() != net: continue
            if layer and self.b.GetLayerName(t.GetLayer()) != layer: continue
            out.append(t)
        return out

    def vias(self, net=None):
        return [t for t in self.b.GetTracks() if t.GetClass() == "PCB_VIA" and (net is None or t.GetNetname() == net)]

    def net(self, name):
        n = self.b.FindNet(name)
        if n is None: sys.exit(f"net not found: {name}")
        return n

    def add_track(self, net, layer, w, a, c):
        if math.dist(a, c) < 1e-4: return 0.0
        t = pcbnew.PCB_TRACK(self.b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(self.b.GetLayerID(layer)); t.SetNet(self.net(net)); self.b.Add(t); return math.dist(a, c)

    def step(self, s):
        op = s["op"]
        if op == "del_track":
            hit = [t for t in self.tracks(s["net"], s["layer"]) if (near(xy(t.GetStart()), s["a"]) and near(xy(t.GetEnd()), s["b"])) or (near(xy(t.GetStart()), s["b"]) and near(xy(t.GetEnd()), s["a"]))]
            if not hit: sys.exit(f"step not applicable, track not found: {s}")
            for t in hit: self.remove(t)
        elif op == "add_track":
            for a, c in zip(s["pts"], s["pts"][1:]): self.add_track(s["net"], s["layer"], s["w"], a, c)
        elif op in ("move_via", "del_via"):
            hit = [v for v in self.vias(s["net"]) if near(xy(v.GetPosition()), s["at"])]
            if len(hit) != 1: sys.exit(f"step not applicable, via not found: {s}")
            if op == "del_via": self.remove(hit[0])
            else: hit[0].SetPosition(V(s["to"]))
        elif op == "add_via":
            proto = self.vias("GND")[0]; v = pcbnew.PCB_VIA(self.b); v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetPosition(V(s["at"])); v.SetWidth(pcbnew.F_Cu, proto.GetWidth(pcbnew.F_Cu)); v.SetDrill(proto.GetDrillValue())
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(self.net(s["net"])); self.b.Add(v)
        elif op == "move_fp":
            f = self.b.FindFootprintByReference(s["ref"])
            if f is None: sys.exit(f"step not applicable, part not found: {s}")
            want = {k: tuple(v) for k, v in s["pads"].items()}
            before = {p.GetNumber(): xy(p.GetPosition()) for p in f.Pads()}
            c = (sum(v[0] for v in want.values()) / len(want), sum(v[1] for v in want.values()) / len(want))
            f.SetPosition(V(c))
            for rot in (0, 90, 180, 270):
                f.SetOrientationDegrees(rot)
                if all(near(xy(p.GetPosition()), want[p.GetNumber()], 0.02) for p in f.Pads() if p.GetNumber() in want): break
            else:
                sys.exit(f"step not applicable, no orientation gives these pad centres: {s}")
            self.log.append(dict(moved=s["ref"], before=before, after={p.GetNumber(): xy(p.GetPosition()) for p in f.Pads()}))
        else:
            sys.exit(f"unknown op {op}")

    def pair(self, name, r):
        nets = {s: f"{name}_{s}" for s in "PN"}; layer = r.get("layer", "B.Cu")
        removed = {s: 0.0 for s in "PN"}
        for s in "PN":
            for t in self.tracks(nets[s], r.get("remove_layer", "In2.Cu")):
                removed[s] += M(t.GetLength()); self.remove(t)
        secs = r["sections"]; first, last = secs[0]["pts"][0], secs[-1]["pts"][-1]
        if "start_pads" in r:       # the run starts on the pads of this part: its old escape tracks and vias go
            f = self.b.FindFootprintByReference(r["start_pads"])
            start = {s: xy(p.GetPosition()) for p in f.Pads() for s in "PN" if p.GetNetname() == nets[s]}
            for s in "PN":
                v = min(self.vias(nets[s]), key=lambda q: math.dist(xy(q.GetPosition()), start[s])); at = xy(v.GetPosition())
                if math.dist(at, start[s]) > 1.5: sys.exit(f"{name}: no escape via near {r['start_pads']}")
                for t in self.tracks(nets[s], secs[0].get("layer", layer)):
                    if math.dist(xy(t.GetStart()), start[s]) < 1.5 and math.dist(xy(t.GetEnd()), start[s]) < 1.5:
                        removed[s] += M(t.GetLength()); self.remove(t)
                self.remove(v)
        vias = {s: [xy(v.GetPosition()) for v in self.vias(nets[s])] for s in "PN"}
        if "start_pads" not in r:
            if any(len(v) != 2 for v in vias.values()): sys.exit(f"{name}: expected two vias per leg, found {vias}")
            start = {s: min(vias[s], key=lambda q: math.dist(q, first)) for s in "PN"}
        end = {s: min(vias[s], key=lambda q: math.dist(q, last)) for s in "PN"}
        for s in "PN":      # the far end is found by net and nearest via; a board whose far via pair has moved stops here
            if math.dist(end[s], last) > 1.5: sys.exit(f"{name}: far-end via of {nets[s]} is {math.dist(end[s], last):.2f} mm from the end of the centre line {last}; re-plan the last section for this board")
            if "start_pads" not in r and math.dist(start[s], first) > 1.5: sys.exit(f"{name}: near-end via of {nets[s]} is {math.dist(start[s], first):.2f} mm from the start of the centre line {first}")
        u = unit((secs[0]["pts"][1][0] - first[0], secs[0]["pts"][1][1] - first[1]))
        cross = u[0] * (start["P"][1] - start["N"][1]) - u[1] * (start["P"][0] - start["N"][0])
        side = {"P": 1 if cross > 0 else -1}; side["N"] = -side["P"]
        length = {}; proto = self.vias(nets["P"])[0]
        for s in "PN":
            L = 0.0; prev = start[s]; wprev = secs[0]["w"]; lay = secs[0].get("layer", layer)
            for sec in secs:
                nl = sec.get("layer", layer)
                if nl != lay:           # layer change: a through via per leg at the given point
                    at = tuple(sec["vias"][s]); L += self.add_track(nets[s], lay, wprev, prev, at)
                    v = pcbnew.PCB_VIA(self.b); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetPosition(V(at))
                    v.SetWidth(pcbnew.F_Cu, proto.GetWidth(pcbnew.F_Cu)); v.SetDrill(proto.GetDrillValue())
                    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(self.net(nets[s])); self.b.Add(v)
                    prev, lay, wprev = at, nl, sec["w"]
                line = offset(sec["pts"], side[s] * (sec["w"] + sec["g"]) / 2)
                L += self.add_track(nets[s], lay, min(wprev, sec["w"]), prev, line[0])
                for a, c in zip(line, line[1:]): L += self.add_track(nets[s], lay, sec["w"], a, c)
                prev, wprev = line[-1], sec["w"]
            L += self.add_track(nets[s], lay, wprev, prev, end[s]); length[s] = L
        self.log.append(dict(pair=name, removed_mm={k: round(v, 3) for k, v in removed.items()},
                             new_mm={k: round(v, 3) for k, v in length.items()}, skew_mm=round(length["P"] - length["N"], 4)))


def main():
    path, cfg = sys.argv[1], json.load(open(sys.argv[2]))
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    B = Board(path)
    for s in cfg.get("steps", []): B.step(s)
    for name, r in cfg["pairs"].items():
        if only and name not in only: continue
        for s in r.get("steps", []): B.step(s)
        B.pair(name, r)
    if "--no-fill" not in sys.argv: pcbnew.ZONE_FILLER(B.b).Fill(B.b.Zones())
    pcbnew.SaveBoard(path, B.b)
    print(json.dumps(B.log, indent=1))


if __name__ == "__main__":
    main()
