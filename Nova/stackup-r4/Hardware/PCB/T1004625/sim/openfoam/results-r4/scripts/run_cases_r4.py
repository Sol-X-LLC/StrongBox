#!/usr/bin/env python3
"""R4 copy (with the design-sweep knobs of the earlier strap study). Build, run and post-process electroThermalFoam cases for T1004625. SIMULATION ONLY; nothing built or measured.
usage: run_cases.py board.json loads.json cases.json workdir outdir [case-name ...]
Needs OpenFOAM v2412 on PATH (blockMesh, electroThermalFoam), numpy, PIL. thermal-mech/ on PYTHONPATH for ratings_board."""
import hashlib, json, os, re, shutil, subprocess, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import etlib as et

HERE = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(sys.argv[1])); LOADS = json.load(open(sys.argv[2])); CFG = json.load(open(sys.argv[3]))
WORK, OUT = sys.argv[4], sys.argv[5]; ONLY = sys.argv[6:]
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
assert LOADS["board_sha256"] == B["sha256"]
F = B["footprints"]; REF = {f["ref"]: f for f in F}
try:
    from ratings_board import rating
except Exception:
    rating = None
is_hub = lambda f: "CYUSB33" in f["value"].upper()
is_reg = lambda f: bool(re.search(r"AP632|TPS628", f["value"]))
H_PAD, H_BOSS = 1 / (1.6e-3 / 2.8 + 2e-4), 1 / 2e-4     # gap pad 1.6 mm @2.8 W/m/K + contact; boss contact 2e-4 m2K/W (ASSUMED, as thermal-mech)
PED, REG_PED, EPAD = 18.0, 10.0, 5.3
_cache = {}


def stack_of(name):
    if name == "board": return B["stack"]
    s = json.load(open(name))                     # shared/STACKUP.json schema t1004625-stackup/1 (solder mask not modelled)
    return [[l["name"], l["t_mm"], l.get("material", "")] for l in s["layers"] if l["type"] in ("copper", "prepreg", "core")]


def rows_hash(name):
    """sha256 of the stackup layer rows (definition in STACKUP-ROGERS.json rows_sha256_definition)."""
    if name == "board": return None
    s = json.load(open(name)); cu = lambda l: l["type"] == "copper"
    r = [[l["name"], l["type"], l["t_mm"], None if cu(l) else l.get("material"), None if cu(l) else l.get("er"), None if cu(l) else l.get("df")] for l in s["layers"]]
    return hashlib.sha256(json.dumps(r, separators=(",", ":")).encode()).hexdigest()


def kdiel(mat, table):
    for key, v in table.items():
        if key != "default" and key.lower() in (mat or "").lower(): return v
    return table["default"]


def grid(mesh, stackname):
    key = (json.dumps(mesh, sort_keys=True), stackname)
    if key not in _cache:
        G = et.Grid(B, stack_of(stackname), mesh["dx"], mesh["dxf"], mesh.get("half", 8.0), mesh.get("nz_diel", 1))
        cu = {l: G.frac(et.copper_mask(G, B, l)) for l in dict.fromkeys(G.kname) if l.endswith(".Cu")}
        _cache[key] = (G, cu, et.barrel_frac(G, B))
    return _cache[key]


def rect_of(f):
    if is_hub(f): return (f["x"] - EPAD / 2, f["y"] - EPAD / 2, f["x"] + EPAD / 2, f["y"] + EPAD / 2)
    xs = [p["x"] - p["ex"] for p in f["pads"]] + [p["x"] + p["ex"] for p in f["pads"]]
    ys = [p["y"] - p["ey"] for p in f["pads"]] + [p["y"] + p["ey"] for p in f["pads"]]
    return (min(xs), min(ys), max(xs), max(ys))


def side_k(G, f): return 0 if f["side"] == "F.Cu" else G.nz - 1


def pad_weights(G, ref, net):
    """Cell volume weights of a part's pads on a net (SMD: its copper layer; through-hole: every copper layer)."""
    w = np.zeros((G.nx, G.ny, G.nz)); f = REF[ref]
    for p in f["pads"]:
        if p["net"] != net or p["type"] == "np_thru_hole": continue
        a = G.rect_frac(p["x"] - p["ex"], p["y"] - p["ey"], p["x"] + p["ex"], p["y"] + p["ey"])
        ks = [k for k, n in enumerate(G.kname) if n.endswith(".Cu")] if p["type"] == "thru_hole" else [side_k(G, f)]
        for k in ks: w[:, :, k] = np.maximum(w[:, :, k], a)
    return w


