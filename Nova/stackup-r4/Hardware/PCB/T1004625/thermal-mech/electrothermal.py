#!/usr/bin/env python3
"""Electro-thermal model of the routed board in vacuum, derived from the .kicad_pcb, plus the plate
energy balance with OPERATING and SURVIVAL reported separately.
  1 DC network of every power net and GND (tracks, vias, zone fills) -> copper drop and Joule heat
  2 3D finite volume (thermal_fv) with per-cell copper from the same geometry, gap-pad pedestals under
    hubs/regulators, a boss at every mounting hole; no convection, no internal radiation (conservative)
  3 lumped plate balance to the cold-plate sink through a strap.
Simulation only. usage: electrothermal.py board.kicad_pcb  (needs refit_enclosure.json)"""
import collections, json, math, sys
import numpy as np, scipy.sparse as sp, pyamg
from matplotlib.path import Path
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.sparse.linalg import spsolve
import thermal_fv as fv, pcbread as pr

B = pr.read(sys.argv[1]); L, H, F = B["W"], B["H"], B["footprints"]
ENC = json.load(open("refit_enclosure.json")); assert ENC["board_sha256"] == B["sha256"]
CU = [s for s in B["stack"] if s[0].endswith(".Cu")]; LAYERS = [s[0] for s in CU]; THK = {s[0]: s[1] * 1e-3 for s in CU}
ZPOS, z = {}, 0.0
for n, t, _ in B["stack"]:
    ZPOS[n] = (z + t / 2) * 1e-3; z += t
RHO20, ALPHA, TP = 1.72e-8, 0.00393, 20e-6     # copper; TP = via plating, ASSUMED
ZDX = 0.5                                     # zone-fill grid for the DC network
JOIN = 1e6                                    # ideal join, excluded from Joule heat

# ---------------------------------------------------------------- load allocation (A at 5 V input)
CASES = dict(                     # hub W, camera A per port, VCONN A per port
    typical=dict(hub=0.644, cam=0.96 / 5, vconn=0.0),
    design=dict(hub=1.0, cam=0.98 / 5, vconn=0.02),
    bound=dict(hub=1.58, cam=0.90, vconn=0.02))       # 1.58 W exceeds the BGA 1 W limit; 0.9 A = advertised port current
EFF, R_EFUSE, R_SW, R_CONTACT = 0.85, 0.030, 0.135, 0.030   # ASSUMED buck eff.; switch 135 mohm datasheet max (recalled)
P33, P12 = 0.286 * 3.3, 0.526 * 1.2                          # per-hub rail split (design-decisions e)

# ---------------------------------------------------------------- copper raster (shared)
def fill_mask(dx, layer, net=None):
    nx, ny = int(round(L / dx)), int(round(H / dx))
    m = np.zeros((nx, ny), bool)
    for zf in B["zones"]:
        if zf["layer"] != layer or (net is not None and zf["net"] != net): continue
        P = np.array(zf["pts"]); (x0, y0), (x1, y1) = P.min(0), P.max(0)
        i = np.arange(max(int(x0 / dx), 0), min(int(x1 / dx) + 1, nx)); j = np.arange(max(int(y0 / dx), 0), min(int(y1 / dx) + 1, ny))
        if not len(i) or not len(j): continue
        I, J = np.meshgrid(i, j, indexing="ij")
        inside = Path(P).contains_points(np.c_[(I.ravel() + .5) * dx, (J.ravel() + .5) * dx])
        m[I.ravel()[inside], J.ravel()[inside]] = True
    return m

