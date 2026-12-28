#!/usr/bin/env python3
"""Multiplexer part change on the board, placement AND copper, one port at a time. Re-runnable on the base board;
objects are addressed by reference, net and position in the old multiplexer's local frame (origin = HD3SS3220 centre,
part rotation removed), never by index. For each port in --ports: the HD3SS3220 footprint UMn is replaced by the
HD3SS3212 land, the TUSB321AI controller UCn is added, the copper that ended on the old part is removed and the copper
in RECIPE is added. Pad nets come from design.py with T1004625_MUX_3212 set to the same ports. Zones are refilled.
The tool prints the copper length change of every SuperSpeed net it touched (pair legs must change by the same amount).
usage: r4_mux_route.py <board in> <board out> --ports 3,4   (run in the design dir; --ports is the full converted set,
ports already converted on the input board are left untouched)"""
import sys, os, math, argparse
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--ports", required=True)
ap.add_argument("--stage", default="both", choices=("both", "copper", "place", "fill")); ap.add_argument("--first-step", action="store_true")
a = ap.parse_args(); os.environ["T1004625_MUX_3212"] = a.ports
if a.stage == "both":                      # two processes: the pcbnew Python layer is not stable across library loads and edits
    import subprocess
    for st, src in (("copper", a.src), ("place", a.dst), ("fill", a.dst)):
        subprocess.run([sys.executable, sys.argv[0], src, a.dst, "--ports", a.ports, "--stage", st] + (["--first-step"] if a.first_step else []), check=True)
    sys.exit(0)
sys.path.insert(0, os.getcwd())
import pcbnew
mm, T = pcbnew.FromMM, pcbnew.ToMM
S = 1.15                                   # HD3SS3212 centre, mm along the old part's long axis
NECK, WIDE = 0.14, 0.30

def _new(cc):
    return dict(mux=(0, S, 0, False), cc=cc, rm=[], rmvia=[], trunc=[], add=[], via=[])

def _mux_ground(R, ep_vias):
    """Old ground fan-out under the old part goes; the four ground pins of the new part are tied to its centre land."""
    g, F = "GND", "F.Cu"
    R["rm"].append((g, F, (-0.5, -3.05, 0.1, 3.1))); R["via"] += [(g, x, y) for x, y in ep_vias]
    R["add"] += [(g, F, 0.2, [(0.25, -1.0), (0.25, -0.2)]), (g, F, 0.2, [(0.25, 3.3), (0.25, 2.5)]), (g, F, 0.2, [(-1.15, 0.9), (-0.4, 0.9)]),
                 (g, F, 0.1, [(-1.15, -0.6), (-0.7, -0.6), (-0.35, -0.25)])]

def _conn_side(R, n, rx1=True, gv=True):
    """The six connector-side nets (same copper at ports 3 to 8): re-landed on the side row of the new part."""
    F = "F.Cu"; rm, trunc, add = R["rm"], R["trunc"], R["add"]
    if gv: R["rmvia"].append(("GND", 1.256, 2.274))               # sits under the lane-1 lands of the new part (not present at port 7)
    for net, y0, yp, xj in ((n + "_TX2_P_M", -0.235, -0.6, 1.965), (n + "_TX2_N_M", 0.235, -0.1, 1.935)):
        rm.append((net, F, (1.2, -0.4, 1.46, 0.4)))
        trunc.append((net, F, (1.455, y0), (2.153, y0), (xj, y0), (2.153, y0)))
        add.append((net, F, NECK, [(1.15, yp), (1.6, yp), (xj, y0)]))
    rm.append((n + "_RX2_P", F, (1.2, 0.5, 1.42, 0.8))); trunc.append((n + "_RX2_P", F, (1.41, 0.64), (2.282, 0.64), (1.84, 0.64), (2.282, 0.64)))
    add.append((n + "_RX2_P", F, NECK, [(1.15, 0.4), (1.6, 0.4), (1.84, 0.64)]))
    rm.append((n + "_RX2_N", F, (1.2, 0.8, 1.42, 1.1))); trunc.append((n + "_RX2_N", F, (1.41, 0.96), (2.178, 0.96), (1.84, 0.96), (2.178, 0.96)))
    add.append((n + "_RX2_N", F, NECK, [(1.15, 0.9), (1.5, 0.9), (1.65, 1.05), (1.75, 1.05), (1.84, 0.96)]))
    rm.append((n + "_TX1_N_M", F, (1.2, 1.2, 2.57, 1.6)))
    add += [(n + "_TX1_N_M", F, NECK, [(1.15, 1.4), (1.6, 1.4), (1.715, 1.515)]), (n + "_TX1_N_M", F, WIDE, [(1.715, 1.515), (2.562, 1.515)])]
    rm.append((n + "_TX1_P_M", F, (1.2, 1.6, 2.37, 2.0)))
    add += [(n + "_TX1_P_M", F, NECK, [(1.15, 1.9), (1.6, 1.9), (1.685, 1.985)]), (n + "_TX1_P_M", F, WIDE, [(1.685, 1.985), (2.368, 1.985)])]
    if not rx1: return                                           # lane-1 receive differs at this port: the recipe draws it
    rm.append((n + "_RX1_N", F, (0.6, 2.2, 2.6, 3.6))); trunc.append((n + "_RX1_N", F, (2.59, 3.565), (3.382, 3.565), (2.915, 3.565), (3.382, 3.565)))
    add += [(n + "_RX1_N", F, NECK, [(1.15, 2.4), (1.75, 2.4)]), (n + "_RX1_N", F, WIDE, [(1.75, 2.4), (2.915, 3.565)])]
    VD = 0.927                                                    # straight drop that keeps the old P - N length difference
    rm.append((n + "_RX1_P", F, (0.3, 2.2, 0.86, 4.1))); trunc.append((n + "_RX1_P", F, (0.853, 4.035), (3.382, 4.035), (2.735 - VD, 4.035), (3.382, 4.035)))
    add += [(n + "_RX1_P", F, NECK, [(1.15, 2.9), (1.6, 2.9)]), (n + "_RX1_P", F, WIDE, [(1.6, 2.9), (1.6, 2.9 + VD), (2.735 - VD, 4.035)])]

