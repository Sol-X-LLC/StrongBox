#!/usr/bin/env python3
"""Deterministic KiCad 10 schematic + symbol-library writer for T1004625.

Every UUID is uuid5(NAMESPACE, <stable key>) so regenerating from the same inputs is byte-identical.
Connectivity is by local net labels on 2.54 mm wire stubs at every pin; unconnected pins get no_connect
markers; nets that contain power_in pins but no power_out driver get a PWR_FLAG.
"""
import uuid

NS = uuid.UUID("6f1d7a2e-1004-4625-9d3c-5b0a7e2c1004")
LIB = "T1004625"
G = 2.54


def U(key):
    return str(uuid.uuid5(NS, key))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Symbol:
    """pins: list of dicts {num, name, type, side('L'|'R'), hidden?}. Pins on each side are stacked top-down."""

    def __init__(self, name, pins, ref_prefix="U", footprint="", datasheet="", description="", power_flag=False):
        self.name, self.pins, self.ref_prefix = name, pins, ref_prefix
        self.footprint, self.datasheet, self.description = footprint, datasheet, description
        self.power_flag = power_flag
        left = [p for p in pins if p["side"] == "L"]
        right = [p for p in pins if p["side"] == "R"]
        n = max(len(left), len(right), 1)
        maxname = max([len(p["name"]) for p in pins] + [4])
        self.hw = G * max(2, int((maxname * 0.65 + 1.5) / G + 1))  # half width of body
        self.top = G * ((n - 1) // 2 + 1)  # body top y (symbol coords, y up)
        self.pos = {}
        for side, lst in (("L", left), ("R", right)):
            for i, p in enumerate(lst):
                y = self.top - G - i * G if n > 1 else 0
                x = -(self.hw + G) if side == "L" else (self.hw + G)
                self.pos[p["num"]] = (x, y)
        self.bottom = self.top - G * (n + 1) if n > 1 else -G * 2

    def sexpr(self, libname):
        """Return symbol definition. libname: 'R' in .kicad_sym, 'T1004625:R' in schematic lib_symbols."""
        o = []
        base = libname.split(":")[-1]
        flags = "(exclude_from_sim no) (in_bom no) (on_board no)" if self.power_flag else "(exclude_from_sim no) (in_bom yes) (on_board yes)"
        pw = "(power) " if self.power_flag else ""
        o.append(f"\t(symbol {q(libname)} {pw}(pin_names (offset 1.016)) {flags}")
        ref = "#FLG" if self.power_flag else self.ref_prefix
        o.append(f"\t\t(property \"Reference\" {q(ref)} (at 0 {f(self.top + G)} 0) (effects (font (size 1.27 1.27)){' (hide yes)' if self.power_flag else ''}))")
        o.append(f"\t\t(property \"Value\" {q(base)} (at 0 {f(self.bottom - G)} 0) (effects (font (size 1.27 1.27))))")
        o.append(f"\t\t(property \"Footprint\" {q(self.footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))")
        o.append(f"\t\t(property \"Datasheet\" {q(self.datasheet)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))")
        o.append(f"\t\t(property \"Description\" {q(self.description)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))")
        o.append(f"\t\t(symbol {q(base + '_0_1')}")
        if self.power_flag:
            o.append(f"\t\t\t(polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))")
        else:
            o.append(f"\t\t\t(rectangle (start {f(-self.hw)} {f(self.top)}) (end {f(self.hw)} {f(self.bottom)}) (stroke (width 0.254) (type default)) (fill (type background)))")
        o.append("\t\t)")
        o.append(f"\t\t(symbol {q(base + '_1_1')}")
        for p in self.pins:
            x, y = self.pos[p["num"]]
            if self.power_flag:
                x, y, ang = 0, 0, 90
            else:
                ang = 0 if p["side"] == "L" else 180
            hide = " (hide yes)" if p.get("hidden") else ""
            o.append(f"\t\t\t(pin {p['type']} line (at {f(x)} {f(y)} {ang}) (length {f(G)}){hide} (name {q(p['name'])} (effects (font (size 1.0 1.0)))) (number {q(p['num'])} (effects (font (size 1.0 1.0)))))")
        o.append("\t\t)")
        o.append("\t\t(embedded_fonts no)")
        o.append("\t)")
        return "\n".join(o)


def write_symbol_lib(path, symbols):
    o = ['(kicad_symbol_lib (version 20241209) (generator "t1004625-gen") (generator_version "10.0")']
    for name in sorted(symbols):
        o.append(symbols[name].sexpr(name))
    o.append(")")
    open(path, "w").write("\n".join(o) + "\n")


class Schematic:
    def __init__(self, project, title, rev, date, company, comments=()):
        self.project, self.title, self.rev, self.date, self.company = project, title, rev, date, company
        self.comments = list(comments)
        self.root_uuid = U("root-sheet")
        self.symbols_used = {}
        self.items = []  # strings
        self.instances = []  # (ref, sym, value, footprint, x, y, pinnets)
        self.flag_n = 0

    def place(self, ref, sym, value, x, y, pinnets, extra_props=None):
        """pinnets: {pinnum: netname | None}. None -> no_connect."""
        self.symbols_used[sym.name] = sym
        self.instances.append(dict(ref=ref, sym=sym, value=value, x=x, y=y, pinnets=pinnets, props=extra_props or {}))

    def _label(self, x, y, name, ang, key):
        just = "left bottom" if ang == 0 else "right bottom"
        self.items.append(f"\t(label {q(name)} (at {f(x)} {f(y)} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(U('lbl:' + key))}))")

    def _wire(self, x1, y1, x2, y2, key):
        self.items.append(f"\t(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid {q(U('w:' + key))}))")

    def render(self, flag_sym, flag_origin):
        out_items = []
        # nets -> pin types to decide PWR_FLAG
        net_types = {}
        for inst in self.instances:
            sym = inst["sym"]
            for p in sym.pins:
                net = inst["pinnets"].get(p["num"], None)
                if net:
                    net_types.setdefault(net, set()).add(p["type"])
        for inst in self.instances:
            sym, X, Y = inst["sym"], inst["x"], inst["y"]
            for p in sym.pins:
                px, py = sym.pos[p["num"]]
                sx, sy = X + px, Y - py
                net = inst["pinnets"].get(p["num"], None)
                key = f"{inst['ref']}:{p['num']}"
                if net is None:
                    self.items.append(f"\t(no_connect (at {f(sx)} {f(sy)}) (uuid {q(U('nc:' + key))}))")
                    continue
                if p["side"] == "L":
                    self._wire(sx, sy, sx - G, sy, key)
                    self._label(sx - G, sy, net, 180, key)
                else:
                    self._wire(sx, sy, sx + G, sy, key)
                    self._label(sx + G, sy, net, 0, key)
        flagged = sorted(n for n, t in net_types.items() if "power_in" in t and "power_out" not in t)
        fx, fy = flag_origin
        for i, net in enumerate(flagged):
            self.flag_n += 1
            x, y = fx + (i % 8) * 8 * G, fy + (i // 8) * 4 * G
            ref = f"#FLG{self.flag_n:02d}"
            self.place(ref, flag_sym, "PWR_FLAG", x, y, {"1": net})
            # pin at symbol origin, points up (90): wire down from pin to label
            self._wire(x, y, x, y + G, "flag:" + net)
            self.items.append(f"\t(label {q(net)} (at {f(x)} {f(y + G)} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid {q(U('lbl:flag:' + net))}))")
        return flagged

    def write(self, path, flag_sym, flag_origin):
        flagged = self.render(flag_sym, flag_origin)
        o = [f'(kicad_sch (version 20250114) (generator "t1004625-gen") (generator_version "10.0")',
             f"\t(uuid {q(self.root_uuid)})", '\t(paper "A0")', "\t(title_block", f"\t\t(title {q(self.title)})",
             f"\t\t(date {q(self.date)})", f"\t\t(rev {q(self.rev)})", f"\t\t(company {q(self.company)})"]
        for i, c in enumerate(self.comments, 1):
            o.append(f"\t\t(comment {i} {q(c)})")
        o.append("\t)")
        o.append("\t(lib_symbols")
        for name in sorted(self.symbols_used):
            o.append(self.symbols_used[name].sexpr(f"{LIB}:{name}"))
        o.append("\t)")
        o += self.items
        for inst in sorted(self.instances, key=lambda d: d["ref"]):
            sym = inst["sym"]
            su = U("sym:" + inst["ref"])
            inst["uuid"] = su
            X, Y = inst["x"], inst["y"]
            pwr = sym.power_flag
            o.append(f"\t(symbol (lib_id {q(LIB + ':' + sym.name)}) (at {f(X)} {f(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom {'no' if pwr else 'yes'}) (on_board {'no' if pwr else 'yes'}) (dnp no) (uuid {q(su)})")
            o.append(f"\t\t(property \"Reference\" {q(inst['ref'])} (at {f(X)} {f(Y - sym.top - G)} 0) (effects (font (size 1.27 1.27)){' (hide yes)' if pwr else ''}))")
            o.append(f"\t\t(property \"Value\" {q(inst['value'])} (at {f(X)} {f(Y - sym.bottom + G)} 0) (effects (font (size 1.27 1.27))))")
            o.append(f"\t\t(property \"Footprint\" {q(sym.footprint)} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))")
            o.append(f"\t\t(property \"Datasheet\" {q(sym.datasheet)} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))")
            o.append(f"\t\t(property \"Description\" \"\" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))")
            for k, v in sorted(inst["props"].items()):
                o.append(f"\t\t(property {q(k)} {q(v)} (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))")
            for p in sym.pins:
                o.append(f"\t\t(pin {q(p['num'])} (uuid {q(U('pin:' + inst['ref'] + ':' + p['num']))}))")
            o.append(f"\t\t(instances (project {q(self.project)} (path {q('/' + self.root_uuid)} (reference {q(inst['ref'])}) (unit 1))))")
            o.append("\t)")
        o.append(f"\t(sheet_instances (path \"/\" (page \"1\")))")
        o.append("\t(embedded_fonts no)")
        o.append(")")
        open(path, "w").write("\n".join(o) + "\n")
        return flagged
