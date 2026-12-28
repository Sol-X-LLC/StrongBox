#!/usr/bin/env python3
"""Reconnect the single-ended nets that KiCad reports open, with the C++ router of route.py.

The open nets are stripped and routed again pad to pad (planes: one via per pad); all other copper, every
differential pair included, is a fixed obstacle. Run finalize_routes.py afterwards.
usage: close_nets.py drc.json      (board in $T1004625_OUT must match routes.json; rewrites routes.json)"""
import json, math, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pcbnew
import design as D, generate_kicad as G, route as R
sys.path.insert(0, os.path.join(HERE, "tools"))
import port_template as P

T = pcbnew.ToMM
PATH = os.path.join(HERE, "routes.json")
PAIR = re.compile(r"J\d_(TX|RX)\d.*|(US[AB]|DS\d)_(H[RT]X_[PN]|D[PM])")


def main():
    rep = json.load(open(sys.argv[1]))
    opened = set()
    for v in rep["unconnected_items"]:
        m = re.search(r"\[([^\]]*)\]", v["items"][0]["description"])
        opened.add(m.group(1))
    assert not [n for n in opened if PAIR.fullmatch(n)], "a pair net is open: fix that first"
    old = json.load(open(PATH))
    # ground keeps its copper (stitching); only the unconnected pads get a new via
    open_pads = set()
    for v in rep["unconnected_items"]:
        for i in v["items"]:
            m = re.match(r"(?:PTH pad|Pad) (\S+) \[([^\]]*)\] of (\S+)", i["description"])
            if m:
                open_pads.add((m.group(3), m.group(1), m.group(2)))
    planes = {n for n, *_ in G.plane_rects()}
    strip = {n for n in opened if n not in planes}
    board = pcbnew.LoadBoard(f"{os.environ['T1004625_OUT']}/{G.NAME}.kicad_pcb")
    # the hand-drawn receptacle pieces (tools/port_template.py) are never stripped
    pads, parts = P.pads_of(board)
    fixed_t, fixed_v = set(), set()
    for j in range(1, 9):
        port = P.Port(j, P.CENTRE_X[j], T(parts[f"J{j}"].GetPosition().y))
        for tr, vi in (P.usb2_template(port, pads)[:2], P.extras(port, pads)):
            a, b = P.as_records(tr, vi)
            fixed_t |= {tuple(x[:6]) for x in a}
            fixed_v |= {(x[0], x[1], x[2]) for x in b}
    keep_t = [t for t in old["tracks"] if t[1] not in strip or tuple(t[:6]) in fixed_t]
    keep_v = [v for v in old["vias"] if v[0] not in strip or (v[0], v[1], v[2]) in fixed_v]
    Rt = R.Router(board)
    units = R.make_units(Rt)
    for u in units:                  # receptacle VBUS: B4-A9 and B9-A4 are drawn, only A4-A9 is left to route
        if u.kind == "net" and u.nets[0].startswith("VBUS") and u.pads[0].ref == u.pads[1].ref and u.pads[0].ref[0] == "J":
            ref, nums = u.pads[0].ref, {u.pads[0].num, u.pads[1].num}
            if nums == {"B4", "B9"}:
                u.pads = [Rt.by_key[ref, "A4"], Rt.by_key[ref, "A9"]]
            elif nums in ({"B4", "A9"}, {"B9", "A4"}):
                u.kind = "drawn"
    todo = []
    for u in units:
        if u.kind == "net" and u.nets[0] in strip:
            todo.append(u)
        elif u.kind == "fan" and u.nets[0] in opened and (u.pads[0].ref, u.pads[0].num, u.nets[0]) in open_pads:
            todo.append(u)
    Rt.net_units = {}
    for net in sorted({t[1] for t in keep_t} | {v[0] for v in keep_v}):
        u = R.Unit(f"{net}@seed", (net,))
        u.tracks = [(R.LNAME.index(l), n, (T(a), T(b)), (T(c), T(d)), T(w)) for l, n, a, b, c, d, w in keep_t if n == net]
        u.vias = [(n, (T(x), T(y))) for n, x, y, dia, drill in keep_v if n == net]
        Rt.make_stamps(u)
        for st_net, st in u.stamps.items():
            for k, idx in st.items():
                Rt.own(Rt.static[k], idx, Rt.nid[st_net])
            Rt.own(Rt.vstatic, R.np.unique(st["V"] % R.N), Rt.nid[st_net])
        for l, n, a, b, w in u.tracks:
            Rt.world.add(R.Item(n, (l,), seg=(a, b), r=w / 2))
        for n, q in u.vias:
            Rt.world.add(R.Item(n, (0, 1, 2, 3), seg=(q, q), r=R.VIA / 2))
    for net, x, y, dia, drill in keep_v:           # drill-to-drill spacing holds within a net too
        Rt.vstatic[Rt.disc_nodes((T(x), T(y)), 0.42)] = -1
    for u in todo:
        u.info, u.swap = {}, None
        for n in u.nets:
            Rt.net_units.setdefault(n, []).append(u)
    todo = R.order_units(todo)
    print("open nets", len(opened), "units", len(todo), flush=True)
    Rt.negotiate(todo, todo, max_iter=int(os.environ.get("ITERS", "14")))
    R.settle(Rt, todo, int(os.environ.get("BUDGET", "5000")))
    good = [u for u in todo if u.tracks or u.vias]
    tracks, vias = R.routes_dict(good)
    fresh = []
    for v in vias:
        if not any(math.hypot(v[1] - w[1], v[2] - w[2]) < 1000 for w in fresh):
            fresh.append(v)
    old["tracks"], old["vias"] = keep_t + tracks, keep_v + fresh
    json.dump(old, open(PATH, "w"), separators=(",", ":"))
    print("routed", len(good), "of", len(todo), "unrouted", [u.name for u in todo if u not in good][:30])


if __name__ == "__main__":
    main()
