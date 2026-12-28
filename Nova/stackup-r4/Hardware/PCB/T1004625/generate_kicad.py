#!/usr/bin/env python3
"""Generate the T1004625 KiCad 10 schematic, libraries, project and PCB.

Run with KiCad 10's Python (pcbnew) and kicad-cli 10.0.x on PATH. Inputs: design.py (netlist),
si-geometry.json (field-solver result) and routes.json (copper saved by
route.py). Output is deterministic: UUIDs come from uuid5 / a seeded KIID.

FILE FORMAT (changed 2026-12-27). Every KiCad file this script leaves behind is in the format of the
running KiCad 10:
  - board: written by pcbnew itself.
  - schematic and symbol library: this script composes them as plain text in the KiCad 9.0 s-expression
    syntax (file tokens 20250114 / 20241209, labelled honestly as generator_version "9.0") in a scratch
    directory, then kicad10_resave() loads and saves them with kicad-cli 10.0.x and checks the tokens. The
    hand-written text never reaches the output directory. Before this change the KiCad 9 text was written
    straight into the tree with a "10.0" label.
  - footprints (T1004625.pretty): checked in, KiCad 10 format, with pinned ids. load_fp() reads an id-free
    copy in creation order so that the seeded ids of the board do not move (deliverable/tree_tools.py).
Check that the tree has not regressed: deliverable/regen_tree.sh --check (format + byte-for-byte replay).
The replay gives the board BEFORE two scripted, idempotent text steps that are not part of this script:
stackup/apply_stackup.py and deliverable/tree_tools.py title-block. regen_tree.sh runs all three.
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, uuid
import pcbnew
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("T1004625_OUT", HERE)
NAME = "T1004625-Orin-Camera-Connection"
STOCK = "/usr/share/kicad/footprints/"
GEO = json.load(open(os.path.join(HERE, "si-geometry.json")))
BW, BH = 150.0, 140.0
NS = uuid.UUID("b6b8c6a2-1004-4625-9e4b-000000000001")
sys.path.insert(0, os.path.join(HERE, "deliverable"))
import tree_tools as TT                                  # pinned footprint ids: fp-replay copy
KICAD_CLI = os.environ.get("KICAD_CLI", "kicad-cli")
RAW_TOKEN = {"kicad_sch": "20250114", "kicad_sym": "20241209"}   # KiCad 9.0 syntax of the composed text


def kicad10_resave(raw):
    """raw: {file name: composed KiCad 9 syntax text}. Load + save each with kicad-cli 10.0.x in a scratch
    directory, check that the saved file carries the running KiCad's token, then move it to OUT."""
    ver = subprocess.run([KICAD_CLI, "version"], capture_output=True, text=True).stdout.strip()
    if not ver.startswith("10.0."):
        raise SystemExit(f"generate_kicad.py needs kicad-cli 10.0.x to save the schematic in KiCad 10 format; found '{ver or 'none'}'")
    with tempfile.TemporaryDirectory() as t:
        for name, text in raw.items():
            open(os.path.join(t, name), "w").write(text)
        # a project file beside the schematic gives KiCad the project name it stores in every symbol instance
        json.dump({"meta": {"filename": f"{NAME}.kicad_pro", "version": 3}}, open(os.path.join(t, f"{NAME}.kicad_pro"), "w"))
        for name in raw:
            kind = name.rsplit(".", 1)[-1]
            if kind not in RAW_TOKEN:
                continue
            cmd = [KICAD_CLI, "sch" if kind == "kicad_sch" else "sym", "upgrade", "--force", name]
            r = subprocess.run(cmd, cwd=t, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"{' '.join(cmd)} failed: {r.stderr[-400:]}")
            head = open(os.path.join(t, name)).read(400)
            tok = re.search(r"\(version (\d+)\)", head)
            if not tok or tok.group(1) <= RAW_TOKEN[kind] or '(generator_version "10.0")' not in head:
                raise SystemExit(f"{name}: not saved in KiCad 10 format (header: {head[:120]!r})")
        for name in raw:
            shutil.copyfile(os.path.join(t, name), os.path.join(OUT, name))


def U(key):
    return str(uuid.uuid5(NS, key))


def mm(v):
    return pcbnew.FromMM(float(v))


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) (hide yes))"


# ====================================================== schematic / symbols
def symbol_geometry(name):
    pins = D.SYMS[name]["pins"]
    nleft = (len(pins) + 1) // 2
    h = nleft * 2.54 + 2.54
    out = []
    top = (nleft - 1) // 2 * 2.54
    for i, (num, pname, ptype) in enumerate(pins):
        left = i < nleft
        row = i if left else i - nleft
        out.append((num, pname, ptype, -15.24 if left else 15.24, top - row * 2.54, 0 if left else 180))
    return out, top + 2.54, top - (nleft - 1) * 2.54 - 2.54


