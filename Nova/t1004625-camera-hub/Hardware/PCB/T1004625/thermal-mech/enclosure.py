#!/usr/bin/env python3
"""Parametric hub-board enclosure + cold plate (CadQuery). Exports one STEP assembly per board size.
All dimensions mm. Connector positions, envelopes and component heights are ASSUMED: the board
layout belongs to another lane; change VARIANTS when it is fixed. Concept model, not a drawing."""
import json, math, sys
import cadquery as cq

P = dict(
    board_t=1.6, clear=1.0,        # board edge to inner wall
    wall=4.0, base_t=5.0, lid_t=1.5,
    standoff_h=5.0,                # base floor to board underside (THT tails 3.3 on M80-5102042)
    top_clear=18.0,                # board top to lid underside (ASSUMED component envelope)
    hole_inset=3.0, boss_d=6.4, tap_d=2.5,
    hub_ped=18.0, reg_ped=10.0, pad_t=1.6,          # compressed pad
    flange=24.0, mount_d=4.3, strap_d=4.3,
    spacer_od=10.0, spacer_h=10.0,                  # G10 isolators under the flange corners
    heater=(70.0, 40.0, 0.3), tstat=(19.0, 10.0),   # ASSUMED envelopes
    port=(21.0, 10.5),             # aperture for 19.4 x 8.5 locking overmold (Newnex drawings)
)
VARIANTS = {
    "60x45": dict(L=60.0, W=45.0, hubs=[(24, 12), (24, 33)], regs=[(32, 42), (40, 6)],
                  # 45 mm / 60 mm edges cannot hold 8 locking ports clear of the corner pads;
                  # only two ports per long edge are cut here.
                  ports={"+y": [17, 43], "-y": [17, 43]},
                  lid=[(30, 22.5, 14, 14), (48, 22.5, 10, 36), (10, 22.5, 10, 28)]),
    "120x90": dict(L=120.0, W=90.0, hubs=[(48, 24), (48, 66)], regs=[(64, 84), (80, 12)],
                   ports={"+y": [27, 60, 93], "-y": [27, 60, 93], "-x": [28, 62]},
                   lid=[(105, 16, 16, 16), (105, 46, 12, 40), (105, 76, 12, 22)]),
}

def box(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))

def cyl(x, y, z0, d, h):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))

def screwlock_cut(side, p, g, L, W, ztop):
    """Amphenol recommended panel cutout (19.05 x 5.55 R1.25, 2 x 2.60 on 23.50, centre 3.15 above PCB),
    panel locally thinned to 2.0 by an outside counterbore; flange seats on the inner face."""
    w, t, zc = P["wall"], 2.0, ztop + 3.15
    def prism(u, du, dz, d0, d1, r=0.0, round_=False):
        s = cq.Workplane("XY")
        s = s.circle(du / 2).extrude(d1 - d0) if round_ else s.box(du, dz, d1 - d0, centered=(True, True, False))
        if r: s = s.edges("|Z").fillet(r)
        return s.translate((u, zc, d0))            # local (u, z, depth outward from inner face)
    cut = prism(0, 19.05, 5.55, -0.5, w + 0.5, r=1.25).union(prism(0, 30.0, 12.0, t, w + 0.5))
    for du in (-11.75, 11.75):
        for d0, d1, dia in ((-0.5, w + 0.5, 2.6), (t - 1.1, t + 0.01, 4.4)):
            cut = cut.union(cq.Workplane("XY").circle(dia / 2).extrude(d1 - d0).translate((du, zc, d0)))
    solid = cut.val()
    n = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0)}[side]
    face = {"+x": (L + g["+x"], p, 0), "-x": (-g["-x"], p, 0), "+y": (p, W + g["+y"], 0), "-y": (p, -g["-y"], 0)}[side]
    xdir = (-n[1], n[0], 0)                        # local u along the wall
    # local Z = outward normal, local Y = global +z
    plane = cq.Plane(origin=face, xDir=xdir, normal=n)
    return cq.Workplane("XY").newObject([solid.transformShape(plane.rG)])

