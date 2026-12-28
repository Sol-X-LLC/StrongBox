#!/usr/bin/env python3
"""Short simulation coupons for the antmicro si-wrapper / gerber2ems flow (KiCad 10 boards, generated).

Not a fab coupon (that is si/coupon/, 150 mm lines).  These are 10/20 mm straight 90-ohm pairs, short enough
for FDTD, in two lengths so launch effects cancel in the loss-per-cm difference.
  ms: F.Cu edge-coupled microstrip over In1 GND    (w/gap from si-geometry.json "outer")
  sl: In2.Cu edge-coupled offset stripline, In1/In3 GND (w/gap from si-geometry.json "inner")
usage (needs pcbnew = KiCad 10 system python):
  make_sim_coupon.py --geometry <si-geometry.json | shared STACKUP.json> --out <dir> [--lengths 10 20]
Each case goes to <out>/<case>/<case>.kicad_pcb + .kicad_pro with net class "90Ohm-USB3-diff"
(the name pattern si-wrapper requires).  Zone-writing idiom follows generate_kicad.py in this design dir.
Evidence class of everything downstream: SIMULATED.  Nothing built or measured."""
import argparse, json, os
import pcbnew

MARGIN_X = 1.0   # board edge to trace end
HALF_H = 2.0     # board is 2*HALF_H wide in y


def mm(v):
    return pcbnew.FromMM(float(v))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def load_geometry(path):
    """Accept si-geometry.json (stackup[], outer, inner) or shared STACKUP.json (layers[] incl. mask)."""
    g = json.load(open(path))
    lays = g.get("stackup") or [l for l in g["layers"] if l["type"] in ("copper", "core", "prepreg")]
    geo = g.get("geometry_90ohm") or g
    outer, inner = geo["outer"], dict(geo["inner"])
    inner.setdefault("layer", (inner.get("layers") or ["In2.Cu"])[0])
    return lays, outer, inner, g.get("stackup_name") or g.get("name", "?")


def stackup_text(lays):
    s = ['(stackup', '(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))']
    n = 0
    for lay in lays:
        if lay["type"] == "copper":
            s.append(f'(layer "{lay["name"]}" (type "copper") (thickness {lay["t_mm"]}))')
        else:
            n += 1
            s.append(f'(layer "dielectric {n}" (type "{lay["type"]}") (thickness {lay["t_mm"]}) '
                     f'(material "{lay.get("material", "FR4")}") (epsilon_r {lay["er"]}) (loss_tangent {lay["df"]}))')
    s += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))', '(layer "B.SilkS" (type "Bottom Silk Screen"))',
          '(copper_finish "ENIG") (dielectric_constraints yes))']
    return "\n".join(s)