def recipe_3(n, h):
    """Port 3 (UM3). n = connector net prefix (J3), h = hub net prefix (DS3). All coordinates local, mm."""
    F, B = "F.Cu", "B.Cu"; g, v5, v33 = "GND", "+5V_A", "+3V3_A"
    R = _new((-5.3, -1.1, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, 1.35), (0, 1.9), (0, 2.45)]); _conn_side(R, n)
    rmvia += [(g, -0.3, -0.9), (g, -0.4, 3.0)]; via.append((g, -5.3, -1.1)); add.append((g, B, 0.1, [(-5.5, -1.65), (-5.3, -1.25), (-5.3, -1.1)]))
    # 5 V: the old pin-30 stub and its via go; the controller supply gets its own via into the 5 V plane
    rm.append((v5, F, (-1.25, -2.45, -0.75, -2.35))); rmvia.append((v5, -1.2, -2.4))
    via.append((v5, -3.5, -2.15)); add.append((v5, B, 0.15, [(-4.7, -1.95), (-4.5, -2.15), (-3.5, -2.15)]))
    # 3.3 V feed to pin 6
    trunc.append((v33, F, (-2.53, 1.0), (-1.5, 1.0), (-2.53, 1.0), (-1.72, 1.0)))
    add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    # hub side pairs
    for net, y0, yp in ((h + "_HTX_P", 0.165, -0.1), (h + "_HTX_N", 0.635, 0.4)):
        rm.append((net, F, (-1.9, -0.3, -1.2, 0.9)))
        trunc.append((net, F, (-5.64, y0), (-1.835, y0), (-5.64, y0), (-2.0, y0)))
        add.append((net, F, NECK, [(-2.0, y0), (-2.0 + (y0 - yp), yp), (-1.15, yp)]))
    for net, yv in ((h + "_HRX_P", 1.35), (h + "_HRX_N", 1.85)):
        rm.append((net, F, (-2.0, 1.2, -1.2, 2.0)))
        add.append((net, F, NECK, [(-1.9, yv), (-1.87, yv), (-1.32, yv + 0.55), (-1.15, yv + 0.55)]))
    # select line: top-layer stub to pin 9; bottom-layer run from the controller round the CC vias
    trunc.append((n + "_DIR", F, (-5.8, 2.5), (-0.8, 2.5), (-5.8, 2.5), (-2.0, 2.5)))
    add += [(n + "_DIR", F, 0.1, [(-2.0, 2.5), (-1.6, 2.9), (-1.15, 2.9)]),
            (n + "_DIR", B, 0.1, [(-5.1, -1.85), (-5.1, -2.4), (-4.9, -2.6), (-1.65, -2.6), (-1.45, -2.4), (-1.45, 2.3), (-1.65, 2.5), (-2.6, 2.5)])]
    via.append((n + "_DIR", -2.6, 2.5))
    # CC lines: the two vias stay, the top-layer stubs go, bottom-layer runs to the controller
    rm += [(n + "_CC1", F, (-2.05, -1.45, -1.45, -1.25)), (n + "_CC2", F, (-2.05, -1.85, -1.45, -1.75))]
    add += [(n + "_CC2", B, 0.1, [(-2.0, -1.8), (-2.15, -1.65), (-3.95, -1.65), (-4.3, -1.3), (-4.65, -1.3)]),
            (n + "_CC1", B, 0.1, [(-2.0, -1.3), (-2.05, -1.25), (-3.85, -1.25), (-4.2, -0.9), (-4.65, -0.9)])]
    # ID: top-layer track ends in a via at the controller
    rm.append((n + "_ID_N", F, (-5.75, -3.05, 0.45, -2.2))); via.append((n + "_ID_N", -5.7, -2.5))
    add.append((n + "_ID_N", B, 0.1, [(-5.7, -2.5), (-5.9, -2.3), (-5.9, -1.85)]))
    # PORT: top-layer track shortened to a via, bottom-layer run to pin 4
    rm.append((n + "_PORT", F, (-2.25, -0.85, -1.45, -0.55))); trunc.append((n + "_PORT", F, (-6.0, -0.7), (-2.2, -0.7), (-6.0, -0.7), (-3.14, -0.7)))
    via.append((n + "_PORT", -3.14, -0.7))
    add.append((n + "_PORT", B, 0.1, [(-3.14, -0.7), (-3.14, 0.05), (-5.0, 0.05), (-5.1, -0.05), (-5.1, -0.35)]))
    # VBUS detect: bottom-layer track re-routed round the controller
    rm += [(n + "_VBUSDET", F, (-2.05, -0.35, -1.45, -0.15)), (n + "_VBUSDET", B, (-2.05, -2.95, -0.75, -0.25))]; rmvia.append((n + "_VBUSDET", -2.0, -0.3))
    trunc.append((n + "_VBUSDET", B, (0.9, -4.6), (-0.8, -2.9), (0.9, -4.6), (-0.05, -3.65)))
    add.append((n + "_VBUSDET", B, 0.1, [(-0.05, -3.65), (-0.15, -3.75), (-6.35, -3.75), (-6.6, -3.5), (-6.6, 0.05), (-6.35, 0.3), (-5.7, 0.3), (-5.5, 0.1), (-5.5, -0.35)]))
    return R

