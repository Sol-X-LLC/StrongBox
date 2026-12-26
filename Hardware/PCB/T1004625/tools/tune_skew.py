#!/usr/bin/env python3
"""Length-match every differential channel in routes.json end to end (serpentines on the shorter side)
and add ground return and thermal vias. Run finalize_routes.py afterwards. usage: tune_skew.py"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import pcbnew
import generate_kicad as G
import route as R


def main():
    r = json.load(open("routes.json"))
    router = R.Router(pcbnew.LoadBoard(G.build("routes.json", quiet=True)))
    pairs = [u for u in R.make_units(router) if u.kind == "pair"]
    R.set_endpoints(pairs)
    tracks, report = R.tune(router, pairs, r["tracks"], r["vias"])
    extra, meta = R.extra_vias(router, tracks, r["vias"])
    r.update(tracks=tracks, vias=sorted(r["vias"] + extra), pairs=report, meta=meta)
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))
    done = [x for x in report if x["ok"]]
    print("tuned channels", len(done), "over 0.12 mm before", sum(x["skew_before_tuning"] > 0.12 for x in done),
          "after", sum(x["skew"] > 0.12 for x in done), meta)


if __name__ == "__main__":
    main()