def electric(G, case_dir, nets, kscale_unused=None):
    info = {}
    for net, d in nets.items():
        sxy = np.full((G.nx, G.ny, G.nz), et.SIG_MIN); sz = sxy.copy()
        for l in dict.fromkeys(G.kname):
            if not l.endswith(".Cu"): continue
            f = G.frac(et.copper_mask(G, B, l, net))
            for k in G.klayer(l): sxy[:, :, k] = np.maximum(f * et.SIG20, et.SIG_MIN); sz[:, :, k] = sxy[:, :, k]
        sz += (et.barrel_frac(G, B, net) * et.SIG20)[:, :, None]
        Is = np.zeros_like(sxy); masks = {}
        for ref, amp in d["loads"].items():
            w = pad_weights(G, ref, net) * G.vol
            if w.sum() == 0: raise SystemExit(f"no pad of {ref} on {net}")
            Is -= amp * w / w.sum() / G.vol; masks[ref] = w > 0
        gp = np.zeros_like(sxy)
        for ref in d["src"]:
            w = pad_weights(G, ref, net)
            if w.max() > 0: gp[w >= 0.5 * w.max()] = 1e4 * et.SIG20 / 1e-6
        assert gp.any(), (net, d["src"])
        n = net.replace("+", "p")
        for nm, dims, a in ((f"sigxy_{n}", et.DIMS["sig"], sxy), (f"sigz_{n}", et.DIMS["sig"], sz), (f"Isrc_{n}", et.DIMS["Isrc"], Is), (f"Gpin_{n}", et.DIMS["Gpin"], gp)):
            et.write_field(f"{case_dir}/0/{nm}", nm, dims, G.to_foam(a))
        info[net] = (n, masks)
    return info


def build_thermal(G, cu, barrel, c, heat, kt, extra_q=None):
    ks = c.get("kscale", 1.0)
    kxy = np.empty((G.nx, G.ny, G.nz)); kz = np.empty_like(kxy)
    for k, (name, mat) in enumerate(zip(G.kname, G.kmat)):
        if name.endswith(".Cu"):
            f = cu[name]; kd = kdiel(G.kmat[k + 1] if k + 1 < G.nz else G.kmat[k - 1], kt)   # resin fill between copper features
            kxy[:, :, k] = f * et.K_CU + (1 - f) * kd[0]; kz[:, :, k] = f * et.K_CU + (1 - f) * kd[1]
        else:
            kd = kdiel(mat, kt); kxy[:, :, k] = kd[0]; kz[:, :, k] = kd[1]
    kz += (barrel * et.K_CU)[:, :, None]
    if c.get("hub_via_cu_fill"):  # copper-filled barrels within 6 mm of a hub centre (fabrication option, same artwork)
        fill = np.zeros((G.nx, G.ny))
        for x, y, size, dr, n in B["vias"]:
            if any(abs(x - f["x"]) < 6 and abs(y - f["y"]) < 6 for f in F if is_hub(f)):
                w = G.rect_frac(x - dr / 2, y - dr / 2, x + dr / 2, y + dr / 2) * G.area
                fill += et.math.pi * ((dr / 2 - et.TP) * 1e-3) ** 2 * w / w.sum() / G.area
        kz += (np.minimum(fill, 1.0) * et.K_CU)[:, :, None]
    kxy *= ks; kz *= ks
    Q = np.zeros_like(kxy)
    def put(rect, P, k):
        w = G.rect_frac(*rect) * G.area
        if w.sum() == 0: raise SystemExit(f"source outside board {rect}")
        Q[:, :, k] += P * w / w.sum() / G.vol[:, :, k]
    for ref, P in heat.items(): put(rect_of(REF[ref]), P, side_k(G, REF[ref]))
    for s in c.get("extra_sources", []): put(s["rect"], s["W"], 0 if s.get("side", "F") == "F" else G.nz - 1)
    kb = G.nz - 1
    img = G.canvas(); d = et.ImageDraw.Draw(img); s = 1 / et.PX
    for hx, hy in B["holes"]:
        d.ellipse([(hx - et.R_PAD) * s, (hy - et.R_PAD) * s, (hx + et.R_PAD) * s, (hy + et.R_PAD) * s], fill=1)
    for hx, hy in B["holes"]:
        d.ellipse([(hx - et.R_HOLE) * s, (hy - et.R_HOLE) * s, (hx + et.R_HOLE) * s, (hy + et.R_HOLE) * s], fill=0)
    boss = G.frac(img) if c.get("bosses", True) else np.zeros((G.nx, G.ny))
    ped = np.zeros((G.nx, G.ny)); hped = np.zeros((G.nx, G.ny))
    if c.get("pedestals", True):
        for f in F:
            sz_ = c.get("hub_ped_mm", PED) if is_hub(f) else REG_PED if is_reg(f) else 0
            if not sz_: continue
            a_ = G.rect_frac(f["x"] - sz_ / 2, f["y"] - sz_ / 2, f["x"] + sz_ / 2, f["y"] + sz_ / 2)
            if is_hub(f): hped = np.maximum(hped, a_)
            else: ped = np.maximum(ped, a_)
    # hub pedestal and boss contact may be changed per case (design sweep); defaults are the baseline values
    h_hub = 1 / (c.get("hub_pad_t_mm", 1.6) * 1e-3 / c.get("hub_pad_k", 2.8) + c.get("hub_pad_r_contact", 2e-4))
    h_boss = 1 / c.get("boss_r", 1 / H_BOSS)
    for r in c.get("extra_pedestals", []): ped = np.maximum(ped, G.rect_frac(*r))
    grip = np.zeros((G.nx, G.ny))
    if c.get("h_grip", 0):
        for g in B["guides"]: grip = np.maximum(grip, G.rect_frac(*g))
    hped = np.clip(hped - boss, 0, 1); ped = np.clip(ped - boss - hped, 0, 1); grip = np.clip(grip - boss - ped - hped, 0, 1)
    G1 = np.zeros_like(kxy); G1[:, :, kb] = (boss * h_boss + ped * H_PAD + hped * h_hub + grip * c.get("h_grip", 0)) / G.dz[kb]
    free_b = np.clip(1 - boss - ped - hped - grip, 0, 1)
    if c.get("hub_top_R_KW"):     # top-side strap: package top -> plate, total junction-to-plate resistance per hub
        for f in F:
            if not is_hub(f): continue
            a_ = G.rect_frac(*rect_of(f)); G1[:, :, 0] += a_ / (c["hub_top_R_KW"] * (a_ * G.area).sum()) / G.dz[0]
    Rr = np.zeros_like(kxy); G2 = np.zeros_like(kxy)
    eps = c.get("eps_eff", 0.0); h = c.get("h_gas", 0.0)
    Rr[:, :, 0] = eps * et.SB / G.dz[0]; Rr[:, :, kb] += eps * et.SB * free_b / G.dz[kb]
    G2[:, :, 0] = h / G.dz[0]; G2[:, :, kb] += h * free_b / G.dz[kb]
    return dict(kxy=kxy, kz=kz, Q=Q, G1=G1, G2=G2, Rr=Rr), dict(boss_area_mm2=float((boss * G.area).sum() * 1e6), ped_area_mm2=float((ped * G.area).sum() * 1e6))


