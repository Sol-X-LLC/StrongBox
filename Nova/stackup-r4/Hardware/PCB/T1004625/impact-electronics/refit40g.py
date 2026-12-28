#!/usr/bin/env python3
"""40 g static + modal screen on the mounts actually in the .kicad_pcb (rerun on any revision).
usage: PYTHONPATH=.:../thermal-mech refit40g.py board.kicad_pcb  -> refit40g.json  (needs ccx)
Masses ASSUMED by footprint family. Linear, isotropic board; simulation only."""
import json, math, os, re, sys
import numpy as np
import fea, pcbread as pr
from params import T

B = pr.read(sys.argv[1]); W, H, F = B["W"], B["H"], B["footprints"]; fea.T = B["thickness"]
MH = [f for f in F if "MountingHole" in f["lib"]]; SCREWS = B["holes"]
def grip_point(r):     # support point of an edge grip: 0.6 mm in from the board edge, mid-length
    x0, y0, x1, y1 = r
    return ((x0 + x1) / 2, (y0 + y1) / 2)
GRIPS = [grip_point(r) for r in B["guides"]]
HOLES = SCREWS + GRIPS          # every support; grips are always modelled as points
MASS = (("XAL4030", .25), ("XAL4020", .15), ("7343", .45), ("TSSOP", .1), ("D_SMB", .1), ("RNH0030", .03), ("VSON", .03),
        ("VFBGA", .12), ("QFN", .2), ("Crystal", .03), ("SOT", .015), ("0805", .02), ("0603", .006), ("0402", .0015), ("0201", .0003),
        ("DQA0010A", .008), ("DPY0002A", .001), ("TestPoint", 0.0), ("Fiducial", 0.0))
unknown = []
def mass(f):   # g: (body, mated plug / cable stub)
    l = f["lib"]
    if pr.is_screwlock(f): return 12.0, 16.0       # diecast receptacle + screws / screw-lock plug + stub, ASSUMED
    if pr.is_usb(f): return 1.0, 10.5
    if "Micro-Fit" in l or "Mega-Fit" in l:
        n = int(re.search(r"(\d)x(\d\d)_P", l)[1]) * int(re.search(r"(\d)x(\d\d)_P", l)[2])
        return {4: (1.5, 6.0), 14: (4.0, 9.0), 20: (6.0, 12.0)}.get(n, (0.3 * n, 0.6 * n))
    for k, m in MASS:
        if k in l: return m, 0.0
    a = (f["box"][2] - f["box"][0]) * (f["box"][3] - f["box"][1]); unknown.append((f["ref"], l))
    return round(0.005 * a, 3), 0.0
comps = []
for f in F:
    if f in MH: continue
    b = f["box"]; m, mm = mass(f)
    comps.append(dict(ref=f["ref"], x=(b[0] + b[2]) / 2, y=(b[1] + b[3]) / 2, dx=b[2] - b[0], dy=b[3] - b[1], m=m, mated=mm,
                      kind="bga" if pr.is_hub(f) else "o"))
fea.mated_mass = lambda c: c["mated"]; fea.MISC_G = 2.0

def dbox(p, b): return math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))
S = np.array([s[:5] for s in B["segments"]], float); V = np.array([v[:3] for v in B["vias"]], float)
def clearance(p):
    q = np.array(p); a = S[:, :2]; d = S[:, 2:4] - a
    t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    fp = min((dbox(p, f["box"]), f["ref"]) for f in F if f not in MH)
    return dict(x=p[0], y=p[1], nearest_fp=fp[1], fp_gap_mm=round(fp[0], 2),
                track_edge_mm=round(float((np.linalg.norm(q - a - t[:, None] * d, axis=1) - S[:, 4] / 2).min()), 2),
                via_edge_mm=round(float((np.hypot(*(V[:, :2] - q).T) - V[:, 2] / 2).min()), 2))