def recipe_4(n, h):
    """Port 4 (UM4): crowded 5 V area on the top side; VBUS detect arrives on In2; controller at local (-5.3, -0.41) below."""
    F, B, I2 = "F.Cu", "B.Cu", "In2.Cu"; g, v5, v33 = "GND", "+5V_A", "+3V3_A"
    R = _new((-5.3, -0.41, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, 2.2)]); _conn_side(R, n)                 # three ground vias already sit under the new centre land
    rmvia += [(g, -0.4, 3.0), (g, -1.75, -2.25)]; via.append((g, -5.5, -1.75)); add.append((g, B, 0.1, [(-5.5, -1.16), (-5.5, -1.75)]))
    rm.append((v5, F, (-1.65, -3.15, -0.75, -2.45)))             # old pin-30 stub; the capacitor's plane via stays
    via.append((v5, -4.5, -2.0)); add.append((v5, B, 0.15, [(-4.7, -1.16), (-4.7, -1.7), (-4.5, -1.9), (-4.5, -2.0)]))
    trunc.append((v33, F, (-4.5, 1.0), (-1.5, 1.0), (-4.5, 1.0), (-1.72, 1.0)))
    add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    # hub transmit pair arrives compact (0.15 / 0.10) at y 0.275 / 0.525; N takes a 0.124 mm dip to match P
    rm += [(h + "_HTX_P", F, (-2.3, -0.3, -1.2, 0.9)), (h + "_HTX_N", F, (-2.3, -0.3, -1.2, 0.9))]
    add += [(h + "_HTX_P", F, NECK, [(-2.29, 0.275), (-1.915, -0.1), (-1.15, -0.1)]),
            (h + "_HTX_N", F, NECK, [(-2.29, 0.525), (-2.166, 0.649), (-2.05, 0.649), (-1.801, 0.4), (-1.15, 0.4)])]
    # hub receive pair: vias stay at (-2.8, 1.4 / 1.9); N keeps the 0.04 mm it had over P
    rm += [(h + "_HRX_P", F, (-2.85, 1.2, -1.2, 2.0)), (h + "_HRX_N", F, (-2.85, 1.2, -1.2, 2.0))]
    add += [(h + "_HRX_P", F, NECK, [(-2.8, 1.4), (-2.0, 1.4), (-1.5, 1.9), (-1.15, 1.9)]),
            (h + "_HRX_N", F, NECK, [(-2.8, 1.9), (-2.5, 1.9), (-2.45, 1.85), (-2.3, 1.85), (-1.75, 2.4), (-1.15, 2.4)])]
    # select line
    trunc.append((n + "_DIR", F, (-4.4, 2.5), (-0.8, 2.5), (-4.4, 2.5), (-2.3, 2.5)))
    add += [(n + "_DIR", F, 0.1, [(-2.3, 2.5), (-1.9, 2.9), (-1.15, 2.9)]),
            (n + "_DIR", B, 0.1, [(-5.1, -1.16), (-5.05, -1.3), (-5.05, -3.45), (-4.85, -3.65), (-1.2, -3.65), (-0.8, -3.25), (-0.8, 3.0), (-1.0, 3.2), (-5.3, 3.2), (-5.5, 3.0)])]
    via.append((n + "_DIR", -5.5, 3.0))
    # CC lines
    rm += [(n + "_CC1", F, (-2.05, -1.75, -1.45, -1.35)), (n + "_CC2", F, (-1.25, -2.25, -1.15, -1.75))]
    add += [(n + "_CC2", B, 0.1, [(-1.2, -2.2), (-4.0, -2.2), (-4.15, -2.05), (-4.15, -0.75), (-4.29, -0.61), (-4.65, -0.61)]),
            (n + "_CC1", B, 0.1, [(-2.0, -1.7), (-2.25, -1.95), (-3.75, -1.95), (-3.9, -1.8), (-3.9, -0.35), (-4.04, -0.21), (-4.65, -0.21)])]
    # ID
    rm.append((n + "_ID_N", F, (-5.05, -6.05, 0.45, -2.45))); trunc.append((n + "_ID_N", F, (-6.3, -5.7), (-5.0, -5.7), (-6.3, -5.7), (-5.9, -5.7)))
    via.append((n + "_ID_N", -5.9, -5.7)); add.append((n + "_ID_N", B, 0.1, [(-5.9, -5.7), (-5.9, -1.16)]))
    # PORT
    rm.append((n + "_PORT", F, (-1.85, -0.95, -1.45, -0.55))); trunc.append((n + "_PORT", F, (-3.0, -2.1), (-1.8, -0.9), (-3.0, -2.1), (-2.5, -1.6)))
    via.append((n + "_PORT", -2.5, -1.6))
    add.append((n + "_PORT", B, 0.1, [(-2.5, -1.6), (-2.6, -1.5), (-2.6, 0.6), (-3.0, 1.0), (-3.9, 1.0), (-4.3, 1.4), (-4.9, 1.4), (-5.1, 1.2), (-5.1, 0.34)]))
    # VBUS detect: the In2 track is shortened to a via under the controller (slow net; no pair copper on In2 is touched)
    rm.append((n + "_VBUSDET", F, (-2.05, -0.25, -1.45, -0.15))); rmvia.append((n + "_VBUSDET", -2.0, -0.2))
    trunc.append((n + "_VBUSDET", I2, (-8.6, -0.2), (-2.0, -0.2), (-8.6, -0.2), (-5.3, -0.2)))
    via.append((n + "_VBUSDET", -5.3, -0.25))
    add += [(n + "_VBUSDET", I2, 0.1, [(-5.3, -0.2), (-5.3, -0.25)]), (n + "_VBUSDET", B, 0.1, [(-5.3, -0.25), (-5.3, -0.1), (-5.5, 0.1), (-5.5, 0.34)])]
    return R

