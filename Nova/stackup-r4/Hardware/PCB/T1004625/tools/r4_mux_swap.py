#!/usr/bin/env python3
"""Multiplexer part change on the board, step 1 of 2: PLACEMENT ONLY (no re-route). Re-runnable; objects are addressed
by reference and net. For each port in --ports the HD3SS3220 footprint UMn is replaced by the HD3SS3212 land (same
rotation, moved --shift mm along the part's long axis) and the TUSB321AI CC controller UCn is added at --cc (local x, y,
rotation in the multiplexer's frame). Pad nets come from design.py with T1004625_MUX_3212 set to the same ports.
Copper is NOT changed: the result fails DRC by design and is the work list for step 2 (see the mux-swap README).
usage: r4_mux_swap.py <board in> <board out> --ports 1,2,... [--shift 1.3] [--cc -0.5,-2.3,90]   (run in the design dir)"""
import sys, os, math, argparse
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--ports", required=True)
ap.add_argument("--shift", type=float, default=1.3); ap.add_argument("--cc", default="-0.5,-2.3,90"); a = ap.parse_args()
os.environ["T1004625_MUX_3212"] = a.ports
sys.path.insert(0, os.getcwd())
import pcbnew, design as D, generate_kicad as G
mm = pcbnew.FromMM; board = pcbnew.LoadBoard(a.src); ccx, ccy, ccr = map(float, a.cc.split(","))
def put(ref, x, y, rot):
    p = D.PARTS[ref]; f = G.load_fp(p["fp"]); f.SetReference(ref); f.SetValue(p["value"])
    f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); f.SetOrientationDegrees(rot); f.SetPath(pcbnew.KIID_PATH("/" + G.U("sym" + ref)))
    board.Add(f)
    for pad in f.Pads():
        net = p["pins"].get(pad.GetNumber())
        if net: pad.SetNet(board.FindNet(net))
    return f
olds = []
for j in [int(x) for x in a.ports.split(",")]:                    # read every old part before any library load
    old = board.FindFootprintByReference(f"UM{j}"); assert "RNH0030A" in old.GetFPIDAsString(), f"UM{j} already changed"
    o = old.GetPosition(); olds.append((j, old, pcbnew.ToMM(o.x), pcbnew.ToMM(o.y), old.GetOrientationDegrees()))
for j, old, x0, y0, rot in olds:
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); loc = lambda lx, ly: (x0 + lx * c + ly * s, y0 - lx * s + ly * c)
    board.Remove(old)
    put(f"UM{j}", *loc(0, a.shift), rot); put(f"UC{j}", *loc(ccx, ccy), rot + ccr)
    print(f"UM{j}: HD3SS3212 at %.3f %.3f rot %g; UC{j} at %.3f %.3f rot %g" % (*loc(0, a.shift), rot, *loc(ccx, ccy), rot + ccr))
pcbnew.SaveBoard(a.dst, board)
