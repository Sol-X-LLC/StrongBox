#!/usr/bin/env python3
"""Unpowered -40..+125 C survival: transient lumped model, ratings screen, CTE strain. SIMULATION ONLY.
usage: survival.py board.kicad_pcb   (needs refit_enclosure.json) -> survival.json
Kept separate from the operating case (electrothermal.py): no board power here.
Tags: [A] assumed, [C] computed, [S] sourced (see SURVIVAL.md)."""
import json, math, sys
import numpy as np
import pcbread as pr
from ratings_board import rating

B = pr.read(sys.argv[1])
ENC = json.load(open("refit_enclosure.json")); assert ENC["board_sha256"] == B["sha256"]
SIGMA = 5.670e-8
T0 = 25.0                       # start / assembly temperature
HOT, COLD = 125.0, -40.0
DAY = 3600.0 * 24

# ---- heat capacity [J/K]
area_b = B["W"] * B["H"] * 1e-6
m_al = (ENC["base_mass_g"] + ENC["lid_mass_g"]) * 1e-3
m_board = area_b * B["thickness"] * 1e-3 * 2300          # [A] filled-laminate + copper average density
C = m_al * 896 + m_board * 900 + 0.06 * 900              # [A] 60 g of parts and hardware

# ---- conductances to the environment [W/K], unpowered
G_PAR = 0.084                   # MLI + G-10 spacers + Ti screws + 10 cables (DESIGN.md s3) [A]
G_STRAP = 0.35                  # strap, closed
G_SW_OFF = 0.0035               # heat switch OFF: ON/OFF 100:1 [A]; demonstrated range 20:1..130:1 [S]
STRAPS = {"strap_fixed": G_STRAP + G_PAR, "heat_switch_open": G_SW_OFF + G_PAR, "switch_open_improved_isolation": G_SW_OFF + 0.03}


def time_to(limit, G, T_env=HOT, C_=C, pcm_kg=0.0, t_melt=61.0, L=244e3):
    """seconds from T0 until the assembly crosses `limit`; PCM holds t_melt until latent heat is used."""
    going_up = T_env > T0
    if (going_up and T_env <= limit) or (not going_up and T_env >= limit): return math.inf
    tau_ = lambda a, b: C_ / G * math.log((T_env - a) / (T_env - b))
    if pcm_kg <= 0 or not (going_up and T0 < t_melt < limit): return tau_(T0, limit)
    Cp = C_ + pcm_kg * 2000                                        # [A] PCM sensible heat 2.0 kJ/kgK
    t1 = Cp / G * math.log((T_env - T0) / (T_env - t_melt))
    t2 = pcm_kg * L / (G * (T_env - t_melt))
    t3 = Cp / G * math.log((T_env - t_melt) / (T_env - limit))
    return t1 + t2 + t3


def integrate(G, t_end, T_env=HOT, A_rad=0.0, eps=0.78, q_abs=0.0, F_hot=0.0, T_surf=HOT, dt=20.0):
    """RK4 transient with an optional radiator (area A_rad) whose view is F_hot to a surface at T_surf,
    the rest to 3 K space; q_abs = absorbed solar W/m2. Returns (T_end, T_max)."""
    def f(T):
        K = T + 273.15
        q = G * (T_env - T)
        if A_rad:
            q += A_rad * (q_abs - eps * SIGMA * (K ** 4 - F_hot * (T_surf + 273.15) ** 4 - (1 - F_hot) * 3.0 ** 4))
        return q / C
    T, mx = T0, T0
    for _ in range(int(t_end / dt)):
        k1 = f(T); k2 = f(T + dt / 2 * k1); k3 = f(T + dt / 2 * k2); k4 = f(T + dt * k3)
        T += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4); mx = max(mx, T)
    return T, mx


def radiator_area(T_lim, G, T_env, eps, q_abs, F_hot, T_surf):
    """steady-state radiator area [m2] holding T_lim; None if the radiator cannot reject at all."""
    K = T_lim + 273.15
    net = eps * SIGMA * (K ** 4 - F_hot * (T_surf + 273.15) ** 4 - (1 - F_hot) * 81.0) - q_abs
    return G * (T_env - T_lim) / net if net > 0 else None