# ---------------------------------------------------------------- DC network per net
def net_model(net, T):
    rho = RHO20 * (1 + ALPHA * (T - 20))
    ids, meta, R, W_ = {}, [], [], {}  # meta: (layer, x, y); W_: track link -> width mm
    def node(l, x, y, kind="t"):
        k = (l, round(x, 3), round(y, 3), kind)
        if k not in ids: ids[k] = len(meta); meta.append((l, x, y, kind))
        return ids[k]
    def link(a, b, g):
        if a != b: R.append((a, b, g))
    segs = [s for s in B["segments"] if s[6] == net]
    vias = [v for v in B["vias"] if v[4] == net]
    pads = [(f, p) for f in F for p in f["pads"] if p["net"] == net]
    pts = collections.defaultdict(list)
    for s in segs:
        pts[s[5]] += [(s[0], s[1]), (s[2], s[3])]
    for v in vias:
        for l in LAYERS: pts[l].append((v[0], v[1]))
    trees = {l: (np.array(p), cKDTree(np.array(p))) for l, p in pts.items()}
    for x0, y0, x1, y1, w, l, _ in segs:          # split each track at every same-net point on it
        P, tree = trees[l]; a, d = np.array((x0, y0)), np.array((x1 - x0, y1 - y0)); n2 = float(d @ d)
        cand = tree.query_ball_point(a + d / 2, math.sqrt(n2) / 2 + w / 2 + 1e-3)
        on = {0.0: (x0, y0), 1.0: (x1, y1)}
        for c in cand:
            t = float((P[c] - a) @ d / n2) if n2 else 0.0
            if 0 < t < 1 and np.linalg.norm(P[c] - a - t * d) <= w / 2: on[t] = tuple(P[c])
        ts = sorted(on)
        for t0, t1 in zip(ts, ts[1:]):
            ln = max(math.dist(on[t0], on[t1]), 1e-3) * 1e-3
            i, j = node(l, *on[t0]), node(l, *on[t1])
            link(i, j, w * 1e-3 * THK[l] / (rho * ln))
            if i != j: W_[len(R) - 1] = w
    zn = {}
    for l in LAYERS:
        m = fill_mask(ZDX, l, net)
        if not m.any(): continue
        idx = -np.ones(m.shape, int)
        for i, j in zip(*np.nonzero(m)): idx[i, j] = node(l, (i + .5) * ZDX, (j + .5) * ZDX, "z")
        g = THK[l] / rho
        for a, b in ((idx[:-1], idx[1:]), (idx[:, :-1], idx[:, 1:])):
            k = (a >= 0) & (b >= 0)
            R += [(int(p), int(q), g) for p, q in zip(a[k], b[k])]
        zi = np.nonzero(m); c = np.c_[(zi[0] + .5) * ZDX, (zi[1] + .5) * ZDX]
        zn[l] = (cKDTree(c), idx[zi])
    for v in vias:                                # barrel between the layers it actually touches
        here = [l for l in LAYERS if (l, round(v[0], 3), round(v[1], 3), "t") in ids
                or (l in zn and zn[l][0].query((v[0], v[1]))[0] <= v[2] / 2 + ZDX)
                or any(abs(p["x"] - v[0]) <= p["ex"] + .05 and abs(p["y"] - v[1]) <= p["ey"] + .05
                       and (l in p["layers"] or (p["type"] == "thru_hole" or "*.Cu" in p["layers"])) for _, p in pads)]
        area = math.pi * (v[3] * 1e-3 - TP) * TP
        ns = [node(l, v[0], v[1]) for l in here]
        for (a, la), (b, lb) in zip(zip(ns, here), zip(ns[1:], here[1:])):
            link(a, b, area / (rho * (ZPOS[lb] - ZPOS[la])))
    padnodes = []
    for f, p in pads:
        ls = LAYERS if p["type"] == "thru_hole" else [l for l in LAYERS if l in p["layers"]]
        if not ls: continue
        c = node(ls[0], p["x"], p["y"], f"p{f['ref']}.{p['num']}.{len(padnodes)}")
        padnodes.append((f, p, c))
        for l in ls:
            if l in trees:
                P, tree = trees[l]
                for k in tree.query_ball_point((p["x"], p["y"]), math.hypot(p["ex"], p["ey"])):
                    if abs(P[k][0] - p["x"]) <= p["ex"] + .05 and abs(P[k][1] - p["y"]) <= p["ey"] + .05:
                        key = (l, round(P[k][0], 3), round(P[k][1], 3), "t")
                        if key in ids: link(c, ids[key], JOIN)
    for n_, (f, p, c) in enumerate(padnodes):     # overlapping pad shapes of one part are one piece of copper
        for g_, q, d in padnodes[n_ + 1:]:
            if g_ is f and abs(p["x"] - q["x"]) <= p["ex"] + q["ex"] and abs(p["y"] - q["y"]) <= p["ey"] + q["ey"]:
                link(c, d, JOIN)
    for (l, x, y, kind), i in list(ids.items()):  # anything inside a same-net fill joins it
        if kind == "z" or l not in zn: continue
        d, k = zn[l][0].query((meta[i][1], meta[i][2]))
        if d <= ZDX * 1.5: link(i, int(zn[l][1][k]), JOIN)
    for f, p, c in padnodes:                      # pads that only meet a fill (thermal spokes)
        for l in (LAYERS if p["type"] == "thru_hole" else [l for l in LAYERS if l in p["layers"]]):
            if l in zn:
                d, k = zn[l][0].query((p["x"], p["y"]))
                if d <= max(p["ex"], p["ey"]) + 0.8: link(c, int(zn[l][1][k]), JOIN)
    return meta, R, padnodes, W_

