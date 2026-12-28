#!/usr/bin/env python3
"""Project-local footprints for T1004625 (written as KiCad 10 .kicad_mod text, deterministic)."""
import os


def _hdr(name, descr, tags):
    return [f'(footprint "{name}" (version 20241229) (generator "t1004625-gen") (generator_version "10.0") (layer "F.Cu")',
            f'\t(descr "{descr}")', f'\t(tags "{tags}")']


def _props(yref, yval):
    return [f'\t(property "Reference" "REF**" (at 0 {yref} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
            f'\t(property "Value" "VAL**" (at 0 {yval} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']


def _line(x1, y1, x2, y2, layer, w):
    return f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (layer "{layer}"))'


def _rect(x1, y1, x2, y2, layer, w):
    return f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))'


def qfn88(path_dir):
    """Infineon LT88B 88-QFN, 10.00x10.00 mm, 0.40 mm pitch, lead b=0.20, L=0.40, EPAD 5.30x5.30
    (CYUSB3314 datasheet 001-73643 Rev *W Fig.15 p.42, spec 001-76569 *B).
    Land pattern (design choice, IPC-7351-style nominal): pad 0.20 x 0.75 mm, toe +0.30 beyond body, heel 0.05 inside the lead;
    pin 1 top of left side, counter-clockwise (pin 66 top of right side, 67-88 top row right->left, matching Rev *W Fig.5).
    EPAD = pad 89 (GND; datasheet: solderable exposed pad, VSS pin 50) with 4x4 0.3 mm thermal vias and 3x3 paste windows."""
    name = "QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm"
    o = _hdr(name, "Infineon LT88B 88-QFN 10x10 P0.4 EP5.3 (CYUSB3314-88LTXI), 001-73643 Rev *W Fig.15", "QFN 88 0.4 Infineon HX3")
    o += ["\t(attr smd)"] + _props(-6.4, 6.4)
    body, plen, pw, pc = 5.0, 0.75, 0.20, 4.925  # pad centre = body - 0.4 + 0.075 + ... (4.55..5.30)
    n = 0
    pads = []
    for side in range(4):
        for i in range(22):
            n += 1
            t = -4.2 + i * 0.4
            if side == 0:   # left, top->bottom
                x, y, w, h = -pc, t, plen, pw
            elif side == 1:  # bottom, left->right
                x, y, w, h = t, pc, pw, plen
            elif side == 2:  # right, bottom->top
                x, y, w, h = pc, -t, plen, pw
            else:            # top, right->left
                x, y, w, h = -t, -pc, pw, plen
            pads.append(f'\t(pad "{n}" smd roundrect (at {x:.3f} {y:.3f}) (size {w:.3f} {h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))')
    ep = 5.3
    pads.append(f'\t(pad "89" smd rect (at 0 0) (size {ep} {ep}) (layers "F.Cu" "F.Mask") (zone_connect 2))')
    for ix in range(4):
        for iy in range(4):
            x, y = -1.8 + ix * 1.2, -1.8 + iy * 1.2
            pads.append(f'\t(pad "89" thru_hole circle (at {x:.3f} {y:.3f}) (size 0.6 0.6) (drill 0.3) (layers "*.Cu") (zone_connect 2))')
    for ix in range(3):
        for iy in range(3):
            x, y = -1.6 + ix * 1.6, -1.6 + iy * 1.6
            pads.append(f'\t(pad "" smd rect (at {x:.3f} {y:.3f}) (size 1.2 1.2) (layers "F.Paste"))')
    o += pads
    c = body + 0.05
    o += [_rect(-body, -body, body, body, "F.Fab", 0.1), _rect(-5.55, -5.55, 5.55, 5.55, "F.CrtYd", 0.05)]
    s = 5.11
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(_line(sx * s, sy * s, sx * 4.5, sy * s, "F.SilkS", 0.12))
            o.append(_line(sx * s, sy * s, sx * s, sy * 4.5, "F.SilkS", 0.12))
    o.append('\t(fp_circle (center -5.6 -4.2) (end -5.45 -4.2) (stroke (width 0.3) (type solid)) (fill yes) (layer "F.SilkS"))')
    o.append("\t(embedded_fonts no)")
    o.append(")")
    os.makedirs(path_dir, exist_ok=True)
    open(os.path.join(path_dir, name + ".kicad_mod"), "w").write("\n".join(o) + "\n")
    return "T1004625:" + name


def write_fp_lib_table(projdir):
    open(os.path.join(projdir, "fp-lib-table"), "w").write(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "T1004625")(type "KiCad")(uri "${KIPRJMOD}/T1004625.pretty")(options "")(descr "T1004625 project footprints"))\n)\n')


def write_sym_lib_table(projdir):
    open(os.path.join(projdir, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "T1004625")(type "KiCad")(uri "${KIPRJMOD}/T1004625.kicad_sym")(options "")(descr "T1004625 project symbols"))\n)\n')


def qfn88_name():
    return "T1004625:QFN-88-1EP_10x10mm_P0.4mm_EP5.3x5.3mm"


def rwy9_name():
    return "T1004625:Texas_RWY0009A_VQFN-HR-9_2x3mm_P0.5mm"


def datamate_name(n):
    return f"T1004625:Harwin_Datamate_J-Tek_M80-510{n:02d}42_2x{n // 2:02d}_P2.00mm_Vertical"


