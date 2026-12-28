#!/usr/bin/env python3
"""Route the eight USB 2.0 trunks (hub -> D303 ESD array) as coupled pairs round the existing copper.

Every other track and via in routes.json is a fixed obstacle. The receptacle-end links come from
tools/port_template.py. The trunk then carries one constant P-N offset (the same for both plug
orientations), taken out by tools/tune_usb2.py. usage: route_usb2.py   (rewrites routes.json)
ENDS: the trunk runs from the hub-side pads of D303 to the hub."""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pcbnew
import design as D, generate_kicad as G, route as R

T = pcbnew.ToMM
PATH = os.path.join(HERE, "routes.json")
USB2 = re.compile(r"(US[AB]|DS\d)_D[PM]$")


def main():
    old = json.load(open(PATH))
    out = os.environ.get("T1004625_OUT", HERE)
    board = pcbnew.LoadBoard(f"{out}/{G.NAME}.kicad_pcb")
    Rt = R.Router(board)
    units = R.make_units(Rt)
    want = re.compile(os.environ.get("ONLY", r".*_USB2\.int"))
    pairs = [u for u in units if u.kind == "pair" and want.fullmatch(u.name)]
    names = {n for u in pairs for n in u.nets}
    Rt.net_units = {}
    # nets the trunks may displace (reconnected afterwards by complete_nets.py): everything that is not a
    # SuperSpeed or USB 2.0 pair and not a wide supply
    hard = re.compile(os.environ.get("HARD", r"J\d_(TX|RX)\d.*|(US[AB]|DS\d)_(H(TX|RX)_[PN]|D[PM])|\+5V.*|VBUS_(J\d|US_[AB])"))
    seeds = []
    nets = sorted({t[1] for t in old["tracks"]} | {v[0] for v in old["vias"]})
    for net in nets:
        if not hard.fullmatch(net):
            continue
        u = R.Unit(f"{net}@seed", (net,))
        u.kind, u.pads, u.direct, u.swap, u.info = "seed", [], True, None, {}
        u.tracks = [(R.LNAME.index(l), n, (T(a), T(b)), (T(c), T(d)), T(w)) for l, n, a, b, c, d, w in old["tracks"] if n == net]
        u.vias = [(n, (T(x), T(y))) for n, x, y, dia, drill in old["vias"] if n == net]
        Rt.make_stamps(u)
        for st_net, st in u.stamps.items():
            nid = Rt.nid[st_net]
            for k, idx in st.items():
                Rt.own(Rt.static[k], idx, nid)
            Rt.own(Rt.vstatic, R.np.unique(st["V"] % R.N), nid)
        for l, n, a, b, w in u.tracks:
            Rt.world.add(R.Item(n, (l,), seg=(a, b), r=w / 2))
        for n, q in u.vias:
            Rt.world.add(R.Item(n, (0, 1, 2, 3), seg=(q, q), r=R.VIA / 2))
        u.stamps = {}
    for u in pairs:
        u.info, u.swap = {}, None
        u.swappable = False
        for n in u.nets:
            Rt.net_units.setdefault(n, []).append(u)
        Rt.prepare_pair(u)
        print(u.name, [(p.ref, p.num) for p in u.pads], "breakouts", len(u.sa), len(u.sb), flush=True)
    left = Rt.negotiate(pairs, pairs, max_iter=int(os.environ.get("ITERS", "30")))
    bad = [u for u in pairs if u.failed or Rt.conflicted(u)]
    good = [u for u in pairs if u not in bad]
    tracks, vias = R.routes_dict(good)
    gone = {n for u in good for n in u.nets}
    print("routed", [u.name for u in good], "open", [(u.name, u.failed) for u in bad])
    json.dump({"tracks": tracks, "vias": vias, "nets": sorted(gone)}, open("/work/usb2.json", "w"))


if __name__ == "__main__":
    main()
