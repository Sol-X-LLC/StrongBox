"""Feasibility: negotiate only the pair units (and flow-through links) on a board with no other copper,
with the pair geometry given by GEOM=old|new. usage: GEOM=old|new|neck python3 tools/r4_feas.py  (cwd = design dir; regenerates the board file there: use a copy)"""
import os, sys, json, time, collections, pickle
sys.path.insert(0, os.getcwd())
import pcbnew, generate_kicad as G
geom = {"old": ((0.14, 0.11), (0.11, 0.13)), "new": ((0.30, 0.17), (0.16, 0.125)), "neck": ((0.30, 0.17), (0.16, 0.125))}[os.environ["GEOM"]]
if os.environ["GEOM"] == "neck":
    G.GEO["neck_mm"] = {"outer": 0.14, "inner": 0.11}
G.GEO["outer"].update(width_mm=geom[0][0], gap_mm=geom[0][1])
G.GEO["inner"].update(width_mm=geom[1][0], gap_mm=geom[1][1])
import route as R
# query half widths must follow the real widths (the stock table tops out at the 0.14 class)
(wo, _), (wi, _) = geom
R.CLS["O"] = [wo / 2, wi / 2, wi / 2, wo / 2]
_cls = R.cls_of
R.cls_of = lambda w: "O" if abs(w - wo) < 1e-6 or abs(w - wi) < 1e-6 else _cls(w)
t0 = time.time()
pcb = G.build(None, quiet=True)
rt = R.Router(pcbnew.LoadBoard(pcb))
units = R.order_units(R.make_units(rt))
P = [u for u in units if u.kind in ("pair", "thru", "leg")]
nobreak = []
for u in P:
    if u.kind == "pair":
        rt.prepare_pair(u)
kinds = collections.Counter(u.kind for u in P)
print("units", dict(kinds), "prepare done", round(time.time() - t0), "s", flush=True)
pre = [(u.name, u.failed) for u in P if u.failed]
print("failed at breakout stage:", len(pre), pre, flush=True)
rt.negotiate(P, P, max_iter=int(os.environ.get("ITERS", "25")))
R.settle(rt, P, int(os.environ.get("BUDGET", "1500")))
bad = [u for u in P if u.failed or rt.conflicted(u)]
res = {"geom": os.environ["GEOM"], "units": dict(kinds), "seconds": round(time.time() - t0),
       "failed_at_breakout": pre,
       "routed_clean": len(P) - len(bad), "blocked": sorted((u.name, u.kind, str(u.failed)) for u in bad),
       "blocked_nets": sorted({n for u in bad for n in u.nets}), "all_nets": sorted({n for u in P for n in u.nets})}
json.dump(res, open(f"/tmp/feas-{os.environ['GEOM']}.json", "w"), indent=1)
print("RESULT", res["routed_clean"], "of", len(P), "blocked nets", len(res["blocked_nets"]), "of", len(res["all_nets"]), res["seconds"], "s")
