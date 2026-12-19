#!/usr/bin/env python3
"""Crater-altitude descent simulation for the StrongBox vision concept.

Mission model (Blaze, 2026-12-19):
  - Start: 100 km circular low lunar orbit (v_circ ~1634 m/s, ~118 min).
  - SpaceX performs the deorbit burn and delivers the descent trajectory.
    StrongBox does NOT deorbit itself. The delivered velocity-vs-altitude
    profile is therefore an INPUT parameter set here, with illustrative
    defaults (the real delivered state is not yet specified; Blaze:
    "assume they provide a burn that's somewhere between impact and
    straight vertical" -- hence the handoff sweep table in the output).
  - StrongBox's job: ignite two class O solid motors at the correct
    altitude so impact is ~100 mph (44.7 m/s). Class O total impulse is
    20,480-40,960 N.s per motor.
  - Altitude comes from crater apparent size: nadir camera renders a
    synthetic crater field with pinhole scaling (d_px = f_px * D / h),
    detector v1 (measure_craters.detect) measures craters, detections are
    matched to "catalogued" craters (D >= 2 km default, mimicking Robbins
    completeness ~1-2 km), altitude estimated via altitude.py median.
    Between catalog fixes the estimate is dead-reckoned with the delivered
    vertical-velocity profile; tau = d/d_dot is computed from crater
    growth (no catalog needed).
  - The required ignition altitude is SOLVED from the motor model
    (fixed thrust direction opposite ignition velocity, mass loss via
    Isp, gravity during burn, ballistic fall after burnout) so that
    impact speed = target. Sanity anchor: burnout at ~0 vertical
    velocity needs h = v^2/(2g) = 44.7^2/(2*1.62) ~= 617 m of fall.
  - Key output: impact velocity vs ignition-altitude error, plus a motor
    sufficiency check (required delta-v vs available, propellant mass,
    max vehicle mass). If the motors cannot do it, it says so.

Defaults are ILLUSTRATIVE, not requirements: delivered speed 800 m/s at
5 km, 45 deg flight-path angle, 70 kg vehicle, 24,000 N.s per motor,
7 s burn, Isp 220 s. Try --delivered-speed-ms 1650 for the pure
ballistic-deorbit case (no SpaceX braking) and watch the sufficiency
check fail at this mass.

Attitude (added 2026-12-19, --no-attitude disables): pitch-plane
rigid body, CO2 cold-gas PD control slewing the thrust axis opposite
the velocity vector before ignition and holding it through the burn
against thrust-line misalignment torque; CO2 consumption vs the 2.5 lb
bottle. Dec 13 design = four corner blocks x three nozzles = 12
thrusters (~1.9 N each, 1.1 N.m pitch/roll); Blaze said "four CO2
thrusters" -- config is parameterized and both interpretations are
reported. Attitude error rotates the thrust vector in the burn
integration, so impact velocity includes the attitude effect.

Landing sites (added 2026-12-19): --site {marius_hills,apollo11},
default marius_hills (planning baseline; Apollo 11 alternate; final
decision open). Site runs use a site-specific SMALL-crater catalog
(default D >= 200 m, the sub-Robbins regime the ignition trigger
needs; --site-catalog-min-m 0 or --no-site-catalog disables it for
the Robbins-only baseline). Catalog provenance: real Robbins subset
(--robbins-csv) and/or user LROC NAC small-crater CSV
(--site-catalog-csv) if provided; otherwise a clearly labeled
SYNTHETIC per-site catalog is generated (seeded; illustrative
density/terrain-relief parameters per site in sites.py -- Marius
Hills volcanic relief vs Apollo 11 flat mare). Synthetic catalogs
are written to catalogs/<site>_site_catalog.csv with a SYNTHETIC
header and per-row source tags; they are NOT real crater data.

Outputs (default ./sim_output_<site>/): descent.mp4, altitude.png,
log.csv, summary.json.

Example:
  .venv/bin/python simulate_descent.py --site marius_hills
  .venv/bin/python simulate_descent.py --site apollo11
  .venv/bin/python simulate_descent.py --no-site-catalog \
      --outdir sim_output   # Robbins-only baseline
  .venv/bin/python simulate_descent.py --delivered-speed-ms 1650 \
      --flight-path-angle-deg 4 --vehicle-mass-kg 45
"""
import argparse
import csv
import json
import math
import os
import statistics
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_craters import detect          # noqa: E402
from altitude import altitude_estimates, time_to_contact  # noqa: E402
import sites as site_catalogs               # noqa: E402

MU_KM3_S2 = 4902.8
R_MOON_KM = 1737.4
G_MOON = 1.62
G0 = 9.80665


# ------------------------------------------------------- delivered trajectory
def delivered_velocity(alt_m, args):
    """SpaceX-delivered state at altitude alt_m: (v_horiz, v_vert, speed).
    Speed varies with altitude by energy (flat-Moon approx) from the
    reference point; flight-path angle held constant. Illustrative
    profile -- replace with the real delivered ephemeris when known."""
    v2 = args.delivered_speed_ms ** 2 + 2 * G_MOON * (
        args.delivered_ref_alt_m - alt_m)
    speed = math.sqrt(max(v2, 1.0))
    fpa = math.radians(args.flight_path_angle_deg)
    return speed * math.cos(fpa), -speed * math.sin(fpa), speed


def build_trajectory(args):
    """Integrate the delivered profile from start altitude to end altitude.
    Returns states with t, alt_m, v_horiz_ms, v_vert_ms, speed_ms,
    ground_track_m."""
    states = []
    alt = args.start_altitude_km * 1000.0
    t = 0.0
    x = 0.0
    while alt > args.end_altitude_m:
        vh, vv, speed = delivered_velocity(alt, args)
        states.append({"t": t, "alt_m": alt, "v_horiz_ms": vh,
                       "v_vert_ms": vv, "speed_ms": speed,
                       "ground_track_m": x})
        # Step ~1.5% of altitude (min 2 m) for smooth sampling.
        dalt = max(2.0, 0.015 * alt)
        dt = dalt / abs(vv)
        alt -= dalt
        x += vh * dt
        t += dt
    vh, vv, speed = delivered_velocity(alt, args)
    states.append({"t": t, "alt_m": alt, "v_horiz_ms": vh,
                   "v_vert_ms": vv, "speed_ms": speed,
                   "ground_track_m": x})
    return states


def sample_by_altitude(traj, start_alt_m, end_alt_m, n_frames):
    targets = np.geomspace(start_alt_m, end_alt_m, n_frames)
    picked, j = [], 0
    for tgt in targets:
        while j < len(traj) - 1 and traj[j]["alt_m"] > tgt:
            j += 1
        if not picked or picked[-1] is not traj[j]:
            picked.append(traj[j])
    return picked


# ------------------------------------------------------------- motor model
def motor_numbers(args):
    total_impulse = args.motor_count * args.motor_impulse_ns
    propellant_kg = total_impulse / (args.isp_s * G0)
    m0 = args.vehicle_mass_kg
    mf = m0 - propellant_kg
    dv_avail = args.isp_s * G0 * math.log(m0 / mf) if mf > 0 else float("inf")
    thrust_n = total_impulse / args.burn_time_s
    return {"total_impulse_ns": total_impulse,
            "propellant_kg": propellant_kg,
            "propellant_per_motor_kg": propellant_kg / args.motor_count,
            "final_mass_kg": mf, "dv_avail_ms": dv_avail,
            "thrust_n": thrust_n,
            "initial_accel_ms2": thrust_n / m0}


def simulate_burn_impact(ign_alt_m, args, att_err0_rad=None,
                         att_rate0_rad_s=0.0):
    """Ignite at ign_alt_m on the delivered profile; nominal thrust
    direction opposite ignition velocity; gravity during burn; ballistic
    fall after burnout. Returns impact speed etc.

    If att_err0_rad is not None, pitch-plane attitude is integrated
    through the burn: thrust direction rotates with attitude error,
    solid-motor thrust-line misalignment applies a disturbance torque,
    and the CO2 controller fights it within its torque limit. With
    att_err0_rad=None the original perfect-attitude model is unchanged.
    """
    vh, vv, speed = delivered_velocity(ign_alt_m, args)
    direction = np.array([-vh / speed, -vv / speed])
    phi0 = math.atan2(direction[1], direction[0])
    total_impulse = args.motor_count * args.motor_impulse_ns
    thrust = total_impulse / args.burn_time_s
    mdot = thrust / (args.isp_s * G0)
    pos = np.array([0.0, ign_alt_m])
    vel = np.array([vh, vv])
    mass = args.vehicle_mass_kg
    dt = 0.02
    t = 0.0
    burnout = None
    att = None
    if att_err0_rad is not None:
        cfg = co2_config(args)
        att = {"err": att_err0_rad, "rate": att_rate0_rad_s,
               "cfg": cfg, "inertia": vehicle_inertia(args),
               "max_abs_err_rad": abs(att_err0_rad),
               "co2_kg": 0.0, "sat_steps": 0, "steps": 0,
               "delay": [0.0] * int(round(
                   args.co2_valve_latency_s / dt)),
               "hold_steps": 0, "last_torque": 0.0}
    while pos[1] > 0:
        if t < args.burn_time_s:
            if att is not None:
                phi = phi0 + att["err"]
                direction = np.array([math.cos(phi), math.sin(phi)])
            acc = thrust / mass * direction + np.array([0.0, -G_MOON])
            mass -= mdot * dt
            if att is not None:
                # Disturbance: thrust line offset from CG (worst-case
                # sign). 6857 N x 0.3 mm = 2.1 N.m > 1.1 N.m CO2
                # authority -- the Dec 13 design's ~0.3 mm limit.
                tau_dist = thrust * args.misalignment_mm / 1000.0
                tau_co2 = attitude_controller(att, dt)
                alpha = (tau_co2 + tau_dist) / att["inertia"]
                att["rate"] += alpha * dt
                att["err"] += att["rate"] * dt
                att["max_abs_err_rad"] = max(
                    att["max_abs_err_rad"], abs(att["err"]))
                att["co2_kg"] += co2_mass_flow(att["cfg"], tau_co2) * dt
                att["steps"] += 1
                if abs(tau_co2) >= 0.999 * att["cfg"]["torque_max_nm"]:
                    att["sat_steps"] += 1
        else:
            if burnout is None:
                burnout = {"alt_m": float(pos[1]),
                           "speed_ms": float(np.linalg.norm(vel)),
                           "v_vert_ms": float(vel[1])}
            acc = np.array([0.0, -G_MOON])
        vel = vel + acc * dt
        pos = pos + vel * dt
        t += dt
        if t > 3600:
            break
    result = {"impact_speed_ms": float(np.linalg.norm(vel)),
              "impact_v_vert_ms": float(vel[1]),
              "impact_v_horiz_ms": float(vel[0]),
              "burnout": burnout,
              "burn_completed": burnout is not None,
              "time_ignition_to_impact_s": t,
              "downrange_m": float(pos[0])}
    if att is not None:
        result["attitude_burn"] = {
            "err_at_ignition_deg": round(math.degrees(att_err0_rad), 3),
            "max_abs_err_deg": round(
                math.degrees(att["max_abs_err_rad"]), 3),
            "err_at_burnout_deg": round(math.degrees(att["err"]), 3),
            "rate_at_burnout_deg_s": round(
                math.degrees(att["rate"]), 3),
            "co2_used_burn_kg": round(att["co2_kg"], 4),
            "saturation_fraction": round(
                att["sat_steps"] / att["steps"], 3) if att["steps"] else 0,
            "misalignment_mm": args.misalignment_mm,
            "disturbance_torque_nm": round(
                thrust * args.misalignment_mm / 1000.0, 3),
            "co2_torque_max_nm": round(att["cfg"]["torque_max_nm"], 3),
        }
    return result


