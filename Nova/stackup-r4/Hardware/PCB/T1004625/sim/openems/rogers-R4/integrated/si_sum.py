#!/usr/bin/env python3
"""Count return-loss channels over the limit per side, topology and case from a run_r4b.sh output directory.
usage: si_sum.py <outdir> <summary.json>.  The 28-channel set leaves out lane 2 of the two upstream ports."""
import json, sys, re
out, dst = sys.argv[1:3]; S = {}
for topo in ("as-built", "customer"):
    S[topo] = {}
    for case in ("nominal", "corner_thin", "corner_thick", "zvia30", "zvia60"):
        j = json.load(open("%s/%s/%s/nets.json" % (out, topo, case))); ch = [c for c in j["channels"] if not c["usb2"] and not c["channel"].startswith("CHECK")]
        c28 = [c for c in ch if not re.match(r"(RX2|TX2)_(J[12]_to_|US[AB]_HTX_to_J[12])", c["channel"])]
        def stat(cs):
            n = lambda k: sum(1 for c in cs if c[k][0] > -10); w = lambda k: max((c[k][0], c["channel"]) for c in cs)
            return dict(channels=len(cs), near_over=n("sdd11_worst_db_to_2p5GHz"), far_over=n("sdd22_worst_db_to_2p5GHz"),
                        near_worst=w("sdd11_worst_db_to_2p5GHz"), far_worst=w("sdd22_worst_db_to_2p5GHz"),
                        il_worst_db=max((-c["sdd21_db"]["2.5GHz"], c["channel"]) for c in cs))
        ds = [c for c in ch if re.search(r"J[3-8]", c["channel"])]
        S[topo][case] = dict(board_sha256=j["board_sha256"], all=stat(ch), post_ruling_28=stat(c28), downstream_24=stat(ds))
        if case == "nominal":
            S[topo]["stubs"] = j["census"]["vias"] if "census" in j else None
            S[topo]["crosstalk"] = j.get("crosstalk")
json.dump(S, open(dst, "w"), indent=1)
for t in S:
    for c in ("nominal", "corner_thin", "corner_thick", "zvia30", "zvia60"):
        for k in ("all", "post_ruling_28", "downstream_24"):
            s = S[t][c][k]; print(t, c, k, s["channels"], "near", s["near_over"], "%.2f" % s["near_worst"][0], s["near_worst"][1], "far", s["far_over"], "%.2f" % s["far_worst"][0], s["far_worst"][1], "IL %.2f" % s["il_worst_db"][0])
