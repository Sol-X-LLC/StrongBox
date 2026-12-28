"""Full router run (route.py main) with R4 or R1 pair geometry. usage: GEOM=old|new|neck python3 tools/r4_route.py (cwd = design dir, use a copy).
Writes routes.json and the board that generate_kicad builds from it, in this scratch copy only."""
import os, sys, json
sys.path.insert(0, os.getcwd())
import generate_kicad as G
geom = {"old": ((0.14, 0.11), (0.11, 0.13)), "new": ((0.30, 0.17), (0.16, 0.125)), "neck": ((0.30, 0.17), (0.16, 0.125))}[os.environ["GEOM"]]
if os.environ["GEOM"] == "neck":
    G.GEO["neck_mm"] = {"outer": 0.14, "inner": 0.11}
G.GEO["outer"].update(width_mm=geom[0][0], gap_mm=geom[0][1])
G.GEO["inner"].update(width_mm=geom[1][0], gap_mm=geom[1][1])
if os.path.exists("routes.json"):
    os.remove("routes.json")
import route as R
(wo, _), (wi, _) = geom
R.CLS["O"] = [wo / 2, wi / 2, wi / 2, wo / 2]
_cls = R.cls_of
R.cls_of = lambda w: "O" if abs(w - wo) < 1e-6 or abs(w - wi) < 1e-6 else _cls(w)
R.main()