def solve_net(net, T, src, sinks):
    """src: list of pad nodes held at 0 V; sinks: {node: A drawn}. Returns drops and Joule per node."""
    meta, R, _, W_ = MODEL[(net, T)]
    n = len(meta); a = np.array([r[0] for r in R]); b = np.array([r[1] for r in R]); g = np.array([r[2] for r in R])
    A = sp.csr_matrix((np.r_[-g, -g], (np.r_[a, b], np.r_[b, a])), (n, n))
    lab = connected_components(A, directed=False)[1]
    live = np.isin(lab, lab[src]); A = A + sp.diags(-np.asarray(A.sum(1)).ravel())
    open_ = [k for k in sinks if not live[k]]
    free = np.nonzero(live)[0]; free = np.setdiff1d(free, src)
    I = np.zeros(n)
    for k, amp in sinks.items():
        if live[k]: I[k] -= amp
    V = np.zeros(n)
    if len(free):
        V[free] = spsolve(A[free][:, free].tocsc(), I[free])
    keep = np.nonzero(live[a] & (g < JOIN))[0]
    q, worst = [], (0.0, 0.0, 0.0, None)          # q: (x, y, layer, W); worst: (A/mm, A, width, where)
    for k in keep:
        i, j = a[k], b[k]; dv = V[i] - V[j]; p = g[k] * dv * dv
        if p <= 0: continue
        (li, xi, yi, _), (lj, xj, yj, _) = meta[i], meta[j]
        n = max(int(math.dist((xi, yi), (xj, yj)) / 0.4), 1)
        for t in (np.arange(n) + 0.5) / n:
            q.append((xi + t * (xj - xi), yi + t * (yj - yi), li if t < 0.5 else lj, p / n))
        if k in W_ and math.dist((xi, yi), (xj, yj)) > 0.5:
            amp = abs(g[k] * dv)
            if amp / W_[k] > worst[0]: worst = (amp / W_[k], amp, W_[k], (li, round(xi, 1), round(yi, 1)))
    return V, q, open_, worst

# ---------------------------------------------------------------- power tree from the board
netparts = collections.defaultdict(set)
for f in F:
    for p in f["pads"]:
        if p["net"]: netparts[p["net"]].add(f["ref"])
REF = {f["ref"]: f for f in F}
def on(net, pred): return [REF[r] for r in sorted(netparts[net]) if pred(REF[r])]
is_l = lambda f: f["lib"].split(":")[-1].startswith("L_") and "0805" not in f["lib"]
is_fb = lambda f: (f["ref"] or "").startswith("FB")