# ---- 1. steady state and time to limit
LIMITS = (50, 65, 70, 80, 85, 105, 125)
soak = {}
for name, G in STRAPS.items():
    soak[name] = dict(G_W_per_K=round(G, 4), tau_h=round(C / G / 3600, 2),
                      hours_from_25C_to={str(L_): (None if math.isinf(t := time_to(L_, G)) else round(t / 3600, 2)) for L_ in LIMITS})
    # transient cross-check of the closed form at 70 C
    t70 = time_to(70, G); T_chk, _ = integrate(G, t70, dt=t70 / 4000)
    assert abs(T_chk - 70) < 0.2, (name, T_chk)

# ---- 2. PCM: mass needed to stay <= limit for a duration (switch open)
pcm = {}
G = STRAPS["heat_switch_open"]
for limit in (70, 85):
    for hours in (6, 24, 14.77 * 24):
        lo, hi = 0.0, 1000.0
        for _ in range(60):
            m = (lo + hi) / 2
            t = time_to(limit, G, pcm_kg=m)
            lo, hi = (m, hi) if t < hours * 3600 else (lo, m)
        pcm[f"limit{limit}_{hours:g}h_kg"] = round(hi, 2)

# ---- 3. radiator (changes the assumed environment: a view to deep space exists)
rad = {}
G = STRAPS["heat_switch_open"]
CASES = dict(                                   # eps, absorbed solar W/m2, view factor to hot surface, surface C
    zenith_OSR_sunlit=(0.78, 0.10 * 1361, 0.0, HOT),        # [A] alpha 0.10 (aged silvered teflon / OSR)
    zenith_OSR_dusty=(0.78, 0.30 * 1361, 0.0, HOT),         # [A] dust-degraded alpha 0.30
    vertical_sees_half_hot=(0.78, 0.10 * 1361 * 0.3, 0.5, HOT),
    all_surroundings_125C=(0.78, 0.0, 1.0, HOT),
)
for name, (eps, q, F, Ts) in CASES.items():
    out = {}
    for lim in (65, 70, 85):
        a = radiator_area(lim, G, HOT, eps, q, F, Ts)
        out[f"area_cm2_for_{lim}C"] = None if a is None else round(a * 1e4, 1)
    if out["area_cm2_for_70C"]:
        T_end, T_max = integrate(G, 3 * DAY, A_rad=out["area_cm2_for_70C"] * 1e-4, eps=eps, q_abs=q, F_hot=F, T_surf=Ts)
        out["sim_3day_T_end_C"], out["sim_3day_T_max_C"] = round(T_end, 1), round(T_max, 1)
    rad[name] = out
# the same radiator left open in the cold case (no louvre): where does it settle?
a = rad["zenith_OSR_sunlit"]["area_cm2_for_70C"] * 1e-4
rad["zenith_radiator_left_open_env_-40C_no_sun"] = round(integrate(G, 10 * DAY, T_env=COLD, A_rad=a, q_abs=0.0)[0], 1)

# ---- 4. cold side
cold = {}
for name, G in STRAPS.items():
    cold[name] = dict(hours_from_25C_to={str(L_): round(time_to(L_, G, T_env=COLD) / 3600, 2) for L_ in (0, -25, -30)},
                      steady_C=COLD,
                      keepalive_W_to_hold={str(s): round(G * (s - COLD), 2) for s in (-20, -25, -30)})
NIGHT_H = 14.77 * 24
night_Wh = {k: round(v["keepalive_W_to_hold"]["-20"] * NIGHT_H) for k, v in cold.items()}
heater = {"24V_W": round(24 ** 2 / 47, 1), "28V_W": round(28 ** 2 / 47, 1)}

# ---- 5. ratings screen of every footprint on the board (storage figure, else operating)
screen = {}
for f in B["footprints"]:
    lib = f["lib"]
    if any(k in lib for k in ("MountingHole", "TestPoint", "Fiducial")): continue
    r = rating(f)
    band, basis = (r["storage"], "storage") if r["storage"] else (r["op"], "operating (no storage figure)")
    fam = r["family"]
    if fam.startswith("MLCC"):                  # bom.csv: GCM/GRT automotive MLCC -55..+125
        band, basis, fam = (-55, 125), "operating per bom.csv MPN", "MLCC Murata GCM/GRT"
    if r["family"] == "unknown": band, basis = None, "UNVERIFIED"
    if f["ref"] in ("C101", "C201"): band, basis, fam = None, "no MPN (BOM gap)", "MLCC 1.5 uF 0402, no part number"
    k = (fam, tuple(band) if band else None, basis)
    screen.setdefault(k, []).append(f["ref"])