def recipe_5(n, h):
    """Port 5 (UM5): both hub pairs arrive on the top layer; lane-1 receive runs compact (0.15 mm) at y 3.675 / 3.925;
    VBUS detect arrives on In5 (slow net). Controller at local (-5.3, -2.5) below, in the via-free area of the bottom side."""
    F, B, I5 = "F.Cu", "B.Cu", "In5.Cu"; g, v5, v33 = "GND", "+5V_A", "+3V3_A"
    R = _new((-5.3, -2.5, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, 1.35), (0, 1.9), (0, 2.45)]); _conn_side(R, n, rx1=False)
    rm.append((g, F, (-0.05, -1.45, 0.25, -1.15)))
    rmvia += [(g, -0.3, -1.0), (g, -0.4, 3.0), (g, -1.5, 2.25)]  # under new lands
    via.append((g, -6.3, -4.1)); add.append((g, B, 0.1, [(-5.5, -3.25), (-5.5, -3.7), (-5.9, -4.1), (-6.3, -4.1)]))   # clear of the 5 V land of the bulk capacitor on top
    # lane-1 receive: N to pin 13, P to pin 12; P takes a straight drop that keeps the old P - N difference (0.414 mm)
    VD = 0.8838
    rm.append((n + "_RX1_N", F, (0.6, 2.2, 1.1, 3.7))); trunc.append((n + "_RX1_N", F, (1.0018, 3.675), (3.4917, 3.675), (2.875, 3.675), (3.4917, 3.675)))
    add += [(n + "_RX1_N", F, NECK, [(1.15, 2.4), (1.6, 2.4)]), (n + "_RX1_N", F, 0.15, [(1.6, 2.4), (2.875, 3.675)])]
    rm.append((n + "_RX1_P", F, (0.3, 2.2, 0.95, 4.0))); trunc.append((n + "_RX1_P", F, (0.8982, 3.925), (3.4917, 3.925), (2.625 - VD, 3.925), (3.4917, 3.925)))
    add += [(n + "_RX1_P", F, NECK, [(1.15, 2.9), (1.6, 2.9)]), (n + "_RX1_P", F, 0.15, [(1.6, 2.9), (1.6, 2.9 + VD), (2.625 - VD, 3.925)])]
    # 5 V: old pin-30 stub and via go; the controller is fed by a new via on the existing 0.6 mm 5 V track
    rm.append((v5, F, (-1.25, -2.55, -0.75, -2.45))); rmvia.append((v5, -1.2, -2.5))
    via.append((v5, -4.5, -3.6)); add.append((v5, B, 0.15, [(-4.7, -3.25), (-4.7, -3.4), (-4.5, -3.6)]))
    # 3.3 V feed to pin 6
    trunc.append((v33, F, (-4.5, 1.0), (-1.5, 1.0), (-4.5, 1.0), (-1.72, 1.0))); add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    # hub transmit pair (compact at y 0.275 / 0.525): N takes a 0.125 mm jog so both legs grow by 0.224 mm
    rm += [(h + "_HTX_P", F, (-2.61, -0.3, -1.2, 0.9)), (h + "_HTX_N", F, (-2.61, -0.3, -1.2, 0.9))]
    add += [(h + "_HTX_P", F, NECK, [(-2.6, 0.275), (-2.225, -0.1), (-1.15, -0.1)]),
            (h + "_HTX_N", F, NECK, [(-2.6, 0.525), (-2.475, 0.65), (-2.35, 0.65), (-2.1, 0.4), (-1.15, 0.4)])]
    # hub receive pair (top layer, 0.30 mm at y 1.365 / 1.835): both legs drop to the new pins, +0.245 / +0.257 mm
    rm += [(h + "_HRX_P", F, (-1.84, 1.3, -1.2, 1.5)), (h + "_HRX_N", F, (-1.84, 1.7, -1.2, 1.9))]
    trunc += [(h + "_HRX_P", F, (-3.44, 1.365), (-1.835, 1.365), (-3.44, 1.365), (-1.9, 1.365)), (h + "_HRX_N", F, (-3.44, 1.835), (-1.835, 1.835), (-3.44, 1.835), (-2.1, 1.835))]
    add += [(h + "_HRX_P", F, NECK, [(-1.9, 1.365), (-1.365, 1.9), (-1.15, 1.9)]), (h + "_HRX_N", F, NECK, [(-2.1, 1.835), (-1.535, 2.4), (-1.15, 2.4)])]
    # select line: top-layer track re-landed on pin 9; one via, then under the switch on the bottom layer to the controller
    rm.append((n + "_DIR", F, (-1.15, 2.45, -0.75, 2.55))); trunc.append((n + "_DIR", F, (-1.9, 3.3), (-1.1, 2.5), (-1.9, 3.3), (-1.5, 2.9)))
    add.append((n + "_DIR", F, 0.1, [(-1.5, 2.9), (-1.15, 2.9)])); via.append((n + "_DIR", -1.7, 3.1))
    add.append((n + "_DIR", B, 0.1, [(-5.1, -3.25), (-5.1, -3.95), (-4.95, -4.1), (-1.3, -4.1), (-1.0, -3.8), (-1.0, 2.4), (-1.7, 3.1)]))
    # CC lines: existing vias, bottom layer
    rm += [(n + "_CC1", F, (-2.05, -1.45, -1.45, -1.35)), (n + "_CC2", F, (-1.65, -2.25, -1.45, -1.75))]
    add += [(n + "_CC1", B, 0.1, [(-2.0, -1.4), (-2.9, -2.3), (-4.65, -2.3)]), (n + "_CC2", B, 0.1, [(-1.6, -2.2), (-2.1, -2.7), (-4.65, -2.7)])]
    # ID: the top-layer track to the old pin goes; a via on what is left of it
    rm.append((n + "_ID_N", F, (-6.15, -3.15, 0.45, -2.45))); trunc.append((n + "_ID_N", F, (-7.2, -4.2), (-6.1, -3.1), (-7.2, -4.2), (-6.3, -3.3)))
    via.append((n + "_ID_N", -6.3, -3.3)); add.append((n + "_ID_N", B, 0.1, [(-6.3, -3.3), (-6.25, -3.25), (-5.9, -3.25)]))
    # PORT: existing via, bottom layer between the 5 V vias
    rm.append((n + "_PORT", F, (-2.35, -0.65, -1.45, -0.55)))
    add.append((n + "_PORT", B, 0.1, [(-2.3, -0.6), (-2.3, -0.3), (-2.6, 0.0), (-4.55, 0.0), (-4.85, -0.3), (-4.85, -1.2), (-5.1, -1.45), (-5.1, -1.75)]))
    # VBUS detect: the In5 run to the old pin goes (slow net); bottom layer from the via at the divider
    rm += [(n + "_VBUSDET", F, (-2.05, -0.25, -1.45, -0.15)), (n + "_VBUSDET", I5, (-5.85, -0.25, -1.95, 1.25))]; rmvia.append((n + "_VBUSDET", -2.0, -0.2))
    add.append((n + "_VBUSDET", B, 0.1, [(-5.8, 1.2), (-5.8, -1.3), (-5.5, -1.6), (-5.5, -1.75)]))
    return R

