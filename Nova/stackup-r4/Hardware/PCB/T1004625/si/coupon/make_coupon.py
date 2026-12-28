#!/usr/bin/env python3
"""Generate the T1004625 differential impedance coupon (KiCad 10 board, same 8-layer stackup as the product).
usage: make_coupon.py   (needs pcbnew; writes T1004625-coupon.kicad_pcb/.kicad_pro beside this file)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import pcbnew
import generate_kicad as G

NAME = "T1004625-coupon"
W, H = 170.0, 50.0
X0 = 10.0
# id, layer, width, gap (None = single trace), length mm, what it answers
LINES = [("A", "F.Cu", 0.14, 0.11, 150.0, "outer 90 ohm pair, product geometry"),
         ("B", "F.Cu", 0.14, 0.11, 50.0, "same, short: subtract from A for insertion loss per mm"),
         ("C", "B.Cu", 0.14, 0.11, 150.0, "bottom 90 ohm pair"),
         ("D", "In2.Cu", 0.11, 0.13, 150.0, "inner stripline 90 ohm pair, In2"),
         ("E", "In5.Cu", 0.11, 0.13, 150.0, "inner stripline 90 ohm pair, In5"),
         ("F", "F.Cu", 0.10, None, 150.0, "uncoupled 0.10 mm trace, as used in breakouts (solved 130 ohm per 2 x SE)")]


def pt(x, y):
    return pcbnew.VECTOR2I(G.mm(x), G.mm(y))


def main():
    path = os.path.join(HERE, NAME + ".kicad_pcb")
    b = pcbnew.NewBoard(path)
    b.SetCopperLayerCount(8)
    b.GetDesignSettings().SetBoardThickness(G.mm(1.6))
    nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(b, n)
            b.Add(nets[n])
        return nets[n]
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*c))
        s.SetLayer(pcbnew.Edge_Cuts)
        b.Add(s)

    def track(layer, n, a, c, w):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pt(*a))
        t.SetEnd(pt(*c))
        t.SetWidth(G.mm(w))
        t.SetLayer(G.LAYER[layer])
        t.SetNet(net(n))
        b.Add(t)

    def via(n, x, y):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pt(x, y))
        v.SetDrill(G.mm(0.2))
        v.SetWidth(G.mm(0.4))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net(n))
        b.Add(v)

    def probe(ref, x, y, pins):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference(ref)
        f.Reference().SetVisible(False)
        f.SetValue("PROBE")
        f.Value().SetVisible(False)
        f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        f.SetPosition(pt(x, y))
        for num, n, dy in pins:
            p = pcbnew.PAD(f)
            p.SetNumber(num)
            p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.F_Cu)
            ls.AddLayer(pcbnew.F_Mask)
            p.SetLayerSet(ls)
            p.SetSize(pt(0.6, 0.6))
            p.SetPosition(pt(x, y + dy))
            p.SetNet(net(n))
            f.Add(p)
        b.Add(f)

    for i, (lid, layer, w, g, L, _why) in enumerate(LINES):
        y = 7.0 + 7.0 * i
        x1, x2 = X0, X0 + L
        half = (w + g) / 2 if g else 0.0
        sigs = [(f"{lid}_P", -1), (f"{lid}_N", 1)] if g else [(f"{lid}_P", 0)]
        for end, (x, d) in enumerate(((x1, 1), (x2, -1))):
            pins = [("1", "GND", -2.0)]
            for n, s in sigs:
                pins.append(("2" if s <= 0 else "3", n, 0.5 * s))
            pins.append(("4", "GND", 2.0))
            probe(f"J{lid}{end + 1}", x, y, pins)
            for gy in (-2.0, 2.0):
                track("F.Cu", "GND", (x, y + gy), (x - d * 1.0, y + gy), 0.25)
                via("GND", x - d * 1.0, y + gy)
            for n, s in sigs:
                py, ly = y + 0.5 * s, y + half * s
                # pad -> (via for inner/bottom layers) -> 45 degree taper to coupled pitch
                sx = x + d * 0.8
                if layer != "F.Cu":
                    track("F.Cu", n, (x, py), (sx, py), w)
                    via(n, sx, py)
                    a = (sx, py)
                else:
                    a = (x, py)
                k = (x + d * 1.6, py)
                if a != k:
                    track(layer, n, a, k, w)
                m = (k[0] + d * abs(py - ly), ly)
                if py != ly:
                    track(layer, n, k, m, w)
        for n, s in sigs:
            ly = y + half * s
            off = abs(0.5 * s - half * s)
            track(layer, n, (x1 + 1.6 + off, ly), (x2 - 1.6 - off, ly), w)
        t = pcbnew.PCB_TEXT(b)
        t.SetText(f"{lid} {layer} {w}/{g if g else 'SE'} L{L:.0f}")
        t.SetPosition(pt(30, y - 2.8))
        t.SetTextSize(pt(1, 1))
        t.SetTextThickness(G.mm(0.15))
        t.SetLayer(pcbnew.F_SilkS)
        b.Add(t)
    # solid reference planes on In1, In3, In6 (In4 is ground here too: nothing is split on a coupon)
    for layer in ("In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu"):
        G.zone(b, "GND", layer, G.rect(0.5, 0.5, W - 0.5, H - 0.5), "GND_" + layer, 0)
    pro = {"board": {"design_settings": {"rules": {"min_clearance": 0.09, "min_track_width": 0.09, "min_via_diameter": 0.4,
                                                   "min_through_hole_diameter": 0.2, "min_copper_edge_clearance": 0.25}}},
           "meta": {"filename": NAME + ".kicad_pro", "version": 3},
           "net_settings": {"classes": [G.netclass("Default", 0.09, 0.1, 0.4, 0.2, 0.1, 0.12, 2147483647)], "meta": {"version": 4}}}
    pcbnew.SaveBoard(path, b)
    text = open(path).read().replace("(setup\n", "(setup\n" + G.stackup_text() + "\n", 1)
    open(path, "w").write(text)
    b2 = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    pcbnew.SaveBoard(path, b2, True)
    json.dump(pro, open(os.path.join(HERE, NAME + ".kicad_pro"), "w"), indent=2)
    print("wrote", path)


if __name__ == "__main__":
    main()
