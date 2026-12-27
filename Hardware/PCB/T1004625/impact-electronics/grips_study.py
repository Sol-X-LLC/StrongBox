#!/usr/bin/env python3
"""Support study with compliant edge grips (CalculiX, simulation only).
usage: PYTHONPATH=.:../thermal-mech grips_study.py board.kicad_pcb spec.json out.json [workers]
spec: {"runs":[{"tag","k":grip N/mm|null(rigid),"E","hs_g","add":[[x,y,k|null]],"h","bc"}]}; x,y in KiCad board mm."""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
pcb, spec, outp = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
sys.argv = [sys.argv[0], pcb]
import importlib.util
g = {"__name__": "refit_lib", "__file__": "refit40g.py"}
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "refit40g.py")).read().split("if __name__ != '__main__'")[0]
exec(compile(src, "refit40g_setup", "exec"), g)
fea, B, W, H = g["fea"], g["B"], g["W"], g["H"]

def one(i_r):
    i, r = i_r
    os.makedirs("work40g", exist_ok=True)
    add = [((a[0], a[1]), a[2]) for a in r.get("add", [])]
    hl = g["HOLES"] + [p for p, _ in add]
    k = r.get("k")
    spring = {p: k for p in g["GRIPS"]} if k else {}
    spring.update({p: kk for p, kk in add if kk})
    res = fea.run(f"work40g/s{i}", W, H, r.get("h", 1.5), hl=hl, comps=g["comps"], bc=r.get("bc", "point"), t=B["thickness"],
                  E=r.get("E", 19500.0), hs_g=r.get("hs_g", 0.0), point_only=set(g["GRIPS"]) | {p for p, _ in add}, spring=spring)
    s = res["g40_z"]; f1 = res["freq_Hz"][0]; c = s.pop("comp")
    d = s["max_defl_mm"]; rnd = g["psd_rand"](d, f1)
    d_min = sorted(min(math.dist(a, b) for b in hl if b != a) for a in hl); span = d_min[len(d_min) // 2]
    Z = g["Z"]
    cases = {f"L{L}_c{cc}": dict(allow_mm=round(Z(span, L, cc), 4), g40_pass=bool(d <= Z(span, L, cc)), ratio=round(rnd / Z(span, L, cc), 3),
                                 ratio_B_board_edge=round(rnd / Z(max(W, H), L, cc), 3)) for L, cc in g["CASES"]}
    out = dict(r, f1_Hz=round(f1, 1), g40_defl_mm=round(d, 5), random3s_mm=round(rnd, 5), at=s["defl_at"], span_mm=round(span, 2),
               supports=len(hl), grip_force_40g_N=round(s["spring_force_max_N"], 2),
               grip_force_random3s_N=round(s["spring_force_max_N"] * rnd / d, 2) if d else 0,
               screw_reaction_N=round(s["reaction_max_per_hole_N"], 1), peak_ue=round(max(v["ue"] for v in c.values())), steinberg=cases)
    return out

if __name__ == "__main__":
    runs = json.load(open(spec))["runs"]
    with ProcessPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 2) as ex:
        out = []
        for o in ex.map(one, list(enumerate(runs))):
            out.append(o); json.dump(dict(board_sha256=B["sha256"], status="SIMULATION; nothing built or measured", runs=out), open(outp, "w"), indent=1)
            print(o["tag"], "f1", o["f1_Hz"], "d40", o["g40_defl_mm"], "rnd", o["random3s_mm"], "at", o["at"], "span", o["span_mm"],
                  "F", o["grip_force_random3s_N"], {k: v["ratio"] for k, v in o["steinberg"].items()}, flush=True)