SW_LIMIT = 0.455 if any("2553" in f["value"] for f in F) else 0.9   # TPS2553-Q1 with 64.9k: <=455 mA (parts order)
if any("25940" in f["value"] for f in F): R_EFUSE = 0.042            # TPS25940 typ (recalled)
QFN = any(pr.is_qfn_hub(f) for f in F)
THETA_JC = 1.62 if QFN else 12.0
HUB_SRC = 5.3 if QFN else 6.0                                      # EPAD / BGA body
CASES["bound"]["cam"] = SW_LIMIT
# Converted ports (HD3SS3212 + TUSB321AI). Supply figures are data-sheet maxima as recorded in
# sim/openfoam/results-r4-mux/README.md: switch 0.8 mA at 3.6 V (TI SLASE74F p6), controller 70 uA at 5.5 V (TI SLLSER2A p5).
# The share of the VCONN power that stays on the board is the same ASSUMED 50 % as for the HD3SS3220, now placed in the controller.
I_SW3212, P_SW3212 = 0.0008, 0.0008 * 3.6
I_CC321, P_CC321 = 0.00007, 0.00007 * 5.5
def tree_loads(c):
    """-> {net: (source refs, {load ref: A})} and per-part heat (W), all from netlist connectivity."""
    nets, heat = {}, collections.Counter()
    gnd = collections.Counter()
    hubs = {f["ref"][-1]: f for f in F if pr.is_hub(f)}
    rail5 = {}                                            # +5V_x -> amps through its eFuse
    ports = {}
    for net in netparts:
        j = [f for f in on(net, pr.is_usb)]; sw = on(net, pr.is_switch)
        if j and sw: ports[net] = (sw[0], j[0])
    for net, (sw, j) in ports.items():
        nets[net] = ([sw["ref"]], {j["ref"]: c["cam"]})
        heat[sw["ref"]] += c["cam"] ** 2 * R_SW; heat[j["ref"]] += c["cam"] ** 2 * R_CONTACT; gnd[j["ref"]] += c["cam"]
    rails = {}                                            # inductor output nets
    for net in netparts:
        ind = on(net, is_l); h = on(net, pr.is_hub); fb = on(net, is_fb)
        if ind and (h or fb):
            v = 3.3 if "3V3" in net else 1.2; pw = (P33 if v == 3.3 else P12) * c["hub"] / (P33 + P12)
            rails[net] = (ind[0], pw / v, pw)
            loads = {}
            direct = h[0]["ref"] if h else None
            via_fb = 0.25 if v == 3.3 else 0.35               # ASSUMED share of the rail behind the ferrite
            for f in fb: loads[f["ref"]] = pw / v * via_fb / len(fb)
            if direct: loads[direct] = pw / v - sum(loads.values())
            nets[net] = ([ind[0]["ref"]], loads)
            for f in fb:
                out = [p["net"] for p in f["pads"] if p["net"] != net]
                if out and on(out[0], pr.is_hub):
                    hr = on(out[0], pr.is_hub)[0]["ref"]; nets[out[0]] = ([f["ref"]], {hr: loads[f["ref"]]})
                    heat[f["ref"]] += loads[f["ref"]] ** 2 * 0.05
    for f in hubs.values():
        heat[f["ref"]] += c["hub"]; gnd[f["ref"]] += c["hub"] / 5 / EFF
    for f in F:                                            # HD3SS3212 on its 3.3 V rail (the rail power feeds the buck loss below)
        if not pr.is_ss_switch(f): continue
        net = [p["net"] for p in f["pads"] if "3V3" in p["net"]][0]
        assert net in rails, ("3.3 V rail of the switch not recognised", f["ref"], net)
        ind, amps, pw = rails[net]; rails[net] = (ind, amps + I_SW3212, pw + P_SW3212)
        nets[net][1][f["ref"]] = nets[net][1].get(f["ref"], 0.0) + I_SW3212; heat[f["ref"]] += P_SW3212
    buck_in = collections.Counter()
    for net, (ind, amps, pw) in rails.items():            # find the regulator behind each inductor
        sw_net = [p["net"] for p in ind["pads"] if p["net"] != net][0]
        reg = on(sw_net, pr.is_reg)[0]
        loss = pw * (1 / EFF - 1); heat[reg["ref"]] += 0.75 * loss; heat[ind["ref"]] += 0.25 * loss
        buck_in[reg["ref"]] += pw / EFF / 5.0
    total = 0.0
    for net in netparts:
        ef = on(net, pr.is_efuse); sws = on(net, pr.is_switch)
        regs = on(net, pr.is_reg)
        if net == "GND" or not (ef and (sws or regs)): continue
        loads = collections.Counter()
        for _, (sw, j) in ports.items():
            if sw in sws: loads[sw["ref"]] += c["cam"]
        for r in regs: loads[r["ref"]] += buck_in[r["ref"]]
        for m in on(net, pr.is_mux_ctl):
            loads[m["ref"]] += c["vconn"] + 0.003; heat[m["ref"]] += 0.015 + c["vconn"] * 5 * 0.5
        for m in on(net, pr.is_cc_ctl):                   # the VCONN path of a converted port runs through the controller
            loads[m["ref"]] += c["vconn"] + I_CC321; heat[m["ref"]] += P_CC321 + c["vconn"] * 5 * 0.5
        amps = sum(loads.values())
        nets[net] = ([ef[0]["ref"]], dict(loads)); rail5[net] = (ef[0], amps)
        heat[ef[0]["ref"]] += amps ** 2 * R_EFUSE; total += amps
    for f in F:                                            # bleed resistors and buffers
        ns = {p["net"] for p in f["pads"]}
        if f["value"].startswith("1.5k") and any(n in ports for n in ns): heat[f["ref"]] += 5.0 ** 2 / 1500
        if "LVC244" in f["value"]: heat[f["ref"]] += 0.02; gnd[f["ref"]] += 0.004
    inlet = None
    for net in netparts:
        efs = on(net, pr.is_efuse); con = on(net, pr.is_conn)
        if efs and con and not on(net, pr.is_switch) and "5V" in net:
            loads = {e["ref"]: sum(a for n, (ef, a) in rail5.items() if ef is e) for e in efs}
            inlet = (net, con[0]["ref"]); nets[net] = ([con[0]["ref"]], loads)
            heat[con[0]["ref"]] += (sum(loads.values()) / 2) ** 2 * R_CONTACT * 2
    assert inlet and ports and rails, ("power tree not recognised", inlet, len(ports), len(rails))
    s = total / sum(gnd.values())                          # ground return carries the input current
    nets["GND"] = ([inlet[1]], {k: v * s for k, v in gnd.items()})
    return nets, heat, total, inlet, ports, rail5

