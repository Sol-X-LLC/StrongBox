#!/usr/bin/env python3
"""Generate the T1004625 SI correlation coupon (KiCad 10 board) - lane openems-si.

usage: make_si_coupon.py [product_board.kicad_pcb]      (needs pcbnew 10; writes T1004625-si-coupon.kicad_pcb/.kicad_pro here)
The (stackup ...) block is copied from the product board file given (default: the board two levels up), so the coupon
always carries the stackup of the board it is panelised with.  Design only: nothing ordered, built or measured.

Structures (all 90 ohm product geometry; every line has identical GSSG probe launches at both ends):
  L1/L2 per routed layer  30 mm and 90 mm pairs  -> 2x-thru / L-2L de-embedding (the 60 mm difference is launch-free)
  U     F.Cu and In5.Cu   60 mm single 0.10 mm traces 1.0 mm apart (the uncoupled breakout copper)
  VS    F-In2-F           pair through two vias per leg, each with the 1.11 mm stub (as J*_RX1 / DS*_HRX)
  VB    F-B-F             same length through two vias per leg, no stub (reference for VS)
  X     F.Cu              two pairs side by side, 0.105 mm between the pairs for 21.5 mm (DS5_HTX/HRX), 4 launches each end
"""
import json, os, sys, re
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "..", "T1004625-Orin-Camera-Connection.kicad_pcb")
NAME = "T1004625-si-coupon"; W, H = 120.0, 112.0; X0 = 8.0
LAY = {n: getattr(pcbnew, n.replace(".", "_")) for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu")}
mm = pcbnew.FromMM


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def stackup_block(path):
    t = open(path).read(); i = t.index("(stackup"); d = 0; j = i
    while True:
        if t[j] == "(": d += 1
        elif t[j] == ")":
            d -= 1
            if d == 0: break
        j += 1
    m = re.search(r'\(property "STACKUP" "([^"]+)"', t)
    return t[i:j + 1], (m.group(1) if m else "see stackup block")


def main():
    path = os.path.join(HERE, NAME + ".kicad_pcb"); b = pcbnew.NewBoard(path); b.SetCopperLayerCount(8)
    b.GetDesignSettings().SetBoardThickness(mm(1.6)); nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(nets[n])
        return nets[n]
    net("GND")
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pt(*a)); s.SetEnd(pt(*c)); s.SetLayer(pcbnew.Edge_Cuts); b.Add(s)

    def track(layer, n, a, c, w):
        if a == c: return
        t = pcbnew.PCB_TRACK(b); t.SetStart(pt(*a)); t.SetEnd(pt(*c)); t.SetWidth(mm(w)); t.SetLayer(LAY[layer]); t.SetNet(net(n)); b.Add(t)

    def via(n, x, y):
        v = pcbnew.PCB_VIA(b); v.SetPosition(pt(x, y)); v.SetDrill(mm(0.2)); v.SetWidth(mm(0.4)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net(n)); b.Add(v)

    def text(s, x, y):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(pt(x, y)); t.SetTextSize(pt(0.8, 0.8)); t.SetTextThickness(mm(0.12)); t.SetLayer(pcbnew.F_SilkS)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); b.Add(t)

    def probe(ref, x, y, sig, d):
        """GSSG launch: signal lands 0.6 mm at +-0.5 mm, ground lands at +-2.0 mm with their own vias."""
        f = pcbnew.FOOTPRINT(b); f.SetReference(ref); f.Reference().SetVisible(False); f.SetValue("PROBE"); f.Value().SetVisible(False)
        f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES); f.SetPosition(pt(x, y))
        pins = [("1", "GND", -2.0), ("4", "GND", 2.0)] + [(str(2 + k), n, dy) for k, (n, dy) in enumerate(sig)]
        for num, n, dy in pins:
            p = pcbnew.PAD(f); p.SetNumber(num); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); p.SetLayerSet(ls)
            p.SetSize(pt(0.6, 0.6)); p.SetPosition(pt(x, y + dy)); p.SetNet(net(n)); f.Add(p)
        b.Add(f)
        for gy in (-2.0, 2.0):
            track("F.Cu", "GND", (x, y + gy), (x - d * 1.0, y + gy), 0.25); via("GND", x - d * 1.0, y + gy)

    def pair_line(lid, layer, w, g, L, y, mid_layer=None, mid_len=0.0):
        """pair from launch to launch; optional middle section on another layer through two vias per leg."""
        half = (w + g) / 2; x1, x2 = X0, X0 + L
        for k, sgn in ((0, -1), (1, 1)):
            n = f"{lid}_{'PN'[k]}"; py, ly = y + 0.5 * sgn, y + half * sgn
            pts_l = []
            for x, d in ((x1, 1), (x2, -1)):
                a = (x, py)
                if layer != "F.Cu":
                    sx = x + d * 0.8; track("F.Cu", n, a, (sx, py), w); via(n, sx, py); a = (sx, py)
                kk = (x + d * 1.6, py); track(layer, n, a, kk, w); m_ = (kk[0] + d * abs(py - ly), ly); track(layer, n, kk, m_, w); pts_l.append(m_)
            (xa, _), (xb, _) = pts_l
            if mid_layer is None:
                track(layer, n, (xa, ly), (xb, ly), w)
            else:
                xm1 = (xa + xb) / 2 - mid_len / 2 + (0.0 if sgn < 0 else 0.0); xm2 = xm1 + mid_len
                # the two legs fan to 1.0 mm pitch at the vias, like the board's via fields
                vy = y + 0.5 * sgn
                track(layer, n, (xa, ly), (xm1 - 1.0, ly), w); track(layer, n, (xm1 - 1.0, ly), (xm1 - 1.0 + abs(vy - ly), vy), w)
                track(layer, n, (xm1 - 1.0 + abs(vy - ly), vy), (xm1, vy), w); via(n, xm1, vy)
                track(mid_layer, n, (xm1, vy), (xm1 + abs(vy - ly), ly), w); track(mid_layer, n, (xm1 + abs(vy - ly), ly), (xm2 - abs(vy - ly), ly), w)
                track(mid_layer, n, (xm2 - abs(vy - ly), ly), (xm2, vy), w); via(n, xm2, vy)
                track(layer, n, (xm2, vy), (xm2 + 1.0 - abs(vy - ly), vy), w); track(layer, n, (xm2 + 1.0 - abs(vy - ly), vy), (xm2 + 1.0, ly), w)
                track(layer, n, (xm2 + 1.0, ly), (xb, ly), w)
                for vx in (xm1, xm2):
                    if sgn < 0: via("GND", vx, y - 1.6)
                    else: via("GND", vx, y + 1.6)
        for e, (x, d) in enumerate(((x1, 1), (x2, -1))):
            probe(f"J{lid}{e + 1}", x, y, [(f"{lid}_P", -0.5), (f"{lid}_N", 0.5)], d)

    rows = []; y = 6.0
    for lid, layer, w, g in (("F", "F.Cu", 0.14, 0.11), ("B", "B.Cu", 0.14, 0.11), ("I2", "In2.Cu", 0.11, 0.13), ("I5", "In5.Cu", 0.11, 0.13)):
        for L in (30.0, 90.0):
            name = f"{lid}L{int(L)}"; pair_line(name, layer, w, g, L, y); text(f"{name} {layer} {w}/{g} L{L:.0f}", X0 + L + 3, y - 0.4)
            rows.append((name, layer, w, g, L, "pair")); y += 7.0
    for lid, layer in (("UF", "F.Cu"), ("UI5", "In5.Cu")):          # uncoupled 0.10 mm singles 1.0 mm apart
        L = 60.0
        for k, sgn in ((0, -1), (1, 1)):
            n = f"{lid}_{'PN'[k]}"; py = y + 0.5 * sgn
            for x, d in ((X0, 1), (X0 + L, -1)):
                if layer != "F.Cu":
                    track("F.Cu", n, (x, py), (x + d * 0.8, py), 0.10); via(n, x + d * 0.8, py)
            a0 = X0 + (0.8 if layer != "F.Cu" else 0.0); track(layer, n, (a0, py), (X0 + L - (0.8 if layer != "F.Cu" else 0.0), py), 0.10)
        for e, (x, d) in enumerate(((X0, 1), (X0 + L, -1))):
            probe(f"J{lid}{e + 1}", x, y, [(f"{lid}_P", -0.5), (f"{lid}_N", 0.5)], d)
        text(f"{lid} {layer} 0.10 single x2, 1.0 pitch L60", X0 + L + 3, y - 0.4); rows.append((lid, layer, 0.10, None, L, "uncoupled")); y += 7.0
    pair_line("VS", "F.Cu", 0.14, 0.11, 60.0, y, mid_layer="In2.Cu", mid_len=20.0); text("VS F-In2-F 2 vias/leg, 1.11 stub", X0 + 63, y - 0.4)
    rows.append(("VS", "F.Cu/In2.Cu", 0.14, 0.11, 60.0, "via stub")); y += 7.0
    pair_line("VB", "F.Cu", 0.14, 0.11, 60.0, y, mid_layer="B.Cu", mid_len=20.0); text("VB F-B-F 2 vias/leg, no stub", X0 + 63, y - 0.4)
    rows.append(("VB", "F.Cu/B.Cu", 0.14, 0.11, 60.0, "via reference")); y += 9.0
    # X: two pairs, 0.105 mm between pairs for 21.5 mm, fanned out to separate launches 7 mm apart
    w, g, gap, Lp = 0.14, 0.11, 0.105, 21.5; pitch = 2 * w + g + gap; xc = X0 + 30.0
    for pi, (lid, yoff) in enumerate((("XA", -3.5), ("XB", 3.5))):
        yc = y + (-pitch / 2 if pi == 0 else pitch / 2)                 # pair centre inside the coupled region
        for k, sgn in ((0, -1), (1, 1)):
            n = f"{lid}_{'PN'[k]}"; ly = yc + sgn * (w + g) / 2; py = y + yoff + 0.5 * sgn
            track("F.Cu", n, (xc - Lp / 2, ly), (xc + Lp / 2, ly), w)
            inner = (sgn > 0) != (yoff > 0)                              # leg on the side away from the fan-out direction
            dlt = (w + g) * (2 ** 0.5 - 1) if inner else 0.0             # start its 45 deg later so the legs keep w+g apart
            for d, xe in ((-1, xc - Lp / 2), (1, xc + Lp / 2)):
                xs = xe + d * dlt; dy = abs(py - ly); xk = xs + d * dy
                track("F.Cu", n, (xe, ly), (xs, ly), w); track("F.Cu", n, (xs, ly), (xk, py), w); track("F.Cu", n, (xk, py), (xc + d * (Lp / 2 + 12.0), py), w)
        for e, d in enumerate((1, -1)):
            probe(f"J{lid}{e + 1}", xc - d * (Lp / 2 + 12.0), y + yoff, [(f"{lid}_P", -0.5), (f"{lid}_N", 0.5)], d)
    text("X two F.Cu pairs, 0.105 between pairs, 21.5 parallel", xc + Lp / 2 + 16, y - 0.4); rows.append(("XA/XB", "F.Cu", w, g, Lp, "crosstalk, pair gap 0.105")); y += 9.0
    for layer in ("In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu"):
        z = pcbnew.ZONE(b); z.SetLayer(LAY[layer]); z.SetNet(b.FindNet("GND")); z.SetZoneName("GND_" + layer); z.SetLocalClearance(mm(0.1)); z.SetMinThickness(mm(0.1))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); ol = z.Outline(); ol.NewOutline()
        for px, py in ((0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)): ol.Append(mm(px), mm(py))
        b.Add(z)
    pcbnew.SaveBoard(path, b)
    blk, sname = stackup_block(SRC)
    t = open(path).read().replace("(setup\n", "(setup\n\t\t" + blk + "\n", 1); open(path, "w").write(t)
    b2 = pcbnew.LoadBoard(path); pcbnew.ZONE_FILLER(b2).Fill(b2.Zones()); pcbnew.SaveBoard(path, b2, True)
    pro = {"board": {"design_settings": {"rules": {"min_clearance": 0.09, "min_track_width": 0.09, "min_via_diameter": 0.4,
                                                   "min_through_hole_diameter": 0.2, "min_copper_edge_clearance": 0.25}}},
           "meta": {"filename": NAME + ".kicad_pro", "version": 3},
           "net_settings": {"classes": [{"name": "Default", "clearance": 0.09, "track_width": 0.1, "via_diameter": 0.4, "via_drill": 0.2,
                                         "diff_pair_width": 0.14, "diff_pair_gap": 0.11, "priority": 2147483647}], "meta": {"version": 4}}}
    json.dump(pro, open(os.path.join(HERE, NAME + ".kicad_pro"), "w"), indent=2)
    json.dump({"stackup": sname, "structures": [dict(id=r[0], layer=r[1], w_mm=r[2], gap_mm=r[3], length_mm=r[4], kind=r[5]) for r in rows],
               "size_mm": [W, H]}, open(os.path.join(HERE, "coupon-structures.json"), "w"), indent=1)
    print("wrote", path, "stackup:", sname)


if __name__ == "__main__":
    main()
