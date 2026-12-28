#!/usr/bin/env python3
"""Independent solver cross-check: same geometry/BCs meshed as C3D8 hexahedra and solved with
CalculiX ccx (*HEAT TRANSFER, STEADY STATE); compare hub temperatures with the FV model."""
import json
import os
import subprocess
import sys
import numpy as np
import thermal_fv as tf

P, ETA, R = 0.720, 0.85, 1.0


def run(name, size, via, bc, dx=0.5, nzd=2):
    b = tf.Board(dx=dx, nz_diel=nzd, via=via)
    nx, ny, nz = b.shape
    q = b.top_source(tf.HUBS, size, P) + b.top_source(tf.REGS, 3.0, P * (1 / ETA - 1))
    h, _ = b.contact_h(bc, R)

    # --- FV
    M, idx, _ = b.assemble(h)
    rhs = np.zeros(M.shape[0]); rhs[idx[:, :, 0][b.active]] = q[b.active]
    x, _ = tf.solve(M, rhs)
    Tfv = tf.surface_T(b, tf.field(b, idx, x), q)

    # --- CalculiX deck. Node layer 0 = bottom face, nz = top face.
    z = np.r_[0, np.cumsum(b.dz[::-1])]
    nid = lambda i, j, k: 1 + i + (nx + 1) * (j + (ny + 1) * k)
    used, elems, mats = set(), [], {}
    eid = 0
    for kk in range(nz):
        c = nz - 1 - kk
        for i in range(nx):
            for j in range(ny):
                if not b.active[i, j]:
                    continue
                eid += 1
                nodes = [nid(i, j, kk), nid(i + 1, j, kk), nid(i + 1, j + 1, kk), nid(i, j + 1, kk),
                         nid(i, j, kk + 1), nid(i + 1, j, kk + 1), nid(i + 1, j + 1, kk + 1),
                         nid(i, j + 1, kk + 1)]
                used.update(nodes)
                elems.append((eid, nodes, i, j, kk))
                key = (round(float(b.Kx[i, j, c]), 4), round(float(b.Kz[i, j, c]), 4))
                mats.setdefault(key, []).append(eid)
    with open(name + ".inp", "w") as f:
        f.write("*NODE, NSET=NALL\n")
        for n in sorted(used):
            m = n - 1
            i, m = m % (nx + 1), m // (nx + 1)
            j, k = m % (ny + 1), m // (ny + 1)
            f.write(f"{n}, {b.xe[i]*1e-3:.9g}, {b.ye[j]*1e-3:.9g}, {z[k]*1e-3:.9g}\n")
        f.write("*ELEMENT, TYPE=C3D8, ELSET=EALL\n")
        for e, nodes, *_ in elems:
            f.write(f"{e}, " + ", ".join(map(str, nodes)) + "\n")
        f.write("*ORIENTATION, NAME=GLOB\n1.,0.,0.,0.,1.,0.\n")
        for m, ((kx, kz), ids) in enumerate(mats.items()):
            f.write(f"*ELSET, ELSET=S{m}\n")
            for s in range(0, len(ids), 12):
                f.write(", ".join(map(str, ids[s:s + 12])) + ",\n")
            f.write(f"*MATERIAL, NAME=M{m}\n*CONDUCTIVITY, TYPE=ORTHO\n{kx},{kx},{kz}\n")
            f.write(f"*SOLID SECTION, ELSET=S{m}, MATERIAL=M{m}, ORIENTATION=GLOB\n")
        f.write("*STEP\n*HEAT TRANSFER, STEADY STATE, SOLVER=ITERATIVE CHOLESKY\n")
        f.write("*DFLUX\n")
        for e, _, i, j, kk in elems:
            if kk == nz - 1 and q[i, j] > 0:
                f.write(f"{e}, S2, {q[i,j]/b.area[i,j]:.9g}\n")
        f.write("*FILM\n")
        for e, _, i, j, kk in elems:
            if kk == 0 and h[i, j] > 0:
                f.write(f"{e}, F1, 0., {h[i,j]:.9g}\n")
        f.write("*NODE PRINT, NSET=NALL\nNT\n*END STEP\n")
    p = subprocess.run(["ccx", "-i", name], capture_output=True, text=True,
                       env=dict(os.environ, OMP_NUM_THREADS="2"))
    open(name + ".ccx.log", "w").write(p.stdout + p.stderr)
    assert p.returncode == 0, p.stdout[-2000:]
    T = np.full((nx + 1) * (ny + 1) * (nz + 1), np.nan)
    for line in open(name + ".dat"):
        s = line.split()
        if len(s) == 2 and s[0].isdigit():
            T[int(s[0]) - 1] = float(s[1])
    top = T[(nx + 1) * (ny + 1) * nz:].reshape(ny + 1, nx + 1).T
    cell = (top[:-1, :-1] + top[1:, :-1] + top[:-1, 1:] + top[1:, 1:]) / 4
    res = {"case": name, "footprint_mm": size, "vias": via, "bc": bc, "nodes": len(used),
           "elements": len(elems), "R_sink_KW": R, "P_hub_W": P}
    for n, c in zip(("hubA", "hubB"), tf.HUBS):
        a = tf.hub_metrics(b, Tfv, size, c)
        cc = tf.hub_metrics(b, np.nan_to_num(cell), size, c)
        res[n] = {"fv_max_K": a[0], "ccx_max_K": cc[0], "max_diff_pct": 100 * (cc[0] / a[0] - 1),
                  "fv_mean_K": a[1], "ccx_mean_K": cc[1], "mean_diff_pct": 100 * (cc[1] / a[1] - 1)}
    return res


if __name__ == "__main__":
    ver = subprocess.run(["ccx", "-v"], capture_output=True, text=True).stdout.strip()
    out = {"ccx_version": ver, "cases": [run("x_novia", 3.0, False, "holes"),
                                         run("x_via", 3.0, True, "holes"),
                                         run("x_8x8_edge", 8.0, False, "edge"),
                                         run("x_novia_dx1", 3.0, False, "holes", dx=1.0, nzd=1)]}
    json.dump(out, open("ccx_crosscheck.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
