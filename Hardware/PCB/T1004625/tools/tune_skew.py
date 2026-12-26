#!/usr/bin/env python3
"""Length-match the pairs in routes.json (serpentines on the shorter leg) and add ground return and thermal vias.
Run after route.py / finalize_routes.py, then run finalize_routes.py again. usage: tune_skew.py"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import pcbnew
import generate_kicad as G
import design as D
import route as R


def main():
    r = json.load(open("routes.json"))
    router = R.Router(pcbnew.LoadBoard(G.build("routes.json", quiet=True)))
    pads = router.by_key
    nets = D.nets()                              # swaps from routes.json already applied
    pairs = []
    for name, p, n in D.SS_PAIRS:
        u = R.Unit(name, (p, n))
        u.endpts = {net: [(pads[k].c, pads[k].rect) for k in sorted(nets[net])] for net in (p, n)}
        pairs.append(u)
    for net in sorted(nets):
        if net.endswith("_DP") and net.startswith(("US", "DS")):
            neg = net[:-1] + "M"
            u = R.Unit(net[:-3] + "_USB2", (net, neg))
            u.endpts = {m: [(pads[k].c, pads[k].rect) for k in sorted(nets[m]) if k[0] in ("U1", "U2") or k[1].startswith("A")]
                        for m in (net, neg)}
            pairs.append(u)
    for u in pairs:                              # tune() treats a unit without copper as unrouted
        u.tracks, u.info = [t for t in r["tracks"] if t[1] in u.nets], {}
    tracks, report = R.tune(router, pairs, r["tracks"], r["vias"])
    extra, meta = R.extra_vias(router, tracks, r["vias"])
    r.update(tracks=tracks, vias=sorted(r["vias"] + extra), pairs=report, meta=meta)
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))
    done = [x for x in report if x["ok"]]
    print("tuned pairs", len(done), "over 0.12 mm before", sum(x["skew_before_tuning"] > 0.12 for x in done),
          "after", sum(x["skew"] > 0.12 for x in done), meta)


if __name__ == "__main__":
    main()