def rwy9(path_dir):
    """TI RWY0009A VQFN-HR 9-pin 2x3 mm. Land pattern = TI 'EXAMPLE BOARD LAYOUT' (TPS62813-Q1 SLVSDU1K, drawing 4224015/B,
    datasheet PDF p.49): pins 2/3/4 bars 2.30x0.25 at y=-0.5/0/+0.5; L-pads 1,5,7,8 (0.775x0.775 outline, 0.25 arm x 0.35 leg);
    pins 6,9 0.25x0.65.  L-pads are built from two overlapping rectangles with the same pad number."""
    name = rwy9_name().split(":")[1]
    o = _hdr(name, "TI RWY0009A VQFN-HR-9 2x3mm, land pattern per drawing 4224015/B (SLVSDU1K p.49)", "VQFN-HR RWY TPS62813")
    o += ["\t(attr smd)"] + _props(-2.5, 2.5)
    pads = []

    def rect(num, x0, y0, x1, y1, paste=True):
        lay = '"F.Cu" "F.Paste" "F.Mask"' if paste else '"F.Cu" "F.Mask"'
        pads.append(f'\t(pad "{num}" smd roundrect (at {(x0 + x1) / 2:.4f} {(y0 + y1) / 2:.4f}) (size {abs(x1 - x0):.4f} {abs(y1 - y0):.4f}) '
                    f'(layers {lay}) (roundrect_rratio 0.2))')
    for num, y in (("2", -0.5), ("3", 0.0), ("4", 0.5)):
        rect(num, -1.15, y - 0.125, 1.15, y + 0.125)
    for num, sx, sy in (("1", -1, -1), ("8", 1, -1), ("5", -1, 1), ("7", 1, 1)):
        # horizontal arm at y = sy*1.0 (0.25 tall) from |x| 0.375..1.15; vertical leg |x| 0.375..0.725 from |y| 0.875..1.65
        rect(num, sx * 1.15, sy * 0.875, sx * 0.375, sy * 1.125)
        rect(num, sx * 0.725, sy * 0.875, sx * 0.375, sy * 1.65)
    rect("9", -0.125, -1.65, 0.125, -1.0)
    rect("6", -0.125, 1.0, 0.125, 1.65)
    o += pads
    o += [_rect(-1.0, -1.5, 1.0, 1.5, "F.Fab", 0.1), _rect(-1.45, -1.95, 1.45, 1.95, "F.CrtYd", 0.05)]
    o.append('\t(fp_circle (center -1.45 -1.75) (end -1.35 -1.75) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS"))')
    o.append("\t(embedded_fonts no)")
    o.append(")")
    open(os.path.join(path_dir, name + ".kicad_mod"), "w").write("\n".join(o) + "\n")


def datamate(path_dir, n):
    """Harwin Datamate J-Tek M80-510XX42 vertical male, board mount with jackscrews (DRG M80-510XXXX iss.4 24.10.24):
    2.00 mm pitch both axes, PTH 0.70 mm; pin span A = n-2; jackscrew hole centres B = n+5 (2.25 mm min holes); body C = n+10.
    Numbering: row 1 = 1..n/2, row 2 = n/2+1..n, same direction (Harwin J-Tek figure; 20-way extrapolated - VERIFY)."""
    name = datamate_name(n).split(":")[1]
    half = n // 2
    o = _hdr(name, f"Harwin Datamate J-Tek {n}-way vertical, jackscrews, DRG M80-510XXXX iss.4", "Harwin Datamate J-Tek")
    o += ["\t(attr through_hole)"] + _props(-3.6, 3.6)
    span = (half - 1) * 2.0
    for i in range(half):
        x = -span / 2 + i * 2.0
        for row, y in ((0, -1.0), (1, 1.0)):
            num = i + 1 + row * half
            shape = "rect" if num == 1 else "circle"
            o.append(f'\t(pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size 1.2 1.2) (drill 0.7) (layers "*.Cu" "*.Mask"))')
    b = (n + 5) / 2.0
    for x in (-b, b):
        o.append(f'\t(pad "MH" thru_hole circle (at {x:.3f} 0) (size 3.6 3.6) (drill 2.3) (layers "*.Cu" "*.Mask"))')
    c = (n + 10) / 2.0
    o += [_rect(-c, -2.5, c, 2.5, "F.Fab", 0.1), _rect(-c - 0.25, -2.75, c + 0.25, 2.75, "F.CrtYd", 0.05),
          _rect(-c - 0.11, -2.61, c + 0.11, 2.61, "F.SilkS", 0.12)]
    o.append("\t(embedded_fonts no)")
    o.append(")")
    open(os.path.join(path_dir, name + ".kicad_mod"), "w").write("\n".join(o) + "\n")


def m2_hole(path_dir):
    """Plated M2 screw-lock hole: drill 2.2 mm, pad 3.0 mm, courtyard r=1.75 mm (fits the 15.00 mm Type-C locking pitch
    beside a 10.7 mm receptacle courtyard)."""
    name = "MountingHole_M2_2.2mm_Pad3.0mm"
    o = _hdr(name, "M2 plated screw-lock hole, drill 2.2, pad 3.0", "mounting hole M2 USB-C locking")
    o += ["\t(attr exclude_from_pos_files)"] + _props(-2.5, 2.5)
    o.append('\t(pad "1" thru_hole circle (at 0 0) (size 3.0 3.0) (drill 2.2) (layers "*.Cu" "*.Mask"))')
    o.append('\t(fp_circle (center 0 0) (end 1.75 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))')
    o.append('\t(fp_circle (center 0 0) (end 1.1 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))')
    o.append("\t(embedded_fonts no)")
    o.append(")")
    open(os.path.join(path_dir, name + ".kicad_mod"), "w").write("\n".join(o) + "\n")


def write_all(path_dir):
    os.makedirs(path_dir, exist_ok=True)
    m2_hole(path_dir)
    qfn88(path_dir)
    rwy9(path_dir)
    datamate(path_dir, 20)
    datamate(path_dir, 10)
