#!/usr/bin/env python3
"""Edge-grip design (simulation/calculation only; nothing built). One grip per Cmts.User guide on the board:
a 6061 ledge post integral with the base under the edge, and a 17-7PH leaf clamp above it (toe, leaf along
the edge, root block, one M2.5 screw into a seat cut in the wall). PEEK pads on ledge and toe. d = distance
in from the board edge, z from the floor top. run: grips.py -> prints the calculated stiffness/stack sheet."""
import math, json
import cadquery as cq

G = dict(
    d0=0.75, d1=1.35,          # contact strip, in from the board edge (both pads)
    length=5.0,                # contact length along the edge
    pad=0.25,                  # unfilled PEEK film, ledge and toe
    leaf_t=0.8,                # 17-7PH CH900, thickness (z)
    beam_d=(-3.9, 0.1),        # leaf beam across the edge: stays outboard of the J10/J11 courtyards (d >= 0.19)
    leaf_L=12.5,               # free length: toe centre to the root block (single grips)
    root_len=5.0, root_t=2.5,  # root block along the edge, thickness
    seat_z=18.5,               # wall seat (top face of the pocket), above the port apertures (13.45)
    preload_N=25.0,            # leaf preload, set by a shim under the root block
    screw="M2 x 6, A286 or Ti, one per clamp, thread insert in 6061, vacuum-rated locking",
)
E_PEEK, E_AL, E_SS = 3600.0, 68900.0, 204000.0       # MPa
ALPHA = dict(al=23.6e-6, board_xy=16e-6, board_z=46e-6, peek=47e-6, ss=11.0e-6)   # 1/K, nominal handbook (ASSUMED)

def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))

def place(edge, s, L, W, a0, a1, d0, d1, z0, z1):
    """box spanning along-edge a0..a1 (relative to s) and depth d0..d1; CAD board frame, edge in KiCad letters."""
    a0, a1 = s + a0, s + a1
    if edge == "L": return box(d0, W - a1, z0, d1 - d0, a1 - a0, z1 - z0)
    if edge == "R": return box(L - d1, W - a1, z0, d1 - d0, a1 - a0, z1 - z0)
    if edge == "T": return box(a0, W - d1, z0, a1 - a0, d1 - d0, z1 - z0)
    return box(a0, d0, z0, a1 - a0, d1 - d0, z1 - z0)

def locate(rect, L, W):
    """KiCad guide rectangle -> (edge letter, along-edge centre in KiCad coords)."""
    x0, y0, x1, y1 = rect
    if x0 <= 0.01 and x1 - x0 < 2: return "L", (y0 + y1) / 2
    if x1 >= L - 0.01 and x1 - x0 < 2: return "R", (y0 + y1) / 2
    return ("T" if y0 <= 0.01 else "B"), (x0 + x1) / 2

