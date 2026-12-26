#!/usr/bin/env python3
"""T1004625 floorplan + placement (runs under KiCad 10 python).  Deterministic shelf packing inside named regions.

Board 120 x 90 mm (rev A was 60 x 45 mm; rev B adds 8 HD3SS3220 muxes, 6 per-port switches + NOR gates, 2 eFuses, 4 bucks,
4 sync buffers, 150 uF/port bulk and AN91378 decoupling; with the 15.00 mm Type-C screw-lock pitch per port it does not fit).
Edges: top = hub-A cameras J3-J5, bottom = hub-B cameras J6-J8, left = upstream J1/J2, right = J10 / J9 / J17.
"""
import os
import pcbnew
from board_template import template
from pcb_builder import read_netlist, load_fp, MM, add_zone, add_via

W, H = 120.0, 90.0
PROJECT = "T1004625-Orin-Camera-Connection"
STOCK = "/usr/share/kicad/footprints/"

# fixed parts: ref -> (x, y, rot, side)
TOP_X = {"J3": 40.0, "J4": 62.0, "J5": 84.0}
BOT_X = {"J6": 40.0, "J7": 62.0, "J8": 84.0}
FIXED = {"U1": (40.0, 33.0, 90, "F"), "U2": (40.0, 57.0, 270, "F"),
         "J1": (4.8, 33.0, 270, "F"), "J2": (4.8, 57.0, 270, "F"),
         "J9": (101.0, 41.0, 0, "F"), "J10": (114.0, 20.0, 90, "F"), "J17": (114.0, 72.0, 90, "F")}
for j, x in TOP_X.items():
    FIXED[j] = (x, 4.8, 180, "F")
for j, x in BOT_X.items():
    FIXED[j] = (x, 85.2, 0, "F")

# regions: group -> list of (x0, y0, x1, y1, side)
REGIONS = {
    "PWR": [(86, 38, 93, 52, "F")],
    "HUBA": [(27, 22, 53, 44, "F")], "HUBA_DEC": [(29, 23, 51, 43, "B")], "HUBA_US": [(9, 24, 26, 42, "F")],
    "HUBA_PWR": [(56, 22, 85, 44, "F")],
    "HUBB": [(27, 46, 53, 68, "F")], "HUBB_DEC": [(29, 47, 51, 67, "B")], "HUBB_US": [(9, 48, 26, 66, "F")],
    "HUBB_PWR": [(56, 46, 85, 68, "F")],
    "SYNC": [(96, 4, 110, 36, "F")], "SYNC_A": [(96, 4, 110, 36, "F")], "SYNC_B": [(96, 54, 110, 86, "F")],
}
for i, (j, x) in enumerate(TOP_X.items(), 1):
    REGIONS[f"HUBA_DS{i}"] = [(x - 10.5, 9, x + 10.5, 21, "F"), (x - 10.5, 9, x + 10.5, 21, "B")]
    REGIONS["USB_" + j] = []
for i, (j, x) in enumerate(BOT_X.items(), 1):
    REGIONS[f"HUBB_DS{i}"] = [(x - 10.5, 69, x + 10.5, 81, "F"), (x - 10.5, 69, x + 10.5, 81, "B")]
    REGIONS["USB_" + j] = []
REGIONS["USB_J1"] = []
REGIONS["USB_J2"] = []


def libdirs(projdir):
    d = {}
    for name in os.listdir(STOCK):
        if name.endswith(".pretty"):
            d[name[:-7]] = STOCK + name
    d["T1004625"] = os.path.join(projdir, "T1004625.pretty")
    return d


def bbox_mm(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))


def rot_box(b, rot):
    x0, y0, x1, y1 = b
    pts = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
    out = []
    for x, y in pts:
        if rot == 0:
            out.append((x, y))
        elif rot == 90:
            out.append((y, -x))
        elif rot == 180:
            out.append((-x, -y))
        else:
            out.append((-y, x))
    xs, ys = [p[0] for p in out], [p[1] for p in out]
    return min(xs), min(ys), max(xs), max(ys)