def build(name, v):
    L, W = v["L"], v["W"]
    c, w, f = P["clear"], P["wall"], P["flange"]
    g = {k: c for k in ("-x", "+x", "-y", "+y")}; g.update(v.get("gap", {}))   # board edge to inner wall face
    ox0, oy0 = -g["-x"] - w, -g["-y"] - w                                      # board lower-left is (0,0), floor z=0
    OL, OW = L + g["-x"] + g["+x"] + 2 * w, W + g["-y"] + g["+y"] + 2 * w
    H = P["standoff_h"] + P["board_t"] + P["top_clear"]
    zb, bt = P["standoff_h"], P["base_t"]
    holes = v.get("holes") or [(P["hole_inset"], P["hole_inset"]), (L - P["hole_inset"], P["hole_inset"]),
                               (P["hole_inset"], W - P["hole_inset"]), (L - P["hole_inset"], W - P["hole_inset"])]

    base = box(ox0 - f, oy0, -bt, OL + 2 * f, OW, bt)
    base = base.union(box(ox0, oy0, 0, OL, OW, H).cut(box(-g["-x"], -g["-y"], 0, L + g["-x"] + g["+x"], W + g["-y"] + g["+y"], H)))
    for x, y in holes:
        base = base.union(cyl(x, y, 0, P["boss_d"], zb))
        base = base.cut(cyl(x, y, zb - 7.0, P["tap_d"], 7.0))
    ped_h = zb - P["pad_t"]
    pads = []
    for centres, s in ((v["hubs"], P["hub_ped"]), (v["regs"], P["reg_ped"])):
        for x, y in centres:
            y0 = min(max(y - s / 2, -g["-y"]), W + g["+y"] - s)
            x0 = min(max(x - s / 2, -g["-x"]), L + g["+x"] - s)
            base = base.union(box(x0, y0, 0, s, s, ped_h))
            pads.append(box(x0, y0, ped_h, s, s, P["pad_t"]))
    merged = pads[0]
    for s_ in pads[1:]:
        merged = merged.union(s_)          # overlapping hub/regulator pedestals share one pad
    pads = [cq.Workplane().newObject([so]) for so in merged.solids().vals()]
    for wall_id, centres in v["ports"].items():
        pw, ph = P["port"]
        z = zb + P["board_t"] + 1.6 - ph / 2      # receptacle mid-height ASSUMED 1.6 above board
        for p in centres:
            if wall_id in v.get("screwlock", ()):
                base = base.cut(screwlock_cut(wall_id, p, g, L, W, zb + P["board_t"]))
                continue
            if wall_id == "+y": cut = box(p - pw / 2, W + g["+y"] - 0.5, z, pw, w + 1, ph)
            elif wall_id == "-y": cut = box(p - pw / 2, oy0 - 0.5, z, pw, w + 1, ph)
            elif wall_id == "-x": cut = box(ox0 - 0.5, p - pw / 2, z, w + 1, pw, ph)
            else: cut = box(L + g["+x"] - 0.5, p - pw / 2, z, w + 1, pw, ph)
            base = base.cut(cut)
    lid_screws = [(ox0 + w / 2, oy0 + w / 2), (ox0 + OL - w / 2, oy0 + w / 2),
                  (ox0 + w / 2, oy0 + OW - w / 2), (ox0 + OL - w / 2, oy0 + OW - w / 2)]
    for x, y in lid_screws:
        base = base.cut(cyl(x, y, H - 6, 1.6, 6))
    xl, xr = ox0 - f, ox0 + OL + f
    mounts = [(x, y) for x in (xl + 6, xr - 6) for y in (oy0 + 6, oy0 + OW - 6)]
    for x, y in mounts:
        base = base.cut(cyl(x, y, -bt, P["mount_d"], bt))
    for x in (ox0 - f / 2, ox0 + OL + f / 2):     # 2 x M4 per flange for copper strap (underside)
        for y in (W / 2 - 14, W / 2 + 14):
            base = base.cut(cyl(x, y, -bt, P["strap_d"], bt))

    lid = box(ox0, oy0, H, OL, OW, P["lid_t"])
    for x, y in lid_screws:
        lid = lid.cut(cyl(x, y, H, 2.2, P["lid_t"]))
    for x, y, dx, dy in v["lid"]:
        lid = lid.cut(box(x - dx / 2, y - dy / 2, H, dx, dy, P["lid_t"]))

    board = box(0, 0, zb, L, W, P["board_t"])
    for x, y in holes:
        board = board.cut(cyl(x, y, zb, 3.2, P["board_t"]))
    hx, hy, ht = P["heater"]
    heater = box(L / 2 - hx / 2, W / 2 - hy / 2, -bt - ht, hx, hy, ht)
    td, th = P["tstat"]
    tstats = [cyl(ox0 - f / 2, W / 2, 0, td, th), cyl(ox0 + OL + f / 2, W / 2, 0, td, th)]
    sx_, sy_ = v.get("sensor", (L / 2, W / 2))
    sensor = box(sx_ - 2, sy_ - 1.5, 0, 4, 3, 1)
    spacers = [cyl(x, y, -bt - P["spacer_h"], P["spacer_od"], P["spacer_h"])
               .cut(cyl(x, y, -bt - P["spacer_h"], P["mount_d"], P["spacer_h"])) for x, y in mounts]

    for s_ in v.get("base_add", []): base = base.union(s_)
    for s_ in v.get("base_cut", []): base = base.cut(s_)
    parts = {"coldplate_base_6061": base, "lid_6061": lid, "board_dummy": board,
             "heater_film": heater, "temp_sensor": sensor}
    parts.update({f"gap_pad_{i+1}": s for i, s in enumerate(pads)})
    parts.update({f"thermostat_{i+1}": s for i, s in enumerate(tstats)})
    parts.update({f"g10_spacer_{i+1}": s for i, s in enumerate(spacers)})

    parts.update(v.get("extra", {}))           # component envelopes from the board, if any
    interf = []
    names = list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a.startswith("env_") and b.startswith("env_"): continue   # board-level, KiCad DRC owns it
            ba, bb_ = parts[a].val().BoundingBox(), parts[b].val().BoundingBox()
            if (ba.xmax < bb_.xmin or bb_.xmax < ba.xmin or ba.ymax < bb_.ymin or bb_.ymax < ba.ymin
                    or ba.zmax < bb_.zmin or bb_.zmax < ba.zmin): continue
            if {a[:7], b[:4]} == {"gap_pad", "env_"}: continue    # pad conforms over B-side parts (listed separately)
            s = parts[a].val().intersect(parts[b].val())
            vol = s.Volume() if not s.isNull() else 0.0
            if vol > 0.01: interf.append((a, b, round(vol, 2)))
    assert all(p.val().isValid() for p in parts.values())
    assert len(base.solids().vals()) == 1, "base is not one solid"
    asm = cq.Assembly(name=f"T1004625_hub_enclosure_{name}")
    for n, s in parts.items():
        if n.startswith("env_") and s.val().BoundingBox().zlen < 2.0: continue   # checked above; small parts left out of the STEP
        asm.add(s, name=n)
    fn = f"T1004625-hub-enclosure-{name}.step"
    asm.export(fn)
    back = cq.importers.importStep(fn)
    vb, vl = base.val().Volume(), lid.val().Volume()
    bb = base.val().BoundingBox()
    A_env = 2 * (OL * OW + OL * (H + bt) + OW * (H + bt)) * 1e-6 + 2 * 2 * f * OW * 1e-6
    # clearance from a port overmold (19.4 wide) to the 6.4 mm mounting pad on the same edge
    clear_pad = {}
    for wall_id, centres in v["ports"].items():
        length = L if wall_id in ("+y", "-y") else W
        clear_pad[wall_id] = round(min(min(centres), length - max(centres)) - 19.4 / 2
                                   - (P["hole_inset"] + 3.2), 2)
    return dict(step=fn, outer_mm=[round(bb.xlen, 1), round(bb.ylen, 1), round(H + P["lid_t"] + bt, 1)],
                base_mass_g=round(vb * 2.70e-3, 1), lid_mass_g=round(vl * 2.70e-3, 1),
                envelope_area_m2=round(A_env, 4), interference_mm3=interf,
                port_to_corner_pad_mm=clear_pad, ports_cut=sum(map(len, v["ports"].values())),
                reimported_solids=len(back.solids().vals()))

if __name__ == "__main__":
    res = {n: build(n, v) for n, v in VARIANTS.items()}
    json.dump(res, open("enclosure.json", "w"), indent=1)
    print(json.dumps(res))
