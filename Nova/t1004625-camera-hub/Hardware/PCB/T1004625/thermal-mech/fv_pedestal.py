#!/usr/bin/env python3
"""Board temperature rise over the cold plate with gap-pad PEDESTALS under the two hubs (not a full
backside plate) plus metal standoffs at the four holes. Reuses the repo FV solver thermal_fv.py
(sims/thermal, copied next to this file). Steady conduction only, vacuum, no radiation.
Design variant adds 10x10 pedestals under the two regulators.
ASSUMED: hub pedestal 18x18 mm; pad 2.0 mm Tflex-class 2.8 W/mK compressed to 1.6 mm; contact
resistance 1e-4 m2K/W per face; standoff film 1e-4*2 m2K/W on the 1.6..3.2 mm annulus;
120x90 board: hub/regulator positions scaled from 60x45 (other lane owns the real layout)."""
import json, numpy as np, thermal_fv as fv

PED, T_PAD, K_PAD, R_C = 18.0, 1.6e-3, 2.8, 1e-4
H_PAD = 1 / (T_PAD / K_PAD + 2 * R_C)
H_HOLE = 1 / (2 * R_C)
REG_PED = 10.0
THETA_JC, EXTRA_W = 12.0, 0.2   # EXTRA_W: ASSUMED muxes/logic/eFuse of the replacement design

def setup(lx, ly):
    fv.LX, fv.LY = lx, ly
    sx, sy = lx / 60, ly / 45
    fv.HOLES = [(3, 3), (lx - 3, 3), (3, ly - 3), (lx - 3, ly - 3)]
    fv.HUBS = [(24 * sx, 12 * sy), (24 * sx, 33 * sy)]
    fv.REGS = [(32 * sx, 42 * sy), (40 * sx, 6 * sy)]

def run(lx, ly, p_hub, via, kscale, standoffs=True, dx=0.5, reg_ped=False):
    setup(lx, ly)
    b = fv.Board(dx=dx, via=via, kscale=kscale)
    a = np.zeros(b.shape[:2])
    for c in fv.HUBS:
        a = np.maximum(a, fv.area_fraction(b.xe, b.ye, fv.rect(*c, PED)))
    if reg_ped:
        for c in fv.REGS:
            a = np.maximum(a, fv.area_fraction(b.xe, b.ye, fv.rect(*c, REG_PED)))
    h = a * H_PAD
    if standoffs:
        h = h + fv.area_fraction(b.xe, b.ye, fv.contact_mask("holes")) * H_HOLE
    h = h * b.active
    q = b.top_source(fv.HUBS, 3.0, p_hub)
    q += b.top_source(fv.REGS, 3.0, p_hub * (1 / 0.85 - 1) + EXTRA_W / 2 + 0.01)
    M, idx, sink = b.assemble(h)
    rhs = np.zeros(M.shape[0]); top = idx[:, :, 0]
    np.add.at(rhs, top[top >= 0], q[top >= 0])
    x, _ = fv.solve(M, rhs)
    removed = float((sink[0] * x).sum())
    assert abs(removed - rhs.sum()) / rhs.sum() < 1e-5
    Ts = fv.surface_T(b, fv.field(b, idx, x), q)
    hub = max(fv.hub_metrics(b, Ts, 3.0, c)[0] for c in fv.HUBS)
    return dict(board=f"{lx:g}x{ly:g}", P_hub=p_hub, vias=via, kscale=kscale, standoffs=standoffs, dx=dx, reg_pedestals=reg_ped,
                heat_W=round(float(rhs.sum()), 3), board_rise_K=round(hub, 2),
                board_max_K=round(float(np.nanmax(Ts)), 2), TJ_rise_K=round(hub + p_hub * THETA_JC, 2))

res = []
for lx, ly in ((60, 45), (120, 90)):
    for p in (0.644, 1.0):
        for via in (False, True):
            for k in (0.5, 1.0):
                res.append(run(lx, ly, p, via, k)); print(res[-1])
    res.append(run(lx, ly, 1.0, False, 0.5, standoffs=False)); print(res[-1])
for lx, ly in ((60, 45), (120, 90)):
    for k in (0.5, 1.0):
        res.append(run(lx, ly, 1.0, True, k, reg_ped=True)); print("reg pedestals", res[-1])
res.append(run(60, 45, 1.0, False, 0.5, dx=0.25)); print("mesh check", res[-1])
json.dump(dict(h_pad_W_m2K=H_PAD, R_pad_K_per_W=1 / (H_PAD * (PED * 1e-3) ** 2), cases=res),
          open("fv_pedestal.json", "w"), indent=1)
