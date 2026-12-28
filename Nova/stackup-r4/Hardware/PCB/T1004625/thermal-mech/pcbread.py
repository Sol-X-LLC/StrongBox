#!/usr/bin/env python3
"""Read-only .kicad_pcb reader shared by the enclosure, electro-thermal and 40 g scripts, so they rerun
mechanically on any board revision. KiCad coordinates (mm, y down), shifted so the Edge.Cuts
bounding box starts at (0,0). usage: pcbread.py board.kicad_pcb [out.json]"""
import collections, hashlib, json, math, re, sys


def _tree(s):
    st = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', s):
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t[1:-1] if t[0] == '"' else t)
    return st[0][0]


def kids(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
def one(n, k): return (kids(n, k) or [None])[0]
def _xy(n): return (float(n[1]), float(n[2]))


def _pts(g):
    t = g[0].split("_", 1)[1]
    if t == "line": return [_xy(one(g, "start")), _xy(one(g, "end"))]
    if t == "rect":
        a, b = _xy(one(g, "start")), _xy(one(g, "end")); return [a, b, (a[0], b[1]), (b[0], a[1])]
    if t == "circle":
        c, e = _xy(one(g, "center")), _xy(one(g, "end")); r = math.dist(c, e)
        return [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
    if t == "arc": return [_xy(one(g, k)) for k in ("start", "mid", "end") if one(g, k)]
    if t == "poly": return [_xy(p) for p in kids(one(g, "pts"), "xy")]
    return []


def _bb(P):
    return [min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)] if P else None


def read(path):
    raw = open(path, "rb").read()
    pcb = _tree(raw.decode())
    edge = []
    for g in pcb:
        if isinstance(g, list) and g and g[0].startswith("gr_") and one(g, "layer") and one(g, "layer")[1] == "Edge.Cuts":
            edge += _pts(g)
    ex0, ey0, ex1, ey1 = _bb(edge)
    O = lambda p: (round(p[0] - ex0, 4), round(p[1] - ey0, 4))
    netname = {n[1]: n[2] for n in kids(pcb, "net") if len(n) > 2}
    def net(n):
        m = one(n, "net")
        if not m: return ""
        return m[2] if len(m) > 2 else netname.get(m[1], m[1])
    fps = []
    for f in kids(pcb, "footprint"):
        at = one(f, "at"); X, Y = float(at[1]), float(at[2]); a = math.radians(float(at[3]) if len(at) > 3 else 0)
        tr = lambda p: O((X + p[0] * math.cos(a) + p[1] * math.sin(a), Y - p[0] * math.sin(a) + p[1] * math.cos(a)))
        props = {p[1]: p[2] for p in kids(f, "property")}
        court, fab, pads = [], [], []
        for g in f:
            if not (isinstance(g, list) and g): continue
            if g[0].startswith("fp_") and g[0] != "fp_text" and one(g, "layer"):
                L = one(g, "layer")[1]
                if L.endswith("CrtYd"): court += [tr(p) for p in _pts(g)]
                elif L.endswith("Fab"): fab += [tr(p) for p in _pts(g)]
            if g[0] == "pad":
                pa = one(g, "at"); sz = one(g, "size"); ang = math.radians(float(pa[3]) if len(pa) > 3 else 0)
                hx, hy = float(sz[1]) / 2, float(sz[2]) / 2
                ex = abs(hx * math.cos(ang)) + abs(hy * math.sin(ang)); ey = abs(hx * math.sin(ang)) + abs(hy * math.cos(ang))
                px, py = tr((float(pa[1]), float(pa[2])))
                prim = one(g, "primitives")
                if prim:                                    # custom pad: bbox of the anchor and its polygons
                    Q = [(0, 0)] + [p for q in prim[1:] if isinstance(q, list) for p in _pts(q)]
                    R = [(u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)) for u, v in Q]
                    x0_, y0_, x1_, y1_ = _bb(R)
                    px, py = px + (x0_ + x1_) / 2, py + (y0_ + y1_) / 2
                    ex, ey = max(ex, (x1_ - x0_) / 2), max(ey, (y1_ - y0_) / 2)
                d = one(g, "drill")
                drill = [float(v) for v in d[1:] if isinstance(v, str) and v != "oval"][0] if d else 0.0
                pads.append(dict(num=g[1], type=g[2], x=px, y=py, ex=ex, ey=ey, net=net(g), drill=drill,
                                 layers=one(g, "layers")[1:]))
        pb = [(p["x"] - p["ex"], p["y"] - p["ey"]) for p in pads] + [(p["x"] + p["ex"], p["y"] + p["ey"]) for p in pads]
        x, y = O((X, Y))
        fps.append(dict(ref=props.get("Reference"), value=props.get("Value") or "", lib=f[1], side=one(f, "layer")[1],
                        x=x, y=y, rot=math.degrees(a), box=_bb(court) or _bb(fab) or _bb(pb) or [x, y, x, y],
                        pads=pads))
    segs = [[*O(_xy(one(g, "start"))), *O(_xy(one(g, "end"))), float(one(g, "width")[1]), one(g, "layer")[1], net(g)]
            for k in ("segment", "arc") for g in kids(pcb, k)]
    vias = [[*O(_xy(one(g, "at"))), float(one(g, "size")[1]), float(one(g, "drill")[1]), net(g)] for g in kids(pcb, "via")]
    zones = []
    for z in kids(pcb, "zone"):
        for fp in kids(z, "filled_polygon"):
            zones.append(dict(layer=one(fp, "layer")[1], net=net(z), pts=[O(_xy(p)) for p in kids(one(fp, "pts"), "xy")]))
    stack = []
    for b in kids(one(one(pcb, "setup"), "stackup"), "layer"):
        th = [float(t[1]) for t in kids(b, "thickness")]
        name = b[1]
        if th and (name.endswith(".Cu") or name.startswith("dielectric")):
            mat = one(b, "material")
            stack.append([name, sum(th), mat[1] if mat else ""])
    holes = [(f["x"], f["y"]) for f in fps if "MountingHole" in f["lib"]]
    guides = []          # edge-grip contact areas: rectangles on Cmts.User (generate_kicad.py GUIDES)
    for g in pcb:
        if isinstance(g, list) and g and g[0] == "gr_rect" and one(g, "layer") and one(g, "layer")[1] == "Cmts.User":
            guides.append([round(v, 4) for v in _bb([O(p) for p in _pts(g)])])
    return dict(sha256=hashlib.sha256(raw).hexdigest(), W=round(ex1 - ex0, 3), H=round(ey1 - ey0, 3),
                thickness=round(sum(s[1] for s in stack), 3), stack=stack, holes=holes, guides=guides, footprints=fps,
                segments=segs, vias=vias, zones=zones)


