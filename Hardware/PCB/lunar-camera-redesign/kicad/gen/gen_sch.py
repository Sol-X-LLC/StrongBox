"""design.py -> <board>.kicad_sch, project symbol lib, footprint lib, lib tables, .kicad_pro."""
import json, os, sys, uuid
from design import BOARDS, SYM

NS = uuid.UUID("6b1f7c1e-2f0a-4a53-9d5e-0c7f1f3a9b11")
def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))

TYPE = {"in": "input", "out": "output", "bi": "bidirectional", "pas": "passive", "pi": "power_in",
        "po": "power_out", "oc": "open_collector", "nc": "no_connect"}
FONT = "(effects (font (size 1.27 1.27)))"


def geometry(sym):
    pl = SYM[sym]
    n = len(pl)
    nl = (n + 1) // 2
    w = 2.54 if n <= 3 else 15.24
    h = (nl - 1) * 2.54
    res = []
    for i, (num, name, t) in enumerate(pl):
        left = i < nl
        row = i if left else i - nl
        x = -(w + 2.54) if left else (w + 2.54)
        y = h / 2 - row * 2.54          # symbol coords: y up
        res.append((num, name, t, x, round(y, 3), 0 if left else 180))
    return res, w, h


def symbol_def(sym, libprefix):
    res, w, h = geometry(sym)
    name = libprefix + sym
    out = ['(symbol "%s" (pin_names (offset 0.5)) (exclude_from_sim no) (in_bom yes) (on_board yes)' % name]
    for k, v, hide in (("Reference", "U", ""), ("Value", sym, ""), ("Footprint", "", "(hide yes)"),
                       ("Datasheet", "", "(hide yes)"), ("Description", "", "(hide yes)"), ("MPN", "", "(hide yes)")):
        out.append('(property "%s" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) %s))' % (k, v, hide))
    out.append('(symbol "%s_1_1"' % sym)
    out.append('(rectangle (start %g %g) (end %g %g) (stroke (width 0.254) (type default)) (fill (type background)))'
               % (-w, h / 2 + 2.54, w, -h / 2 - 2.54))
    for num, pname, t, x, y, ang in res:
        out.append('(pin %s line (at %g %g %d) (length 2.54) (name "%s" %s) (number "%s" %s))'
                   % (TYPE[t], x, y, ang, pname, FONT, num, FONT))
    out.append("))")
    return "\n".join(out)


FLAG_DEF = ('(symbol "%sPWR_FLAG" (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) '
            '(exclude_from_sim no) (in_bom yes) (on_board yes)'
            '(property "Reference" "#FLG" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
            '(property "Value" "PWR_FLAG" (at 0 3 0) (effects (font (size 1.27 1.27))))'
            '(symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 2.54) (name "pwr" ' + FONT +
            ') (number "1" ' + FONT + '))))')