MODEL = {}
def electrical(case, T):
    c = CASES[case]; nets, heat, total, inlet, ports, rail5 = tree_loads(c)
    out, joule, opens = {}, [], []
    for net, (srcs, loads) in sorted(nets.items()):
        if (net, T) not in MODEL: MODEL[(net, T)] = net_model(net, T)
        meta, R, padnodes, _ = MODEL[(net, T)]
        bypart = collections.defaultdict(list)
        for f, p, i in padnodes: bypart[f["ref"]].append(i)
        src = [i for r in srcs for i in bypart[r]]
        sinks = collections.Counter()
        for r, amp in loads.items():
            for i in bypart[r]: sinks[i] += amp / len(bypart[r])
        if not src or not sinks:
            opens.append((net, "no pad")); continue
        V, q, open_, worst = solve_net(net, T, src, dict(sinks))
        opens += [(net, meta[i][3]) for i in open_]
        drop = {r: round(1e3 * max((abs(V[i]) for i in bypart[r]), default=0), 2) for r in loads}
        out[net] = dict(current_A=round(sum(loads.values()), 3), max_drop_mV=max(drop.values()), joule_mW=round(1e3 * sum(x[3] for x in q), 2),
                        worst_track=dict(A=round(float(worst[1]), 3), width_mm=worst[2], at=worst[3]) if worst[3] else None)
        joule += q
    port = {}
    for net, (sw, j) in sorted(ports.items()):
        r5 = [n for n, (ef, a) in rail5.items() if sw["ref"] in nets[n][1]][0]
        ef, amps = rail5[r5]
        drop = dict(inlet_copper=out[inlet[0]]["max_drop_mV"], efuse=round(1e3 * amps * R_EFUSE, 1),
                    rail_copper=out[r5]["max_drop_mV"], switch=round(1e3 * c["cam"] * R_SW, 1),
                    vbus_copper=out[net]["max_drop_mV"], ground=out["GND"]["max_drop_mV"],
                    contacts=round(1e3 * c["cam"] * R_CONTACT, 1))
        total_mV = sum(drop.values())
        port[j["ref"]] = dict(drops_mV=drop, total_mV=round(total_mV, 1), V_at_receptacle_from_5V15=round(5.15 - total_mV / 1e3, 3))
    return dict(case=case, T_cu_C=T, input_A=round(total, 3), nets=out, ports=port, open_pads=opens), heat, joule

# ---------------------------------------------------------------- thermal
PED, REG_PED, H_PAD, H_BOSS = 18.0, 10.0, 1 / (1.6e-3 / 2.8 + 2e-4), 1 / (2e-4)
FINE, BASE = 0.1, 1.0                          # copper raster; thermal cell away from the hubs, mm
FRAC_CACHE = {}
def copper_integral(layer):
    """Summed-area table of the layer's copper (zone fills + tracks) on a FINE raster."""
    if layer not in FRAC_CACHE:
        m = fill_mask(FINE, layer)
        for x0, y0, x1, y1, w, l, _ in B["segments"]:
            if l != layer: continue
            n = max(int(math.dist((x0, y0), (x1, y1)) / (FINE / 2)), 1); r = max(w / 2, FINE / 2)
            for t in np.linspace(0, 1, n + 1):
                cx, cy = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
                i0, i1 = max(int((cx - r) / FINE), 0), min(int((cx + r) / FINE) + 1, m.shape[0])
                j0, j1 = max(int((cy - r) / FINE), 0), min(int((cy + r) / FINE) + 1, m.shape[1])
                I, J = np.ogrid[i0:i1, j0:j1]
                m[i0:i1, j0:j1] |= np.hypot((I + .5) * FINE - cx, (J + .5) * FINE - cy) <= r
        for f in F:                                       # footprint pads are copper too (hub EPAD etc.)
            for p in f["pads"]:
                if p["type"] == "np_thru_hole" or not (layer in p["layers"] or "*.Cu" in p["layers"] or "F&B.Cu" in p["layers"] and layer in ("F.Cu", "B.Cu")): continue
                m[max(int((p["x"] - p["ex"]) / FINE), 0):int((p["x"] + p["ex"]) / FINE) + 1,
                  max(int((p["y"] - p["ey"]) / FINE), 0):int((p["y"] + p["ey"]) / FINE) + 1] = True
        sat = np.zeros((m.shape[0] + 1, m.shape[1] + 1))
        sat[1:, 1:] = m.cumsum(0, dtype=np.float64).cumsum(1)
        FRAC_CACHE[layer] = sat
    return FRAC_CACHE[layer]

def copper_fraction(xe, ye, layer):
    sat = copper_integral(layer)
    i = np.clip(np.rint(xe / FINE).astype(int), 0, sat.shape[0] - 1); j = np.clip(np.rint(ye / FINE).astype(int), 0, sat.shape[1] - 1)
    v = sat[np.ix_(i, j)]
    tot = v[1:, 1:] - v[:-1, 1:] - v[1:, :-1] + v[:-1, :-1]
    return np.clip(tot / np.maximum(np.outer(np.diff(i), np.diff(j)), 1), 0, 1)

