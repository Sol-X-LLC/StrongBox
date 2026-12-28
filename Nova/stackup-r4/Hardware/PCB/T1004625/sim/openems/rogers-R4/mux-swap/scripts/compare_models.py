#!/usr/bin/env python3
"""usage: compare_models.py <outdir of run_mux_models.sh> <summary.json> <table.md> ; per-model and per-channel table. CALCULATED."""
import json, sys, pathlib
root = pathlib.Path(sys.argv[1]); res = {}; rows = {}
for d in sorted(p for p in root.iterdir() if (p / "nominal" / "nets.json").exists()):
    n = json.load(open(d / "nominal" / "nets.json")); ss = [r for r in n["channels"] if "error" not in r and not r["usb2"] and not r["channel"].startswith("CHECK")]
    corners = {}
    for c in ("corner_thin", "corner_thick", "zvia30", "zvia60"):
        m = json.load(open(d / c / "nets.json")); s2 = [r for r in m["channels"] if "error" not in r and not r["usb2"] and not r["channel"].startswith("CHECK")]
        corners[c] = dict(sdd11_over=sum(r["sdd11_worst_db_to_2p5GHz"][0] > -10 for r in s2), sdd11_worst=max(r["sdd11_worst_db_to_2p5GHz"][0] for r in s2),
                          sdd22_over=sum(r["sdd22_worst_db_to_2p5GHz"][0] > -10 for r in s2), sdd22_worst=max(r["sdd22_worst_db_to_2p5GHz"][0] for r in s2),
                          il_worst_db=min(r["sdd21_db"]["2.5GHz"] for r in s2))
    chk = {r["channel"]: r["sdd11_worst_db_to_2p5GHz"][0] for r in n["channels"] if r["channel"].startswith("CHECK")}
    x = n.get("crosstalk", {})
    res[d.name] = dict(board_sha256=n["board_sha256"], mux_model=n["mux_model"], channels=len(ss),
        sdd11_over=sum(r["sdd11_worst_db_to_2p5GHz"][0] > -10 for r in ss), sdd11_worst_db=max(r["sdd11_worst_db_to_2p5GHz"][0] for r in ss),
        sdd22_over=sum(r["sdd22_worst_db_to_2p5GHz"][0] > -10 for r in ss), sdd22_worst_db=max(r["sdd22_worst_db_to_2p5GHz"][0] for r in ss),
        il_2p5GHz_db_worst=min(r["sdd21_db"]["2.5GHz"] for r in ss), il_2p5GHz_db_best=max(r["sdd21_db"]["2.5GHz"] for r in ss),
        skew_ps_worst=max(abs(r["skew_ps_sum_of_delays_p_minus_n"]) for r in ss), model_alone_sdd11_db=chk,
        crosstalk=dict(cases=x.get("n_cases"), fail=x.get("n_fail"), worst_db=max((c["judged_db"] for c in x.get("cases", [])), default=None)), corners=corners)
    for r in ss: rows.setdefault(r["channel"], {})[d.name] = (r["sdd11_worst_db_to_2p5GHz"][0], r["sdd22_worst_db_to_2p5GHz"][0], r["sdd21_db"]["2.5GHz"])
json.dump(dict(evidence="CALCULATED 2D cascade, limit -10 dB working (0.1 to 2.5 GHz); nothing built or measured", models=res, per_channel=rows), open(sys.argv[2], "w"), indent=1)
ms = list(res); t = ["| channel | " + " | ".join("%s SDD11 / SDD22 / IL dB" % m for m in ms) + " |", "|---|" + "---|" * len(ms)]
for c, v in rows.items(): t.append("| %s | " % c + " | ".join("%.2f / %.2f / %.2f" % v[m] for m in ms) + " |")
t.append("| **over -10 dB (SDD11 / SDD22), worst** | " + " | ".join("**%d / %d**, %.2f / %.2f" % (res[m]["sdd11_over"], res[m]["sdd22_over"], res[m]["sdd11_worst_db"], res[m]["sdd22_worst_db"]) for m in ms) + " |")
open(sys.argv[3], "w").write("\n".join(t) + "\n")
for m in ms: print(m, {k: v for k, v in res[m].items() if k not in ("corners", "mux_model", "board_sha256")}, "\n   corners", res[m]["corners"], "\n   model", res[m]["mux_model"])