def write_sch(board, outdir):
    name = board.name
    sheet_uuid = uid(name, "sheet")
    used = sorted({p["sym"] for p in board.parts})
    # nets needing PWR_FLAG: has a power_in pin but no power_out pin
    ptypes = {}
    for p in board.parts:
        tmap = {num: t for num, _, t in SYM[p["sym"]]}
        for num, net in p["nets"].items():
            ptypes.setdefault(net, []).append(tmap[num])
    flags = sorted(n for n, t in ptypes.items() if "pi" in t and "po" not in t)
    body, x, y, rowh = [], 30.0, 30.0, 0.0
    PAGE_W = 1150.0
    groups = {}
    for p in board.parts:
        groups.setdefault(p["group"], []).append(p)

    def glabel(net, lx, ly, ang, key):
        just = "right" if ang == 180 else "left"
        return ('(global_label "%s" (shape passive) (at %g %g %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s")'
                ' (property "Intersheetrefs" "${INTERSHEET_REFS}" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes))))'
                % (net, lx, ly, ang, just, uid(name, "gl", key), lx, ly))

    def snap(v):
        return round(round(v / 2.54) * 2.54, 3)

    for gname, parts in groups.items():
        if x > 30:
            x, y, rowh = 30.0, y + rowh + 12, 0.0
        body.append('(text "%s" (exclude_from_sim no) (at %g %g 0) (effects (font (size 3 3)) (justify left)) (uuid "%s"))'
                    % (gname.upper(), 30, y - 4, uid(name, "title", gname)))
        for p in parts:
            res, w, h = geometry(p["sym"])
            maxlab = max([len(n) for n in p["nets"].values()] + [4])
            cell_w = 2 * (w + 2.54) + 2 * (maxlab * 1.2 + 4)
            cell_h = h + 16
            if x + cell_w > PAGE_W:
                x, y, rowh = 30.0, y + rowh, 0.0
            cx, cy = snap(x + cell_w / 2), snap(y + cell_h / 2)
            x += cell_w
            rowh = max(rowh, cell_h)
            u = uid(name, "sym", p["ref"])
            p["uuid"] = u
            dnp = "yes" if "DNP" in p["value"] else "no"
            s = ['(symbol (lib_id "lunar:%s") (at %g %g 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp %s) (uuid "%s")'
                 % (p["sym"], cx, cy, dnp, u)]
            for k, v, dy, hide in (("Reference", p["ref"], -h / 2 - 6.5, ""), ("Value", p["value"], h / 2 + 6, ""),
                                   ("Footprint", p["fp"], 0, "(hide yes)"), ("Datasheet", "", 0, "(hide yes)"),
                                   ("Description", "", 0, "(hide yes)"), ("MPN", p["mpn"], 0, "(hide yes)")):
                s.append('(property "%s" "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) %s))' % (k, v, cx, snap(cy + dy), hide))
            for num, *_ in res:
                s.append('(pin "%s" (uuid "%s"))' % (num, uid(name, p["ref"], num)))
            s.append('(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (name, sheet_uuid, p["ref"]))
            s.append(")")
            body.append("\n".join(s))
            for num, pname, t, px, py, ang in res:
                ax, ay = round(cx + px, 3), round(cy - py, 3)
                net = p["nets"].get(num)
                if net is None:
                    body.append('(no_connect (at %g %g) (uuid "%s"))' % (ax, ay, uid(name, "nc", p["ref"], num)))
                else:
                    body.append(glabel(net, ax, ay, 180 if ang == 0 else 0, p["ref"] + ":" + num))
    # power flags
    y = y + rowh + 20
    x = 30.0
    body.append('(text "POWER FLAGS (nets fed through passives/connectors)" (exclude_from_sim no) (at 30 %g 0) (effects (font (size 3 3)) (justify left)) (uuid "%s"))'
                % (y - 8, uid(name, "title", "flags")))
    for i, net in enumerate(flags):
        if x > PAGE_W - 40:
            x, y = 30.0, y + 20
        cx, cy = snap(x + 20), snap(y)
        x += 45
        ref = "#FLG%02d" % (i + 1)
        u = uid(name, "flag", net)
        body.append('(symbol (lib_id "lunar:PWR_FLAG") (at %g %g 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "%s")'
                    '(property "Reference" "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes)))'
                    '(property "Value" "PWR_FLAG" (at %g %g 0) %s)'
                    '(pin "1" (uuid "%s")) (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))'
                    % (cx, cy, u, ref, cx, cy, cx, cy - 5, FONT, uid(name, "flagpin", net), name, sheet_uuid, ref))
        body.append(glabel(net, cx, cy, 0, "flag:" + net))
    page_h = y + 40
    libs = [symbol_def(s, "lunar:") for s in used] + [FLAG_DEF % "lunar:"]
    sch = ('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s")\n'
           '(paper "User" %g %g)\n(title_block (title "%s") (comment 1 "Generated from gen/design.py - edit there, not here")'
           ' (comment 2 "NOT fab-ready: see README residual list"))\n(lib_symbols\n%s)\n%s\n'
           '(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n'
           % (sheet_uuid, PAGE_W + 30, round(page_h), name, "\n".join(libs), "\n".join(body)))
    open(os.path.join(outdir, name + ".kicad_sch"), "w").write(sch)
    lib = '(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n%s)\n' % (
        "\n".join([symbol_def(s, "") for s in sorted(SYM)] + [FLAG_DEF % ""]))
    open(os.path.join(outdir, "lunar.kicad_sym"), "w").write(lib)
    open(os.path.join(outdir, "sym-lib-table"), "w").write(
        '(sym_lib_table (version 7) (lib (name "lunar")(type "KiCad")(uri "${KIPRJMOD}/lunar.kicad_sym")(options "")(descr "")))\n')
    return flags


# ---------------------------------------------------------------- footprints
def pad(num, kind, shape, x, y, sx, sy, drill=None, layers=None):
    d = "(drill %g)" % drill if drill else ""
    layers = layers or ('"F.Cu" "F.Mask" "F.Paste"' if kind == "smd" else '"*.Cu" "*.Mask"')
    return '(pad "%s" %s %s (at %g %g) (size %g %g) %s (layers %s))' % (num, kind, shape, x, y, sx, sy, d, layers)


def fp_file(name, pads, courtyard, descr):
    x1, y1, x2, y2 = courtyard
    rect = lambda layer, w: ('(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type default)) (fill no) (layer "%s"))'
                             % (x1, y1, x2, y2, w, layer))
    return ('(footprint "%s" (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")\n'
            '(descr "%s")\n(property "Reference" "REF**" (at 0 %g 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
            '(property "Value" "%s" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
            '(attr %s)\n%s\n%s\n%s\n)\n') % (name, descr, y1 - 1, name, y2 + 1, "smd", rect("F.CrtYd", 0.05),
                                           rect("F.Fab", 0.1), "\n".join(pads))


def write_fplib(outdir):
    d = os.path.join(outdir, "lunar.pretty")
    os.makedirs(d, exist_ok=True)
    # Samtec QTH-060-01-H-D-A, from Samtec print "QTH-XXX-XX-X-D-XXX" rev M
    pads = []
    for bank, x0 in ((0, -17.2515), (1, 2.7515)):
        for i in range(30):
            n = bank * 60 + 2 * i + 1
            pads.append(pad(n, "smd", "rect", x0 + 0.5 * i, -3.086, 0.305, 1.45))
            pads.append(pad(n + 1, "smd", "rect", x0 + 0.5 * i, 3.086, 0.305, 1.45))
        c1 = x0 + 7.25 - 8.4455
        for k, (off, ln) in enumerate(((0, 2.54), (5.271, 4.70), (11.621, 4.70), (16.892, 2.54))):
            pads.append(pad(121 + bank * 4 + k, "smd", "rect", c1 + off, 0, ln, 0.64))
    for sx in (-19.24, 19.24):
        pads.append(pad("", "np_thru_hole", "circle", sx, -2.03, 1.02, 1.02, 1.02))
    open(os.path.join(d, "Samtec_QTH-060-01-H-D-A.kicad_mod"), "w").write(fp_file(
        "Samtec_QTH-060-01-H-D-A", pads, (-20.3, -4.1, 20.3, 4.1), "Samtec QTH-060-01-x-D-A land pattern, Samtec print rev M"))
    # FAKRA right angle plug: derived from the mechanical drawing only (MB_355 not obtained)
    pads = [pad(2, "thru_hole", "circle", sx, sy, 2.3, 2.3, 1.5) for sx in (-3.0, 3.0) for sy in (0, 7.0)]
    pads.append(pad(1, "smd", "rect", 0, 0.68, 1.2, 1.4))
    open(os.path.join(d, "Rosenberger_59S2AQ-40MT5_UNVERIFIED_LAND.kicad_mod"), "w").write(fp_file(
        "Rosenberger_59S2AQ-40MT5_UNVERIFIED_LAND", pads, (-4.5, -2.8, 4.5, 8.8),
        "UNVERIFIED land pattern from datasheet mechanical views; get Rosenberger MB_355 before fab"))
    open(os.path.join(d, "L_Coilcraft_1008PS_UNVERIFIED_LAND.kicad_mod"), "w").write(fp_file(
        "L_Coilcraft_1008PS_UNVERIFIED_LAND", [pad(1, "smd", "rect", -1.6, 0, 1.0, 3.0), pad(2, "smd", "rect", 1.6, 0, 1.0, 3.0)],
        (-2.4, -2.15, 2.4, 2.15), "UNVERIFIED land for a 3.8x3.8 mm 1008PS inductor; take Coilcraft's land pattern before fab"))
    open(os.path.join(outdir, "fp-lib-table"), "w").write(
        '(fp_lib_table (version 7) (lib (name "lunar")(type "KiCad")(uri "${KIPRJMOD}/lunar.pretty")(options "")(descr "")))\n')


def netclass(name, track, clearance, via=0.55, drill=0.3, dpw=0.18, dpg=0.18, prio=0):
    return {"name": name, "track_width": track, "clearance": clearance, "via_diameter": via, "via_drill": drill,
            "diff_pair_width": dpw, "diff_pair_gap": dpg, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "bus_width": 12, "wire_width": 6, "line_style": 0, "priority": prio,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "tuning_profile": ""}


def write_pro(board, outdir, widths):
    nets = sorted({n for p in board.parts for n in p["nets"].values()})
    assign = []
    for n in nets:
        cls = None
        if n.startswith("CSI"):
            cls = "CSI_100R_DIFF"
        elif "RIN" in n or n.startswith("DOUT"):
            cls = "CSI_100R_DIFF"   # TI: coupled 100 ohm from the SerDes pins to the AC caps
        elif n.startswith("COAX") and "_P" not in n and "_TN" not in n:
            cls = "RF_50R"
        elif n in ("VIN_RAW", "VIN_F", "VIN_RP", "V12"):
            cls = "PWR12"
        elif n.startswith(("VPOC", "1V8", "3V8", "2V8", "COAX")) or n.endswith("SW"):
            cls = "PWR"
        if cls:
            assign.append({"netclass": cls, "pattern": n})
    pro = {
        "meta": {"filename": board.name + ".kicad_pro", "version": 3},
        "net_settings": {"meta": {"version": 4}, "classes": [
            netclass("Default", 0.15, 0.127, prio=2147483647),
            netclass("CSI_100R_DIFF", widths["diff_w"], 0.127, 0.5, 0.25, widths["diff_w"], widths["diff_g"], 0),
            netclass("RF_50R", widths["se_w"], 0.127, prio=1),
            netclass("PWR", 0.3, 0.127, prio=2),
            netclass("PWR12", 0.4, 0.127, 0.6, 0.3, prio=3),
        ], "netclass_patterns": assign, "netclass_assignments": None, "net_colors": None},
        "board": {"design_settings": {"rules": {
            "min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.45, "min_through_hole_diameter": 0.2,
            "min_via_annular_width": 0.1, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.2,
            "min_hole_to_hole": 0.25, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1,
            "solder_mask_to_copper_clearance": 0.0, "min_resolved_spokes": 1}}},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    }
    json.dump(pro, open(os.path.join(outdir, board.name + ".kicad_pro"), "w"), indent=1)


if __name__ == "__main__":
    root = sys.argv[1]
    widths = json.load(open(sys.argv[2]))
    for bname, fn in BOARDS.items():
        b = fn()
        out = os.path.join(root, bname)
        os.makedirs(out, exist_ok=True)
        flags = write_sch(b, out)
        write_fplib(out)
        write_pro(b, out, widths)
        print(bname, len(b.parts), "parts; PWR_FLAG on", len(flags), "nets")
