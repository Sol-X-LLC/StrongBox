#!/usr/bin/env python3
"""Mesh study for the real-via model: 40x40 mm crop around hub U1 with its pedestal only."""
import json, numpy as np, thermal_fv as fv, fv_pedestal as fp
B = json.load(open("board_150x140.json"))
cu = {"F.Cu": .10, "In1.Cu": .90, "In2.Cu": .10, "In3.Cu": .90, "In4.Cu": .85, "In5.Cu": .10, "In6.Cu": .90, "B.Cu": .05}
fv.STACK = [(n, t, "cu", cu[n]) if n in cu else (n, t, "ro" if n[-1] in "1357" else "bp", 0) for n, t in B["stack"]]
U = B["footprints"]["U1"]; x0, y0 = U["x"] - 20, U["y"] - 20
fv.LX = fv.LY = 40.0; fv.HOLES = []
A_VIA = np.pi * 0.18 * 0.02
res = []
for src in (3.0, 6.0):
    for k in (0.5, 1.0):
        for dx in (1.0, 0.5, 0.25):
            b = fv.Board(dx=dx, nz_diel=1, kscale=k)
            n = np.zeros(b.shape[:2])
            for x, y, _ in B["vias"]:
                if 0 <= x - x0 < 40 and 0 <= y - y0 < 40:
                    n[int((x - x0) / dx), int((y - y0) / dx)] += 1
            b.Kz += np.minimum(n * A_VIA / dx**2, 0.5)[:, :, None] * fv.K_CU * k
            h = fv.area_fraction(b.xe, b.ye, fv.rect(20, 20, fp.PED)) * fp.H_PAD
            q = b.top_source([(20, 20)], src, 1.58)
            M, idx, _ = b.assemble(h)
            rhs = np.zeros(M.shape[0]); top = idx[:, :, 0]; np.add.at(rhs, top[top >= 0], q[top >= 0])
            sol, _ = fv.solve(M, rhs)
            Ts = fv.surface_T(b, fv.field(b, idx, sol), q)
            r = dict(source_mm=src, kscale=k, dx=dx, P=1.58, hub_max_rise_K=round(fv.hub_metrics(b, Ts, src, (20, 20))[0], 2))
            res.append(r); print(r, flush=True)
json.dump(res, open("fv_150x140_mesh.json", "w"), indent=1)