def symbol_text(name, libid):
    pins, ytop, ybot = symbol_geometry(name)
    ref = D.SYMS[name]["ref"]
    s = [f'(symbol {q(libid)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'  (property "Reference" "{ref}" (at 0 {ytop + 2.54:.2f} 0) {FONT})',
         f'  (property "Value" {q(name)} (at 0 {ybot - 2.54:.2f} 0) {FONT})',
         f'  (property "Footprint" "" (at 0 0 0) {HIDE})',
         f'  (property "Datasheet" "" (at 0 0 0) {HIDE})',
         f'  (property "Description" "" (at 0 0 0) {HIDE})',
         f'  (symbol {q(name + "_1_1")}',
         f'    (rectangle (start -12.7 {ytop:.2f}) (end 12.7 {ybot:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))']
    for num, pname, ptype, x, y, ang in pins:
        s.append(f'    (pin {ptype} line (at {x:.2f} {y:.2f} {ang}) (length 2.54) (name {q(pname)} {FONT}) (number {q(num)} {FONT}))')
    s += ['  )', ')']
    return "\n".join(s)


FLAG_SYM = """(symbol {libid} (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))
)"""


def glabel(net, x, y, ang, key):
    just = "right" if ang == 180 else "left"
    return (f'(global_label {q(net)} (shape passive) (at {x:.2f} {y:.2f} {ang}) (effects (font (size 1.0 1.0)) (justify {just})) '
            f'(uuid "{U(key)}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:.2f} {y:.2f} 0) {HIDE}))')