def solve_ignition_altitude(args):
    """Find ignition altitude giving target impact speed. Impact speed vs
    ignition altitude is U-shaped: too low and the burn cannot complete
    before ground impact; too high and gravity re-accelerates the vehicle
    after burnout. Scan for the minimum, then bisect the upper branch.
    Returns (alt or None, diagnostic dict)."""
    grid = np.geomspace(150.0, 30_000.0, 60)
    impacts = [simulate_burn_impact(h, args)["impact_speed_ms"]
               for h in grid]
    i_min = int(np.argmin(impacts))
    diag = {"min_impact_ms": round(float(impacts[i_min]), 1),
            "min_impact_at_alt_m": round(float(grid[i_min]), 0),
            "impact_at_30km_ms": round(float(impacts[-1]), 1)}
    if impacts[i_min] > args.target_impact_ms:
        diag["reason"] = ("minimum achievable impact "
                          f"{impacts[i_min]:.0f} m/s at ignition alt "
                          f"{grid[i_min]:.0f} m still exceeds target: "
                          "motors insufficient for delivered speed/mass "
                          "(or burn too long to complete low enough)")
        return None, diag
    if impacts[-1] < args.target_impact_ms:
        diag["reason"] = ("even igniting at 30 km, impact is below "
                          "target: motors oversized for delivered "
                          "speed/mass")
        return None, diag
    lo, hi = float(grid[i_min]), 30_000.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if simulate_burn_impact(mid, args)["impact_speed_ms"] \
                > args.target_impact_ms:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi), diag


def sufficiency(args, ign_alt_m):
    mn = motor_numbers(args)
    vh, vv, speed = delivered_velocity(ign_alt_m, args)
    gravity_loss = G_MOON * args.burn_time_s * math.sin(
        math.radians(args.flight_path_angle_deg))
    dv_required = speed - args.target_impact_ms + gravity_loss
    # Max vehicle mass whose available dv still meets dv_required
    # (propellant fixed by impulse/Isp).
    ratio = math.exp(dv_required / (args.isp_s * G0))
    prop = mn["propellant_kg"]
    max_mass = ratio * prop / (ratio - 1) if ratio > 1 else float("inf")
    return {**mn, "delivered_speed_at_ignition_ms": speed,
            "dv_required_ms": dv_required,
            "gravity_loss_ms": gravity_loss,
            "dv_margin_ms": mn["dv_avail_ms"] - dv_required,
            "sufficient": mn["dv_avail_ms"] >= dv_required,
            "max_vehicle_mass_kg": max_mass}


# ------------------------------------------- CO2 attitude control
# Pitch-plane rigid body. Control objective: thrust axis opposite the
# velocity vector at ignition (90-FPA deg from vertical; 45 deg in the
# default case), held through the burn. Dec 13 design on record: four
# corner blocks x three nozzles (up/down/tangential) = 12 thrusters,
# ~1.9 N each at 20 C, ~1.1 N.m pitch/roll, ~1.34 N.m yaw, one 2.5 lb
# bottle, normally-closed valves. Blaze 2026-12-19 said "four CO2 cold
# gas thrusters" -- blocks/nozzles/firing-count are parameters so both
# interpretations can be run; default = Dec 13 four-block design.
# Gravity-gradient torque at 100 km LLO for I~3 kg.m2 is ~1e-5 N.m:
# negligible, not modeled. Bottle thrust assumed constant (unregulated
# vapor feed will decay as bottle cools/depletes -- not modeled).

def co2_config(args, literal_four=False):
    """Torque authority from thruster geometry. Default arm 0.29 m with
    2 thrusters firing per axis reproduces the design's 1.1 N.m
    (2 x 1.9 N x 0.29 m). literal_four=True: only 4 thrusters total,
    1 firing per axis -> half the torque, no redundancy."""
    firing = 1 if literal_four else args.co2_thrusters_firing_per_axis
    torque = firing * args.co2_thrust_n * args.co2_moment_arm_m
    return {"blocks": args.co2_blocks,
            "nozzles_per_block": 1 if literal_four
            else args.co2_nozzles_per_block,
            "thrusters_total": args.co2_blocks * (
                1 if literal_four else args.co2_nozzles_per_block),
            "firing_per_axis": firing,
            "thrust_per_thruster_n": args.co2_thrust_n,
            "moment_arm_m": args.co2_moment_arm_m,
            "torque_max_nm": torque,
            "co2_isp_s": args.co2_isp_s,
            "bottle_kg": args.co2_bottle_kg,
            "interpretation": "literally 4 thrusters (1 firing/axis)"
            if literal_four else
            "Dec 13 design: 4 corner blocks x 3 nozzles = 12 thrusters"}


def vehicle_inertia(args):
    """Pitch inertia: explicit parameter, else solid-cube estimate
    I = (1/6) m a^2 (70 kg, 0.5 m -> 2.9 kg.m2). Two class O motors
    are long; real I may be several x this -- slew time scales as
    sqrt(I), hold capability (torque balance) does not depend on I."""
    if args.inertia_kg_m2 > 0:
        return args.inertia_kg_m2
    return args.vehicle_mass_kg * args.vehicle_size_m ** 2 / 6.0


def co2_mass_flow(cfg, torque_nm):
    """kg/s for a commanded torque: firing thrusters throttle by duty
    cycle (pulse-width), mdot = F/(Isp*g0) at full thrust."""
    frac = min(1.0, abs(torque_nm) / cfg["torque_max_nm"]) \
        if cfg["torque_max_nm"] > 0 else 0.0
    full = cfg["firing_per_axis"] * cfg["thrust_per_thruster_n"] \
        / (cfg["co2_isp_s"] * G0)
    return frac * full


def attitude_controller(att, dt):
    """PD controller, torque-clamped, with deadband, valve latency
    (command delay line) and minimum on-time. att holds err (rad,
    thrust-axis angle minus target), rate, cfg, inertia. The gains are
    read from att['args']."""
    args = att["args"] if "args" in att else att_cfg_args[0]
    # Shortest-path error for control (state itself stays unwrapped so
    # tumble rotations remain visible in burn statistics).
    err = (att["err"] + math.pi) % (2 * math.pi) - math.pi
    rate = att["rate"]
    # Integral term: a pure PD controller has steady-state error
    # tau_dist/(I*wn^2) under constant misalignment torque -- 21 deg at
    # 0.1 mm with default gains. Integral action is what actually
    # holds attitude during the burn; anti-windup clamps its torque
    # contribution to the authority limit.
    att["integral"] = att.get("integral", 0.0) + err * dt
    wn, zeta = args.attitude_wn_rad_s, args.attitude_zeta
    ki = args.attitude_ki_factor * wn ** 3
    if ki > 0:
        i_max = att["cfg"]["torque_max_nm"] / (att["inertia"] * ki)
        att["integral"] = max(-i_max, min(i_max, att["integral"]))
    if abs(math.degrees(err)) < args.attitude_deadband_deg \
            and abs(math.degrees(rate)) < args.attitude_deadband_deg \
            and abs(att["inertia"] * ki * att["integral"]) \
            < 0.02 * att["cfg"]["torque_max_nm"]:
        tau_cmd = 0.0
    else:
        tau_cmd = att["inertia"] * (-wn ** 2 * err
                                    - 2 * zeta * wn * rate
                                    - ki * att["integral"])
        tau_cmd = max(-att["cfg"]["torque_max_nm"],
                      min(att["cfg"]["torque_max_nm"], tau_cmd))
    # Minimum on-time: once firing, hold the command briefly.
    if att["hold_steps"] > 0:
        att["hold_steps"] -= 1
        tau_cmd = att["last_torque"]
    elif tau_cmd != 0.0 and att["last_torque"] == 0.0:
        att["hold_steps"] = max(
            0, int(round(args.co2_min_on_time_s / dt)) - 1)
    att["last_torque"] = tau_cmd
    # Valve latency delay line.
    att["delay"].append(tau_cmd)
    return att["delay"].pop(0)


# attitude_controller needs args; burn integration builds att without it
# for brevity above, so run() stashes args here before any burn call.
att_cfg_args = [None]