def parts(edge, s, direction, L, W, zb, t, wall_gap=1.0, s2=None):
    """-> dict of solids: ledge (add to base), ledge_pad, toe_pad, clamp, screw; cut (wall seat pocket + tapped hole).
    Single grip: toe at s, leaf runs `direction` to a root block and screw. s2 given: one yoke clamping s and s2
    with the screw midway (where two neighbouring leaves have no room)."""
    g = G; hl = g["length"] / 2
    top = zb + t; sz = g["seat_z"]; out = -wall_gap                  # wall inner face at d = -wall_gap
    b0, b1 = g["beam_d"]; d_out = -(wall_gap + 3.4)                  # pocket depth; an outside boss keeps 1.6 mm of wall
    def P(a0, a1, d0, d1, z0, z1, at=None):
        return place(edge, s if at is None else at, L, W, min(a0, a1), max(a0, a1), d0, d1, z0, z1)
    toes = [s] if s2 is None else [s, s2]
    res = {}
    def add(k, v): res[k] = v if k not in res else res[k].union(v)
    for a in toes:
        add("ledge", P(-hl, hl, g["d0"], g["d1"], 3.6, zb - g["pad"], a).union(P(-hl, hl, out, g["d1"], 0, 3.6, a)))
        add("ledge_pad", P(-hl, hl, g["d0"], g["d1"], zb - g["pad"], zb, a))
        add("toe_pad", P(-hl, hl, g["d0"], g["d1"], top, top + g["pad"], a))
        add("clamp", P(-hl, hl, g["d0"], g["d1"], top + g["pad"], sz, a).union(P(-hl, hl, b0, g["d1"], sz, sz + g["leaf_t"], a)))
    if s2 is None:
        dd = direction
        r0, r1 = g["leaf_L"] * dd, (g["leaf_L"] + g["root_len"]) * dd
        beam = P(-hl * dd, r0, b0, b1, sz, sz + g["leaf_t"]); sa = (r0 + r1) / 2
        p0, p1 = -(hl + 0.3) * dd, r1 + 0.3 * dd
    else:
        m = (s2 - s) / 2
        r0, r1 = m - g["root_len"] / 2, m + g["root_len"] / 2
        beam = P(0, s2 - s, b0, b1, sz, sz + g["leaf_t"]); sa = m
        p0, p1 = -hl - 0.3, s2 - s + hl + 0.3
    res["clamp"] = res["clamp"].union(beam).union(P(r0, r1, b0, b1, sz, sz + g["root_t"]))
    sd = -(wall_gap + 1.5)
    def cyl(a, d, z0, z1, dia):
        bb = P(a - 0.001, a + 0.001, d - 0.001, d + 0.001, 0, 1).val().BoundingBox()
        return cq.Workplane("XY").circle(dia / 2).extrude(z1 - z0).translate(((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, z0))
    res["clamp"] = res["clamp"].cut(cyl(sa, sd, sz, sz + g["root_t"], 2.4))
    res["cut"] = P(p0, p1, d_out, out + 0.01, sz, 40.0).union(cyl(sa, sd, sz - 4.5, sz + 0.01, 1.6))
    res["boss"] = P(p0 - 1.0, p1 + 1.0, -(wall_gap + 5.0), -(wall_gap + 3.9), 13.5, 24.6)
    res["screw"] = cyl(sa, sd, sz + g["root_t"], sz + g["root_t"] + 2.0, 3.8)
    return res

def leaf_k(Lf, t=None):
    """toe stiffness of the leaf: beam bending in series with torsion (toe is offset from the beam centre line)."""
    t = t or G["leaf_t"]; b0, b1 = G["beam_d"]; w = b1 - b0
    e_off = (G["d0"] + G["d1"]) / 2 - (b0 + b1) / 2
    return 1 / (4 * Lf ** 3 / (E_SS * w * t ** 3) + e_off ** 2 * Lf / (E_SS / 2.6 * w * t ** 3 / 3))

def sheet():
    g = G; A = (g["d1"] - g["d0"]) * g["length"]
    k_leaf = leaf_k(g["leaf_L"])
    k_pad = E_PEEK * A / g["pad"]; k_fin = E_AL * A / (5.0 - g["pad"] - 3.6); k_toe = E_SS * A / (g["seat_z"] - 6.85)
    k_ledge = 1 / (1 / k_pad + 1 / k_fin)
    F = g["preload_N"]; defl = F / k_leaf
    stress = 6 * F * g["leaf_L"] / ((g["beam_d"][1] - g["beam_d"][0]) * g["leaf_t"] ** 2)
    k_yoke = leaf_k(8.0)                                   # 21 mm yoke, screw midway: 8 mm free each side
    buckle = math.pi ** 2 * E_SS * (g["length"] * (g["d1"] - g["d0"]) ** 3 / 12) / (4 * (g["seat_z"] - 6.85) ** 2)
    # z frame: wall seat above the floor minus everything stacked inside it
    per_K = (g["seat_z"] * ALPHA["al"] - ((5.0 - g["pad"]) * ALPHA["al"] + 2 * g["pad"] * ALPHA["peek"] + 1.6 * ALPHA["board_z"]
             + (g["seat_z"] - 6.85) * ALPHA["ss"]))
    tol = dict(board_thickness=0.16, pads=0.05, seat_height=0.05, clamp_toe=0.05, ledge_height=0.03)
    out = dict(k_yoke_toe_N_mm=round(k_yoke, 1), yoke_preload_deflection_mm=round(F / k_yoke, 3), contact_area_mm2=round(A, 2), contact_stress_MPa=round(F / A, 1), k_leaf_N_mm=round(k_leaf, 1), k_ledge_path_N_mm=round(k_ledge),
               k_toe_axial_N_mm=round(k_toe), preload_N=F, preload_deflection_mm=round(defl, 3), leaf_stress_MPa=round(stress),
               toe_buckling_N=round(buckle), thermal_gap_change_um_per_K=round(per_K * 1e3, 3),
               preload_change_cold_minus62K_N=round(-62 * per_K * k_leaf, 2), preload_change_hot_plus103K_N=round(103 * per_K * k_leaf, 2),
               tolerance_mm=tol, preload_spread_unshimmed_worst_N=round(sum(tol.values()) * k_leaf, 1),
               preload_spread_shimmed_0p05_N=round((0.05 + 0.03) * k_leaf, 1))
    # in-plane: wall (6061) moves against the board about the board centre
    for name, half in (("x_75mm", 75.0), ("y_70mm", 70.0)):
        for tag, dT in (("cold", -62), ("hot", 103)):
            out[f"wall_vs_board_{name}_{tag}_mm"] = round(half * (ALPHA["al"] - ALPHA["board_xy"]) * dT, 3)
    return out

if __name__ == "__main__":
    print(json.dumps(sheet(), indent=1))