rows = [dict(family=k[0], band_C=k[1], basis=k[2], qty=len(v), refs=v[:6],
             hot_margin_K=None if not k[1] else k[1][1] - HOT, cold_margin_K=None if not k[1] else COLD - k[1][0])
        for k, v in screen.items()]
rows.sort(key=lambda r: (r["hot_margin_K"] is not None, r["hot_margin_K"] or 0))

# ---- 6. CTE strain -40..+125 (assembled at 25 C)
ALPHA = dict(al6061=23.6e-6, laminate_xy=14e-6, qfn_eff=10e-6, ceramic=7e-6)   # [A]/typical, ppm/K
holes = ENC["holes_cad"]
cx, cy = np.mean(holes, axis=0)
r_max = max(math.hypot(x - cx, y - cy) for x, y in holes)
span = max(math.dist(a_, b_) for a_ in holes for b_ in holes)
cte = dict(assumed_alpha_per_K=ALPHA, bolt_pattern_max_radius_mm=round(r_max, 1), max_hole_spacing_mm=round(span, 1))
for label, T in (("hot", HOT), ("cold", COLD)):
    d = (ALPHA["al6061"] - ALPHA["laminate_xy"]) * (T - T0) * r_max
    cte[f"{label}_boss_to_hole_radial_mm"] = round(d, 3)
cte["M3_clearance_radial_mm"] = 0.1            # [A] 3.2 mm hole, 3.0 mm screw


def coffin_manson(dalpha, dT, dnp_mm, h_mm, t_dwell_min=360.0, Tmean=(HOT + COLD) / 2):
    """Engelmaier leadless solder-joint estimate (SnPb constants; indicative only for SAC). Cycles to 50 % failure."""
    g = dalpha * dT * dnp_mm / h_mm
    c = -0.442 - 6e-4 * Tmean + 1.74e-2 * math.log(1 + 360 / t_dwell_min)
    return g, 0.5 * (g / (2 * 0.325)) ** (1 / c)


joints = {}
for name, da, dnp, h in (("hub QFN-88 10x10, corner", ALPHA["laminate_xy"] - ALPHA["qfn_eff"], 7.07, 0.06),
                         ("MLCC 0805", ALPHA["laminate_xy"] - ALPHA["ceramic"], 1.0, 0.05),
                         ("2016 crystal", ALPHA["laminate_xy"] - ALPHA["ceramic"], 1.28, 0.05)):
    g, N = coffin_manson(da, HOT - COLD, dnp, h)
    joints[name] = dict(shear_strain=round(g, 4), N50_cycles=int(N))
cte["solder_joints"] = joints
cte["hub_qfn_sensitivity"] = {f"dalpha{int(d*1e6)}ppm_standoff{int(h*1000)}um": int(coffin_manson(d, HOT - COLD, 7.07, h)[1])
                              for d in (3e-6, 4e-6, 7e-6) for h in (0.05, 0.075, 0.10)}
cte["hub_qfn_N50_conditioned_minus20_plus70"] = int(coffin_manson(4e-6, 90.0, 7.07, 0.06, Tmean=25.0)[1])
cte["lunar_day_night_cycles_per_year"] = round(365.25 / 29.53, 1)

res = dict(status="SIMULATION / CALCULATION ONLY; nothing built or measured", board_sha256=B["sha256"],
           heat_capacity_J_per_K=round(C), environment="unpowered; external and sink anywhere in -40..+125 C",
           hot_soak=soak, pcm_octacosane_61C=pcm, radiator=rad, cold_side=cold, lunar_night_keepalive_Wh_at_minus20C=night_Wh,
           heater_47ohm=heater, ratings_screen=rows, cte=cte)
json.dump(res, open("survival.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "ratings_screen"}, indent=1))
for r in rows: print(r["family"], r["band_C"], r["basis"], r["qty"], r["refs"][:3])