def recipe_8(n, h):
    """Port 8 (UM8): hub side as at port 5 (both hub pairs on the top layer), connector side as at ports 3 and 4;
    VBUS detect arrives on In2 (slow net; that In2 run is removed). Controller at local (-5.3, -2.5) below."""
    F, B, I2 = "F.Cu", "B.Cu", "In2.Cu"; g, v5, v33 = "GND", "+5V_B", "+3V3_B"
    R = _new((-5.3, -2.5, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, 1.35), (0, 1.9), (0, 2.45)]); _conn_side(R, n)
    rm.append((g, F, (-0.05, -1.45, 0.25, -1.15)))
    rmvia += [(g, -0.3, -1.0), (g, -0.4, 3.0)]  # under new lands
    via.append((g, -6.3, -4.1)); add.append((g, B, 0.1, [(-5.5, -3.25), (-5.5, -3.7), (-5.9, -4.1), (-6.3, -4.1)]))   # clear of the 5 V land of the bulk capacitor on top
    # 5 V: old pin-30 stub and via go; the controller is fed by a new via on the existing 0.6 mm 5 V track
    rm.append((v5, F, (-1.25, -2.55, -0.75, -2.45))); rmvia.append((v5, -1.2, -2.5))
    via.append((v5, -4.5, -3.6)); add.append((v5, B, 0.15, [(-4.7, -3.25), (-4.7, -3.4), (-4.5, -3.6)]))
    # 3.3 V feed to pin 6
    trunc.append((v33, F, (-4.5, 1.0), (-1.5, 1.0), (-4.5, 1.0), (-1.72, 1.0))); add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    # hub transmit pair (compact at y 0.275 / 0.525): N takes a 0.125 mm jog so both legs grow by 0.224 mm
    rm += [(h + "_HTX_P", F, (-2.61, -0.3, -1.2, 0.9)), (h + "_HTX_N", F, (-2.61, -0.3, -1.2, 0.9))]
    add += [(h + "_HTX_P", F, NECK, [(-2.6, 0.275), (-2.225, -0.1), (-1.15, -0.1)]),
            (h + "_HTX_N", F, NECK, [(-2.6, 0.525), (-2.475, 0.65), (-2.35, 0.65), (-2.1, 0.4), (-1.15, 0.4)])]
    # hub receive pair (top layer, 0.30 mm at y 1.365 / 1.835): both legs drop to the new pins, +0.245 / +0.257 mm
    rm += [(h + "_HRX_P", F, (-1.84, 1.3, -1.2, 1.5)), (h + "_HRX_N", F, (-1.84, 1.7, -1.2, 1.9))]
    trunc += [(h + "_HRX_P", F, (-3.44, 1.365), (-1.835, 1.365), (-3.44, 1.365), (-1.9, 1.365)), (h + "_HRX_N", F, (-3.44, 1.835), (-1.835, 1.835), (-3.44, 1.835), (-2.1, 1.835))]
    add += [(h + "_HRX_P", F, NECK, [(-1.9, 1.365), (-1.365, 1.9), (-1.15, 1.9)]), (h + "_HRX_N", F, NECK, [(-2.1, 1.835), (-1.535, 2.4), (-1.15, 2.4)])]
    # select line: top-layer track re-landed on pin 9; one via, then under the switch on the bottom layer to the controller
    trunc.append((n + "_DIR", F, (-2.9, 2.5), (-0.8, 2.5), (-2.9, 2.5), (-2.4, 2.5))); add.append((n + "_DIR", F, 0.1, [(-2.4, 2.5), (-2.0, 2.9), (-1.15, 2.9)]))
    via.append((n + "_DIR", -2.4, 2.5))
    add.append((n + "_DIR", B, 0.1, [(-5.1, -3.25), (-5.1, -3.95), (-4.95, -4.1), (-1.3, -4.1), (-1.0, -3.8), (-1.0, 1.9), (-1.6, 2.5), (-2.4, 2.5)]))
    # CC lines: existing vias, bottom layer
    rm += [(n + "_CC1", F, (-2.05, -1.45, -1.45, -1.35)), (n + "_CC2", F, (-1.65, -2.25, -1.45, -1.75))]
    add += [(n + "_CC1", B, 0.1, [(-2.0, -1.4), (-2.9, -2.3), (-4.65, -2.3)]), (n + "_CC2", B, 0.1, [(-1.6, -2.2), (-2.1, -2.7), (-4.65, -2.7)])]
    # ID: the top-layer track to the old pin goes; a via on what is left of it
    rm.append((n + "_ID_N", F, (-6.15, -3.15, 0.45, -2.45))); trunc.append((n + "_ID_N", F, (-7.2, -4.2), (-6.1, -3.1), (-7.2, -4.2), (-6.3, -3.3)))
    via.append((n + "_ID_N", -6.3, -3.3)); add.append((n + "_ID_N", B, 0.1, [(-6.3, -3.3), (-6.25, -3.25), (-5.9, -3.25)]))
    # PORT: existing via, bottom layer between the 5 V vias
    rm.append((n + "_PORT", F, (-2.35, -0.65, -1.45, -0.55)))
    add.append((n + "_PORT", B, 0.1, [(-2.3, -0.6), (-2.3, -0.3), (-2.6, 0.0), (-4.55, 0.0), (-4.85, -0.3), (-4.85, -1.2), (-5.1, -1.45), (-5.1, -1.75)]))
    # VBUS detect: the In2 run to the old pin goes (slow net); bottom layer from the via at the divider
    rm += [(n + "_VBUSDET", F, (-2.05, -0.25, -1.45, -0.15)), (n + "_VBUSDET", I2, (-6.15, -0.25, -1.95, 0.95))]; rmvia.append((n + "_VBUSDET", -2.0, -0.2))
    add.append((n + "_VBUSDET", B, 0.1, [(-6.1, 0.9), (-6.1, 0.2), (-5.8, -0.1), (-5.8, -1.3), (-5.5, -1.6), (-5.5, -1.75)]))
    return R

def recipe_6(n, h):
    """Port 6 (UM6): the USB2 pair of this port runs on the bottom layer under the switch, so the select line crosses it on
    In2 (two vias, 4.9 mm, slow net). Hub transmit changes layer next to the switch (vias kept), hub receive is on top.
    Controller at local (-5.3, -1.55) below."""
    F, B, I2 = "F.Cu", "B.Cu", "In2.Cu"; g, v5, v33 = "GND", "+5V_B", "+3V3_B"
    R = _new((-5.3, -1.55, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, -0.1), (0, 1.9), (0, 2.45)]); _conn_side(R, n)      # centre-land vias clear of the USB2 pair on the bottom
    rm.append((g, F, (-0.45, -2.05, 0.35, -0.75))); rmvia += [(g, 0.3, -0.8), (g, -0.4, 3.0), (g, -2.5, -1.5)]
    via.append((g, -5.5, -3.1)); add.append((g, B, 0.1, [(-5.5, -2.3), (-5.5, -3.1)]))
    rm.append((v5, F, (-1.25, -2.45, -0.75, -2.35))); rmvia.append((v5, -1.2, -2.4))
    via.append((v5, -4.1, -3.2)); add.append((v5, B, 0.15, [(-4.7, -2.3), (-4.7, -2.6), (-4.1, -3.2)]))    # on the joint of the 0.6 mm 5 V track
    trunc.append((v33, F, (-2.6, 1.0), (-1.5, 1.0), (-2.6, 1.0), (-1.72, 1.0))); add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    # hub transmit: vias stay; both legs +0.224 mm (N takes a 0.05 mm bump)
    rm += [(h + "_HTX_P", F, (-2.75, -0.3, -1.2, 0.9)), (h + "_HTX_N", F, (-2.75, -0.3, -1.2, 0.9))]
    add += [(h + "_HTX_P", F, NECK, [(-2.7, 0.2), (-1.7, 0.2), (-1.4, -0.1), (-1.15, -0.1)]),
            (h + "_HTX_N", F, NECK, [(-2.7, 0.6), (-2.4, 0.6), (-2.35, 0.65), (-2.2, 0.65), (-2.15, 0.6), (-1.65, 0.6), (-1.45, 0.4), (-1.15, 0.4)])]
    # hub receive (top layer, 0.21 mm at y 1.44 / 1.76): both legs +0.320 mm (P takes a 0.09 mm bump)
    rm += [(h + "_HRX_P", F, (-1.77, 1.35, -1.2, 1.5)), (h + "_HRX_N", F, (-1.77, 1.7, -1.2, 1.85))]
    trunc += [(h + "_HRX_P", F, (-4.515, 1.44), (-1.76, 1.44), (-4.515, 1.44), (-2.5, 1.44)), (h + "_HRX_N", F, (-4.515, 1.76), (-1.76, 1.76), (-4.515, 1.76), (-2.1, 1.76))]
    add += [(h + "_HRX_P", F, NECK, [(-2.5, 1.44), (-2.41, 1.35), (-2.2, 1.35), (-2.11, 1.44), (-1.9, 1.44), (-1.44, 1.9), (-1.15, 1.9)]),
            (h + "_HRX_N", F, NECK, [(-2.1, 1.76), (-1.46, 2.4), (-1.15, 2.4)])]
    # select line: top track cut back to a via, re-landed on pin 9; In2 under the USB2 pair; bottom layer to the controller
    trunc.append((n + "_DIR", F, (-3.8, 2.5), (-0.8, 2.5), (-3.8, 2.5), (-2.4, 2.5))); add.append((n + "_DIR", F, 0.1, [(-2.4, 2.5), (-2.0, 2.9), (-1.15, 2.9)]))
    via += [(n + "_DIR", -2.4, 2.5), (n + "_DIR", -2.4, -2.4)]; add.append((n + "_DIR", I2, 0.1, [(-2.4, -2.4), (-2.4, 2.5)]))
    add.append((n + "_DIR", B, 0.1, [(-5.1, -2.3), (-5.1, -3.25), (-4.65, -3.7), (-3.25, -3.7), (-3.05, -3.5), (-3.05, -2.9), (-2.55, -2.4), (-2.4, -2.4)]))
    # CC lines
    rm += [(n + "_CC1", F, (-2.05, -1.45, -1.45, -1.25)), (n + "_CC2", F, (-2.05, -1.85, -1.45, -1.75))]
    add += [(n + "_CC1", B, 0.1, [(-2.0, -1.3), (-4.3, -1.3), (-4.35, -1.35), (-4.65, -1.35)]), (n + "_CC2", B, 0.1, [(-2.0, -1.8), (-4.3, -1.8), (-4.35, -1.75), (-4.65, -1.75)])]
    # ID
    rm.append((n + "_ID_N", F, (-5.75, -2.85, 0.45, -2.45))); trunc.append((n + "_ID_N", F, (-6.8, -3.6), (-5.7, -2.5), (-6.8, -3.6), (-6.3, -3.1)))
    via.append((n + "_ID_N", -6.3, -3.1)); add.append((n + "_ID_N", B, 0.1, [(-6.3, -3.1), (-5.9, -2.7), (-5.9, -2.3)]))
    # PORT: top track cut back to a via in the controller land
    rm.append((n + "_PORT", F, (-2.25, -0.85, -1.45, -0.55))); trunc.append((n + "_PORT", F, (-6.0, -0.7), (-2.2, -0.7), (-6.0, -0.7), (-5.25, -0.7)))
    add.append((n + "_PORT", F, 0.1, [(-5.25, -0.7), (-5.1, -0.85)])); via.append((n + "_PORT", -5.1, -0.85))
    # VBUS detect: existing via, bottom layer
    rm.append((n + "_VBUSDET", F, (-2.05, -0.25, -1.45, -0.15)))
    add.append((n + "_VBUSDET", B, 0.1, [(-2.0, -0.2), (-2.0, -0.5), (-2.3, -0.8), (-4.0, -0.8), (-4.5, -0.3), (-5.3, -0.3), (-5.5, -0.5), (-5.5, -0.8)]))
    return R

