#!/usr/bin/env python3
"""Enclosure / cold plate / heater / STEP refit derived from the .kicad_pcb (rerun on any revision).
usage: refit_enclosure.py board.kicad_pcb     -> refit_enclosure.json + T1004625-hub-enclosure-<WxH>.step
CAD y = H - KiCad y. Component heights (pcbread.HEIGHTS) and port aperture are ASSUMED."""
import json, math, sys
import enclosure as e, pcbread as pr

B = pr.read(sys.argv[1]); L, W, F = B["W"], B["H"], B["footprints"]
P = e.P; P["board_t"] = B["thickness"]
cad = lambda x, y: (x, W - y)
def cbox(f): x0, y0, x1, y1 = f["box"]; return x0, W - y1, x1, W - y0

ports, lid, sides = {}, [], {}
for f in filter(pr.is_conn, F):
    x0, y0, x1, y1 = cbox(f)
    if pr.is_usb(f):
        d = {"-x": x0, "+x": L - x1, "-y": y0, "+y": W - y1}; s = min(d, key=d.get)
        ports.setdefault(s, []).append(cad(f["x"], f["y"])[1 if "x" in s else 0]); sides[f["ref"]] = (s, round(d[s], 2))
    else:
        lid.append(((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 6, y1 - y0 + 6))

z0 = P["standoff_h"]; envs = {}
# screw-lock receptacles: the wall sits on the flange front face, so the wall offset comes from the footprint
gap, screw, flange_gap = {}, set(), {}
for f in filter(pr.is_screwlock, F):
    s = sides[f["ref"]][0]; dx_, dy_ = pr.outward(f); ox_, oy_ = cad(f["x"], f["y"]); dy_ = -dy_
    at = lambda d: (ox_ + dx_ * d, oy_ + dy_ * d)
    front, rear = at(pr.SL_FLANGE_FRONT), at(pr.SL_FLANGE_REAR)
    beyond = {"+x": front[0] - L, "-x": -front[0], "+y": front[1] - W, "-y": -front[1]}[s]
    flange_gap[f["ref"]] = round(beyond, 3); gap[s] = max(beyond, gap.get(s, 0)); screw.add(s)
    zt = z0 + P["board_t"]
    xa, ya = rear; xb, yb = front
    if "x" in s: envs[f"env_{f['ref']}_flange"] = e.box(min(xa, xb), oy_ - 14.25, zt - 1.25, abs(xb - xa), 28.5, 8.8)
    else: envs[f"env_{f['ref']}_flange"] = e.box(ox_ - 14.25, min(ya, yb), zt - 1.25, 28.5, abs(yb - ya), 8.8)
for f in F:
    h = pr.height(f)
    if h <= 0: continue
    x0, y0, x1, y1 = cbox(f)
    if pr.is_screwlock(f):                        # diecast body 22.5 wide up to the flange rear face
        ox_, oy_ = cad(f["x"], f["y"]); dx_, dy_ = pr.outward(f); s = sides[f["ref"]][0]
        a_, b_ = -3.1, pr.SL_FLANGE_REAR
        if "x" in s: x0, x1, y0, y1 = *sorted((ox_ + dx_ * a_, ox_ + dx_ * b_)), oy_ - 11.25, oy_ + 11.25
        else: x0, x1, (y0, y1) = ox_ - 11.25, ox_ + 11.25, sorted((oy_ - dy_ * a_, oy_ - dy_ * b_))
    elif pr.is_conn(f) and pr.is_usb(f):          # body only: clip courtyard to the board
        x0, x1 = max(x0, 0), min(x1, L)
    zz = z0 + P["board_t"] if f["side"] == "F.Cu" else z0 - h
    envs[f"env_{f['ref']}"] = e.box(x0, y0, zz, x1 - x0, y1 - y0, h)

# edge grips: a ledge post from the floor under the board edge and a clamp finger on top. The finger is a separate
# bracket fixed to the wall (its fixing screws are not modelled); both take load axially. Insulating pad ASSUMED.
grips = []
for n, (x0, y0, x1, y1) in enumerate(B["guides"], 1):
    y0, y1 = W - y1, W - y0
    c_, wl = P["clear"], 12.0     # tall enough to reach the solid wall band above the port apertures
    if x0 <= 0.01:       a, b, cy, dy = -c_, x1, y0, y1 - y0
    elif x1 >= L - 0.01: a, b, cy, dy = x0, L + c_, y0, y1 - y0
    else: a = None
    if a is not None: rx, ry, rdx, rdy = a, cy, b - a, dy
    elif y0 <= 0.01: rx, ry, rdx, rdy = x0, -c_, x1 - x0, y1 + c_
    else: rx, ry, rdx, rdy = x0, y0, x1 - x0, W + c_ - y0
    ledge = e.box(rx, ry, 0, rdx, rdy, z0)
    finger = e.box(rx, ry, z0 + P["board_t"], rdx, rdy, wl)
    envs[f"grip{n}_ledge"] = ledge; envs[f"grip{n}_clamp"] = finger
    grips.append([round(v_, 2) for v_ in (rx, ry, rx + rdx, ry + rdy)])

hubs_ = [cad(f["x"], f["y"]) for f in F if pr.is_hub(f)]
def free(p):
    return (all(math.dist(p, cad(*h)) > 8 for h in B["holes"]) and
            all(max(abs(p[0] - c[0]), abs(p[1] - c[1])) > 13 for c in [cad(f["x"], f["y"]) for f in F if pr.is_hub(f) or pr.is_reg(f)]))
mid = (sum(h[0] for h in hubs_) / len(hubs_), sum(h[1] for h in hubs_) / len(hubs_))
sensor = min(((x, y) for x in range(10, int(L) - 9) for y in range(10, int(W) - 9) if free((x, y))), key=lambda p: math.dist(p, mid))
v = dict(L=L, W=W, gap=gap, screwlock=screw, sensor=sensor, holes=[cad(*h) for h in B["holes"]], hubs=[cad(f["x"], f["y"]) for f in F if pr.is_hub(f)],
         regs=[cad(f["x"], f["y"]) for f in F if pr.is_reg(f)], ports=ports, lid=lid, extra=envs)
name = f"{L:g}x{W:g}"
res = e.build(name, v); res.pop("port_to_corner_pad_mm")

# ---- what sits under the board: B-side parts and THT tails vs bosses, pads and pedestals
TAIL = 3.3   # ASSUMED THT tail below the board (Micro-Fit 43045 class)
peds = [(c, P["hub_ped"]) for c in v["hubs"]] + [(c, P["reg_ped"]) for c in v["regs"]]
in_ped = lambda x, y: any(abs(x - cx) <= s / 2 and abs(y - cy) <= s / 2 for (cx, cy), s in peds)
def dist_box(p, b): return math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))
tht = [(*cad(p["x"], p["y"]), f["ref"]) for f in F if "MountingHole" not in f["lib"] for p in f["pads"] if p["type"] == "thru_hole"
       and not (pr.is_hub(f) and p["drill"] <= 0.6)]   # hub thermal holes have no leads