def foam(cmd, case_dir, log):
    t = time.time()
    with open(f"{case_dir}/{log}", "w") as f:
        r = subprocess.run(cmd, cwd=case_dir, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit(f"{cmd} failed, see {case_dir}/{log}")
    return time.time() - t


def run_case(name, c):
    mesh = CFG["meshes"][c.get("mesh", CFG["default_mesh"])]; stackname = c.get("stack", "board")
    G, cu, barrel = grid(mesh, stackname)
    mkey = re.sub(r"\W+", "_", c.get("mesh", CFG["default_mesh"]) + "_" + os.path.basename(stackname))
    cd = f"{WORK}/{mkey}"
    if not os.path.exists(f"{cd}/constant/polyMesh/points"):
        shutil.copytree(f"{HERE}/../../case-template", cd, dirs_exist_ok=True)
        open(f"{cd}/system/blockMeshDict", "w").write(G.blockmesh())
        tm = foam(["blockMesh"], cd, "log.blockMesh")
        print(f"  mesh {mkey}: {G.nx}x{G.ny}x{G.nz} = {G.nx*G.ny*G.nz} cells, blockMesh {tm:.0f}s", flush=True)
    shutil.rmtree(f"{cd}/0", ignore_errors=True); shutil.rmtree(f"{cd}/1", ignore_errors=True); os.makedirs(f"{cd}/0")
    L = LOADS["cases"][c["load"]]; heat = dict(L["heat"])
    for ref, P in c.get("heat_override", {}).items(): heat[ref] = P
    Tp = c["T_plate_C"] + 273.15
    fields, geo = build_thermal(G, cu, barrel, c, heat, {m: [v * c.get("kd_scale", 1.0) for v in kk] for m, kk in CFG["k_dielectric"].items()})
    nets, ninfo = {}, {}
    qj_from = c.get("joule_from")
    if qj_from:                               # reuse a solved Joule field, rescaled for copper temperature
        src = np.load(f"{OUT}/{qj_from}.npz"); sc = (1 + 0.00393 * (c["T_plate_C"] - 20)) / (1 + 0.00393 * (float(src["T_plate_C"]) - 20))
        assert src["Pj"].shape == fields["Q"].shape, "joule_from needs the same mesh"
        fields["Q"] = fields["Q"] + src["Pj"] * sc / G.vol
    elif c.get("electric", True):
        nets = {n: d for n, d in L["nets"].items() if sum(d["loads"].values()) >= CFG.get("net_min_A", 0.1)}
        ninfo = electric(G, cd, nets)
    for nm, a in fields.items(): et.write_field(f"{cd}/0/{nm}", nm, et.DIMS[nm], G.to_foam(a))
    et.write_field(f"{cd}/0/T", "T", et.DIMS["T"], Tp + 10.0)
    open(f"{cd}/constant/electroThermalDict", "w").write(
        "FoamFile { version 2.0; format ascii; class dictionary; object electroThermalDict; }\n"
        f"T1 {Tp:.4f};\nT2 {c.get('T_gas_C', c['T_plate_C']) + 273.15:.4f};\nTenc {c.get('T_enc_C', c['T_plate_C']) + 273.15:.4f};\n"
        f"alphaCu 0.00393;\nsigmaInPlaneArithmetic {'true' if c.get('sigma_arith', True) else 'false'};\nnOuter {2 if nets else 1};\nnRad 12;\nnets ({' '.join(v[0] for v in ninfo.values())});\n")
    ts = foam(["electroThermalFoam"], cd, "log.solver")
    log = open(f"{cd}/log.solver").read()
    en = [dict(zip(l.split()[3::2], map(float, l.split()[4::2]))) for l in log.splitlines() if l.startswith("ENERGY")][-1]
    netlines = {}
    for l in log.splitlines():
        if l.startswith("NET "):
            p = l.split(); netlines[p[1]] = dict(zip(p[4::2], map(float, p[5::2])))
    T = G.from_foam(et.read_field(f"{cd}/1/T")) - 273.15
    Pj = G.from_foam(et.read_field(f"{cd}/1/Qj")) * G.vol if nets else (np.load(f"{OUT}/{qj_from}.npz")["Pj"] * sc if qj_from else np.zeros_like(T))
    res = dict(case=name, joule_W_reused=round(float(Pj.sum()), 5) if qj_from else None, **{k: v for k, v in c.items() if k not in ("heat_override",)}, board_sha256=B["sha256"],
               cells=int(T.size), grid=[G.nx, G.ny, G.nz], rows_sha256=rows_hash(stackname), solver_s=round(ts, 1), energy=en, geometry=geo,
               T_max_C=round(float(T.max()), 2), T_min_C=round(float(T.min()), 2), laminate_max_C=round(float(T.max()), 2))
    drops = {}
    for net, (n, masks) in ninfo.items():
        V = G.from_foam(et.read_field(f"{cd}/1/V_{n}"))
        drops[net] = dict(current_A=round(sum(nets[net]["loads"].values()), 4), joule_mW=round(1e3 * netlines[n]["joule_W"], 3),
                          I_pin_A=round(netlines[n]["I_pin_A"], 4), drop_mV={r: round(1e3 * float(np.abs(V[m]).max()), 3) for r, m in masks.items()},
                          drop_mean_mV={r: round(1e3 * float(np.abs(V[m]).mean()), 3) for r, m in masks.items()})
    res["nets"] = drops
    parts = {}
    for f in F:
        if not f["pads"] or "MountingHole" in f["lib"] or "TestPoint" in f["lib"] or "Fiducial" in f["lib"]: continue
        w = G.rect_frac(*rect_of(f)) > 0
        if not w.any(): continue
        t = T[:, :, side_k(G, f)][w]
        parts[f["ref"]] = [round(float(t.max()), 2), round(float(t.mean()), 2)]
    res["part_board_T_C"] = parts
    hubs = [f["ref"] for f in F if is_hub(f)]
    res["hub_rise_max_K"] = round(max(parts[h][0] for h in hubs) - c["T_plate_C"], 2) if hubs else None
    res["hub_rise_mean_K"] = round(max(parts[h][1] for h in hubs) - c["T_plate_C"], 2) if hubs else None
    json.dump(res, open(f"{OUT}/{name}.json", "w"), indent=1)
    np.savez_compressed(f"{OUT}/{name}.npz", Ttop=T[:, :, 0].astype(np.float32), Tbot=T[:, :, -1].astype(np.float32), xe=G.xe, ye=G.ye,
                        Pj=Pj.astype(np.float32) if c.get("save_qj") else np.zeros(1), T_plate_C=c["T_plate_C"],
                        PjMap=Pj.sum(2).astype(np.float32), area=G.area)
    shutil.copy(f"{cd}/log.solver", f"{OUT}/{name}.log.solver")
    print(f"{name}: cells {T.size} solve {ts:.0f}s Q {en['Q_parts_W']:.3f}+{en['Q_joule_W']:.4f} W closure {en['closure']:.2e} "
          f"plate {en['out_plate_W']:.3f} rad {en['out_rad_W']:.3f} gas {en['out_gas_W']:.3f} hub rise {res['hub_rise_max_K']} K Tmax {res['T_max_C']} C", flush=True)
    return res


for name in (ONLY or list(CFG["cases"])):          # in the order asked for (anchors before the cases that reuse their Joule field)
    run_case(name, CFG["cases"][name])