def recipe_7(n, h):
    """Port 7 (UM7): a wall of 5 V vias between switch and controller leaves one 0.6 mm corridor on the bottom layer for
    PORT, CC1 and CC2; the select line runs round the south and under the switch; VBUS detect is tapped on its In5 run.
    Controller at local (-5.3, -0.9) below."""
    F, B, I5 = "F.Cu", "B.Cu", "In5.Cu"; g, v5, v33 = "GND", "+5V_B", "+3V3_B"
    R = _new((-5.3, -0.9, 90, True)); rm, rmvia, trunc, add, via = R["rm"], R["rmvia"], R["trunc"], R["add"], R["via"]
    _mux_ground(R, [(0, 1.35), (0, 1.9), (0, 2.45)]); _conn_side(R, n, rx1=False, gv=False)
    rm.append((g, F, (-0.05, -1.25, 0.25, -1.15)))
    rmvia += [(g, -0.3, -0.7), (g, -0.3, -1.2), (g, 0.2, -0.7), (g, 0.2, -1.2), (g, -0.4, 3.0), (g, 0.1, 3.0)]   # under or beside new lands
    via.append((g, -5.5, -2.2)); add.append((g, B, 0.1, [(-5.5, -1.65), (-5.5, -2.2)]))
    # lane-1 receive (routed differently here): N as at port 3; P drop 0.729 mm keeps the old P - N difference (0.462 mm)
    VD = 0.7286
    rm.append((n + "_RX1_N", F, (0.6, 2.2, 1.12, 3.7))); trunc.append((n + "_RX1_N", F, (1.1118, 3.565), (3.3817, 3.565), (2.915, 3.565), (3.3817, 3.565)))
    add += [(n + "_RX1_N", F, NECK, [(1.15, 2.4), (1.75, 2.4)]), (n + "_RX1_N", F, WIDE, [(1.75, 2.4), (2.915, 3.565)])]
    rm.append((n + "_RX1_P", F, (0.3, 2.2, 1.02, 4.05))); trunc.append((n + "_RX1_P", F, (1.0082, 4.035), (2.062, 4.035), (2.735 - VD, 4.035), (2.062, 4.035)))
    add += [(n + "_RX1_P", F, NECK, [(1.15, 2.9), (1.6, 2.9)]), (n + "_RX1_P", F, WIDE, [(1.6, 2.9), (1.6, 2.9 + VD), (2.735 - VD, 4.035)])]
    rm.append((v5, F, (-1.35, -3.05, -0.75, -2.45))); rmvia.append((v5, -1.3, -3.0))
    add.append((v5, B, 0.15, [(-4.7, -1.65), (-4.7, -2.6), (-5.2, -3.1)]))                    # existing 5 V via
    trunc.append((v33, F, (-2.2, 1.0), (-1.5, 1.0), (-2.2, 1.0), (-1.72, 1.0))); add.append((v33, F, 0.1, [(-1.72, 1.0), (-1.32, 1.4), (-1.15, 1.4)]))
    rm += [(h + "_HTX_P", F, (-2.35, -0.3, -1.2, 0.9)), (h + "_HTX_N", F, (-2.35, -0.3, -1.2, 0.9))]
    add += [(h + "_HTX_P", F, NECK, [(-2.3, 0.2), (-1.7, 0.2), (-1.4, -0.1), (-1.15, -0.1)]),
            (h + "_HTX_N", F, NECK, [(-2.3, 0.6), (-2.15, 0.6), (-2.1, 0.65), (-1.95, 0.65), (-1.9, 0.6), (-1.65, 0.6), (-1.45, 0.4), (-1.15, 0.4)])]
    rm += [(h + "_HRX_P", F, (-1.77, 1.35, -1.2, 1.5)), (h + "_HRX_N", F, (-1.77, 1.7, -1.2, 1.85))]
    trunc += [(h + "_HRX_P", F, (-3.515, 1.44), (-1.76, 1.44), (-3.515, 1.44), (-2.5, 1.44)), (h + "_HRX_N", F, (-3.515, 1.76), (-1.76, 1.76), (-3.515, 1.76), (-2.1, 1.76))]
    add += [(h + "_HRX_P", F, NECK, [(-2.5, 1.44), (-2.41, 1.35), (-2.2, 1.35), (-2.11, 1.44), (-1.9, 1.44), (-1.44, 1.9), (-1.15, 1.9)]),
            (h + "_HRX_N", F, NECK, [(-2.1, 1.76), (-1.46, 2.4), (-1.15, 2.4)])]
    # select line
    trunc.append((n + "_DIR", F, (-5.8, 2.5), (-0.8, 2.5), (-5.8, 2.5), (-2.4, 2.5))); add.append((n + "_DIR", F, 0.1, [(-2.4, 2.5), (-2.0, 2.9), (-1.15, 2.9)]))
    via.append((n + "_DIR", -2.4, 2.5))
    add.append((n + "_DIR", B, 0.1, [(-5.1, -1.65), (-5.1, -2.45), (-5.6, -2.95), (-5.6, -3.45), (-5.3, -3.75), (-1.15, -3.75), (-0.85, -3.45), (-0.85, 1.9), (-1.45, 2.5), (-2.4, 2.5)]))
    # CC lines and PORT through the corridor
    rm += [(n + "_CC1", F, (-2.05, -1.65, -1.45, -1.35)), (n + "_CC2", F, (-1.25, -2.25, -1.15, -1.75))]
    add += [(n + "_CC1", B, 0.1, [(-2.0, -1.6), (-2.0, -1.85), (-2.25, -2.1), (-3.9, -2.1), (-4.1, -1.9), (-4.1, -0.7), (-4.65, -0.7)]),
            (n + "_CC2", B, 0.1, [(-1.2, -2.2), (-1.32, -2.32), (-4.23, -2.32), (-4.45, -2.1), (-4.45, -1.1), (-4.65, -1.1)])]
    rm.append((n + "_PORT", F, (-1.85, -0.95, -1.45, -0.55))); trunc.append((n + "_PORT", F, (-2.9, -2.0), (-1.8, -0.9), (-2.9, -2.0), (-2.6, -1.7)))
    via.append((n + "_PORT", -2.6, -1.7))
    add.append((n + "_PORT", B, 0.1, [(-2.6, -1.7), (-2.78, -1.88), (-3.72, -1.88), (-3.9, -1.7), (-3.9, 0.2), (-4.1, 0.4), (-4.9, 0.4), (-5.1, 0.2), (-5.1, -0.15)]))
    # ID: via on the top-layer track that comes from the south; bottom layer round the south of the select line
    rm.append((n + "_ID_N", F, (-1.05, -4.35, 0.45, -2.45))); trunc.append((n + "_ID_N", F, (-2.1, -5.4), (-1.0, -4.3), (-2.1, -5.4), (-1.3, -4.6)))
    via.append((n + "_ID_N", -1.3, -4.6))
    add.append((n + "_ID_N", B, 0.1, [(-5.9, -1.65), (-5.9, -2.0), (-6.1, -2.2), (-6.1, -3.9), (-5.95, -4.05), (-1.55, -4.05), (-1.3, -4.3), (-1.3, -4.6)]))
    # VBUS detect: tapped on its In5 run under the controller; the In5 run to the old pin goes
    rm += [(n + "_VBUSDET", F, (-2.05, -0.35, -1.45, -0.15)), (n + "_VBUSDET", I5, (-2.75, -0.35, -1.95, -0.05))]; rmvia.append((n + "_VBUSDET", -2.0, -0.3))
    trunc.append((n + "_VBUSDET", I5, (-6.7, -0.1), (-2.7, -0.1), (-6.7, -0.1), (-5.5, -0.1))); add.append((n + "_VBUSDET", I5, 0.1, [(-5.5, -0.1), (-5.5, -0.2)]))
    via.append((n + "_VBUSDET", -5.5, -0.2))                  # 0.12 mm clear of the receive pair that crosses above on the top layer
    return R