def write_schematic():
    root = U("sheet")
    names = sorted(D.SYMS)
    raw = {}
    raw["T1004625.kicad_sym"] = (
        '(kicad_symbol_lib (version 20241209) (generator "t1004625_gen") (generator_version "9.0")\n'
        + "\n".join(symbol_text(n, n) for n in names)
        + "\n" + FLAG_SYM.replace("{libid}", '"PWR_FLAG"') + "\n)\n")
    body = []
    # place symbols column-wise, grouped by block, on a 2.54 mm grid
    order = sorted(D.PARTS, key=lambda r: (D.PARTS[r]["block"], -len(D.PARTS[r]["pins"]),
                                           re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))
    colw, pageh = 76.2, 797.56
    col, y = 0, 25.4
    for ref in order:
        p = D.PARTS[ref]
        pins, ytop, ybot = symbol_geometry(p["sym"])
        need = (ytop - ybot) + 10.16
        if y + need > pageh:
            col, y = col + 1, 25.4
        x = 50.8 + col * colw
        cy = y + math.ceil((ytop + 5.08) / 2.54) * 2.54
        y += math.ceil(need / 2.54) * 2.54
        dnp = "yes" if p["dnp"] else "no"
        s = [f'(symbol (lib_id "T1004625:{p["sym"]}") (at {x:.2f} {cy:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref.startswith("TP") else "yes"}) (on_board yes) (dnp {dnp}) (uuid "{U("sym" + ref)}")',
             f'  (property "Reference" {q(ref)} (at {x:.2f} {cy - ytop - 1.27:.2f} 0) {FONT})',
             f'  (property "Value" {q(p["value"])} (at {x:.2f} {cy - ybot + 1.27:.2f} 0) {FONT})',
             f'  (property "Footprint" {q(p["fp"])} (at {x:.2f} {cy:.2f} 0) {HIDE})',
             f'  (property "Datasheet" "" (at {x:.2f} {cy:.2f} 0) {HIDE})',
             f'  (property "Description" "" (at {x:.2f} {cy:.2f} 0) {HIDE})',
             f'  (property "MPN" {q(p["mpn"])} (at {x:.2f} {cy:.2f} 0) {HIDE})']
        s += [f'  (pin {q(n[0])} (uuid "{U("pin" + ref + n[0])}"))' for n in pins]
        s.append(f'  (instances (project "{NAME}" (path "/{root}" (reference {q(ref)}) (unit 1)))))')
        body.append("\n".join(s))
        for num, pname, ptype, dx, dy, ang in pins:
            px, py = x + dx, cy - dy
            net = p["pins"][num]
            if net:
                body.append(glabel(net, px, py, 180 if ang == 0 else 0, f"lbl{ref}.{num}"))
            else:
                body.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid "{U("nc" + ref + num)}"))')
    pagew = 50.8 + (col + 1) * colw
    for i, net in enumerate(D.FLAGS, 1):
        x, yy, ref = 50.8 + (i - 1) % 14 * 38.1, pageh + 12.7 + (i - 1) // 14 * 12.7, f"#FLG{i:02d}"
        body.append(f'(symbol (lib_id "T1004625:PWR_FLAG") (at {x:.2f} {yy:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U("flag" + net)}")\n'
                    f'  (property "Reference" "{ref}" (at {x:.2f} {yy - 2.54:.2f} 0) {HIDE})\n'
                    f'  (property "Value" "PWR_FLAG" (at {x:.2f} {yy - 5.08:.2f} 0) {FONT})\n'
                    f'  (pin "1" (uuid "{U("flagpin" + net)}"))\n'
                    f'  (instances (project "{NAME}" (path "/{root}" (reference "{ref}") (unit 1)))))')
        body.append(glabel(net, x, yy, 0, "flaglbl" + net))
    libs = [symbol_text(n, "T1004625:" + n) for n in names] + [FLAG_SYM.replace("{libid}", '"T1004625:PWR_FLAG"')]
    head = [f'(kicad_sch (version 20250114) (generator "t1004625_gen") (generator_version "9.0")',
            f'(uuid "{root}")',
            f'(paper "User" {pagew:.0f} 850)',
            '(title_block (title "T1004625 Orin Camera Connection - dual CYUSB3314-88LTXS USB 3 hub") (date "2026-12-25") (rev "B-PRELIM") '
            '(company "StrongBox / Lunar Lander GNC") (comment 1 "NOT fabrication-ready. See Notes.md."))',
            "(lib_symbols"] + libs + [")"]
    raw[f"{NAME}.kicad_sch"] = "\n".join(head + body + ['(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)", ")"]) + "\n"
    raw["sym-lib-table"] = '(sym_lib_table (version 7)\n  (lib (name "T1004625") (type "KiCad") (uri "${KIPRJMOD}/T1004625.kicad_sym") (options "") (descr "")))\n'
    kicad10_resave(raw)


# ====================================================== footprints
def write_footprints():
    """The project footprints (T1004625.pretty, KiCad 10 format) are checked in; only the library table is written."""
    if OUT != HERE:                  # scratch builds need the checked-in library beside the board
        shutil.copytree(f"{HERE}/T1004625.pretty", f"{OUT}/T1004625.pretty", dirs_exist_ok=True)
    with open(f"{OUT}/fp-lib-table", "w") as f:
        f.write('(fp_lib_table (version 7)\n  (lib (name "T1004625") (type "KiCad") (uri "${KIPRJMOD}/T1004625.pretty") (options "") (descr "")))\n')


# ====================================================== placement
HUB_XY = {"U1": (70.0, 37.0), "U2": (70.0, 93.0)}   # puts every QFN pad centre on the 0.1 mm routing grid
PORT_Y = {3: 16.25, 4: 36.85, 5: 57.45, 6: 82.55, 7: 103.15, 8: 123.75}   # >= 20.4 mm pitch: locking plug overmold is 19.4 mm
FIXED = {}  # ref -> (x, y, rot)
FIXED.update({k: (x, y, 0) for k, (x, y) in HUB_XY.items()})
# connector x and y are chosen so the corridor between the two SMT pad rows, and every B-row pad, is on the routing grid
for j, y in ((1, 37.05), (2, 93.05)):
    FIXED[f"J{j}"] = (4.935, y, 270)
    FIXED[f"UM{j}"] = (18.0, round(y - 0.05, 2), 180)
for p, y in PORT_Y.items():
    FIXED[f"J{p}"] = (BW - 4.935, y, 90)
    FIXED[f"UM{p}"] = (BW - 18.0, round(y - 0.05, 2), 0)
FIXED.update({"J9": (40.0, 6.5, 0), "J10": (22.0, BH - 7.0, 0), "J11": (105.0, BH - 7.0, 0),
              "US1": (45.0, BH - 17.0, 90), "US2": (64.0, BH - 17.0, 90), "D9": (52.0, 6.0, 0),
              "U3": (34.0, 16.0, 0), "U4": (34.0, 114.0, 0),
              "U5": (46.0, 20.0, 0), "U7": (46.0, 56.0, 0), "U6": (46.0, 110.0, 0), "U8": (46.0, 76.0, 0),
              "TP%d" % (len(D.TESTPOINTS) - 3): (20.0, 4.0, 0), "TP%d" % (len(D.TESTPOINTS) - 2): (100.0, 4.0, 0),
              "TP%d" % (len(D.TESTPOINTS) - 1): (15.0, 134.0, 0), "TP%d" % len(D.TESTPOINTS): (138.0, 131.0, 0)})
# crystal and load caps within 10 mm of hub pins 68 / 69
for hi, (hx, hy) in enumerate(HUB_XY.values(), 1):
    cin, cout = D.XTAL_CAPS[hi]
    FIXED.update({f"Y{hi}": (hx + 4.0, hy - 8.0, 0), cin: (hx + 1.7, hy - 8.2, 90), cout: (hx + 6.3, hy - 8.0, 90)})
# ESD arrays in a column just inboard of each receptacle, on the line of the pairs they protect
for j in range(1, 9):
    x, y, rot = FIXED[f"J{j}"]
    if rot == 90:
        FIXED.update({f"D{j}01": (BW - 10.3, y + 2.65, 180), f"D{j}03": (BW - 10.3, y, 180), f"D{j}02": (BW - 10.3, y - 2.65, 180)})
    else:
        FIXED.update({f"D{j}01": (10.3, y - 2.65, 0), f"D{j}03": (10.3, y, 0), f"D{j}02": (10.3, y + 2.65, 0)})
# Supports chosen by CalculiX screening of the mated-plug load (impact-electronics/ANALYSIS.md s12, simulation
# only). HOLES: M3 screws; no footprint courtyard closer than HOLE_CLEAR to a hole edge, and a copper keep-out
# of WASHER_R on every layer. GUIDES: enclosure edge grips (no holes, no copper change) where connectors and
# parts leave no legal hole, mainly the camera-port edge.
HOLES = [(4.0, 4.0), (76.0, 4.0), (132.0, 4.0), (20.0, 16.0), (100.0, 12.0), (86.0, 22.0), (116.0, 24.0),
         (36.0, 28.0), (14.0, 48.0), (36.0, 50.0), (116.0, 54.0), (86.0, 56.0), (48.0, 66.0), (20.0, 68.0),
         (75.0, 70.0), (96.0, 70.0), (132.0, 70.0), (114.0, 74.0), (4.0, 76.0), (28.0, 84.0), (114.0, 98.0),
         (8.0, 106.0), (22.0, 122.0), (4.0, 126.0), (92.0, 132.0)]
GUIDE_LEN, GUIDE_DEEP = 5.0, 1.35   # contact length along the edge and engagement in from it
GUIDES = ([("R", y) for y in (5.0, 26.5, 48.0, 71.0, 93.0, 114.0, 135.0)] + [("L", 26.5)] +
          [("T", x) for x in (34.5, 54.5, 114.5)] + [("B", x) for x in (15.0, 56.0, 68.0, 130.0)])


def guide_rect(edge, s):
    a, b, d = s - GUIDE_LEN / 2, s + GUIDE_LEN / 2, GUIDE_DEEP
    return {"L": (0, a, d, b), "R": (BW - d, a, BW, b), "T": (a, 0, b, d), "B": (a, BH - d, b, BH)}[edge]


HOLE_CLEAR = 5.0
# The automatic passive placement below was run against the earlier 14-hole pattern and routes.json is routed to
# that result. These positions are kept as placement exclusions only (no hole is drilled there unless in HOLES),
# so no part moves; tools/verify_netlist.py checks the real HOLES and GUIDES against the placed courtyards.
PLACEMENT_HOLES = [(4.0, 4.0), (75.0, 4.0), (132.0, 4.0), (132.0, 26.6), (132.0, 47.2), (4.0, 70.0), (75.0, 70.0),
                   (132.0, 70.0), (132.0, 92.8), (132.0, 113.4), (4.0, BH - 4.0), (83.0, BH - 4.0),
                   (BW - 4.0, BH - 4.0), (60.0, BH - 4.0)]
WASHER_R = 3.45                    # no signal copper inside this radius
PEDESTAL = 18.0                    # square cold-plate pedestal under each hub, B side (thermal-mech/DESIGN.md)


def ac_caps():
    """Series caps sit between the mux and its connector, in pin order; mux decoupling beside it."""
    for ref, p in D.PARTS.items():
        a, b = p["pins"].get("1"), p["pins"].get("2")
        if a and a.endswith("_M"):
            j, lane, pol = re.match(r"J(\d)_(TX\d)_([PN])_M", a).groups()
            x, y, rot = FIXED[f"UM{j}"]
            off = {("TX1", "N"): 1.25, ("TX1", "P"): 1.95, ("TX2", "P"): -0.6, ("TX2", "N"): 0.1}[(lane, pol)]
            FIXED[ref] = (x + 4.0, y + off, 0) if rot == 0 else (x - 4.0, y - off, 180)
    for ref, (j, kind) in D.MUX_CAP.items():
        x, y, rot = FIXED[f"UM{j}"]
        dx, dy = {"33": (-2.6, 3.8), "5": (-1.6, -3.8), "bulk": (-4.4, -4.4)}[kind]
        FIXED[ref] = (x + dx, y + dy, 0) if rot == 0 else (x - dx, y - dy, 180)


# areas kept free of searched passives on F so the SuperSpeed pairs have a way through
def keepouts():
    out = []
    for j in range(1, 9):
        x, y, rot = FIXED[f"UM{j}"]
        if rot == 0:
            out += [(x - 6, y - 3.0, x - 1.8, y + 3.2), (x - 2.5, y - 3.0, x + 10, y + 3.6), (x - 1.5, y + 2.5, x + 5.5, y + 5.5)]
        else:
            out += [(x + 1.8, y - 3.2, x + 6, y + 3.0), (x - 10, y - 3.6, x + 2.5, y + 3.0), (x - 5.5, y - 5.5, x + 1.5, y - 2.5)]
    for x, y in HUB_XY.values():
        out.append((x - 7.5, y - 7.5, x + 7.5, y + 7.5))
    return out


_REPLAY = []


def replay_pretty():
    """Id-free copy of the checked-in KiCad 10 footprints, items in pinned creation order (see the header)."""
    if not _REPLAY:
        d = os.path.join(tempfile.mkdtemp(prefix="t1004625-fp-"), "T1004625.pretty")
        for m in TT.make_replay(f"{HERE}/T1004625.pretty", d):
            print("WARNING " + m, file=sys.stderr)
        _REPLAY.append(d)
    return _REPLAY[0]


def load_fp(libid):
    lib, name = libid.split(":")
    path = replay_pretty() if lib == "T1004625" else STOCK + lib + ".pretty"
    f = pcbnew.FootprintLoad(path, name)
    assert f, libid
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def bbox(fp, margin=0.1):
    """Courtyard box in mm (falls back to the pad box)."""
    fp.BuildCourtyardCaches()
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    bb = fp.GetCourtyard(layer).BBox()
    if bb.GetWidth() <= 0:
        bb = fp.GetBoundingBox(False)
    f = pcbnew.ToMM
    return (f(bb.GetLeft()) - margin, f(bb.GetTop()) - margin, f(bb.GetRight()) + margin, f(bb.GetBottom()) + margin)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Boxes:
    """rectangles in 6 mm buckets"""

    def __init__(self, items=()):
        self.b = {}
        for x in items:
            self.append(x)

    def cells(self, r):
        return ((i, j) for i in range(int(r[0] // 6), int(r[2] // 6) + 1) for j in range(int(r[1] // 6), int(r[3] // 6) + 1))

    def append(self, r):
        for c in self.cells(r):
            self.b.setdefault(c, []).append(r)

    def __iadd__(self, items):
        for x in items:
            self.append(x)
        return self

    def hits(self, r):
        for c in self.cells(r):
            for o in self.b.get(c, ()):
                if overlap(r, o):
                    return True
        return False


def anchor_of(ref, placed, netmap):
    """Where a passive wants to be: next to the pin its most specific net serves."""
    p = D.PARTS[ref]
    best = None
    for net in p["pins"].values():
        if not net or net == "GND":
            continue
        others = [(r, n) for r, n in netmap[net] if r != ref and r in placed]
        if not others:
            continue
        # prefer small nets, then ICs/connectors over other passives
        others.sort(key=lambda t: (-len(D.PARTS[t[0]]["pins"]), t))
        key = (len(netmap[net]), net)
        if best is None or key < best[0]:
            r, n = others[0]
            if len(netmap[net]) > 6:  # rails: stay inside the part's own block
                same = [t for t in others if D.PARTS[t[0]]["block"] == p["block"]]
                if same:
                    r, n = same[0]
            pos = placed[r].FindPadByNumber(n).GetPosition()
            best = (key, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y))
    if best:
        return best[1], best[2]
    same = [placed[r] for r in placed if D.PARTS[r]["block"] == p["block"]]
    pos = same[0].GetPosition() if same else V(BW / 2, BH / 2)
    return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)


# Positions of every part. Written from the searched placement, then edited by tools/port_template.py
# (ESD arrays and TX capacitors in line with the receptacle and mux pins).
PLACEMENT = os.path.join(HERE, "placement.json")


def place_all(board):
    netmap = D.nets()
    ac_caps()
    placed, boxes = {}, {False: Boxes(), True: Boxes()}
    hk = 1.6 + HOLE_CLEAR + 0.05
    for x, y in PLACEMENT_HOLES:
        boxes[False].append((x - hk, y - hk, x + hk, y + hk))
        boxes[True].append((x - hk, y - hk, x + hk, y + hk))
    keep = keepouts()
    keepb = Boxes(keep)

    def put(ref, x, y, rot, back):
        p = D.PARTS[ref]
        f = load_fp(p["fp"])
        f.SetParent(board)
        f.SetReference(ref)
        f.SetValue(p["value"])
        f.SetPosition(V(x, y))
        f.SetOrientationDegrees(rot)
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        f.SetField("MPN", p["mpn"])
        f.GetField("MPN").SetVisible(False)
        if back:
            f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if p["dnp"]:
            f.SetDNP(True)
        f.SetPath(pcbnew.KIID_PATH("/" + U("sym" + ref)))
        return f

    def commit(ref, f, back):
        board.Add(f)
        placed[ref] = f
        last = {}
        last[back] = bbox(f, 0.05 if ref in FIXED else 0.12 if ref in D.CAP_PIN else 0.2)
        boxes[back].append(last[back])
        for pad in f.Pads():
            net = D.PARTS[ref]["pins"].get(pad.GetNumber())
            if net:
                pad.SetNet(board.FindNet(net))
            elif pad.GetNumber():
                num = pad.GetNumber()
                pname = dict((a, b) for a, b, c in D.SYMS[D.PARTS[ref]["sym"]]["pins"])
                if num in pname:  # KiCad's schematic-parity name for a no-connect pin
                    nm = f"unconnected-({ref}-{pname[num].replace('/', '{slash}')}-Pad{num})"
                    item = pcbnew.NETINFO_ITEM(board, nm)
                    board.Add(item)
                    pad.SetNet(item)
        if any(pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for pad in f.Pads()):
            boxes[not back].append(last[back])

    if os.path.exists(PLACEMENT):       # every position pinned: nothing is searched
        saved = json.load(open(PLACEMENT))
        assert set(saved) == set(D.PARTS), set(saved) ^ set(D.PARTS)
        for ref in sorted(saved):
            x, y, rot, back = saved[ref]
            commit(ref, put(ref, x, y, rot, bool(back)), bool(back))
        return placed

    for ref in sorted(FIXED, key=lambda r: (r not in D.PARTS, r)):
        x, y, rot = FIXED[ref]
        commit(ref, put(ref, x, y, rot, False), False)

    def search(ref, ax, ay, back, rmax=40.0, margin=0.2, avoid=None):
        avoid = keepb if avoid is None else avoid
        f0 = put(ref, ax, ay, 0, back)
        dims = {}
        for rot in (0, 90):
            f0.SetOrientationDegrees(rot)
            b = bbox(f0, margin)
            dims[rot] = (b[0] - ax, b[1] - ay, b[2] - ax, b[3] - ay)
        step = 0.25
        for k in range(0, int(rmax / step)):
            r = k * step
            n = max(1, int(2 * math.pi * r / step))
            for i in range(n):
                a = 2 * math.pi * i / n
                x, y = round((ax + r * math.cos(a)) * 20) / 20, round((ay + r * math.sin(a)) * 20) / 20
                for rot, d in dims.items():
                    box = (x + d[0], y + d[1], x + d[2], y + d[3])
                    if box[0] < 0.5 or box[1] < 0.5 or box[2] > BW - 0.5 or box[3] > BH - 0.5:
                        continue
                    if boxes[back].hits(box):
                        continue
                    if not back and avoid.hits(box):
                        continue
                    commit(ref, put(ref, x, y, rot, back), back)
                    return
        raise RuntimeError(f"no room for {ref} near {ax},{ay}")

    # 1. per-pin decoupling goes on the back under the QFN pad ring. These 0201s (0.33 mm) are the only
    #    parts allowed inside the 18 x 18 mm cold-plate pedestal area (nothing above 0.5 mm; see verify_netlist.py)
    for x, y in HUB_XY.values():
        boxes[True].append((x - 2.7, y - 2.7, x + 2.7, y + 2.7))     # exposed-pad thermal vias
    for ref in sorted(D.CAP_PIN, key=lambda r: int(r[1:])):
        hub, pin = D.CAP_PIN[ref]
        pos = placed[hub].FindPadByNumber(pin).GetPosition()
        search(ref, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), True, margin=0.1, avoid=Boxes())
    # 2. everything else: large parts first, then by anchor
    rest = [r for r in D.PARTS if r not in placed]
    area = {}
    for r in rest:
        b = bbox(load_fp(D.PARTS[r]["fp"]))
        area[r] = (b[2] - b[0]) * (b[3] - b[1])
    rest.sort(key=lambda r: (-(area[r] > 6), -len(D.PARTS[r]["pins"]), -area[r] if area[r] > 6 else 0, r))
    while rest:
        ready = [r for r in rest if any(n and n != "GND" and any(t[0] in placed and t[0] != r for t in netmap[n])
                                        for n in D.PARTS[r]["pins"].values())]
        ref = (ready or rest)[0]
        rest.remove(ref)
        ax, ay = anchor_of(ref, placed, netmap)
        search(ref, ax, ay, False)
    return placed


# ====================================================== board
def outline(board):
    r = pcbnew.PCB_SHAPE(board)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(V(0, 0))
    r.SetEnd(V(BW, BH))
    r.SetLayer(pcbnew.Edge_Cuts)
    r.SetWidth(mm(0.1))
    board.Add(r)
    for i, (x, y) in enumerate(HOLES, 1):
        f = load_fp("T1004625:MountingHole_3.4mm_M3")
        f.SetReference(f"H{i}")
        f.SetPosition(V(x, y))
        f.Reference().SetVisible(False)
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM)
        board.Add(f)
        keepout(board, x, y, WASHER_R, f"mount_H{i}")
    for edge, pos in GUIDES:        # edge-grip contact areas, documentation layer read by the enclosure scripts
        x0, y0, x1, y1 = guide_rect(edge, pos)
        g = pcbnew.PCB_SHAPE(board)
        g.SetShape(pcbnew.SHAPE_T_RECT)
        g.SetStart(V(x0, y0))
        g.SetEnd(V(x1, y1))
        g.SetLayer(pcbnew.Cmts_User)
        g.SetWidth(mm(0.05))
        board.Add(g)


def keepout(board, x, y, r, name):
    """rule area on every copper layer: no tracks, vias or plane copper under a screw head"""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for n in LAYER:
        ls.AddLayer(getattr(pcbnew, n.replace(".", "_")))
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for k in range(32):
        a = 2 * math.pi * k / 32
        ol.Append(mm(x + r * math.cos(a)), mm(y + r * math.sin(a)))
    board.Add(z)


LAYER = {n: getattr(pcbnew, n.replace(".", "_")) for n in
         ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"]}


def zone(board, net, layer, pts, name, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(LAYER[layer])
    z.SetNet(board.FindNet(net))
    z.SetZoneName(name)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.1))
    z.SetMinThickness(mm(0.1))
    z.SetThermalReliefGap(mm(0.15))
    z.SetThermalReliefSpokeWidth(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(mm(x), mm(y))
    board.Add(z)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def plane_rects():
    """(net, layer, rectangle, priority). route.py uses the same list to place plane vias."""
    out = [("GND", layer, (0.5, 0.5, BW - 0.5, BH - 0.5), 0) for layer in ("In1.Cu", "In3.Cu", "In6.Cu")]
    out += [("+5V_A", "In4.Cu", (0.5, 0.5, BW - 0.5, 69.8), 0), ("+5V_B", "In4.Cu", (0.5, 70.2, BW - 0.5, BH - 0.5), 0)]
    for hub, h in (("U1", "A"), ("U2", "B")):
        x, y = HUB_XY[hub]
        out += [(f"+1V2_{h}", "In4.Cu", (x - 26, y - 17, x + 3.5, y + 17), 2),
                (f"+3V3_{h}", "In4.Cu", (x + 3.9, 6.0 if h == "A" else 71.0, BW - 22, 69.0 if h == "A" else 128.0), 1)]
    out.append(("+5V_IN", "In5.Cu", (27.0, 1.0, 43.0, 118.0), 0))
    return out


def pedestal_outlines(board):
    """B side: the cold-plate pedestal footprint under each hub (documentation only; no parts inside)."""
    h = PEDESTAL / 2
    for x, y in HUB_XY.values():
        r = pcbnew.PCB_SHAPE(board)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(V(x - h, y - h))
        r.SetEnd(V(x + h, y + h))
        r.SetLayer(pcbnew.B_Fab)
        r.SetWidth(mm(0.1))
        board.Add(r)


def planes(board):
    pedestal_outlines(board)
    for i, (x, y) in enumerate(HUB_XY.values(), 1):     # ground guard pour round each crystal and its load caps
        zone(board, "GND", "F.Cu", rect(x + 0.6, y - 10.2, x + 7.6, y - 6.2), f"XTAL_GUARD_{i}", 3)
    for net, layer, (x0, y0, x1, y1), prio in plane_rects():
        zone(board, net, layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], f"{net}_{layer}", prio)


def apply_routes(board, path):
    if not os.path.exists(path):
        return 0
    r = json.load(open(path))
    for layer, net, x1, y1, x2, y2, w in r["tracks"]:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(x1, y1))
        t.SetEnd(pcbnew.VECTOR2I(x2, y2))
        t.SetWidth(w)
        t.SetLayer(LAYER[layer])
        t.SetNet(board.FindNet(net))
        board.Add(t)
    for net, x, y, dia, drill in r["vias"]:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(x, y))
        v.SetDrill(drill)
        v.SetWidth(dia)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(board.FindNet(net))
        board.Add(v)
    return len(r["tracks"]) + len(r["vias"])


