"""Netlist (exported from the schematic by kicad-cli) -> placed board; `route` imports a Freerouting SES.

usage: build_pcb.py place <projdir> <board>   |   build_pcb.py finish <projdir> <board>
"""
import json, math, os, re, sys
import pcbnew
from pcbnew import FromMM as mm, VECTOR2I
from design import BOARDS
import tune

FPDIR = "/usr/share/kicad/footprints"


def parse(s):
    tok = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', s)
    stack = [[]]
    for t in tok:
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def kid(node, key, default=""):
    k = kids(node, key)
    return k[0][1] if k and len(k[0]) > 1 else default


def load_netlist(path):
    root = parse(open(path).read())
    comps = {}
    for c in kids(kids(root, "components")[0], "comp"):
        comps[kid(c, "ref")] = dict(value=kid(c, "value"), fp=kid(c, "footprint"), tstamp=kid(c, "tstamps"),
                                    fields={kid(f, "name"): (f[2] if len(f) > 2 else "") for f in kids(kids(c, "fields")[0], "field")})
    nets = {}
    for n in kids(kids(root, "nets")[0], "net"):
        for node in kids(n, "node"):
            nets[(kid(node, "ref"), kid(node, "pin"))] = (kid(n, "name"), kid(node, "pinfunction"), kid(node, "pintype"))
    return comps, nets


def vec(x, y):
    return VECTOR2I(mm(x), mm(y))


CIB_LAYERS = dict(count=8, planes={"In1.Cu": "GND", "In3.Cu": "GND", "In4.Cu": "V12", "In6.Cu": "GND"},
                  outer={"F.Cu": "GND", "B.Cu": "GND"}, thick=2.4)
HEAD_LAYERS = dict(count=4, planes={"In1.Cu": "GND", "In2.Cu": "GND"}, outer={"F.Cu": "GND", "B.Cu": "GND"}, thick=1.6)


def layers_for(name):
    return CIB_LAYERS if name == "camera_interface_board" else HEAD_LAYERS