bside = [f for f in F if f["side"] == "B.Cu"]
under = {}
for (cx, cy), s in peds:
    hit = [f for f in bside if abs(f["x"] - cx) < s / 2 and abs(W - f["y"] - cy) < s / 2]
    under[f"pedestal({cx:g},{cy:g})"] = dict(B_side_parts=len(hit), max_height_mm=max([pr.height(f) for f in hit], default=0),
                                             tht_tails=sum(abs(x - cx) <= s / 2 and abs(y - cy) <= s / 2 for x, y, _ in tht))
boss_clash = [dict(hole=h, ref=f["ref"], gap_mm=round(dist_box(h, cbox(f)), 2)) for h in v["holes"] for f in bside
              if dist_box(h, cbox(f)) < P["boss_d"] / 2]
boss_tht = [dict(hole=h, ref=r, dist_mm=round(math.dist(h, (x, y)), 2)) for h in v["holes"] for x, y, r in tht
            if math.dist(h, (x, y)) < P["boss_d"] / 2 + 1.0]
pitch = {s: [round(b - a, 2) for a, b in zip(sorted(q), sorted(q)[1:])] for s, q in ports.items()}
OVERMOLD = 28.5 if screw else 19.4              # receptacle flange width / Newnex screw-lock overmold width
corner = {s: [round(min(abs(p - h[1 if "x" in s else 0]) for h in v["holes"]
                        if (abs(h[0] - (0 if s == "-x" else L)) < 8 if "x" in s else abs(h[1] - (0 if s == "-y" else W)) < 8))
                    - OVERMOLD / 2 - P["boss_d"] / 2, 2) for p in q]
          for s, q in ports.items()
          if any((abs(h[0] - (0 if s == "-x" else L)) < 8 if "x" in s else abs(h[1] - (0 if s == "-y" else W)) < 8) for h in v["holes"])}
top = max((pr.height(f), f["ref"]) for f in F if f["side"] == "F.Cu")
res.update(edge_grips=len(grips), grip_footprints_cad=grips, screwlock_fitted=bool(screw), wall_offset_from_board_mm={k: round(x, 3) for k, x in gap.items()},
           flange_front_beyond_edge_mm=flange_gap, temp_sensor_cad=sensor,
           gap_pad_note="B-side envelopes embed in the gap pads by design; 1.6 mm compressed pad vs listed max part height",
           board_sha256=B["sha256"], board_mm=[L, W, B["thickness"]], mounts=len(v["holes"]), holes_cad=v["holes"],
           hubs_cad=v["hubs"], regs_cad=v["regs"], usb_port_side_and_edge_gap_mm=sides, port_pitch_mm=pitch,
           overmold_gap_mm={s: [round(p - OVERMOLD, 2) for p in q] for s, q in pitch.items()},
           lid_windows_cad=[[round(a, 2) for a in w] for w in lid], under_pedestals=under,
           boss_bside_clash=boss_clash, boss_tht_near=boss_tht,
           tht_tail_floor_clearance_mm=round(z0 - TAIL, 2), bside_parts=len(bside),
           tallest_top_part=[top[1], top[0]], lid_clearance_over_tallest_mm=round(P["top_clear"] - top[0], 2),
           envelopes_in_step=len(envs), envelope_heights="ASSUMED (pcbread.HEIGHTS)")
json.dump(res, open("refit_enclosure.json", "w"), indent=1)
print(json.dumps({k: v_ for k, v_ in res.items() if k not in ("holes_cad", "lid_windows_cad")}, indent=1))