# ====================================================== project + stackup
def netclass(name, clearance, width, via, drill, dpw, dpg, prio):
    return {"bus_width": 12, "clearance": clearance, "diff_pair_gap": dpg, "diff_pair_via_gap": 0.25,
            "diff_pair_width": dpw, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": name,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": prio, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": width, "via_diameter": via, "via_drill": drill, "wire_width": 6}


def write_project():
    w, g = GEO["outer"]["width_mm"], GEO["outer"]["gap_mm"]
    ss = sorted(n for _, a, b in D.SS_PAIRS for n in (a, b))
    hs = sorted(n for n in D.nets() if re.match(r"(US[AB]|DS\d)_D[PM]$", n))
    power = sorted(n for n in D.nets() if re.match(r"(\+|VBUS_J|VBUS_US_[AB]$|U\d_SW$|GND$)", n))
    pro = {"board": {"design_settings": {"meta": {"version": 2}, "rules": {
        "min_clearance": 0.09, "min_connection": 0.0, "min_copper_edge_clearance": 0.25, "min_hole_clearance": 0.15,
        "min_hole_to_hole": 0.2, "min_through_hole_diameter": 0.2, "min_track_width": 0.09, "min_via_annular_width": 0.1,
        "min_via_diameter": 0.4, "min_silk_clearance": 0.0, "solder_mask_to_copper_clearance": 0.0}}},
        "boards": [], "erc": {"meta": {"version": 0}},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{NAME}.kicad_pro", "version": 3},
        "net_settings": {"classes": [
            netclass("Default", 0.09, 0.1, 0.4, 0.2, 0.1, 0.12, 2147483647),
            netclass("POWER", 0.09, 0.25, 0.4, 0.2, 0.1, 0.12, 1),
            netclass("USB3_SS_90R", 0.09, w, 0.4, 0.2, w, g, 0),
            netclass("USB2_HS_90R", 0.09, w, 0.4, 0.2, w, g, 2)],
            "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
            "netclass_patterns": [{"netclass": c, "pattern": n.replace("+", "\\+")}
                                  for c, l in (("POWER", power), ("USB3_SS_90R", ss), ("USB2_HS_90R", hs)) for n in l]},
        "schematic": {"meta": {"version": 1}}, "sheets": [[U("sheet"), "Root"]],
        "text_variables": {"STACKUP": GEO["stackup_name"]}}
    json.dump(pro, open(f"{OUT}/{NAME}.kicad_pro", "w"), indent=2, sort_keys=True)


def stackup_text():
    s = ['(stackup']
    for name, color in (("F.SilkS", None), ("F.Mask", None)):
        kind = "Top Silk Screen" if "Silk" in name else "Top Solder Mask"
        s.append(f'(layer "{name}" (type "{kind}")' + (' (thickness 0.01)' if "Mask" in name else '') + ')')
    n = 0
    for lay in GEO["stackup"]:
        if lay["type"] == "copper":
            s.append(f'(layer "{lay["name"]}" (type "copper") (thickness {lay["t_mm"]}))')
        else:
            n += 1
            s.append(f'(layer "dielectric {n}" (type "{lay["type"]}") (thickness {lay["t_mm"]}) (material "{lay["material"]}") '
                     f'(epsilon_r {lay["er"]}) (loss_tangent {lay["df"]}))')
    s += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))', '(layer "B.SilkS" (type "Bottom Silk Screen"))',
          '(copper_finish "ENIG") (dielectric_constraints yes))']
    return "\n".join(s)


