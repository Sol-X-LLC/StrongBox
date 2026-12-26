#!/usr/bin/env python3
"""Board over cold plate, 150x140 board: real hub/regulator positions, real stackup and the real
routed vias (barrel copper added to through-plane k; 20 um plating ASSUMED). Pedestals/gap pad and
standoffs as fv_pedestal.py. Plane copper fractions are the repo solver's ASSUMED values."""
import json, numpy as np, thermal_fv as fv, fv_pedestal as fp

B = json.load(open("board_150x140.json"))
F = B["footprints"]
XY = lambda r: (F[r]["x"], F[r]["y"])
cu = {"F.Cu": .10, "In1.Cu": .90, "In2.Cu": .10, "In3.Cu": .90, "In4.Cu": .85, "In5.Cu": .10, "In6.Cu": .90, "B.Cu": .05}
fv.STACK = [(n, t, "cu", cu[n]) if n in cu else (n, t, "ro" if n[-1] in "1357" else "bp", 0) for n, t in B["stack"]]
fv.LX, fv.LY = 150.0, 140.0
fv.HOLES = [XY(f"H{i}") for i in range(1, 5)]
HUBS, REGS = [XY("U1"), XY("U2")], [XY(f"U{i}") for i in (5, 6, 7, 8)]
PLATE_UM = 20e-3
A_VIA = np.pi * (0.2 - PLATE_UM) * PLATE_UM          # mm2 copper per 0.2 mm via
# per-hub electrical load (design-decisions e): 3.3 V 286 mA, 1.2 V 526 mA = 1.58 W bound
CASES = {"typ": (0.644, 0.45), "bga_limit": (1.0, 0.95), "bound": (1.58, 0.95)}  # hub W, misc W (incl VCONN)

def run(case, kscale, dx=0.5, vias=True):
    p, misc = CASES[case]
    b = fv.Board(dx=dx, nz_diel=1, kscale=kscale)
    if vias:
        n = np.zeros(b.shape[:2])
        for x, y, _ in B["vias"]:
            n[min(int(x / dx), b.shape[0] - 1), min(int(y / dx), b.shape[1] - 1)] += 1
        frac = np.minimum(n * A_VIA / (dx * dx), 0.5)
        b.Kz += frac[:, :, None] * fv.K_CU * kscale
    a = np.zeros(b.shape[:2])
    for centres, s in ((HUBS, fp.PED), (REGS, fp.REG_PED)):
        for c in centres:
            a = np.maximum(a, fv.area_fraction(b.xe, b.ye, fv.rect(*c, s)))
    h = (a * fp.H_PAD + fv.area_fraction(b.xe, b.ye, fv.contact_mask("holes")) * fp.H_HOLE) * b.active
    q = b.top_source(HUBS, 3.0, p)
    loss = lambda rail: rail * p / 1.58 * (1 / 0.85 - 1)
    q += b.top_source(REGS[:2], 3.0, loss(0.631))                      # U5, U6 1.2 V
    q += b.top_source(REGS[2:], 3.0, loss(0.944))                      # U7, U8 3.3 V
    q += b.top_source([XY("U3"), XY("U4")], 3.0, 0.033 * (p / 1.58) ** 2)
    q += b.top_source([XY(f"UP{i}") for i in range(3, 9)], 2.0, 0.003)
    q += b.top_source([XY(f"UM{i}") for i in range(1, 9)], 3.0, misc / 8)
    M, idx, sink = b.assemble(h)
    rhs = np.zeros(M.shape[0]); top = idx[:, :, 0]
    np.add.at(rhs, top[top >= 0], q[top >= 0])
    x, _ = fv.solve(M, rhs)
    assert abs(float((sink[0] * x).sum()) / rhs.sum() - 1) < 1e-5
    Ts = fv.surface_T(b, fv.field(b, idx, x), q)
    hub = max(fv.hub_metrics(b, Ts, 3.0, c)[0] for c in HUBS)
    mx = np.unravel_index(np.nanargmax(Ts), Ts.shape)
    r = dict(case=case, kscale=kscale, dx=dx, vias=vias, P_hub=p, heat_W=round(float(rhs.sum()), 2),
             hub_rise_K=round(hub, 2), board_max_rise_K=round(float(np.nanmax(Ts)), 2),
             board_max_at_mm=[float(b.X[mx]), float(b.Y[mx])], TJ_rise_K=round(hub + p * 12.0, 2))
    print(r, flush=True)
    return r

res = [run(c, k) for c in CASES for k in (0.5, 1.0)]
res += [run("bound", 0.5, vias=False), run("bound", 0.5, dx=1.0)]
json.dump(res, open("fv_150x140.json", "w"), indent=1)