def graded_axis(length, h_fine, centres):
    """Cell edges: h_fine within 7 mm of a hub centre, BASE elsewhere (edges snapped to 0.05 mm)."""
    cuts = {0.0, float(length)}
    for c in centres: cuts |= {max(round(c - 7, 1), 0.0), min(round(c + 7, 1), float(length))}
    cuts = sorted(cuts); out = [0.0]
    for a, b in zip(cuts, cuts[1:]):
        fine = any(abs((a + b) / 2 - c) < 7 for c in centres)
        n = max(int(math.ceil((b - a) / (h_fine if fine else BASE) - 1e-9)), 1)
        out += list(np.linspace(a, b, n + 1)[1:])
    return np.array(out)

DIEL_K = {"RO4003C": fv.K_RO4003C, "RO4450F": fv.K_RO4450F}
def thermal(case, heat, joule, kscale, dx=0.25, src_hub=None):
    src_hub = src_hub or HUB_SRC
    fv.STACK = [(n, t, "cu", 0.0) if n.endswith(".Cu") else (n, t, "bp" if "4450" in m else "ro", 0) for n, t, m in B["stack"]]
    fv.LX, fv.LY, fv.HOLES = L, H, B["holes"]
    hubs = [f for f in F if pr.is_hub(f)]
    fv.axis = lambda length, _dx: graded_axis(length, dx, [f["x" if length == L else "y"] for f in hubs])
    assert abs(L - H) > 1e-6
    b = fv.Board(dx=dx, nz_diel=1, kscale=kscale)
    ix = lambda x: min(max(int(np.searchsorted(b.xe, x, "right")) - 1, 0), b.shape[0] - 1)
    iy = lambda y: min(max(int(np.searchsorted(b.ye, y, "right")) - 1, 0), b.shape[1] - 1)
    cu_index = []
    for k, (n, t, m) in enumerate(B["stack"]):
        if n.endswith(".Cu"):
            f = copper_fraction(b.xe, b.ye, n); cu_index.append(k)
            kk = (f * fv.K_CU + (1 - f) * fv.K_RO4450F) * kscale
            b.Kx[:, :, k] = kk; b.Kz[:, :, k] = kk
    zk = {n: k for k, (n, t, m) in enumerate(B["stack"])}
    cnt = np.zeros(b.shape[:2])
    # board vias plus the plated thermal holes inside the hub footprints (barrel only, unfilled)
    epad = [(p["x"], p["y"], 0, p["drill"], "") for f in hubs for p in f["pads"] if p["type"] == "thru_hole" and 0 < p["drill"] <= 0.6]
    for x, y, size, drill, _ in B["vias"] + epad:
        i, j = ix(x), iy(y)
        cnt[i, j] += math.pi * (drill - TP * 1e3) * TP * 1e3       # mm2 barrel copper
    b.Kz += np.minimum(cnt / (b.area * 1e6), 0.5)[:, :, None] * fv.K_CU * kscale
    a = np.zeros(b.shape[:2])
    for f in F:
        s = PED if pr.is_hub(f) else REG_PED if pr.is_reg(f) else 0
        if s: a = np.maximum(a, fv.area_fraction(b.xe, b.ye, fv.rect(f["x"], f["y"], s)))
    h = (a * H_PAD + fv.area_fraction(b.xe, b.ye, fv.contact_mask("holes")) * H_BOSS) * b.active
    q3 = np.zeros(b.shape)
    def put_rect(x0, y0, x1, y1, P, k):
        cx = np.clip(np.minimum(b.xe[1:], x1) - np.maximum(b.xe[:-1], x0), 0, None)
        cy = np.clip(np.minimum(b.ye[1:], y1) - np.maximum(b.ye[:-1], y0), 0, None)
        w = np.outer(cx, cy) * b.active; q3[:, :, k] += P * w / w.sum()
    for ref, P in heat.items():
        f = REF[ref]
        k = 0 if f["side"] == "F.Cu" else b.shape[2] - 1
        if pr.is_hub(f):
            put_rect(f["x"] - src_hub / 2, f["y"] - src_hub / 2, f["x"] + src_hub / 2, f["y"] + src_hub / 2, P, k)
        else:
            xs = [p["x"] for p in f["pads"]]; ys = [p["y"] for p in f["pads"]]
            put_rect(min(xs) - .5, min(ys) - .5, max(xs) + .5, max(ys) + .5, P, k)
    for x, y, l, P in joule:
        i, j = ix(x), iy(y)
        if not b.active[i, j]: continue
        q3[i, j, zk[l]] += P
    M, idx, sink = b.assemble(h)
    rhs = np.zeros(M.shape[0]); m = idx >= 0; np.add.at(rhs, idx[m], q3[m])
    x, _ = fv.solve(M, rhs, ml=pyamg.smoothed_aggregation_solver(M), tol=1e-9)
    assert abs(float((sink[0] * x).sum()) / rhs.sum() - 1) < 1e-4
    T = fv.field(b, idx, x); Ts = fv.surface_T(b, T, q3[:, :, 0])
    def rise_at(ref, size):
        f = REF[ref]; return fv.hub_metrics(b, Ts, size, (f["x"], f["y"]))[0]
    parts = {r: round(rise_at(r, 3.0), 2) for r in REF
             if "MountingHole" not in REF[r]["lib"] and 1.5 < REF[r]["x"] < L - 1.5 and 1.5 < REF[r]["y"] < H - 1.5}
    hub_refs = [f["ref"] for f in F if pr.is_hub(f)]
    hub = max(rise_at(r, src_hub) for r in hub_refs)
    hub_mean = max(fv.hub_metrics(b, Ts, src_hub, (REF[r]["x"], REF[r]["y"]))[1] for r in hub_refs)
    mx = np.unravel_index(np.nanargmax(Ts), Ts.shape)
    return dict(case=case, kscale=kscale, dx=dx, hub_source_mm=src_hub, heat_W=round(float(rhs.sum()), 3),
                copper_joule_W=round(float(sum(j[3] for j in joule)), 4), hub_rise_K=round(hub, 2), hub_mean_rise_K=round(hub_mean, 2),
                TJ_rise_K=round(hub + CASES[case]["hub"] * THETA_JC, 2), theta_JC=THETA_JC,
                board_max_rise_K=round(float(np.nanmax(Ts)), 2), board_max_at_mm=[float(b.X[mx]), float(b.Y[mx])],
                part_rise_K=parts)

