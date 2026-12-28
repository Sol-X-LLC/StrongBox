#!/usr/bin/env python3
"""Upstream ports to USB 3 Standard-A, no multiplexer: PLACEMENT AND NETS ONLY, no re-route. PROVISIONAL part choice.
usage (in the design dir): r4_usba_swap.py <board in> <board out> [r4_usba_swap.json]
Objects are addressed by reference and net. Pad nets come from design.py with T1004625_USBA set. Parts that the USB-A
schematic no longer has are removed, J1/J2 are replaced, and copper of the affected nets is removed inside the upstream
port strip (x < x_strip_mm) or everywhere when the net itself disappears. The result has open connections by design:
it is the work list for the re-route."""
import sys, os, json, subprocess
cfg = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "r4_usba_swap.json")))
ports = ",".join(str(p["port"]) for p in cfg["ports"]); os.environ["T1004625_USBA"] = ports
sys.path.insert(0, os.getcwd())
def parts_with(v):
    code = "import json,sys,design as D; json.dump(sorted(D.PARTS), sys.stdout)"
    return set(json.loads(subprocess.check_output([sys.executable, "-c", code], env=dict(os.environ, T1004625_USBA=v))))
import pcbnew, design as D, generate_kicad as G
mm = pcbnew.FromMM; B = pcbnew.LoadBoard(sys.argv[1])
removed = sorted(parts_with("") - set(D.PARTS)); assert not set(D.PARTS) - parts_with(""), "unexpected new parts"
fp = {f.GetReference(): f for f in B.GetFootprints()}
old_nets, gone = {}, set()
def nets_of(f): return {p.GetNetname() for p in f.Pads() if p.GetNetname() and p.GetNetname() != "GND"}
touched = set()
for r in removed: touched |= nets_of(fp[r]); B.RemoveNative(fp[r])
for c in cfg["ports"]:
    ref = "J%d" % c["port"]; old = fp[ref]; assert "USB_C" in old.GetFPIDAsString(), ref + " already changed"
    touched |= nets_of(old); path = old.GetPath(); B.RemoveNative(old)
    p = D.PARTS[ref]; f = G.load_fp(p["fp"]); f.SetReference(ref); f.SetValue(p["value"]); f.SetPath(path)
    f.SetPosition(pcbnew.VECTOR2I(mm(c["x"]), mm(c["y"]))); f.SetOrientationDegrees(c["rot"]); B.Add(f); fp[ref] = f
def net(name):
    n = B.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(B, name); B.Add(n)
    return n
repinned = []
for ref, p in D.PARTS.items():
    f = fp.get(ref)
    if f is None: continue
    for pad in f.Pads():
        want = p["pins"].get(pad.GetNumber()) or ""
        have = pad.GetNetname()
        if have == want or have.startswith("unconnected-") and not want: continue
        touched |= {x for x in (have, want) if x and x != "GND"}
        if want: pad.SetNet(net(want))
        else:
            nm = next((x[1] for x in D.SYMS[p["sym"]]["pins"] if x[0] == pad.GetNumber()), None)
            if nm: pad.SetNet(net("unconnected-(%s-%s-Pad%s)" % (ref, nm, pad.GetNumber())))
            else: pad.SetNetCode(0)
        repinned.append([ref, pad.GetNumber(), have, want])
live = {pad.GetNetname() for f in B.GetFootprints() for pad in f.Pads()}
cut = 0
for t in list(B.GetTracks()):
    n = t.GetNetname()
    if n not in touched or n.startswith("+"): continue   # power copper stays; dangling ends show in DRC
    x = min(pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetEnd().x))
    if n not in live or x < cfg["x_strip_mm"]: B.RemoveNative(t); cut += 1
pcbnew.SaveBoard(sys.argv[2], B)
print(json.dumps(dict(removed_parts=removed, pads_renetted=len(repinned), copper_items_removed=cut,
                      nets_gone=sorted(touched - live), nets_touched=sorted(touched))))