def overlap(a, b, m=0.0):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def screw_holes(comps):
    """Two M2 holes per USB-C at +/-7.5 mm along the edge (USB Type-C Locking Connector Spec Rev 1.0 Fig 3-4: 15.00 mm)."""
    out = {}
    for j, (x, y, rot, side) in FIXED.items():
        if not j.startswith("J") or j in ("J9", "J10", "J17"):
            continue
        holes = sorted(r for r, c in comps.items() if c["value"].startswith("M2 screw-lock " + j + "L") or
                       c["value"].startswith("M2 screw-lock " + j + "R"))
        if rot == 270:      # left edge
            pos = [(x + 1.0, y - 7.5), (x + 1.0, y + 7.5)]
        elif rot == 180:    # top edge
            pos = [(x - 7.5, y + 1.0), (x + 7.5, y + 1.0)]
        else:               # bottom edge
            pos = [(x - 7.5, y - 1.0), (x + 7.5, y - 1.0)]
        for r, p in zip(holes, pos):
            out[r] = (p[0], p[1], 0, "F")
    return out


def pack(comps, groups, sizes, fixed):
    placement = dict(fixed)
    occupied = {"F": [], "B": []}
    for r, (x, y, rot, side) in fixed.items():
        b = rot_box(sizes[r], rot)
        occupied[side].append((x + b[0], y + b[1], x + b[2], y + b[3]))
        if r in ("U1", "U2"):   # EPAD thermal vias (4x4 at 1.2 mm, 0.6 pads) block the rear side under the hub centre
            occupied["B"].append((x - 2.6, y - 2.6, x + 2.6, y + 2.6))
    unplaced = []
    for g in sorted(groups):
        refs = [r for r in groups[g] if r not in placement]
        refs.sort(key=lambda r: (-(sizes[r][3] - sizes[r][1]) * (sizes[r][2] - sizes[r][0]), r))
        regs = REGIONS.get(g)
        if regs is None:
            raise SystemExit(f"no region for group {g}")
        for r in refs:
            bx = sizes[r]
            w, h = bx[2] - bx[0], bx[3] - bx[1]
            done = False
            for (x0, y0, x1, y1, side) in regs:
                y = y0
                while y + h <= y1 + 1e-6 and not done:
                    x = x0
                    while x + w <= x1 + 1e-6:
                        cand = (x, y, x + w, y + h)
                        hit = next((o for o in occupied[side] if overlap(cand, o, 0.15)), None)
                        if hit is None:
                            placement[r] = (round(x - bx[0], 3), round(y - bx[1], 3), 0, side)
                            occupied[side].append(cand)
                            done = True
                            break
                        x = max(x + 0.25, hit[2] + 0.15)
                    y += 0.25
                if done:
                    break
            if not done:
                unplaced.append((g, r))
    return placement, unplaced


def build(design, outdir):
    os.makedirs(os.path.join(outdir, "build"), exist_ok=True)
    comps = read_netlist(os.path.join(outdir, "build", "netlist.xml"))
    libs = libdirs(outdir)
    sizes, groups = {}, {}
    gmap = {p["ref"]: p["group"] for p in design.parts}
    for ref, c in comps.items():
        fp = load_fp(c["footprint"], libs)
        sizes[ref] = bbox_mm(fp)
        groups.setdefault(gmap[ref], []).append(ref)
    fixed = dict(FIXED)
    fixed.update(screw_holes(comps))
    placement, unplaced = pack(comps, groups, sizes, fixed)
    if unplaced:
        raise SystemExit(f"UNPLACED {len(unplaced)}: {unplaced[:20]}")
    pcbpath = os.path.join(outdir, PROJECT + ".kicad_pcb")
    open(pcbpath, "w").write(template("T1004625 Orin Camera Connection", "B-PRELIM", "2026-12-25"))
    board = pcbnew.LoadBoard(pcbpath)
    from pcb_builder import populate
    missing, netinfo = populate(board, comps, placement, libs)
    assert not missing, missing
    # outline
    for (x1, y1, x2, y2) in ((0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        board.Add(s)
    # planes: In1/In3/In6 = GND (full), In4 = 5V_A (top half) / 5V_B (bottom half)
    full = [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)]
    for lay in (pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.In6_Cu):
        add_zone(board, netinfo, "/GND", lay, full, clearance=0.2)
    add_zone(board, netinfo, "/5V_A", pcbnew.In4_Cu, [(0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, 44.8), (0.5, 44.8)], clearance=0.25)
    add_zone(board, netinfo, "/5V_B", pcbnew.In4_Cu, [(0.5, 45.2), (W - 0.5, 45.2), (W - 0.5, H - 0.5), (0.5, H - 0.5)], clearance=0.25)
    board.Save(pcbpath)
    print("placed", len(placement), "footprints; board", W, "x", H)
