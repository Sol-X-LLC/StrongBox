#!/usr/bin/env python3
"""Claim C5: per channel, the cascade as routed against the same cascade with every coupled stretch at the target
geometry (uncoupled legs, vias and part models unchanged). CALCULATED; nothing built or measured.
usage: offtarget_effect.py as-routed/nets.json all-target/nets.json out.json"""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
assert a["board_sha256"] == b["board_sha256"]
B = {c["channel"]: c for c in b["channels"] if "error" not in c}
rows = [{"channel": c["channel"], "rl_worst_db_as_routed": c["sdd11_worst_db_to_2p5GHz"][0], "rl_worst_db_all_target": B[c["channel"]]["sdd11_worst_db_to_2p5GHz"][0],
         "il_2p5GHz_db_as_routed": c["sdd21_db"]["2.5GHz"], "il_2p5GHz_db_all_target": B[c["channel"]]["sdd21_db"]["2.5GHz"]}
        for c in a["channels"] if "error" not in c and not c["channel"].startswith("CHECK")]
over = lambda k: sum(r[k] > -10 for r in rows if not r["channel"].startswith("USB2"))
json.dump({"board_sha256": a["board_sha256"], "superspeed_channels_over_minus10_as_routed": over("rl_worst_db_as_routed"),
           "superspeed_channels_over_minus10_all_target": over("rl_worst_db_all_target"), "channels": rows}, open(sys.argv[3], "w"), indent=1)
print(over("rl_worst_db_as_routed"), over("rl_worst_db_all_target"))
