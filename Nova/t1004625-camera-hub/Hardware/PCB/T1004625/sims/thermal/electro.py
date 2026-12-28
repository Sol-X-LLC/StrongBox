#!/usr/bin/env python3
"""DC IR drop / Joule heat of the 5 V distribution: 2D sheet-resistance FV on the In4 plane plus
GND return planes, and hand calcs for the as-drawn 2 mm B.Cu tracks. Assumes the via stitching
that the as-routed board DOES NOT have (0 vias: 5 V is not actually connected in copper)."""
import json
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

RHO20, ALPHA = 1.72e-8, 0.00393
SRC = (7, 42)                                               # J9 PWR_IN
CAMS = [(52, y) for y in (6, 15, 24, 30, 38, 42)]           # J3..J8
BUCKS = [(32, 42), (40, 6)]                                 # U5, U6
DX = 0.5


def plane(sheet_R, loads):
    """Inject load currents, pull at source patch; return (worst drop V, Joule W)."""
    x = np.arange(1 + DX / 2, 59, DX); y = np.arange(1 + DX / 2, 44, DX)
    nx, ny = len(x), len(y)
    n = np.arange(nx * ny).reshape(nx, ny)
    i = np.r_[n[:-1].ravel(), n[:, :-1].ravel()]
    j = np.r_[n[1:].ravel(), n[:, 1:].ravel()]
    g = np.full(len(i), 1 / sheet_R)
    L = sp.csr_matrix((np.r_[-g, -g, g, g], (np.r_[i, j, i, j], np.r_[j, i, i, j])), (nx * ny,) * 2)
    X, Y = np.meshgrid(x, y, indexing="ij")

    def patch(c):  # 2 x 2 mm contact patch
        return n[(np.abs(X - c[0]) <= 1) & (np.abs(Y - c[1]) <= 1)]

    I = np.zeros(nx * ny)
    for c, amps in loads:
        p = patch(c); I[p] -= amps / len(p)
    ref = patch(SRC)
    free = np.setdiff1d(n.ravel(), ref)
    V = np.zeros(nx * ny)
    V[free] = spsolve(L[free][:, free].tocsc(), I[free])
    return float(-V.min()), float(I @ V)


def loads(total_A=None):
    l = [(c, 0.96 / 5) for c in CAMS] + [(c, 0.644 / 0.85 / 5) for c in BUCKS]
    if total_A:
        s = total_A / sum(a for _, a in l)
        l = [(c, a * s) for c, a in l]
    return l


if __name__ == "__main__":
    out = {"note": "In4 VBUS_5V 58x43 mm, 18 um, 85% coverage; GND return = In1+In3+In6 (18 um, 90%) in "
                   "parallel. Connector/eFuse/cable/via resistances excluded.", "cases": []}
    for T in (20, 125):
        rho = RHO20 * (1 + ALPHA * (T - 20))
        Rs_p = rho / (18e-6 * 0.85); Rs_g = rho / (3 * 18e-6 * 0.90)
        for label, amps in (("typical_load", None), ("spec_7A", 7.0)):
            l = loads(amps)
            I = sum(a for _, a in l)
            v1, p1 = plane(Rs_p, l); v2, p2 = plane(Rs_g, l)
            out["cases"].append({
                "path": "In4 plane + GND planes", "T_C": T, "load": label, "I_A": I,
                "sheet_R_5V_mohm_sq": Rs_p * 1e3, "drop_5V_mV": v1 * 1e3, "drop_GND_mV": v2 * 1e3,
                "joule_W": p1 + p2})
            # conservative: whole current over the full 45 mm of the single 2 mm B.Cu tracks
            R = rho * 0.045 / (2e-3 * 35e-6)
            out["cases"].append({
                "path": "2 mm x 35 um B.Cu track pair (as drawn, 45 mm, full current end-to-end)",
                "T_C": T, "load": label, "I_A": I, "R_each_mohm": R * 1e3,
                "drop_roundtrip_mV": 2 * I * R * 1e3, "joule_W": 2 * I * I * R})
    json.dump(out, open("electro_ir.json", "w"), indent=1)
    for c in out["cases"]:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()})