def recipe_first_step(n, h):
    """NOT a finished recipe. The part of the conversion that is common to every port: both parts placed (controller at the
    port-3 spot), switch ground and the six connector-side nets re-landed. Hub side, supply and slow nets are left open, so the
    gates fail; the violation list is the work list for that port's own recipe. Needs --first-step."""
    R = _new((-5.3, -1.1, 90, True)); _mux_ground(R, []); _conn_side(R, n); return R

RECIPES = {3: (recipe_3, "J3", "DS3"), 4: (recipe_4, "J4", "DS4"), 5: (recipe_5, "J5", "DS5"), 6: (recipe_6, "J6", "DS6"), 7: (recipe_7, "J7", "DS7"), 8: (recipe_8, "J8", "DS8")}
FIRST_STEP = {1: ("J1", "USA"), 2: ("J2", "USB")}   # upstream ports: not to be converted; kept only as the record of the one first-step run
def recipe_of(j):
    if j in RECIPES: return RECIPES[j]
    if not a.first_step: sys.exit("port %d has no finished recipe (see recipe_first_step and --first-step)" % j)
    return (recipe_first_step,) + FIRST_STEP[j]

board = pcbnew.LoadBoard(a.src); ports = [int(x) for x in a.ports.split(",")]
if a.stage == "fill":
    pcbnew.ZONE_FILLER(board).Fill(board.Zones()); pcbnew.SaveBoard(a.dst, board); sys.exit(0)