res = dict(board_sha256=B["sha256"], status="SIMULATION; nothing built or measured", vacuum="conduction only",
           hub_footprint_thermal_holes={f["ref"]: sum(p["type"] == "thru_hole" and 0 < p["drill"] <= 0.6 for p in f["pads"]) for f in F if pr.is_hub(f)},
           electrical=[], thermal=[])
HEAT = {}
for case in CASES:
    for T in (25, 100):
        e_, heat, joule = electrical(case, T); res["electrical"].append(e_)
        print(case, T, "input", e_["input_A"], "open", e_["open_pads"][:8], {n: (v["max_drop_mV"], v["joule_mW"]) for n, v in e_["nets"].items() if n in ("GND",)},
              "Vport min", min(p["V_at_receptacle_from_5V15"] for p in e_["ports"].values()), flush=True)
    HEAT[case] = (heat, joule)                              # 100 C copper drives the thermal cases
def run(*a, **k):
    r = thermal(a[0], *HEAT[a[0]], *a[1:], **k); res["thermal"].append(r)
    print({x: y for x, y in r.items() if x != "part_rise_K"}, flush=True)
    return r
for case in CASES:
    for ks in (0.5, 1.0): run(case, ks)
run("design", 0.5, src_hub=3.0)
for h_ in (0.5, 0.2, 0.15): run("design", 0.5, dx=h_)          # mesh study under the hubs

# ---------------------------------------------------------------- plate balance
SIG, G_S, MARGIN = 5.670e-8, 0.35, 10.0
def parasitics():
    A = ENC["envelope_area_m2"]
    d = dict(mli=0.03 * SIG * A * 4 * 310 ** 3, g10=4 * 0.3 * math.pi / 4 * (10e-3 ** 2 - 4.3e-3 ** 2) / 10e-3,
             ti_screws=4 * 6.7 * 8.8e-6 / 13e-3, usb_cables=8 * 390 * 3e-6 / 0.3,
             sync_gpio=390 * (6 * 0.6e-6 + 1.3e-6) / 0.3, power=390 * 4 * 0.82e-6 / 0.3)   # 4 x 18 AWG
    return {k: round(v, 4) for k, v in d.items()}
gp = parasitics(); Gp = sum(gp.values()); G = G_S + Gp
bal = dict(G_strap_W_K=G_S, G_parasitic_W_K=round(Gp, 4), parasitic_parts=gp, margin_K=MARGIN)
from ratings_board import rating
RT = {r: rating(f) for r, f in REF.items() if "MountingHole" not in f["lib"] and "TestPoint" not in f["lib"]}
oper = {}
for r in [r for r in res["thermal"] if r["dx"] == 0.25 and r["hub_source_mm"] == HUB_SRC]:
    rise = r["part_rise_K"]
    op = {k: RT[k]["op"][1] - v for k, v in rise.items() if k in RT and RT[k]["op"]}
    ref = min(op, key=op.get)
    lim = {f"part {ref} ({REF[ref]['value']}) rated {RT[ref]['op'][1]} C, local rise {rise[ref]} K": op[ref] - MARGIN,
           "hub TJ<=125": 125 - r["TJ_rise_K"] - MARGIN, "A-to-C cable end<=80": 80 - MARGIN,
           "hub cold plate <=70 (parts-decisions.md)": 70.0}
    who = min(lim, key=lim.get); tp = lim[who]; Q = r["heat_W"]
    oper[f"{r['case']} k x{r['kscale']}"] = dict(
        heat_W=Q, plate_max_C=round(tp, 1), plate_limit_by=who,
        sink_max_C_external_125=round(tp - (Q + Gp * (125 - tp)) / G_S, 1),
        sink_min_C_no_heater_external_m40=round(-20 - (Q - Gp * 20) / G_S, 1))