def build(case, layer, w, g, length, lays, outdir):
    d = os.path.join(outdir, case)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, case + ".kicad_pcb")
    W, H = length + 2 * MARGIN_X, 2 * HALF_H
    b = pcbnew.NewBoard(path)
    b.SetCopperLayerCount(8)
    b.GetDesignSettings().SetBoardThickness(mm(1.6))
    nets = {}
    for n in ("GND", "CPN_P", "CPN_N"):
        nets[n] = pcbnew.NETINFO_ITEM(b, n)
        b.Add(nets[n])
    r = pcbnew.PCB_SHAPE(b)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(pt(0, 0)); r.SetEnd(pt(W, H)); r.SetLayer(pcbnew.Edge_Cuts); r.SetWidth(mm(0.05))
    b.Add(r)
    lid = b.GetLayerID(layer)
    ys = {"CPN_P": HALF_H - (w + g) / 2, "CPN_N": HALF_H + (w + g) / 2}
    for n, y in ys.items():
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pt(MARGIN_X, y)); t.SetEnd(pt(MARGIN_X + length, y)); t.SetWidth(mm(w)); t.SetLayer(lid); t.SetNet(nets[n])
        b.Add(t)
    if layer == "F.Cu":
        # trace-width SMD lands at both ends so si-wrapper has pads to hang Simulation Ports on
        for ref, x in (("J1", MARGIN_X), ("J2", MARGIN_X + length)):
            f = pcbnew.FOOTPRINT(b)
            f.SetReference(ref); f.Reference().SetVisible(False); f.SetValue("LAND"); f.Value().SetVisible(False)
            f.SetPosition(pt(x, HALF_H))
            for num, n in (("1", "CPN_P"), ("2", "CPN_N")):
                p = pcbnew.PAD(f)
                p.SetNumber(num); p.SetShape(pcbnew.PAD_SHAPE_RECT); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
                ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); p.SetLayerSet(ls)
                p.SetSize(pt(w, w)); p.SetPosition(pt(x, ys[n])); p.SetNet(nets[n])
                f.Add(p)
            b.Add(f)
    # GND stitching vias (all planes tied together, as on the product board), 1.4 mm either side of the pair.
    # Aux origin bottom-left + `--drill-origin plot` keeps drill Y positive: gerber2ems' drill regex has no minus sign.
    b.GetDesignSettings().SetAuxOrigin(pt(0, H))
    nx = int(W // 2.0)
    for i in range(nx + 1):
        for y in (0.6, H - 0.6):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pt(0.6 + i * (W - 1.2) / nx, y)); v.SetDrill(mm(0.2)); v.SetWidth(pcbnew.F_Cu, mm(0.4))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets["GND"])
            b.Add(v)
    for zl in ("In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu"):
        z = pcbnew.ZONE(b)
        z.SetLayer(b.GetLayerID(zl)); z.SetNet(nets["GND"]); z.SetZoneName("GND_" + zl)
        z.SetLocalClearance(mm(0.1)); z.SetMinThickness(mm(0.1))
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            ol.Append(mm(x), mm(y))
        b.Add(z)
    pcbnew.SaveBoard(path, b)
    text = open(path).read().replace("(setup\n", "(setup\n" + stackup_text(lays) + "\n", 1)
    open(path, "w").write(text)
    cls = {"bus_width": 12, "clearance": 0.09, "diff_pair_gap": g, "diff_pair_via_gap": 0.25, "diff_pair_width": w,
           "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)",
           "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": w, "via_diameter": 0.4, "via_drill": 0.2, "wire_width": 6}
    pro = {"board": {"design_settings": {"rules": {"min_clearance": 0.09, "min_track_width": 0.09,
                                                   "min_copper_edge_clearance": 0.0}}},
           "meta": {"filename": case + ".kicad_pro", "version": 3},
           "net_settings": {"classes": [dict(cls, name="Default", priority=2147483647), dict(cls, name="90Ohm-USB3-diff", priority=0)],
                            "meta": {"version": 4},
                            "netclass_patterns": [{"netclass": "90Ohm-USB3-diff", "pattern": "CPN_P"},
                                                  {"netclass": "90Ohm-USB3-diff", "pattern": "CPN_N"}]}}
    b2 = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(path, b2, True)
    # project file LAST: a plain SaveBoard rewrites .kicad_pro and drops the net classes
    json.dump(pro, open(os.path.join(d, case + ".kicad_pro"), "w"), indent=2)
    meta = {"case": case, "layer": layer, "w_mm": w, "gap_mm": g, "length_mm": length, "board_mm": [W, H],
            "ends_mm": {n: [[MARGIN_X, H - y], [MARGIN_X + length, H - y]] for n, y in ys.items()},
            "note": "ends_mm are in gerber2ems coordinates: origin bottom-left of the board, y up"}
    json.dump(meta, open(os.path.join(d, "coupon.json"), "w"), indent=1)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geometry", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lengths", type=float, nargs="+", default=[10.0, 20.0])
    a = ap.parse_args()
    lays, outer, inner, name = load_geometry(a.geometry)
    os.makedirs(a.out, exist_ok=True)
    json.dump({"stackup_name": name, "layers": lays}, open(os.path.join(a.out, "stackup-used.json"), "w"), indent=1)
    for L in a.lengths:
        build(f"ms_L{L:g}", "F.Cu", outer["width_mm"], outer["gap_mm"], L, lays, a.out)
        build(f"sl_L{L:g}", inner.get("layer", "In2.Cu"), inner["width_mm"], inner["gap_mm"], L, lays, a.out)


if __name__ == "__main__":
    main()