def build(route_file="routes.json", quiet=False):
    os.makedirs(OUT, exist_ok=True)
    pcbnew.KIID.SeedGenerator(1004625)
    write_footprints()
    write_schematic()
    write_project()
    pcb = f"{OUT}/{NAME}.kicad_pcb"
    pro_text = open(f"{OUT}/{NAME}.kicad_pro").read()
    board = pcbnew.NewBoard(pcb)
    board.SetCopperLayerCount(8)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    for n in sorted(D.nets()):
        board.Add(pcbnew.NETINFO_ITEM(board, n))
    outline(board)
    place_all(board)
    planes(board)
    ncopper = apply_routes(board, os.path.join(HERE, route_file)) if route_file else 0
    pcbnew.SaveBoard(pcb, board)
    text = open(pcb).read()
    text = text.replace("(setup\n", "(setup\n" + stackup_text() + "\n", 1)
    open(pcb, "w").write(text)
    open(f"{OUT}/{NAME}.kicad_pro", "w").write(pro_text)  # keep the generated net classes
    b2 = pcbnew.LoadBoard(pcb)
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    b2.Save(pcb) if False else pcbnew.SaveBoard(pcb, b2, True)
    open(f"{OUT}/{NAME}.kicad_pro", "w").write(pro_text)
    if not quiet:
        print(f"parts {len(D.PARTS)} nets {len(D.nets())} routed items {ncopper}")
    return pcb


if __name__ == "__main__":
    build()