table = collections.defaultdict(list)
for r, rt in RT.items():
    table[(REF[r]["value"], rt["family"], str(rt["op"]), str(rt["storage"]), rt["source"])].append(r)
res["ratings"] = [dict(value=k[0], family=k[1], operating_C=k[2], storage_C=k[3], source=k[4], qty=len(v), refs=sorted(v)[:8]) for k, v in sorted(table.items())]
heaters = {}
dem = G * 30
Qt = oper["typical k x0.5"]["heat_W"]
for v in (24, 28):
    P = v * v / 47
    heaters[f"{v}V"] = dict(P_W=round(P, 1), sink_min_C_hubs_off=round(-10 - (P - Gp * 30) / G_S, 1),
                            sink_min_C_hubs_on=round(-10 - (P + Qt - Gp * 30) / G_S, 1))
C = (ENC["base_mass_g"] + ENC["lid_mass_g"] + 250) * 0.9
T_inf = -40 + (24 * 24 / 47) / G
bal["operating"] = dict(
    definition="board powered; external -40..+125; plate held inside a conditioned zone -20..plate_max by strap to sink",
    cases=oper, heater_47ohm=heaters, heater_demand_W_hubs_off_sink_and_external_m40=round(dem, 2),
    warmup_min_m40_to_m20_24V=round(C / G * math.log((T_inf + 40) / (T_inf + 20)) / 60, 1) if T_inf > -20 else None,
    heater_stuck_on_32V_plate_C=round((32 ** 2 / 47 + G_S * oper["typical k x0.5"]["sink_max_C_external_125"] + Gp * 125) / G, 1),
    external_m40_to_125_without_conditioning="NOT met: a part cannot be colder than sink/ambient without a heat pump")
# survival: unpowered
def t_to(T0, Tlim, Tinf, tau):
    return None if (Tinf - Tlim) <= 0 else round(tau * math.log((Tinf - T0) / (Tinf - Tlim)) / 3600, 2)
tau = C / G
bal["parts_below_125C_unpowered"] = sorted({f"{REF[r]['value']}: {'storage' if rt['storage'] else 'operating (no storage figure)'} max {(rt['storage'] or rt['op'])[1]} C"
                                          for r, rt in RT.items() if (rt["storage"] or rt["op"]) and (rt["storage"] or rt["op"])[1] < 125})
bal["parts_rating_unverified"] = sorted({REF[r]["value"] for r, rt in RT.items() if not rt["op"]})
bal["survival_unpowered"] = dict(
    definition="no power, no heater; sink and external each anywhere in -40..+125",
    equilibrium_plate_C={f"sink {s:+d} / ext {x:+d}": round((G_S * s + Gp * x) / G, 1)
                         for s, x in ((-40, -40), (25, 125), (70, 125), (125, 125))},
    max_sink_C_for_plate_80C_at_ext_125=round((80 * G - Gp * 125) / G_S, 1),
    max_sink_C_for_plate_85C_at_ext_125=round((85 * G - Gp * 125) / G_S, 1),
    tau_h=round(tau / 3600, 2), heat_capacity_J_K=round(C),
    hours_from_25C_to_85C_soak_sink_and_ext_125=t_to(25, 85, 125, tau),
    hours_from_25C_to_70C_soak_sink_and_ext_125=t_to(25, 70, 125, tau))
# the hub rise still climbs as the mesh under the hubs is refined, so state the plate limit at every mesh too
mesh = [r for r in res["thermal"] if r["case"] == "design" and r["kscale"] == 0.5 and r["hub_source_mm"] == HUB_SRC]
bal["mesh_study_design_k0.5"] = {f"{r['dx']} mm": dict(hub_max_rise_K=r["hub_rise_K"], hub_mean_rise_K=r["hub_mean_rise_K"],
                                                       plate_max_C=round(min(70.0, 85 - r["hub_rise_K"] - MARGIN), 1))
                                 for r in sorted(mesh, key=lambda r: -r["dx"])}
res["balance"] = bal
json.dump(res, open("refit_electrothermal.json", "w"), indent=1)
print(json.dumps(bal, indent=1))