def simulate_slew(args, err0_deg, rate0_deg_s, cfg=None, t_max=120.0):
    """Standalone slew-to-target from initial error/rate. Returns settle
    time (|err|<0.5 deg and |rate|<0.5 deg/s sustained 1 s), CO2 used,
    peak rate. Used for the initial-error sweep and config comparison."""
    cfg = cfg or co2_config(args)
    att_cfg_args[0] = args
    dt = 0.02
    att = {"err": math.radians(err0_deg),
           "rate": math.radians(rate0_deg_s), "cfg": cfg,
           "inertia": vehicle_inertia(args), "args": args,
           "delay": [0.0] * int(round(args.co2_valve_latency_s / dt)),
           "hold_steps": 0, "last_torque": 0.0}
    co2 = 0.0
    peak_rate = abs(att["rate"])
    settle_t = None
    quiet = 0.0
    t = 0.0
    while t < t_max:
        tau = attitude_controller(att, dt)
        att["rate"] += tau / att["inertia"] * dt
        att["err"] += att["rate"] * dt
        co2 += co2_mass_flow(cfg, tau) * dt
        peak_rate = max(peak_rate, abs(att["rate"]))
        if abs(math.degrees(att["err"])) < 0.5 \
                and abs(math.degrees(att["rate"])) < 0.5:
            quiet += dt
            if quiet >= 1.0:
                settle_t = t - 1.0
                break
        else:
            quiet = 0.0
        t += dt
    return {"initial_err_deg": err0_deg,
            "initial_rate_deg_s": rate0_deg_s,
            "settle_time_s": round(settle_t, 2)
            if settle_t is not None else None,
            "co2_used_kg": round(co2, 4),
            "peak_rate_deg_s": round(math.degrees(peak_rate), 2)}


def simulate_attitude_descent(args, traj):
    """Attitude from slew-start altitude to end of delivered profile.
    Before slew start the vehicle drifts at initial rate (camera nadir
    rendering in the main loop is unaffected -- see README caveat: a
    45 deg thrust-axis attitude tilts a body-fixed camera, so slew
    start timing vs imaging is a real design trade). Returns series of
    dicts sampled every step plus summary."""
    cfg = co2_config(args)
    att_cfg_args[0] = args
    dt = 0.02
    t_slew = next((s["t"] for s in traj
                   if s["alt_m"] <= args.attitude_slew_start_alt_m),
                  traj[-1]["t"])
    att = {"err": math.radians(args.initial_attitude_error_deg),
           "rate": math.radians(args.initial_rate_deg_s), "cfg": cfg,
           "inertia": vehicle_inertia(args), "args": args,
           "delay": [0.0] * int(round(args.co2_valve_latency_s / dt)),
           "hold_steps": 0, "last_torque": 0.0}
    series = []
    co2 = 0.0
    sat = steps = 0
    t = 0.0
    t_end = traj[-1]["t"]
    settle_t = None
    quiet = 0.0
    while t <= t_end:
        if t >= t_slew:
            tau = attitude_controller(att, dt)
            att["rate"] += tau / att["inertia"] * dt
            co2 += co2_mass_flow(cfg, tau) * dt
            steps += 1
            if abs(tau) >= 0.999 * cfg["torque_max_nm"]:
                sat += 1
            if settle_t is None:
                if abs(math.degrees(att["err"])) < 0.5 \
                        and abs(math.degrees(att["rate"])) < 0.5:
                    quiet += dt
                    if quiet >= 1.0:
                        settle_t = t - 1.0
                else:
                    quiet = 0.0
        else:
            # Initial error/rate are defined AT slew start (dispersion
            # delivered by SpaceX separation + coarse pointing), not
            # integrated from t=0.
            tau = 0.0
        if t >= t_slew:
            att["err"] += att["rate"] * dt
        series.append({"t": t, "err_deg": math.degrees(att["err"]),
                       "rate_deg_s": math.degrees(att["rate"]),
                       "torque_nm": tau, "co2_kg": co2})
        t += dt
    return {"series": series, "cfg": cfg, "t_slew_start_s": t_slew,
            "settle_time_s": settle_t,
            "slew_duration_s": (settle_t - t_slew)
            if settle_t is not None else None,
            "co2_pre_ignition_kg": co2,
            "saturation_fraction": sat / steps if steps else 0.0,
            "inertia_kg_m2": vehicle_inertia(args)}


def attitude_at(series, t):
    """Sample attitude series at time t (nearest step)."""
    if not series:
        return None
    i = min(len(series) - 1, max(0, int(round(t / 0.02))))
    return series[i]


def attitude_sweep(args, ign_alt_target):
    """Misalignment hold table + config comparison + initial errors."""
    thrust = args.motor_count * args.motor_impulse_ns / args.burn_time_s
    rows = []
    for mm in (0.0, 0.1, 0.3, 1.0, 3.0):
        saved = args.misalignment_mm
        args.misalignment_mm = mm
        burn = simulate_burn_impact(ign_alt_target, args,
                                    att_err0_rad=0.0)
        args.misalignment_mm = saved
        tau_dist = thrust * mm / 1000.0
        rows.append({
            "misalignment_mm": mm,
            "disturbance_torque_nm": round(tau_dist, 2),
            "co2_can_hold": tau_dist <= co2_config(args)["torque_max_nm"],
            "max_att_err_deg": burn["attitude_burn"]["max_abs_err_deg"],
            "impact_speed_ms": round(burn["impact_speed_ms"], 1),
            "co2_burn_g": round(
                burn["attitude_burn"]["co2_used_burn_kg"] * 1000, 1),
            "saturation_fraction":
                burn["attitude_burn"]["saturation_fraction"]})
    configs = []
    for literal in (False, True):
        cfg = co2_config(args, literal_four=literal)
        slew = simulate_slew(args, args.initial_attitude_error_deg,
                             args.initial_rate_deg_s, cfg=cfg)
        configs.append({
            "interpretation": cfg["interpretation"],
            "thrusters_total": cfg["thrusters_total"],
            "torque_max_nm": round(cfg["torque_max_nm"], 2),
            "max_holdable_misalignment_mm": round(
                cfg["torque_max_nm"] / thrust * 1000, 2),
            "slew_settle_s": slew["settle_time_s"],
            "slew_co2_g": round(slew["co2_used_kg"] * 1000, 1)})
    errors = [simulate_slew(args, e, args.initial_rate_deg_s)
              for e in (5.0, 20.0, 45.0, 90.0)]
    # Controller bandwidth sensitivity at the default misalignment:
    # torque authority alone does not hold attitude -- loop bandwidth
    # (sensor rate, latency, valve response) decides the transient.
    bandwidth = []
    saved_wn = args.attitude_wn_rad_s
    for wn in (0.8, 1.5, 2.5, 4.0):
        args.attitude_wn_rad_s = wn
        burn = simulate_burn_impact(ign_alt_target, args,
                                    att_err0_rad=0.0)
        bandwidth.append({
            "wn_rad_s": wn,
            "misalignment_mm": args.misalignment_mm,
            "max_att_err_deg": burn["attitude_burn"]["max_abs_err_deg"],
            "impact_speed_ms": round(burn["impact_speed_ms"], 1)})
    args.attitude_wn_rad_s = saved_wn
    return {"misalignment_table": rows, "config_comparison": configs,
            "initial_error_slews": errors,
            "bandwidth_sensitivity": bandwidth,
            "motor_thrust_n": round(thrust)}


# ------------------------------------------------------------- crater field
def generate_field(track_length_m, catalog_min_m, density_scale, rng,
                   site_catalog_min_m=0.0, site_rows=None,
                   site_density_scale=1.0):
    """Synthetic craters along the ground track. Catalogued D >=
    catalog_min_m with mild separation enforcement; uncatalogued small
    craters near the final segment. Density is enriched vs the real Moon
    (see README) and adjustable via density_scale.

    Site catalog: site_rows are unified catalog rows from
    sites.build_site_catalog (east/north offsets from the landing
    site, which sits at x=track_length_m, y=0). They are placed at
    their catalogued positions with catalogued diameters/elevations
    and flagged site_catalogued so the matcher can use them; the
    rendered field and the onboard catalog therefore agree, exactly
    as they would with a real LROC-derived catalog (matching still
    uses projected truth positions -- optimistic, see README)."""
    craters = []
    strip_len = track_length_m + 160_000.0
    strip_wid = 160_000.0
    n_cat = int(density_scale * site_density_scale
                * strip_len * strip_wid / 20_000.0 ** 2)
    placed = []
    attempts = 0
    while len(placed) < n_cat and attempts < n_cat * 30:
        attempts += 1
        u = rng.random()
        d = min(catalog_min_m * (1.0 - u) ** (-1.0 / 1.8), 25_000.0)
        x = float(rng.uniform(-80_000, strip_len))
        y = float(rng.uniform(-strip_wid / 2, strip_wid / 2))
        if any(math.hypot(x - p["x"], y - p["y"])
               < 0.85 * (d + p["diameter_m"]) / 2 for p in placed):
            continue
        placed.append({"id": f"C{len(placed)}", "x": x, "y": y,
                       "diameter_m": float(d), "catalogued": True})
    craters.extend(placed)
    # A few catalogued craters near the final approach (synthetic
    # placement) so the low-altitude regime is exercised at all.
    for k, (dx, dy, d) in enumerate([
            (-18_000, 3_000, 3_200), (-9_000, -2_500, 2_400),
            (-4_500, 1_800, 2_100), (-1_500, -900, 2_600),
            (2_000, 1_200, 3_800), (6_000, -3_500, 2_200)]):
        craters.append({"id": f"Csite{k}", "x": track_length_m + dx,
                        "y": float(dy), "diameter_m": float(d),
                        "catalogued": True})
    # Site small-crater catalog at catalogued positions.
    if site_rows:
        for i, r in enumerate(site_rows):
            if r["diameter_m"] >= catalog_min_m:
                continue  # Robbins layer already represented above
            craters.append({
                "id": f"SC{i}",
                "x": track_length_m + r["east_m"],
                "y": r["north_m"],
                "diameter_m": float(r["diameter_m"]),
                "catalogued": False, "site_catalogued": True,
                "elevation_m": float(r.get("elevation_m", 0.0)),
                "source": r.get("source", "site_catalog")})
    # Uncatalogued small craters (below the site-catalog floor when a
    # site catalog is in use, so catalog completeness is not silently
    # violated; otherwise the original sub-Robbins clutter).
    small_cap = (site_catalog_min_m * 0.95 if site_catalog_min_m > 0
                 else catalog_min_m * 0.95)
    n_small = int(2500 * density_scale * site_density_scale)
    for i in range(n_small):
        u = rng.random()
        d = min(60.0 * (1.0 - u) ** (-1.0 / 1.5), small_cap)
        craters.append({
            "id": f"S{i}",
            "x": float(rng.uniform(track_length_m - 60_000,
                                   track_length_m + 10_000)),
            "y": float(rng.uniform(-15_000, 15_000)),
            "diameter_m": float(d), "catalogued": False,
            "site_catalogued": bool(
                not site_rows and site_catalog_min_m > 0
                and d >= site_catalog_min_m)})
    return craters