if a.stage == "place":
    olds = []
    for j in ports:                                                # read every old part before any library load
        old = board.FindFootprintByReference(f"UM{j}")
        if "RNH0030A" not in old.GetFPIDAsString(): print(f"UM{j}: already converted, left as it is"); continue
        o = old.GetPosition(); olds.append((j, old, T(o.x), T(o.y), old.GetOrientationDegrees()))
    import design as D, generate_kicad as G
    def put(ref, x, y, rot, back):
        p = D.PARTS[ref]; f = G.load_fp(p["fp"]); f.SetParent(board); f.SetReference(ref); f.SetValue(p["value"]); pos = pcbnew.VECTOR2I(mm(round(x, 4)), mm(round(y, 4)))
        f.SetPosition(pos); f.SetOrientationDegrees(rot); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        f.SetField("MPN", p["mpn"]); f.GetField("MPN").SetVisible(False)
        if back: f.Flip(pos, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPath(pcbnew.KIID_PATH("/" + G.U("sym" + ref)))
        board.Add(f); pname = dict((u, v) for u, v, w in D.SYMS[p["sym"]]["pins"])
        for pad in f.Pads():
            num = pad.GetNumber(); net = p["pins"].get(num) or p["pins"].get(int(num) if num.isdigit() else num)
            if net: pad.SetNet(board.FindNet(net))
            elif num in pname or (num.isdigit() and int(num) in pname):   # KiCad's schematic-parity name for a no-connect pin
                nm = "unconnected-(%s-%s-Pad%s)" % (ref, str(pname.get(num, pname.get(int(num)))).replace("/", "{slash}"), num)
                item = pcbnew.NETINFO_ITEM(board, nm); board.Add(item); pad.SetNet(item)
            q = pad.GetPosition(); print("   %s.%s %.3f %.3f %s %s" % (ref, num, T(q.x) - x0, T(q.y) - y0, board.GetLayerName(pad.GetPrincipalLayer()), pad.GetNetname()))
    for j, old, x0, y0, rot in olds:
        fn, n, h = recipe_of(j); R = fn(n, h); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        loc = lambda lx, ly: (x0 + lx * c + ly * s, y0 - lx * s + ly * c)
        board.Remove(old)
        put(f"UM{j}", *loc(*R["mux"][:2]), rot + R["mux"][2], R["mux"][3]); put(f"UC{j}", *loc(*R["cc"][:2]), rot + R["cc"][2], R["cc"][3])
        print(f"UM{j}: HD3SS3212 local {R['mux']}, UC{j} local {R['cc']}")
    pcbnew.SaveBoard(a.dst, board); sys.exit(0)
olds = []
for j in ports:                                                    # copper stage runs first, on the old part's frame
    old = board.FindFootprintByReference(f"UM{j}")
    if "RNH0030A" not in old.GetFPIDAsString(): continue                     # already converted: its copper is left as it is
    o = old.GetPosition(); olds.append((j, old, T(o.x), T(o.y), old.GetOrientationDegrees()))
XY = lambda v: (T(v.x), T(v.y))
GEO = {}                                                           # geometry snapshot (plain numbers) taken before any edit
ALL = list(board.GetTracks())
for t in ALL: GEO[id(t)] = (XY(t.GetPosition()),) * 2 if t.GetClass() == "PCB_VIA" else (XY(t.GetStart()), XY(t.GetEnd()))
tmpl = next(t for t in ALL if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and T(t.GetDrill()) == 0.2)
SS = ("_HTX_", "_HRX_", "_TX1_", "_TX2_", "_RX1_", "_RX2_")
DL = {}                                                            # copper length change per SuperSpeed net, mm
def acc(net, sign, p, q):
    if any(k in net for k in SS): DL[net] = DL.get(net, 0) + sign * math.hypot(p[0] - q[0], p[1] - q[1])
stats = {}
for j, old, x0, y0, rot in olds:
    fn, n, h = recipe_of(j); R = fn(n, h); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    loc = lambda lx, ly: (x0 + lx * c + ly * s, y0 - lx * s + ly * c)
    inv = lambda X, Y: ((X - x0) * c - (Y - y0) * s, (X - x0) * s + (Y - y0) * c)
    P = lambda lx, ly: pcbnew.VECTOR2I(int(round(loc(lx, ly)[0] * 1e6)), int(round(loc(lx, ly)[1] * 1e6)))   # exact nm: a track end must sit on its via centre
    lid = lambda name: board.GetLayerID(name)
    near = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.01
    st = stats.setdefault(j, dict(rm=0, rmvia=0, trunc=0, seg=0, via=0))
    segs = [t for t in ALL if t.GetClass() != "PCB_VIA"]; vias = [t for t in ALL if t.GetClass() == "PCB_VIA"]
    for net, layer, (xa, ya, xb, yb) in R["rm"]:
        hit = [t for t in segs if t.GetNetname() == net and t.GetLayer() == lid(layer) and all(xa <= q[0] <= xb and ya <= q[1] <= yb for q in (inv(*GEO[id(t)][0]), inv(*GEO[id(t)][1])))]
        if not hit and j not in RECIPES: print("FIRST-STEP UM%d: nothing to remove %s %s %s" % (j, net, layer, (xa, ya, xb, yb))); continue
        assert hit, ("nothing to remove", net, layer, (xa, ya, xb, yb))
        for t in hit: acc(net, -1, *GEO[id(t)]); board.Remove(t); segs.remove(t); ALL.remove(t); st["rm"] += 1
    for net, x, y in R["rmvia"]:
        hit = [t for t in vias if t.GetNetname() == net and near(inv(*GEO[id(t)][0]), (x, y))]
        if len(hit) != 1 and j not in RECIPES: print("FIRST-STEP UM%d: via not found %s %s %s" % (j, net, x, y)); continue
        assert len(hit) == 1, ("via not found", net, x, y)
        board.Remove(hit[0]); vias.remove(hit[0]); ALL.remove(hit[0]); st["rmvia"] += 1
    for net, layer, p1, p2, q1, q2 in R["trunc"]:
        hit = [t for t in segs if t.GetNetname() == net and t.GetLayer() == lid(layer) and
               ((near(inv(*GEO[id(t)][0]), p1) and near(inv(*GEO[id(t)][1]), p2)) or (near(inv(*GEO[id(t)][0]), p2) and near(inv(*GEO[id(t)][1]), p1)))]
        if len(hit) != 1 and j not in RECIPES: print("FIRST-STEP UM%d: segment not found %s %s %s" % (j, net, p1, p2)); continue
        assert len(hit) == 1, ("segment not found", net, p1, p2, len(hit))
        acc(net, -1, p1, p2); acc(net, 1, q1, q2); hit[0].SetStart(P(*q1)); hit[0].SetEnd(P(*q2)); st["trunc"] += 1
    for net, layer, w, pts in R["add"]:
        ni = board.FindNet(net); assert ni, net
        for p, q in zip(pts, pts[1:]):
            acc(net, 1, p, q); t = pcbnew.PCB_TRACK(board); t.SetStart(P(*p)); t.SetEnd(P(*q)); t.SetWidth(mm(w)); t.SetLayer(lid(layer)); t.SetNet(ni); board.Add(t); st["seg"] += 1
    for net, x, y in R["via"]:
        ni = board.FindNet(net); assert ni, net
        v = pcbnew.PCB_VIA(board); v.SetViaType(tmpl.GetViaType()); v.SetLayerPair(tmpl.TopLayer(), tmpl.BottomLayer()); v.SetPosition(P(x, y))
        v.SetWidth(pcbnew.F_Cu, tmpl.GetWidth(pcbnew.F_Cu)); v.SetDrill(tmpl.GetDrill()); v.SetNet(ni)
        v.SetFrontTentingMode(tmpl.GetFrontTentingMode()); v.SetBackTentingMode(tmpl.GetBackTentingMode()); v.SetRemoveUnconnected(tmpl.GetRemoveUnconnected())
        board.Add(v); st["via"] += 1
for j in stats: print(f"UM{j}: copper {stats[j]}")
for k in sorted(DL): print("  length change %-14s %+.3f mm" % (k, DL[k]))
pcbnew.SaveBoard(a.dst, board)