clr = [clearance(h) for h in SCREWS]
BOSS_R = 3.2
conn = {f["ref"]: round(min(dbox(h, f["box"]) for h in HOLES), 2) for f in F if pr.is_conn(f)}
d = sorted(min(math.dist(a, b) for b in HOLES if b != a) for a in HOLES); span = d[len(d) // 2]
def Z(Bm, Lc=8.0, c=1.75):   # Steinberg allowable, mm; Lc = largest part length (8 mm BGA courtyard class)
    return 0.00022 * (Bm / 25.4) / (c * (B["thickness"] / 25.4) * math.sqrt(Lc / 25.4)) * 25.4
CASES = ((6, 1.75), (10, 1.75), (10, 2.25))     # (part length mm, Steinberg constant C)
def psd_rand(g40_defl, f1):    # 3-sigma estimate from the first mode (Miles, Q = 10), static 40 g shape
    psd = 0.16 if f1 <= 800 else 0.16 * (800 / f1) ** 2
    return g40_defl * 3 * math.sqrt(math.pi / 2 * f1 * 10 * psd) / 40
out = dict(board_sha256=B["sha256"], status="SIMULATION; nothing built or measured", board_mm=[W, H, B["thickness"]],
           mounts=len(HOLES), screws=len(SCREWS), edge_grips=len(GRIPS), holes=SCREWS, grips=GRIPS, median_mount_spacing_mm=round(span, 1), Z_board_mm=round(Z(max(W, H), 6), 3),
           Z_span_mm=round(Z(span, 6), 3), hole_clearance=clr,
           holes_inside_boss_radius=[c for c in clr if c["fp_gap_mm"] < BOSS_R or c["track_edge_mm"] < 0.3 or c["via_edge_mm"] < 0.3],
           connector_gap_to_nearest_hole_mm=conn, masses_estimated_from_area=unknown, runs=[])
if __name__ != '__main__': raise SystemExit
here = os.getcwd(); os.makedirs("work40g", exist_ok=True); os.chdir("work40g")
def run(tag, h, bc, **kw):
    kw.setdefault("point_only", set(GRIPS))
    r = fea.run("f", W, H, h, hl=HOLES, comps=comps, bc=bc, t=B["thickness"], **kw); g = r["g40_z"]; c = g.pop("comp")
    f1 = r["freq_Hz"][0]; psd = 0.16 if f1 <= 800 else 0.16 * (800 / f1) ** 2
    worst = max(c, key=lambda k: c[k]["defl_mm"]); pk = max(c, key=lambda k: c[k]["ue"])
    hubs = [f["ref"] for f in F if pr.is_hub(f)]
    r.update(tag=tag, random3s_defl_mm=g["max_defl_mm"] * 3 * math.sqrt(math.pi / 2 * f1 * 10 * psd) / 40,
             worst_defl_part=worst, peak_strain_part=pk, peak_part_ue=round(c[pk]["ue"]), hub_ue={k: round(c[k]["ue"]) for k in hubs},
             conn_ue={k: round(c[k]["ue"]) for k in conn if k in c})
    out["runs"].append(r); json.dump(out, open(os.path.join(here, "refit40g.json"), "w"), indent=1)
    print(tag, bc, h, round(r["mass_g"], 1), [round(q) for q in r["freq_Hz"][:3]], "defl", round(g["max_defl_mm"], 4), worst,
          "hub", r["hub_ue"], "peak", pk, r["peak_part_ue"], "N", round(g["reaction_max_per_hole_N"], 1),
          "rand", round(r["random3s_defl_mm"], 3), flush=True)
for bc in ("washer", "point"): run("nominal", 1.5, bc)
for bc in ("washer", "point"):
    for h in (3, 2, 1.25): run("conv", h, bc)
if any(pr.is_screwlock(f) for f in F):     # variant: panel screws also hold the connector (stiff, optimistic)
    pts = [(min(max(f["x"], 1), W - 1), min(max(f["y"], 1), H - 1)) for f in F if pr.is_screwlock(f)]
    base_h = list(HOLES); HOLES = base_h + pts
    for bc in ("washer", "point"): run("panel_assisted", 1.5, bc)
    HOLES = base_h
for tag, kw in (("E14", dict(E=14000)), ("E24", dict(E=24000)), ("heatsink10g", dict(hs_g=10.0))):
    for bc in ("washer", "point"): run(tag, 1.5, bc, **kw)
_all = list(HOLES); HOLES = list(SCREWS)          # what the screws alone would do (grips not engaged)
run("screws_only", 1.5, "point"); HOLES = _all
for r in out["runs"]:     # screen verdicts: allowable for three (part length mm, constant) choices
    r["steinberg"] = {f"L{L}_c{c}": dict(allow_mm=round(Z(span, L, c), 4), g40_pass=bool(r["g40_z"]["max_defl_mm"] <= Z(span, L, c)),
                      random_ratio=round(r["random3s_defl_mm"] / Z(span, L, c), 3)) for L, c in ((6, 1.75), (10, 1.75), (10, 2.25))}
json.dump(out, open(os.path.join(here, "refit40g.json"), "w"), indent=1)
for r in out["runs"]: print(r["tag"], r["bc"], r["h"], r["steinberg"])
print("Z board/span", out["Z_board_mm"], out["Z_span_mm"], "span", span)
for c in clr: print(c)
print("unknown masses", unknown[:10])