def add_zone(bd, net, layer, pts, name, prio=0, solid=False):
    z = pcbnew.ZONE(bd)
    z.SetLayer(bd.GetLayerID(layer))
    z.SetNet(bd.FindNet(net))
    z.SetZoneName(name)
    z.SetAssignedPriority(prio)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.15))
    z.SetMinThickness(mm(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.2)); z.SetThermalReliefSpokeWidth(mm(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    bd.Add(z)


def place(projdir, name):
    design = BOARDS[name]()
    W, H = design.size
    comps, nets = load_netlist(os.path.join(projdir, "out", name + ".net"))
    pcb_path = os.path.join(projdir, name + ".kicad_pcb")
    pro = open(os.path.join(projdir, name + ".kicad_pro")).read()
    bd = pcbnew.NewBoard(pcb_path)
    L = layers_for(name)
    bd.SetCopperLayerCount(L["count"])
    bd.GetDesignSettings().SetBoardThickness(mm(L["thick"]))
    for ly in L["planes"]:
        bd.SetLayerType(bd.GetLayerID(ly), pcbnew.LT_POWER)
    netitems = {}
    for (netname, _, _) in nets.values():
        if netname not in netitems:
            ni = pcbnew.NETINFO_ITEM(bd, netname); bd.Add(ni); netitems[netname] = ni

    meta = {p["ref"]: p for p in design.parts}
    assert set(comps) == set(meta), set(comps) ^ set(meta)
    fps = {}
    for ref, c in comps.items():
        lib, fpn = c["fp"].split(":")
        path = os.path.join(projdir, "lunar.pretty") if lib == "lunar" else os.path.join(FPDIR, lib + ".pretty")
        fp = pcbnew.FootprintLoad(path, fpn)
        assert fp, c["fp"]
        fp.SetFPID(pcbnew.LIB_ID(lib, fpn))
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["tstamp"]))
        for k, v in c["fields"].items():
            if k in ("Footprint", "Reference", "Value"):
                continue
            fp.SetField(k, v)
            fp.GetFieldByName(k).SetVisible(False)
        attr = fp.GetAttributes() & ~(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_DNP)
        if "DNP" in c["value"]:
            attr |= pcbnew.FP_DNP
        fp.SetAttributes(attr)
        fp.Value().SetVisible(False)
        if not re.match(r"^(U|J2)", ref) or (name == "camera_head" and ref == "U1"):
            fp.Reference().SetVisible(False)
        for pad in fp.Pads():
            key = (ref, pad.GetNumber())
            if key in nets:
                netname, fn, pt = nets[key]
                pad.SetNet(netitems[netname])
                pad.SetPinFunction(fn); pad.SetPinType(pt)
        fps[ref] = fp

    # ---- placement: anchors first, then nearest free spot to the requested point ----
    boxes = {"F": [], "B": []}
    thru = []

    def bbox(fp, side):
        cy = fp.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        return [pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())]

    def hits(b, side, margin):
        for o in boxes[side] + thru:
            if b[0] < o[2] + margin and o[0] < b[2] + margin and b[1] < o[3] + margin and o[1] < b[3] + margin:
                return True
        return False

    def prio(ref):
        if re.match(r"^(H|J)\d", ref): return 0
        if re.match(r"^U\d", ref): return 1
        if re.match(r"^(L|Y|Q|D)\d", ref): return 2
        return 3

    moved = []
    for ref in sorted(fps, key=lambda r: (prio(r), list(meta).index(r))):
        fp, p = fps[ref], meta[ref]
        bd.Add(fp)
        want_x, want_y = p["x"], p["y"]
        if p["near"]:
            iref, pin, dist = p["near"]
            ic = fps[iref]
            c0 = ic.GetPosition()
            pp = [q for q in ic.Pads() if q.GetNumber() == pin][0].GetPosition()
            vx, vy = pcbnew.ToMM(pp.x - c0.x), pcbnew.ToMM(pp.y - c0.y)
            if abs(vx) >= abs(vy):
                ox, oy = math.copysign(1, vx), 0
            else:
                ox, oy = 0, math.copysign(1, vy)
            want_x, want_y = pcbnew.ToMM(pp.x) + ox * dist, pcbnew.ToMM(pp.y) + oy * dist
        fp.SetPosition(vec(want_x, want_y))
        if p["side"] == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetOrientationDegrees(p["rot"])
        fp.BuildCourtyardCaches()
        base = bbox(fp, p["side"])
        anchor = prio(ref) == 0
        # parts with extra breathing room so the router can escape fine-pitch pins
        margin = 1.0 if re.match(r"^U\d", ref) else 0.3
        best = None
        for r in range(0, 400):
            rad = r * 0.4
            angs = [0] if r == 0 else [i * 2 * math.pi / max(8, int(rad * 6)) for i in range(max(8, int(rad * 6)))]
            for a in angs:
                dx, dy = rad * math.cos(a), rad * math.sin(a)
                b = [base[0] + dx, base[1] + dy, base[2] + dx, base[3] + dy]
                if anchor or (b[0] > 0.6 and b[1] > 0.6 and b[2] < W - 0.6 and b[3] < H - 0.6 and not hits(b, p["side"], margin)):
                    best = (dx, dy, b)
                    break
            if best:
                break
        assert best, "no room for " + ref
        dx, dy, b = best
        x, y = round((want_x + dx) / 0.05) * 0.05, round((want_y + dy) / 0.05) * 0.05
        fp.SetPosition(vec(x, y))
        if math.hypot(dx, dy) > 4:
            moved.append((ref, round(math.hypot(dx, dy), 1)))
        boxes[p["side"]].append(b)
        if any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and re.match(r"^(H|J)\d", ref) for pad in fp.Pads()):
            (thru).append(b) if ref.startswith("H") else boxes["B" if p["side"] == "F" else "F"].append(b)
    print("moved >4mm from intent:", moved)

    for (x1, y1, x2, y2) in ((0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)):
        s = pcbnew.PCB_SHAPE(bd, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(vec(x1, y1)); s.SetEnd(vec(x2, y2)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); bd.Add(s)

    # anti-pad in L2 under the coax-side pad of the first PoC bead (SIMS.md change 2)
    for p_ in design.parts:
        if p_["value"] == "1k5@1GHz" and re.match(r"^(COAX\d*)$", p_["nets"]["1"]):
            pad = [q for q in fps[p_["ref"]].Pads() if q.GetNumber() == "1"][0]
            bb = pad.GetBoundingBox()
            z = pcbnew.ZONE(bd)
            z.SetIsRuleArea(True)
            z.SetLayer(bd.GetLayerID("In1.Cu"))
            z.SetZoneName("antipad_" + p_["ref"])
            z.SetDoNotAllowCopperPour(True) if hasattr(z, "SetDoNotAllowCopperPour") else z.SetDoNotAllowZoneFills(True)
            z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            ol = z.Outline(); ol.NewOutline()
            m = mm(0.15)
            for x_, y_ in ((bb.GetLeft() - m, bb.GetTop() - m), (bb.GetRight() + m, bb.GetTop() - m),
                           (bb.GetRight() + m, bb.GetBottom() + m), (bb.GetLeft() - m, bb.GetBottom() + m)):
                ol.Append(int(x_), int(y_))
            bd.Add(z)
    full = [(0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, H - 0.4), (0.4, H - 0.4)]
    for ly, net in L["planes"].items():
        add_zone(bd, net, ly, full, net + "_" + ly)
    t = pcbnew.PCB_TEXT(bd)
    t.SetText("%s  REV A0  NOT FAB-READY" % name)
    t.SetPosition(vec(W / 2, H - 1.5)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(VECTOR2I(mm(1), mm(1))); t.SetTextThickness(mm(0.15)); bd.Add(t)
    print("fanout ok/fail:", tune.fanout(bd, W, H, set(L["planes"].values())))
    pcbnew.SaveBoard(pcb_path, bd)
    open(os.path.join(projdir, name + ".kicad_pro"), "w").write(pro)   # NewBoard/Save may rewrite it
    bd = pcbnew.LoadBoard(pcb_path)
    assert pcbnew.ExportSpecctraDSN(bd, os.path.join(projdir, "out", name + ".dsn"))


def set_stackup(pcb_path, name):
    cu = lambda n, t: '(layer "%s" (type "copper") (thickness %g))' % (n, t)
    di = lambda i, k, t: ('(layer "dielectric %d" (type "%s") (thickness %g) (material "370HR") (epsilon_r 4.0) (loss_tangent 0.02))'
                          % (i, k, t))
    mask = lambda s: '(layer "%s.Mask" (type "%s Solder Mask") (thickness 0.02))' % (s, "Top" if s == "F" else "Bottom")
    if name == "camera_interface_board":
        ds = [("prepreg", .2), ("core", .25), ("prepreg", .25), ("core", .664), ("prepreg", .25), ("core", .25), ("prepreg", .2)]
        cus = [("F.Cu", .043), ("In1.Cu", .035), ("In2.Cu", .035), ("In3.Cu", .035), ("In4.Cu", .035),
               ("In5.Cu", .035), ("In6.Cu", .035), ("B.Cu", .043)]
    else:
        ds = [("prepreg", .2), ("core", 1.0), ("prepreg", .2)]
        cus = [("F.Cu", .043), ("In1.Cu", .035), ("In2.Cu", .035), ("B.Cu", .043)]
    items = [mask("F")]
    for i, (n, t) in enumerate(cus):
        items.append(cu(n, t))
        if i < len(ds):
            items.append(di(i + 1, *ds[i]))
    items.append(mask("B"))
    s = open(pcb_path).read()
    block = "(stackup\n%s\n(copper_finish \"ENIG\") (dielectric_constraints yes))\n" % "\n".join(items)
    assert "(stackup" not in s
    s = s.replace("(setup", "(setup\n" + block, 1)
    open(pcb_path, "w").write(s)


def finish(projdir, name):
    pcb_path = os.path.join(projdir, name + ".kicad_pcb")
    pro = open(os.path.join(projdir, name + ".kicad_pro")).read()
    bd = pcbnew.LoadBoard(pcb_path)
    design = BOARDS[name]()
    W, H = design.size
    L = layers_for(name)
    ses = os.path.join(projdir, "out", name + ".ses")
    assert pcbnew.ImportSpecctraSES(bd, ses), "SES import failed"
    # stripline layers need narrower traces for the same impedance (sims/stackup.md)
    narrowed = 0
    if name == "camera_interface_board":
        inner = {bd.GetLayerID("In2.Cu"), bd.GetLayerID("In5.Cu")}
        for t in bd.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA) or t.GetLayer() not in inner:
                continue
            w = pcbnew.ToMM(t.GetWidth())
            if abs(w - 0.226) < 0.002:
                t.SetWidth(mm(0.129)); narrowed += 1
            elif abs(w - 0.349) < 0.002:
                t.SetWidth(mm(0.203)); narrowed += 1
    for fp in bd.GetFootprints():
        if name == "camera_head" and fp.GetReference() in ("U1", "U4"):
            fp.Reference().SetVisible(False)
    tuned = tune.tune(bd, W, H)
    print("tuning:", tuned)
    full = [(0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, H - 0.4), (0.4, H - 0.4)]
    for ly, net in L["outer"].items():
        add_zone(bd, net, ly, full, net + "_" + ly)
    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
    pcbnew.SaveBoard(pcb_path, bd)
    open(os.path.join(projdir, name + ".kicad_pro"), "w").write(pro)
    set_stackup(pcb_path, name)

    # routed-length report (CSI pair skew, FPD launch length)
    lens, vias = {}, {}
    for t in bd.GetTracks():
        n = t.GetNetname()
        if isinstance(t, pcbnew.PCB_VIA):
            vias[n] = vias.get(n, 0) + 1
        else:
            lens[n] = lens.get(n, 0) + pcbnew.ToMM(t.GetLength())
    rep = {"narrowed_inner_segments": narrowed, "tuning": tuned, "csi_pairs": {}, "rf": {}}
    for n in sorted(lens):
        if n.startswith("CSI") and n.endswith("_P"):
            m = n[:-2] + "_N"
            rep["csi_pairs"][n[:-2]] = dict(p_mm=round(lens[n], 2), n_mm=round(lens.get(m, 0), 2),
                                            skew_mm=round(abs(lens[n] - lens.get(m, 0)), 2),
                                            vias=(vias.get(n, 0), vias.get(m, 0)))
        if re.match(r"^(COAX\d*$|DES\d_RIN\d[PN]$|DOUT[PN]$)", n):
            rep["rf"][n] = dict(mm=round(lens[n], 2), vias=vias.get(n, 0))
    json.dump(rep, open(os.path.join(projdir, "out", "route_lengths.json"), "w"), indent=1)
    print("tracks", sum(1 for _ in bd.GetTracks()), "narrowed", narrowed)


def redsn(projdir, name):
    """preroute board + current SES -> DSN that keeps the existing wiring, for another routing round."""
    bd = pcbnew.LoadBoard(os.path.join(projdir, name + ".kicad_pcb"))
    assert pcbnew.ImportSpecctraSES(bd, os.path.join(projdir, "out", name + ".ses"))
    assert pcbnew.ExportSpecctraDSN(bd, os.path.join(projdir, "out", name + "_next.dsn"))


if __name__ == "__main__":
    {"place": place, "finish": finish, "redsn": redsn}[sys.argv[1]](sys.argv[2], sys.argv[3])
