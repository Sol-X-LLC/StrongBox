#!/usr/bin/env python3
"""R4 thermal case matrix. usage (from sim/openfoam): make_cases_r4.py board.json /abs/STACKUP-ROGERS-R4.json outdir
SIMULATION ONLY; nothing built or measured. Writes into outdir: cases.json (the earlier Rogers matrix re-bound to R4,
plus hub-strap and hub-power cases), board36.json and cases36.json (36-hole hub field WHAT-IF, not on the board)."""
import copy, json, os, runpy, sys

bj, stack, out = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = f"{out}/cases.json"
sys.argv = ["make_cases_rogers.py", tmp, stack]
runpy.run_path(f"{HERE}/../../scripts/make_cases_rogers.py")
cfg = json.load(open(tmp)); C = cfg["cases"]; B = json.load(open(bj))
base = C["a_design_70"]
def add(n, b=base, **k): C[n] = dict(b, **k)
PMAX = {"U1": 1.573, "U2": 1.573}                 # rail-maximum hub power (earlier strap study)
# hub-top strap, ASSUMED and undesigned: total junction-to-plate resistance per hub in K/W
for tp in (0, 70, 85): add(f"s22_design_{tp}", C[f"a_design_{tp}"], hub_top_R_KW=22.0)
add("s10_design_70", hub_top_R_KW=10.0)
add("s22_design_70_k1", C["a_design_70_k1"], hub_top_R_KW=22.0)
add("pmax_design_70", heat_override=PMAX)
add("pmax_s22_design_70", hub_top_R_KW=22.0, heat_override=PMAX)
add("pmax_s10_design_70", hub_top_R_KW=10.0, heat_override=PMAX)
U9 = dict(C["a_usb900_5V_85"], T_plate_C=70); add("a_usb900_5V_70", U9)
add("s22_usb900_70", U9, hub_top_R_KW=22.0)
MUX = [[f["x"] - 5, f["y"] - 5, f["x"] + 5, f["y"] + 5] for f in B["footprints"] if f["ref"].startswith("UM")]
assert len(MUX) == 8
add("s22_mux_design_70", hub_top_R_KW=22.0, extra_pedestals=MUX)      # multiplexer pads: not in the design either
add("s22_mux_usb900_70", U9, hub_top_R_KW=22.0, extra_pedestals=MUX)
for n, m in (("250", "h3_250"), ("0313", "h3_0313")):                  # mesh check of the strapped case, thermal only
    add(f"ms_design_70_h3_{n}", C[f"m_design_70_h3_{n}"], hub_top_R_KW=22.0, eps_eff=0.099)
add("mux_design_70", extra_pedestals=MUX)                             # multiplexer pads without the strap
add("mux_usb900_70", U9, extra_pedestals=MUX)
# mesh check away from the hubs (the multiplexers set the plate limit): whole board 0.25 mm, and 2 cells per dielectric
cfg["meshes"]["u250"] = dict(dx=0.25, dxf=0.25, half=3.0)
cfg["meshes"]["z2"] = dict(dx=0.5, dxf=0.25, half=3.0, nz_diel=2)
for m in ("u250", "z2"): add(f"g_design_70_{m}", C["m_design_70_h3_250"], mesh=m)
# the other two load cases of the power tree, each solved with its own copper loss (one shared load-case table)
for ld in ("typical", "bound"):
    add(f"E_{ld}_70", C["E_design_70"], load=ld)
    add(f"a_{ld}own_70", load=ld, joule_from=f"E_{ld}_70")
# envelope-study pedestal: stepped hub pedestal (central 11 x 11 mm with 1.0 mm, 6 W/m.K pad inside the 18 x 18 ring) and
# 8 x 8 mm lands under the multiplexers. None of it is in the enclosure design today.
RING = [[f["x"] - 9, f["y"] - 9, f["x"] + 9, f["y"] + 9] for f in B["footprints"] if f["ref"] in ("U1", "U2")]
MUX8 = [[f["x"] - 4, f["y"] - 4, f["x"] + 4, f["y"] + 4] for f in B["footprints"] if f["ref"].startswith("UM")]
ENV = dict(hub_ped_mm=11.0, hub_pad_t_mm=1.0, hub_pad_k=6.0, extra_pedestals=RING + MUX8)
add("env_design_70", **ENV)
add("env_boundown_70", load="bound", joule_from="E_bound_70", **ENV)
add("mux8_design_70", extra_pedestals=MUX8)
json.dump(cfg, open(tmp, "w"), indent=1)

# ---- 36-hole hub field: 6 x 6 at 0.8 mm pitch, 0.3 mm drill, replacing the 16 holes on the board (same pad size/net)
B36 = copy.deepcopy(B); n36 = 0
for f in B36["footprints"]:
    if f["ref"] not in ("U1", "U2"): continue
    th = [p for p in f["pads"] if p["type"] == "thru_hole"]
    if len(th) != 16:                      # the board already carries another hole field: no what-if to build
        print(len(C), "cases; the 36-hole what-if is skipped (the board has %d holes under %s)" % (len(th), f["ref"])); sys.exit(0)
    assert {p["drill"] for p in th} == {0.3}
    proto = th[0]; offs = [-2.0, -1.2, -0.4, 0.4, 1.2, 2.0]
    f["pads"] = [p for p in f["pads"] if p["type"] != "thru_hole"]
    f["pads"] += [dict(proto, x=round(f["x"] + dx, 4), y=round(f["y"] + dy, 4)) for dx in offs for dy in offs]
    n36 += 36
assert n36 == 72
json.dump(B36, open(f"{out}/board36.json", "w"))
W = "36-hole hub field: NOT on the board (collides with routed copper); solver what-if only"
json.dump(dict(cfg, cases={"h36_design_70": dict(base, whatif=W), "h36_env_design_70": dict(base, whatif=W, **ENV), "h36_s22_design_70": dict(base, hub_top_R_KW=22.0, whatif=W)}),
          open(f"{out}/cases36.json", "w"), indent=1)
print(len(C), "cases + 3 what-if")