# ---- part classification used by all three scripts (value / library name, not reference numbers)
def is_hub(f): return "CYUSB33" in f["value"].upper()
def is_reg(f): return bool(re.search(r"AP632|TPS628", f["value"]))
def is_efuse(f): return bool(re.search(r"TPS2592|TPS2594", f["value"]))
def is_qfn_hub(f): return is_hub(f) and ("QFN" in f["lib"].upper() or "LTX" in f["value"].upper())
# MUSBR-M1CB-Q0 drawing P-MUSBR-M1CB-X0 rev C, mm from the shell-slot line toward the mating face
SL_FLANGE_REAR, SL_FLANGE_FRONT, SL_NOSE = 7.17, 9.37, 11.87
def outward(f):
    a = math.radians(f["rot"]); return (round(math.sin(a), 6), round(math.cos(a), 6))   # local +y
def is_switch(f): return bool(re.search(r"TPS255", f["value"]))
def is_mux(f): return "HD3SS" in f["value"]
# HD3SS3220: switch with the Type-C controller and the VCONN switch inside, 5 V supply.
# HD3SS3212: switch only, 3.3 V supply; its port carries a separate TUSB321AI controller (5 V supply, VCONN switch inside).
def is_mux_ctl(f): return "HD3SS3220" in f["value"]
def is_ss_switch(f): return "HD3SS3212" in f["value"]
def is_cc_ctl(f): return "TUSB321" in f["value"]
def is_screwlock(f): return "MUSBR" in (f["lib"] + f["value"]).upper()
def is_usb(f): return is_screwlock(f) or "USB_C" in f["lib"] or "USB3" in f["lib"] or bool(re.match(r"J\d", f["ref"] or "") and f["value"].upper().startswith("USB"))
def is_conn(f): return bool(re.match(r"J\d", f["ref"] or ""))

# Height above its board face, mm. ASSUMED from package families, not from vendor models.
HEIGHTS = (("MUSBR", 6.15), ("Micro-Fit", 10.0), ("Mega-Fit", 12.0), ("USB_C", 3.3), ("XAL4030", 3.1), ("XAL4020", 2.1),
           ("7343", 3.1), ("D_SMB", 2.4), ("0805", 1.4), ("TSSOP", 1.2), ("SOT", 1.1), ("BGA", 1.0), ("QFN-88", 1.0),
           ("VSON", 1.0), ("RNH", 0.8), ("Crystal", 0.8), ("0603", 0.9), ("0402", 0.6), ("0201", 0.33),
           ("MountingHole", 0.0), ("TestPoint", 0.0), ("Fiducial", 0.0))
def height(f):
    return next((h for k, h in HEIGHTS if k in f["lib"]), 1.5)


if __name__ == "__main__":
    B = read(sys.argv[1])
    if len(sys.argv) > 2: json.dump(B, open(sys.argv[2], "w"))
    print(B["W"], B["H"], B["thickness"], "holes", len(B["holes"]), "fp", len(B["footprints"]),
          "seg", len(B["segments"]), "via", len(B["vias"]), "zonefills", len(B["zones"]))
    print(B["stack"])
    for f in B["footprints"]:
        if is_conn(f) or is_hub(f) or is_reg(f) or is_efuse(f): print(f["ref"], f["value"], f["lib"].split(":")[-1], f["side"], f["x"], f["y"], [round(v, 2) for v in f["box"]])
    print(collections.Counter(f["lib"].split(":")[-1] for f in B["footprints"]))