def render_frame(state, craters, args, rng):
    alt = max(state["alt_m"], 50.0)
    cx_ground = state["ground_track_m"] + alt * math.tan(
        math.radians(args.tilt_deg))
    img = (120 + rng.normal(0, args.noise_sigma, (args.height, args.width))
           ).clip(0, 255).astype(np.uint8)
    visible = []
    for c in craters:
        # Terrain relief: a crater on elevated ground is closer than
        # the flat-plane altitude; the estimator does not know this,
        # which is exactly the Marius Hills relief error term.
        eff_alt = max(alt - c.get("elevation_m", 0.0), 50.0)
        px = args.width / 2 + args.focal_px * (c["x"] - cx_ground) / eff_alt
        py = args.height / 2 + args.focal_px * c["y"] / eff_alt
        d_px = args.focal_px * c["diameter_m"] / eff_alt
        if d_px < 3:
            continue
        if not (-d_px < px < args.width + d_px
                and -d_px < py < args.height + d_px):
            continue
        visible.append((c, px, py, d_px))
    visible.sort(key=lambda v: -v[3])
    projected = []
    for c, px, py, d_px in visible:
        r = max(1, int(round(d_px / 2)))
        centre = (int(round(px)), int(round(py)))
        if r >= 4:
            thick = max(1, int(d_px // 40))
            cv2.circle(img, centre, r, 85, -1)                    # bowl
            # Rim drawn INSIDE the true diameter so the outer edge is the
            # catalog rim (detector bias then comes from blur/CLAHE).
            rr = max(1, r - thick // 2)
            cv2.ellipse(img, centre, (rr, rr), 0, 200, 340, 185, thick)
            cv2.ellipse(img, centre, (rr, rr), 0, 20, 160, 60, thick)
        else:
            cv2.circle(img, centre, r, 80, -1)
        projected.append({**c, "px": px, "py": py, "d_px_true": d_px})
    img = cv2.GaussianBlur(img, (3, 3), 0)
    return img, projected


def match_detections(detections, projected, catalog_min_m):
    """Nearest-centre match to projected catalogued craters. In flight
    this is pattern matching against the pre-extracted local catalog;
    projected truth stands in for predicted positions (optimistic)."""
    catalog = [p for p in projected
               if (p["catalogued"] and p["diameter_m"] >= catalog_min_m)
               or p.get("site_catalogued")]
    matches, used = [], set()
    for det in detections:
        best, best_dist = None, None
        for p in catalog:
            if p["id"] in used:
                continue
            dist = math.hypot(det["x"] - p["px"], det["y"] - p["py"])
            # Diameter-consistency gate: a small uncatalogued crater near
            # a catalog position must not match it (in flight this is the
            # diameter-ratio pattern-match constraint).
            ratio = det["diameter_px"] / p["d_px_true"]
            if dist < max(12.0, 0.45 * p["d_px_true"]) \
                    and 0.55 < ratio < 1.7 \
                    and (best_dist is None or dist < best_dist):
                best, best_dist = p, dist
        if best is not None:
            used.add(best["id"])
            matches.append({"det": det, "crater": best,
                            "centre_err_px": best_dist})
    return matches



def handoff_sweep(args):
    """Delta-v / impulse needed across plausible SpaceX handoff states:
    cancel velocity to 44.7 m/s straight down. Impulse via simple
    mass*dv (conservative; rocket equation needs less propellant impulse
    for the same dv because mass drops during burn)."""
    cases = [(1600, 10), (1200, 30), (800, 45), (500, 60), (300, 75)]
    rows = []
    for speed, fpa_deg in cases:
        fpa = math.radians(fpa_deg)
        vh, vv = speed * math.cos(fpa), -speed * math.sin(fpa)
        dv = math.hypot(0 - vh, -args.target_impact_ms - vv)
        impulse = args.vehicle_mass_kg * dv
        pair_max = args.motor_count * 40960
        pair_min = args.motor_count * 20480
        if impulse > pair_max * 1.05:
            verdict = "two class O INSUFFICIENT"
        elif impulse > pair_max * 0.9:
            verdict = "top-end class O pair only (marginal)"
        elif impulse > pair_min:
            verdict = "feasible with mid/upper class O pair"
        else:
            verdict = "feasible with class O pair"
        rows.append({"handoff_speed_ms": speed, "fpa_deg": fpa_deg,
                     "dv_required_ms": round(dv),
                     "impulse_needed_kns_at_vehicle_mass":
                         round(impulse / 1000),
                     "thrust_axis_from_vertical_deg": 90 - fpa_deg,
                     "verdict": verdict})
    return rows


# ------------------------------------------------------------------- main
def resolve_site(args):
    """Resolve --site / site-catalog arguments into args.site_info,
    args.site_rows, args.site_catalog_provenance and a default outdir.

    Site catalog defaults ON at D >= 200 m for site runs (the whole
    point of a site catalog); --site-catalog-min-m 0 or
    --no-site-catalog gives the Robbins-only baseline."""
    info = dict(site_catalogs.SITES[args.site])
    args.site_info = {"key": args.site, **info}
    if args.site_catalog_min_m is None:
        args.site_catalog_min_m = 200.0
    args.site_rows = []
    args.site_catalog_provenance = None
    args.site_catalog_path = None
    if args.site_catalog_min_m > 0:
        rows, prov = site_catalogs.build_site_catalog(
            args.site, min_diameter_m=args.site_catalog_min_m,
            radius_km=args.site_catalog_radius_km, seed=args.seed,
            robbins_csv=args.robbins_csv,
            small_catalog_csv=args.site_catalog_csv,
            density_scale=args.site_density_scale)
        args.site_rows = rows
        args.site_catalog_provenance = prov
        catalog_dir = args.catalog_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "catalogs")
        args.site_catalog_path = os.path.join(
            catalog_dir, f"{args.site}_site_catalog.csv")
        site_catalogs.write_catalog_csv(args.site_catalog_path, rows,
                                        prov)
    if not args.outdir:
        base = os.path.dirname(os.path.abspath(__file__))
        args.outdir = os.path.join(
            base, f"sim_output_{args.site}"
            if args.site_catalog_min_m > 0 else "sim_output")
    return args


def run(args):
    att_cfg_args[0] = args
    resolve_site(args)
    rng = np.random.default_rng(args.seed
                                + args.site_info["seed_offset"])
    r_orbit_km = R_MOON_KM + args.start_altitude_km
    v_circ = math.sqrt(MU_KM3_S2 / r_orbit_km) * 1000
    period_min = 2 * math.pi * r_orbit_km * 1000 / v_circ / 60

    # Ignition altitude: user override or solved from motor model.
    solved_alt, solve_diag = solve_ignition_altitude(args)
    if args.ignition_altitude_m > 0:
        ign_alt_target = args.ignition_altitude_m
        ign_source = "user parameter"
    elif solved_alt is not None:
        ign_alt_target = solved_alt
        ign_source = "solved from motor model for target impact speed"
    else:
        ign_alt_target = 5000.0
        ign_source = ("fallback 5000 m (no altitude achieves target: "
                      + solve_diag.get("reason", "?") + ")")
    suff = sufficiency(args, ign_alt_target)
    nominal = simulate_burn_impact(ign_alt_target, args)

    traj = build_trajectory(args)
    track_length = traj[-1]["ground_track_m"]
    craters = generate_field(
        track_length, args.catalog_min_km * 1000,
        args.density_scale, rng, args.site_catalog_min_m,
        site_rows=args.site_rows,
        site_density_scale=(args.site_density_scale
                            if args.site_density_scale is not None
                            else args.site_info["density_scale"]))
    states = sample_by_altitude(traj, args.start_altitude_km * 1000,
                                args.end_altitude_m, args.frames)
    att_sim = simulate_attitude_descent(args, traj) if args.attitude \
        else None

    os.makedirs(args.outdir, exist_ok=True)
    rows, video_frames = [], []
    prev_matched = {}       # crater id -> (t, corrected diameter px)
    prev_detections = []    # (x, y, diameter px, t)
    est_alt_propagated = None
    prev_t = None
    last_catalog_fix = None
    ignition = None
    gated_fix_alt = None    # last innovation-gated fix (recovery check)
    gated_streak = 0

    for fi, st in enumerate(states):
        gray, projected = render_frame(st, craters, args, rng)
        detections = detect(gray, args.min_diameter_px,
                            args.max_diameter_px)
        matches = match_detections(detections, projected,
                                   args.catalog_min_km * 1000)

        est = est_raw = None
        if matches:
            tuples, tuples_raw = [], []
            for m in matches:
                off = math.degrees(math.atan2(
                    math.hypot(m["crater"]["px"] - args.width / 2,
                               m["crater"]["py"] - args.height / 2),
                    args.focal_px))
                tuples.append((m["crater"]["diameter_m"],
                               max(1.0, (m["det"]["diameter_px"]
                               - args.diameter_bias_px)
                               * args.calibration_factor), off))
                tuples_raw.append((m["crater"]["diameter_m"],
                                   m["det"]["diameter_px"], off))
            est = altitude_estimates(args.focal_px, tuples)
            if len(tuples) >= 3:
                keep = [tp for tp, a in zip(tuples, est["all_m"])
                        if abs(a - est["altitude_m"])
                        < 0.35 * est["altitude_m"]]
                if keep and len(keep) < len(tuples):
                    est = altitude_estimates(args.focal_px, keep)
            est_raw = altitude_estimates(args.focal_px, tuples_raw)
            last_catalog_fix = {"t_s": st["t"], "true_alt_m": st["alt_m"],
                                "est_alt_m": est["altitude_m"],
                                "n_matches": len(matches)}

        # Dead-reckoned estimate: reset on catalog fix, else propagate
        # with delivered vertical velocity at the estimated altitude.
        if est is not None:
            if est_alt_propagated is not None and prev_t is not None:
                # Propagate to now, then blend the fix in (complementary
                # filter) so one noisy single-crater fix cannot yank the
                # estimate -- and the ignition trigger -- around.
                _, vv_est, _ = delivered_velocity(
                    max(est_alt_propagated, 50.0), args)
                est_alt_propagated = max(10.0, est_alt_propagated
                                         + vv_est * (st["t"] - prev_t))
                # Innovation gate: reject fixes wildly inconsistent
                # with the propagated estimate (bad match protection),
                # but recover if consecutive gated fixes agree with
                # each other (propagated estimate was the wrong one).
                if abs(est["altitude_m"] / est_alt_propagated - 1) > 0.18:
                    if gated_fix_alt is not None and abs(
                            est["altitude_m"] / gated_fix_alt - 1) < 0.10:
                        gated_streak += 1
                    else:
                        gated_streak = 1
                    gated_fix_alt = est["altitude_m"]
                    w = 1.0 if gated_streak >= 3 else 0.0
                    if w == 1.0:
                        gated_streak = 0
                else:
                    gated_streak = 0
                    w = 1 - (1 - args.fix_weight) ** len(matches)
                est_alt_propagated = (
                    w * est["altitude_m"]
                    + (1 - w) * est_alt_propagated)
            else:
                est_alt_propagated = est["altitude_m"]
        elif est_alt_propagated is not None and prev_t is not None:
            _, vv_est, _ = delivered_velocity(
                max(est_alt_propagated, 50.0), args)
            est_alt_propagated = max(
                10.0, est_alt_propagated + vv_est * (st["t"] - prev_t))
        prev_t = st["t"]

        # Tau from matched-crater growth, plus unmatched-detection growth.
        taus = []
        for m in matches:
            cid = m["crater"]["id"]
            d_corr = max(1.0, (m["det"]["diameter_px"]
                               - args.diameter_bias_px)
                               * args.calibration_factor)
            if cid in prev_matched:
                t_prev, d_prev = prev_matched[cid]
                if st["t"] > t_prev and d_corr > d_prev:
                    taus.append(time_to_contact(
                        d_corr, (d_corr - d_prev) / (st["t"] - t_prev)))
            prev_matched[cid] = (st["t"], d_corr)
        if prev_detections:
            t_prev = prev_detections[0][3]
            dt = st["t"] - t_prev
            if dt > 0:
                for det in detections:
                    # Predict expansion about image centre is unknown
                    # without altitude; nearest-centre is the crude v1.
                    cand = min(prev_detections, key=lambda p: math.hypot(
                        det["x"] - p[0], det["y"] - p[1]), default=None)
                    if cand and math.hypot(det["x"] - cand[0],
                                           det["y"] - cand[1]) \
                            < 0.5 * det["diameter_px"] \
                            and det["diameter_px"] > cand[2]:
                        taus.append(time_to_contact(
                            det["diameter_px"],
                            (det["diameter_px"] - cand[2]) / dt))
        tau = statistics.median(taus) if taus else None
        tau_truth = (st["alt_m"] / abs(st["v_vert_ms"])
                     if st["v_vert_ms"] < -1 else None)
        prev_detections = [(d["x"], d["y"], d["diameter_px"], st["t"])
                           for d in detections]

        err_pct = ((est["altitude_m"] - st["alt_m"]) / st["alt_m"] * 100
                   if est else None)
        prop_err_pct = ((est_alt_propagated - st["alt_m"])
                        / st["alt_m"] * 100
                        if est_alt_propagated is not None else None)

        # Ignition trigger on the propagated estimate, interpolated
        # between frames for sub-frame timing.
        fired_now = False
        if ignition is None and est_alt_propagated is not None \
                and est_alt_propagated <= ign_alt_target \
                and rows:
            prev = rows[-1]
            # Fraction of the interval at which estimate crossed target.
            est_prev = prev["_est_prop_m"]
            frac = 0.0
            if est_prev is not None and est_prev > est_alt_propagated:
                frac = (est_prev - ign_alt_target) / \
                    (est_prev - est_alt_propagated)
                frac = min(max(frac, 0.0), 1.0)
            true_ign_alt = prev["true_alt_m"] + frac * (
                st["alt_m"] - prev["true_alt_m"])
            ign_t = prev["t_s"] + frac * (st["t"] - prev["t_s"])
            att_ign = attitude_at(att_sim["series"], ign_t) \
                if att_sim else None
            if att_ign is not None:
                burn = simulate_burn_impact(
                    true_ign_alt, args,
                    att_err0_rad=math.radians(att_ign["err_deg"]),
                    att_rate0_rad_s=math.radians(att_ign["rate_deg_s"]))
                # Perfect-attitude impact at same altitude, to isolate
                # the attitude contribution to impact velocity.
                burn_perfect = simulate_burn_impact(true_ign_alt, args)
            else:
                burn = simulate_burn_impact(true_ign_alt, args)
                burn_perfect = burn
            ignition = {
                "frame": fi, "t_s": ign_t,
                "target_alt_m": ign_alt_target,
                "true_alt_m": true_ign_alt,
                "err_m": true_ign_alt - ign_alt_target,
                "last_catalog_fix": last_catalog_fix,
                "attitude_at_ignition": (
                    {"err_deg": round(att_ign["err_deg"], 3),
                     "rate_deg_s": round(att_ign["rate_deg_s"], 3),
                     "co2_used_pre_ignition_kg": round(
                         att_ign["co2_kg"], 4),
                     "impact_speed_perfect_attitude_ms": round(
                         burn_perfect["impact_speed_ms"], 2),
                     "impact_speed_attitude_effect_ms": round(
                         burn["impact_speed_ms"]
                         - burn_perfect["impact_speed_ms"], 2)}
                    if att_ign is not None else None),
                **burn,
            }
            fired_now = True

        att_frame = attitude_at(att_sim["series"], st["t"]) \
            if att_sim else None
        rows.append({
            "site": args.site,
            "frame": fi, "t_s": round(st["t"], 2),
            "true_alt_m": round(st["alt_m"], 1),
            "est_alt_m": round(est["altitude_m"], 1) if est else "",
            "est_alt_raw_m": round(est_raw["altitude_m"], 1)
            if est_raw else "",
            "err_pct": round(err_pct, 2) if err_pct is not None else "",
            "est_prop_m": round(est_alt_propagated, 1)
            if est_alt_propagated is not None else "",
            "prop_err_pct": round(prop_err_pct, 2)
            if prop_err_pct is not None else "",
            "n_detections": len(detections), "n_matches": len(matches),
            "tau_s": round(tau, 1) if tau else "",
            "tau_truth_s": round(tau_truth, 1) if tau_truth else "",
            "v_horiz_ms": round(st["v_horiz_ms"], 1),
            "v_vert_ms": round(st["v_vert_ms"], 1),
            "speed_ms": round(st["speed_ms"], 1),
            "ground_track_km": round(st["ground_track_m"] / 1000, 1),
            "att_err_deg": round(att_frame["err_deg"], 2)
            if att_frame else "",
            "att_rate_deg_s": round(att_frame["rate_deg_s"], 2)
            if att_frame else "",
            "co2_used_g": round(att_frame["co2_kg"] * 1000, 1)
            if att_frame else "",
            "ignition": "FIRE" if fired_now else "",
            "_est_prop_m": est_alt_propagated,
        })

        # Annotated frame.
        vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        matched_dets = {id(m["det"]) for m in matches}
        for m in matches:
            det = m["det"]
            cv2.circle(vis, (int(det["x"]), int(det["y"])),
                       int(det["diameter_px"] / 2), (0, 255, 0), 2)
            cv2.putText(vis, f"{m['crater']['diameter_m']/1000:.1f}km",
                        (int(det["x"]) + 6, int(det["y"])),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
        for det in detections:
            if id(det) not in matched_dets:
                cv2.circle(vis, (int(det["x"]), int(det["y"])),
                           int(det["diameter_px"] / 2), (0, 180, 255), 1)
        hud = [
            f"{args.site_info['name']} "
            f"({args.site_info['lat']:.3f}N {args.site_info['lon']:.3f}E)"
            + (" [SYNTHETIC site catalog]"
               if args.site_catalog_provenance
               and args.site_catalog_provenance["synthetic"] else
               " [site catalog]" if args.site_rows else
               " [Robbins-only baseline]"),
            f"t={st['t']:.0f}s true alt {st['alt_m']/1000:7.2f} km",
            "est alt " + (f"{est_alt_propagated/1000:7.2f} km "
                          f"({prop_err_pct:+.1f}%) matches {len(matches)}"
                          + ("" if est else " [dead reckoning]")
                          if est_alt_propagated is not None
                          else "-- no fix yet --"),
            f"v_h {st['v_horiz_ms']:6.0f} v_v {st['v_vert_ms']:6.0f} m/s"
            + (f" tau {tau:.0f}s" if tau else "")
            + f"  ignite at {ign_alt_target:.0f} m",
        ]
        if att_frame is not None:
            hud.append(
                f"att err {att_frame['err_deg']:+.1f} deg "
                f"rate {att_frame['rate_deg_s']:+.1f} deg/s "
                f"CO2 {att_frame['co2_kg']*1000:.0f} g")
        if ignition is not None:
            hud.append("*** SOLID MOTORS FIRED ***")
        cv2.rectangle(vis, (0, 0), (args.width, 26 * len(hud) + 12),
                      (0, 0, 0), -1)
        for i, line in enumerate(hud):
            cv2.putText(vis, line, (12, 30 + 26 * i),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.72,
                        (0, 80, 255) if line.startswith("***")
                        else (0, 255, 255), 2)
        video_frames.append(cv2.resize(
            vis, (960, int(960 * args.height / args.width))))

    # ------------------------------------------------------------- outputs
    mp4_path = os.path.join(args.outdir, "descent.mp4")
    writer = cv2.VideoWriter(
        mp4_path, cv2.VideoWriter_fourcc(*"mp4v"), 8,
        (video_frames[0].shape[1], video_frames[0].shape[0]))
    for frame in video_frames:
        writer.write(frame)
    writer.release()

    csv_rows = [{k: v for k, v in r.items() if not k.startswith("_")}
                for r in rows]
    with open(os.path.join(args.outdir, "log.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    regimes = [(50_000, 1e9, ">50 km"), (20_000, 50_000, "20-50 km"),
               (5_000, 20_000, "5-20 km"), (1_000, 5_000, "1-5 km"),
               (0, 1_000, "<1 km")]
    regime_stats = {}
    for lo, hi, label in regimes:
        errs = [abs(r["err_pct"]) for r in rows
                if r["err_pct"] != "" and lo <= r["true_alt_m"] < hi]
        regime_stats[label] = {
            "frames": sum(1 for r in rows if lo <= r["true_alt_m"] < hi),
            "frames_with_catalog_estimate": len(errs),
            "median_abs_err_pct": round(statistics.median(errs), 2)
            if errs else None,
            "max_abs_err_pct": round(max(errs), 2) if errs else None,
        }
    viable = [r for r in rows if r["n_matches"] >= 3
              and r["err_pct"] != "" and abs(r["err_pct"]) < 10]
    viability_alt = max((r["true_alt_m"] for r in viable), default=None)
    matched_rows = [r for r in rows if r["n_matches"] >= 1]
    breakdown_alt = min((r["true_alt_m"] for r in matched_rows),
                        default=None)

    # Impact velocity vs ignition-altitude error sweep.
    sweep = {}
    for dh in (-1000, -500, -250, -100, 0, 100, 250, 500, 1000):
        h = ign_alt_target + dh
        if h > 50:
            sweep[f"{dh:+d} m"] = round(
                simulate_burn_impact(h, args)["impact_speed_ms"], 1)

    # Pure ballistic-deorbit scenario check (SpaceX deorbits, no braking):
    ballistic_args = argparse.Namespace(**vars(args))
    ballistic_args.delivered_speed_ms = 1650.0
    ballistic_args.flight_path_angle_deg = 4.0
    ballistic_suff = sufficiency(ballistic_args, ign_alt_target)

    # Attitude summary: slew, hold, CO2 budget.
    att_summary = None
    if att_sim is not None:
        sweep_att = attitude_sweep(args, ign_alt_target)
        cfg = att_sim["cfg"]
        co2_burn_kg = (ignition["attitude_burn"]["co2_used_burn_kg"]
                       if ignition and "attitude_burn" in ignition
                       else 0.0)
        co2_total = att_sim["co2_pre_ignition_kg"] + co2_burn_kg
        t_available = ((ignition["t_s"] - att_sim["t_slew_start_s"])
                       if ignition else None)
        att_summary = {
            "config": cfg,
            "inertia_kg_m2": round(att_sim["inertia_kg_m2"], 3),
            "inertia_assumption": (
                "explicit parameter" if args.inertia_kg_m2 > 0 else
                f"solid cube (1/6) m a^2, m={args.vehicle_mass_kg} kg, "
                f"a={args.vehicle_size_m} m (illustrative)"),
            "target_thrust_axis_from_vertical_deg":
                90 - args.flight_path_angle_deg,
            "initial_err_deg": args.initial_attitude_error_deg,
            "initial_rate_deg_s": args.initial_rate_deg_s,
            "slew_start_alt_m": args.attitude_slew_start_alt_m,
            "slew_start_t_s": round(att_sim["t_slew_start_s"], 1),
            "slew_settle_duration_s": (
                round(att_sim["slew_duration_s"], 2)
                if att_sim["slew_duration_s"] is not None else None),
            "time_slew_start_to_ignition_s": (
                round(t_available, 1) if t_available is not None
                else None),
            "slew_completed_before_ignition": (
                att_sim["settle_time_s"] is not None and ignition
                is not None
                and att_sim["settle_time_s"] < ignition["t_s"]),
            "attitude_at_ignition": ignition["attitude_at_ignition"]
            if ignition else None,
            "burn": ignition.get("attitude_burn") if ignition else None,
            "co2_pre_ignition_kg": round(
                att_sim["co2_pre_ignition_kg"], 4),
            "co2_burn_kg": co2_burn_kg,
            "co2_total_kg": round(co2_total, 4),
            "co2_bottle_kg": args.co2_bottle_kg,
            "co2_bottle_fraction_used": round(
                co2_total / args.co2_bottle_kg, 4),
            "co2_within_bottle": co2_total <= args.co2_bottle_kg,
            "saturation_fraction_pre_ignition": round(
                att_sim["saturation_fraction"], 3),
            "max_holdable_misalignment_mm": round(
                cfg["torque_max_nm"]
                / (args.motor_count * args.motor_impulse_ns
                   / args.burn_time_s) * 1000, 2),
            "sweep": sweep_att,
            "notes": "pitch-plane only; constant bottle thrust (no "
                     "pressure/temperature decay); gravity-gradient "
                     "torque ~1e-5 N.m neglected; camera rendering "
                     "stays nadir even though thrust-axis attitude "
                     "tilts a body-fixed camera (design trade)",
        }

    summary = {
        "parameters": {k: v for k, v in vars(args).items()
                       if k not in ("site_rows",)},
        "site": {
            **args.site_info,
            "site_catalog_min_m": args.site_catalog_min_m,
            "site_catalog_rows": len(args.site_rows),
            "site_catalog_path": args.site_catalog_path,
            "site_catalog_provenance": args.site_catalog_provenance,
        },
        "attitude_co2": att_summary,
        "orbit_context": {"start_altitude_km": args.start_altitude_km,
                          "v_circ_ms": round(v_circ, 1),
                          "period_min": round(period_min, 1),
                          "note": "SpaceX does deorbit; delivered profile "
                                  "is an illustrative input"},
        "ignition_altitude_target_m": round(ign_alt_target, 1),
        "ignition_altitude_source": ign_source,
        "solve_diagnostic": solve_diag,
        "nominal_burn": nominal,
        "motor_sufficiency": {k: (round(v, 2) if isinstance(v, float)
                                  else v) for k, v in suff.items()},
        "ballistic_deorbit_scenario_1650ms": {
            "dv_required_ms": round(ballistic_suff["dv_required_ms"], 1),
            "dv_avail_ms": round(ballistic_suff["dv_avail_ms"], 1),
            "sufficient": ballistic_suff["sufficient"],
            "max_vehicle_mass_kg": round(
                ballistic_suff["max_vehicle_mass_kg"], 1)},
        "impact_speed_vs_ignition_error_ms": sweep,
        "handoff_sweep": handoff_sweep(args),
        "thrust_alignment_note": (
            "solids must thrust opposite the velocity vector, not "
            "purely vertical: thrust axis is (90-FPA) deg from vertical "
            f"({90-args.flight_path_angle_deg:.0f} deg in default case); "
            "attitude alignment at ignition is critical and CO2 "
            "thrusters cannot counter solid-motor misalignment"),
        "regime_stats": regime_stats,
        "viability_altitude_m": viability_alt,
        "lowest_altitude_with_catalog_match_m": breakdown_alt,
        "ignition_event": ignition,
        "descent_time_s": round(traj[-1]["t"], 1),
        "ground_track_km": round(track_length / 1000, 1),
        "frames": len(rows),
    }
    with open(os.path.join(args.outdir, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2, default=str)

    make_plot(rows, args, ign_alt_target, ignition,
              os.path.join(args.outdir, "altitude.png"), att_sim)

    # ------------------------------------------------------------- console
    prov = args.site_catalog_provenance
    print(f"Site: {args.site_info['name']} "
          f"({args.site_info['lat']:.5f}N, {args.site_info['lon']:.5f}E) "
          f"-- {args.site_info['role']}; terrain: "
          f"{args.site_info['terrain']}.")
    if prov:
        print(f"Site catalog: D >= {args.site_catalog_min_m:.0f} m, "
              f"{len(args.site_rows)} rows within "
              f"{args.site_catalog_radius_km:.0f} km -> "
              f"{args.site_catalog_path}; layers "
              f"{ {k: v['rows'] for k, v in prov['layers'].items()} }"
              + ("; SYNTHETIC small-crater layer (not real data)"
                 if prov["synthetic"] else "; user-supplied catalog"))
    else:
        print("Site catalog: DISABLED (Robbins-only baseline, "
              f"D >= {args.catalog_min_km:.1f} km).")
    print(f"Orbit context: {args.start_altitude_km:.0f} km circular, "
          f"v_circ {v_circ:.0f} m/s, period {period_min:.0f} min. "
          f"SpaceX deorbits; delivered profile illustrative: "
          f"{args.delivered_speed_ms:.0f} m/s at "
          f"{args.delivered_ref_alt_m:.0f} m, FPA "
          f"{args.flight_path_angle_deg:.0f} deg.")
    print(f"Motors: {args.motor_count} x {args.motor_impulse_ns:.0f} N.s "
          f"class O, burn {args.burn_time_s:.0f} s, Isp {args.isp_s:.0f} s; "
          f"propellant {suff['propellant_per_motor_kg']:.1f} kg/motor "
          f"({suff['propellant_kg']:.1f} kg total); vehicle mass "
          f"{args.vehicle_mass_kg:.0f} kg (illustrative -- note two "
          f"motors' propellant alone vs the old 27 kg cube figure).")
    print(f"Delta-v: available {suff['dv_avail_ms']:.0f} m/s, required "
          f"~{suff['dv_required_ms']:.0f} m/s (delivered "
          f"{suff['delivered_speed_at_ignition_ms']:.0f} -> "
          f"{args.target_impact_ms:.1f} m/s + gravity loss "
          f"{suff['gravity_loss_ms']:.0f}); margin "
          f"{suff['dv_margin_ms']:+.0f} m/s -> "
          f"{'SUFFICIENT' if suff['sufficient'] else 'NOT ENOUGH'}; "
          f"max vehicle mass for this delivered speed "
          f"{suff['max_vehicle_mass_kg']:.0f} kg.")
    print(f"Ballistic-deorbit scenario (1650 m/s delivered, no braking): "
          f"required {ballistic_suff['dv_required_ms']:.0f} m/s vs "
          f"available {ballistic_suff['dv_avail_ms']:.0f} -> "
          f"{'sufficient' if ballistic_suff['sufficient'] else 'NOT ENOUGH'}"
          f" at {args.vehicle_mass_kg:.0f} kg; max mass "
          f"{ballistic_suff['max_vehicle_mass_kg']:.0f} kg.")
    print(f"Ignition altitude target {ign_alt_target:.0f} m "
          f"({ign_source}); nominal burnout "
          f"{nominal['burnout']['alt_m']:.0f} m at "
          f"{nominal['burnout']['speed_ms']:.0f} m/s, impact "
          f"{nominal['impact_speed_ms']:.1f} m/s "
          f"({nominal['impact_speed_ms']*2.237:.0f} mph).")
    print(f"Camera {args.width}x{args.height} f={args.focal_px:.0f} px "
          f"(equiv {args.focal_px*3840/args.width:.0f} px @3840, HFOV "
          f"{math.degrees(2*math.atan(args.width/2/args.focal_px)):.0f} deg)")
    for label, s in regime_stats.items():
        print(f"  {label:9s} frames {s['frames']:3d} catalog-est "
              f"{s['frames_with_catalog_estimate']:3d} median |err| "
              f"{s['median_abs_err_pct']} % max {s['max_abs_err_pct']} %")
    if viability_alt:
        print(f"Catalog matching viable (>=3 matches, <10% err) from "
              f"{viability_alt/1000:.1f} km in this run; lowest catalog "
              f"match {breakdown_alt:.0f} m -- below that, dead reckoning "
              f"+ tau only.")
    if ignition:
        fix = ignition["last_catalog_fix"]
        print(f"IGNITION EVENT: fired at true alt "
              f"{ignition['true_alt_m']:.0f} m (target "
              f"{ign_alt_target:.0f}, err {ignition['err_m']:+.0f} m), "
              f"impact {ignition['impact_speed_ms']:.1f} m/s "
              f"({ignition['impact_speed_ms']*2.237:.0f} mph). "
              + (f"Last catalog fix at true alt {fix['true_alt_m']:.0f} m "
                 f"({fix['n_matches']} matches), then dead reckoning."
                 if fix else "No catalog fix before ignition!"))
    else:
        print("IGNITION EVENT: never triggered -- check log.csv")
    print("Handoff sweep (dv to cancel to 44.7 m/s vertical; impulse "
          f"at {args.vehicle_mass_kg:.0f} kg, simple mass*dv):")
    for r in handoff_sweep(args):
        print(f"  {r['handoff_speed_ms']:4d} m/s @{r['fpa_deg']:2d} deg: "
              f"dv {r['dv_required_ms']:4d} m/s, impulse "
              f"{r['impulse_needed_kns_at_vehicle_mass']:3d} kN.s, thrust "
              f"axis {r['thrust_axis_from_vertical_deg']} deg from "
              f"vertical -- {r['verdict']}")
    print("Thrust alignment: solids must thrust opposite velocity, not "
          f"purely vertical ({90-args.flight_path_angle_deg:.0f} deg from "
          "vertical in this case); CO2 thrusters cannot counter "
          "misalignment.")
    print("Impact speed vs ignition-altitude error (m/s): "
          + ", ".join(f"{k}: {v}" for k, v in sweep.items()))
    if att_summary is not None:
        a = att_summary
        cfg = a["config"]
        print(f"CO2 attitude control: {cfg['interpretation']}; "
              f"{cfg['firing_per_axis']} firing/axis x "
              f"{cfg['thrust_per_thruster_n']} N x "
              f"{cfg['moment_arm_m']} m arm = "
              f"{cfg['torque_max_nm']:.2f} N.m pitch torque; inertia "
              f"{a['inertia_kg_m2']:.2f} kg.m2 ({a['inertia_assumption']});"
              f" target thrust axis "
              f"{a['target_thrust_axis_from_vertical_deg']:.0f} deg from "
              f"vertical.")
        print(f"  (a) slew: initial err {a['initial_err_deg']:.0f} deg "
              f"+ {a['initial_rate_deg_s']:.1f} deg/s, slew starts at "
              f"{a['slew_start_alt_m']:.0f} m alt (t="
              f"{a['slew_start_t_s']:.0f} s), settles in "
              f"{a['slew_settle_duration_s']} s; "
              f"{a['time_slew_start_to_ignition_s']} s available to "
              f"ignition -> "
              f"{'SLEW COMPLETES' if a['slew_completed_before_ignition'] else 'DOES NOT SETTLE'}"
              f"; attitude err at ignition "
              f"{a['attitude_at_ignition']['err_deg'] if a['attitude_at_ignition'] else '?'} deg.")
        if a["burn"]:
            b = a["burn"]
            print(f"  (b) burn hold: misalignment "
                  f"{b['misalignment_mm']} mm = "
                  f"{b['disturbance_torque_nm']:.2f} N.m disturbance vs "
                  f"{b['co2_torque_max_nm']:.2f} N.m CO2 (max holdable "
                  f"{a['max_holdable_misalignment_mm']} mm); max att err "
                  f"during burn {b['max_abs_err_deg']:.2f} deg, "
                  f"saturation {b['saturation_fraction']:.0%}; impact "
                  f"effect of attitude "
                  f"{a['attitude_at_ignition']['impact_speed_attitude_effect_ms']:+.2f} m/s "
                  f"vs perfect attitude at same ignition altitude.")
        print(f"  (c) CO2 budget: pre-ignition "
              f"{a['co2_pre_ignition_kg']*1000:.0f} g + burn "
              f"{a['co2_burn_kg']*1000:.0f} g = "
              f"{a['co2_total_kg']*1000:.0f} g of "
              f"{a['co2_bottle_kg']*1000:.0f} g bottle "
              f"({a['co2_bottle_fraction_used']:.1%}) -> "
              f"{'WITHIN BOTTLE' if a['co2_within_bottle'] else 'EXCEEDS BOTTLE'}"
              f" (Isp {cfg['co2_isp_s']:.0f} s assumed, constant thrust).")
        print("  Misalignment sweep (burn from solved ignition alt, "
              "zero initial att err):")
        for r in a["sweep"]["misalignment_table"]:
            print(f"    {r['misalignment_mm']:4.1f} mm: disturbance "
                  f"{r['disturbance_torque_nm']:5.2f} N.m, hold "
                  f"{'YES' if r['co2_can_hold'] else 'NO '}, max err "
                  f"{r['max_att_err_deg']:8.2f} deg, impact "
                  f"{r['impact_speed_ms']:.1f} m/s, CO2 burn "
                  f"{r['co2_burn_g']:.0f} g, sat "
                  f"{r['saturation_fraction']:.0%}")
        print("  Config comparison (user said 'four thrusters'; design "
              "on record is four blocks):")
        for r in a["sweep"]["config_comparison"]:
            print(f"    {r['interpretation']}: {r['thrusters_total']} "
                  f"thrusters, torque {r['torque_max_nm']:.2f} N.m, max "
                  f"holdable misalignment "
                  f"{r['max_holdable_misalignment_mm']} mm, slew settle "
                  f"{r['slew_settle_s']} s, slew CO2 "
                  f"{r['slew_co2_g']:.0f} g")
        print(f"  Controller bandwidth sensitivity at "
              f"{args.misalignment_mm} mm misalignment: " + ", ".join(
                  f"wn {r['wn_rad_s']} -> max err "
                  f"{r['max_att_err_deg']:.1f} deg, impact "
                  f"{r['impact_speed_ms']:.0f} m/s"
                  for r in a["sweep"]["bandwidth_sensitivity"]))
        print("  Initial-error slews: " + ", ".join(
            f"{r['initial_err_deg']:.0f} deg -> "
            f"{r['settle_time_s']} s/{r['co2_used_kg']*1000:.0f} g"
            for r in a["sweep"]["initial_error_slews"]))
    print(f"Outputs in {args.outdir}/: descent.mp4, altitude.png, "
          f"log.csv, summary.json")
    return summary


def make_plot(rows, args, ign_alt_target, ignition, path, att_sim=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = [r["t_s"] for r in rows]
    n_panels = 4 if att_sim is not None else 3
    fig, axes = plt.subplots(n_panels, 1, figsize=(11, 3 * n_panels),
                             sharex=True)
    axes[0].plot(t, [r["true_alt_m"] / 1000 for r in rows],
                 label="true altitude")
    axes[0].plot([r["t_s"] for r in rows if r["est_alt_m"] != ""],
                 [r["est_alt_m"] / 1000 for r in rows
                  if r["est_alt_m"] != ""], "o", ms=4,
                 label="catalog estimate")
    axes[0].plot([r["t_s"] for r in rows if r["est_prop_m"] != ""],
                 [r["est_prop_m"] / 1000 for r in rows
                  if r["est_prop_m"] != ""], "-", lw=1,
                 label="propagated estimate (dead reckoning)")
    axes[0].axhline(ign_alt_target / 1000, color="r", ls="--",
                    label=f"ignition altitude {ign_alt_target:.0f} m")
    axes[0].set_yscale("log")
    axes[0].set_ylabel("altitude (km, log)")
    axes[0].legend()
    axes[0].grid(True, which="both", alpha=0.3)
    axes[0].set_title(
        f"Crater-altitude ignition sim -- {args.site_info['name']} "
        f"({args.site_info['lat']:.3f}N {args.site_info['lon']:.3f}E)"
        + (" [SYNTHETIC site catalog]"
           if args.site_catalog_provenance
           and args.site_catalog_provenance["synthetic"] else "")
        + f"\nSpaceX-delivered profile "
        f"{args.delivered_speed_ms:.0f} m/s illustrative, "
        f"{args.motor_count}x{args.motor_impulse_ns:.0f} N.s class O")

    axes[1].plot([r["t_s"] for r in rows if r["err_pct"] != ""],
                 [r["err_pct"] for r in rows if r["err_pct"] != ""],
                 "o-", ms=3, label="catalog err %")
    axes[1].plot([r["t_s"] for r in rows if r["prop_err_pct"] != ""],
                 [r["prop_err_pct"] for r in rows
                  if r["prop_err_pct"] != ""], "-", lw=1,
                 label="propagated err %")
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set_ylabel("altitude error (%)")
    axes[1].set_ylim(-60, 35)
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    axes[2].plot(t, [r["v_horiz_ms"] for r in rows], label="horizontal")
    axes[2].plot(t, [r["v_vert_ms"] for r in rows], label="vertical")
    axes[2].plot(t, [r["speed_ms"] for r in rows], label="speed")
    axes[2].set_ylabel("delivered velocity (m/s)")
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    if att_sim is not None:
        ser = att_sim["series"]
        # Downsample the 50 Hz series for plotting.
        ser = ser[::10]
        axes[3].plot([s["t"] for s in ser],
                     [s["err_deg"] for s in ser],
                     label="attitude error (deg, thrust axis vs target)")
        axes[3].axhline(0, color="k", lw=0.8)
        axes[3].axhspan(-1, 1, color="g", alpha=0.15,
                        label="+/-1 deg band")
        axes[3].axvline(att_sim["t_slew_start_s"], color="m", ls="--",
                        label="CO2 slew start")
        axes[3].set_ylabel("attitude error (deg)")
        axes[3].set_ylim(-5, max(10.0, args.initial_attitude_error_deg
                                 * 1.2))
        ax_co2 = axes[3].twinx()
        ax_co2.plot([s["t"] for s in ser],
                    [s["co2_kg"] * 1000 for s in ser], color="c",
                    label="CO2 used (g)")
        ax_co2.set_ylabel("CO2 used pre-ignition (g)", color="c")
        h1, l1 = axes[3].get_legend_handles_labels()
        h2, l2 = ax_co2.get_legend_handles_labels()
        axes[3].legend(h1 + h2, l1 + l2, fontsize=8)
        axes[3].grid(True, alpha=0.3)
    axes[-1].set_xlabel("time on delivered descent profile (s)")
    if ignition:
        for ax in axes:
            ax.axvline(ignition["t_s"], color="r", ls=":", alpha=0.7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start-altitude-km", type=float, default=100.0,
                    help="circular orbit / imaging start altitude "
                         "(default 100 km LLO)")
    ap.add_argument("--delivered-speed-ms", type=float, default=800.0,
                    help="SpaceX-delivered speed at ref altitude "
                         "(ILLUSTRATIVE; 1650 = pure ballistic deorbit)")
    ap.add_argument("--delivered-ref-alt-m", type=float, default=5000.0)
    ap.add_argument("--flight-path-angle-deg", type=float, default=45.0,
                    help="delivered flight-path angle below horizontal "
                         "(ILLUSTRATIVE)")
    ap.add_argument("--ignition-altitude-m", type=float, default=0.0,
                    help="0 = solve from motor model for target impact; "
                         ">0 = fixed trigger altitude")
    ap.add_argument("--target-impact-ms", type=float, default=44.7,
                    help="100 mph = 44.7 m/s")
    ap.add_argument("--motor-impulse-ns", type=float, default=24000.0,
                    help="total impulse per motor (class O: "
                         "20480-40960 N.s)")
    ap.add_argument("--motor-count", type=int, default=2)
    ap.add_argument("--burn-time-s", type=float, default=7.0)
    ap.add_argument("--isp-s", type=float, default=220.0)
    ap.add_argument("--vehicle-mass-kg", type=float, default=70.0,
                    help="total mass at ignition incl. motors "
                         "(ILLUSTRATIVE)")
    ap.add_argument("--end-altitude-m", type=float, default=250.0)
    ap.add_argument("--frames", type=int, default=110)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--focal-px", type=float, default=1000.0,
                    help="focal px at sim width (1000@1280 = 3000@3840)")
    ap.add_argument("--tilt-deg", type=float, default=0.0)
    ap.add_argument("--site", choices=sorted(site_catalogs.SITES),
                    default="marius_hills",
                    help="landing site (marius_hills = planning "
                         "baseline, apollo11 = alternate)")
    ap.add_argument("--catalog-min-km", type=float, default=2.0,
                    help="Robbins-layer completeness floor (km)")
    ap.add_argument("--site-catalog-min-m", type=float, default=None,
                    help="small-crater site catalog floor (m); "
                         "default 200 for site runs; 0 disables "
                         "(Robbins-only baseline)")
    ap.add_argument("--no-site-catalog", dest="site_catalog_min_m",
                    action="store_const", const=0.0,
                    help="disable site catalog (Robbins-only baseline)")
    ap.add_argument("--site-catalog-radius-km", type=float, default=50.0,
                    help="site catalog extraction/generation radius")
    ap.add_argument("--site-catalog-csv", default=None,
                    help="user small-crater catalog CSV (lat/lon/"
                         "diameter_m, e.g. from LROC NAC); replaces "
                         "the synthetic layer")
    ap.add_argument("--robbins-csv", default=None,
                    help="real Robbins catalog CSV; site subset is "
                         "extracted and merged")
    ap.add_argument("--site-density-scale", type=float, default=None,
                    help="override per-site illustrative crater "
                         "density scale from sites.py")
    ap.add_argument("--catalog-dir", default=None,
                    help="where catalogs/<site>_site_catalog.csv is "
                         "written (default ./catalogs)")
    ap.add_argument("--density-scale", type=float, default=1.0)
    ap.add_argument("--calibration-factor", type=float, default=0.90)
    ap.add_argument("--diameter-bias-px", type=float, default=1.5,
                    help="subtracted before calibration factor: detector "
                         "edge-spread bias is partly constant in px")
    ap.add_argument("--fix-weight", type=float, default=0.35,
                    help="per-match complementary-filter weight; total "
                         "weight = 1-(1-w)^n_matches")
    ap.add_argument("--min-diameter-px", type=float, default=20.0)
    ap.add_argument("--max-diameter-px", type=float, default=650.0)
    ap.add_argument("--noise-sigma", type=float, default=6.0)
    ap.add_argument("--seed", type=int, default=7)
    # CO2 attitude control (Dec 13 design: 4 blocks x 3 nozzles).
    ap.add_argument("--no-attitude", dest="attitude",
                    action="store_false",
                    help="disable CO2 attitude model (perfect attitude, "
                         "original behavior)")
    ap.add_argument("--co2-blocks", type=int, default=4,
                    help="corner thruster blocks (user: 'four CO2 "
                         "thrusters'; design on record: four blocks)")
    ap.add_argument("--co2-nozzles-per-block", type=int, default=3,
                    help="nozzles per block (1 = literally 4 thrusters)")
    ap.add_argument("--co2-thrusters-firing-per-axis", type=int,
                    default=2)
    ap.add_argument("--co2-thrust-n", type=float, default=1.9,
                    help="thrust per thruster at 20 C (Dec 13 design)")
    ap.add_argument("--co2-moment-arm-m", type=float, default=0.29,
                    help="default reproduces design pitch/roll torque "
                         "1.1 N.m = 2 x 1.9 N x 0.29 m")
    ap.add_argument("--co2-isp-s", type=float, default=65.0,
                    help="cold-gas CO2 Isp assumption (60-70 s class)")
    ap.add_argument("--co2-bottle-kg", type=float, default=1.134,
                    help="dedicated bottle mass (2.5 lb)")
    ap.add_argument("--co2-valve-latency-s", type=float, default=0.05)
    ap.add_argument("--co2-min-on-time-s", type=float, default=0.02)
    ap.add_argument("--vehicle-size-m", type=float, default=0.5,
                    help="cube side for inertia estimate (illustrative)")
    ap.add_argument("--inertia-kg-m2", type=float, default=0.0,
                    help="0 = derive (1/6) m a^2 from mass/size")
    ap.add_argument("--initial-attitude-error-deg", type=float,
                    default=20.0,
                    help="thrust-axis error vs ignition target at slew "
                         "start (illustrative dispersion)")
    ap.add_argument("--initial-rate-deg-s", type=float, default=1.0)
    ap.add_argument("--attitude-slew-start-alt-m", type=float,
                    default=20000.0,
                    help="altitude where CO2 slew to ignition attitude "
                         "begins (later = camera stays nadir longer)")
    ap.add_argument("--misalignment-mm", type=float, default=0.1,
                    help="solid-motor thrust-line offset from CG "
                         "(design limit ~0.3 mm at 5000 N)")
    ap.add_argument("--attitude-wn-rad-s", type=float, default=2.5,
                    help="PID controller natural frequency (0.8 rad/s "
                         "is too soft: 14 deg burn transient at 0.1 mm; "
                         "see bandwidth sweep in output)")
    ap.add_argument("--attitude-zeta", type=float, default=0.9)
    ap.add_argument("--attitude-ki-factor", type=float, default=0.5,
                    help="integral gain = factor * wn^3 (0 = pure PD, "
                         "which leaves ~21 deg steady error at 0.1 mm "
                         "misalignment with default gains)")
    ap.add_argument("--attitude-deadband-deg", type=float, default=0.1)
    ap.add_argument("--outdir", default=None,
                    help="default sim_output_<site>/ (sim_output/ "
                         "for the Robbins-only baseline)")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
