#!/usr/bin/env python3
"""contract_check.py - does the routed board still honour the stackup contract? Pure Python, TOOL class.

  python3 deliverable/contract_check.py BOARD.kicad_pcb [--old OLD.kicad_pcb] [--json OUT.json]

Reads only the board file(s), design.py (pair net names) and si-geometry.json / stackup/STACKUP.json
(contract numbers). It measures board geometry; it says nothing about impedance, loss or eye quality.

1. Pair geometry census. Every differential-pair track is sampled every 0.05 mm. A sample is "at contract
   geometry" when its own width equals the contract width for its layer (+-0.001 mm) and a parallel track
   of the mate net lies at the contract gap (+-0.011 mm). Same test as si/coupled_copper.py (routing lane),
   here read from the board file itself and split per layer.
2. Reference plane. For every sample: which net owns the stored zone fill directly above/below on the
   NEAREST plane layer of the committed stackup (F.Cu and In2 -> In1, In5 and B.Cu -> In6) and, for the
   inner layers, on the far plane (In2 -> In3, In5 -> In4). Stored fills are used as they are in the file.
   The point-in-polygon banding is taken from the defect-hunt lane's refplane.py (bt100fs-defect-hunt).
3. Connector positions and mounting-hole drill, against --old.
4. Whether si-geometry.json, the project net classes and STACKUP.json state the same width / gap.
"""
import collections, hashlib, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.dirname(HERE)
sys.path.insert(0, DESIGN)
STEP, WTOL, GTOL, PAR, REACH = 0.05, 0.001, 0.011, 0.05, 0.40
NEAR = {"F.Cu": "In1.Cu", "In2.Cu": "In1.Cu", "In5.Cu": "In6.Cu", "B.Cu": "In6.Cu"}
FAR = {"In2.Cu": "In3.Cu", "In5.Cu": "In4.Cu"}
SIG = ("F.Cu", "In2.Cu", "In5.Cu", "B.Cu")


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
    stack = [[]]
    for m in tok.finditer(text):
        t = m.group(0)
        if t == "(":
            n = []; stack[-1].append(n); stack.append(n)
        elif t == ")":
            stack.pop()
        elif t[0] == '"':
            stack[-1].append(t[1:-1])
        else:
            stack[-1].append(t)
    return stack[0][0]


def kids(n, name):
    return [c for c in n if isinstance(c, list) and c and c[0] == name]


def kid(n, name):
    k = kids(n, name)
    return k[0] if k else None


class Poly:
    BAND = 0.25

    def __init__(s, pts, net):
        s.net = net
        s.x0 = min(p[0] for p in pts); s.x1 = max(p[0] for p in pts)
        s.y0 = min(p[1] for p in pts); s.y1 = max(p[1] for p in pts)
        s.b = collections.defaultdict(list)
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            if a[1] == b[1]:
                continue
            lo, hi = sorted((a[1], b[1]))
            for k in range(int((lo - s.y0) // s.BAND), int((hi - s.y0) // s.BAND) + 1):
                s.b[k].append((a[0], a[1], b[0], b[1]))

    def inside(s, x, y):
        if not (s.x0 <= x <= s.x1 and s.y0 <= y <= s.y1):
            return False
        c = False
        for x1, y1, x2, y2 in s.b.get(int((y - s.y0) // s.BAND), ()):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                c = not c
        return c


def load(path):
    raw = open(path, "rb").read()
    root = parse(raw.decode("utf-8"))
    B = {"sha": hashlib.sha256(raw).hexdigest(), "segs": collections.defaultdict(list), "polys": collections.defaultdict(list),
         "fp": {}, "vias": 0}
    for s in kids(root, "segment"):
        a, b = kid(s, "start"), kid(s, "end")
        B["segs"][kid(s, "net")[1], kid(s, "layer")[1]].append(
            (complex(float(a[1]), float(a[2])), complex(float(b[1]), float(b[2])), float(kid(s, "width")[1])))
    B["arcs"] = len(kids(root, "arc"))
    B["vias"] = len(kids(root, "via"))
    for z in kids(root, "zone"):
        net = (kid(z, "net") or [0, ""])[1]
        for fp in kids(z, "filled_polygon"):
            pts = [(float(q[1]), float(q[2])) for q in kid(fp, "pts")[1:] if isinstance(q, list) and q[0] == "xy"]
            if len(pts) >= 3:
                B["polys"][kid(fp, "layer")[1]].append(Poly(pts, net))
    for f in kids(root, "footprint"):
        ref = next((p[2] for p in kids(f, "property") if p[1] == "Reference"), "")
        at = kid(f, "at")
        drills = sorted({float(kid(p, "drill")[1]) for p in kids(f, "pad") if kid(p, "drill") and len(kid(p, "drill")) > 1
                         and re.match(r"^[0-9.]+$", str(kid(p, "drill")[1]))})
        B["fp"][ref] = {"lib": f[1], "x": float(at[1]), "y": float(at[2]), "rot": float(at[3]) if len(at) > 3 else 0.0,
                        "drills": drills}
    return B


def mate(n):
    if n.endswith("_DP"): return n[:-1] + "M"
    if n.endswith("_DM"): return n[:-1] + "P"
    s = "_M" if n.endswith("_M") else ""
    b = n[:-2] if s else n
    return b[:-1] + {"P": "N", "N": "P"}[b[-1]] + s


def under(B, layer, x, y):
    for p in B["polys"][layer]:
        if p.inside(x, y):
            return p.net
    return None


def census(B, contract):
    import design as D
    ss = {x for _, a, b in D.SS_PAIRS for x in (a, b)}
    hs = {n for n in D.nets() if re.match(r"(US[AB]|DS\d)_D[PM]$", n)}
    out = collections.defaultdict(lambda: collections.Counter())
    hist = collections.defaultdict(lambda: collections.Counter())
    other_layers = collections.Counter()
    for n in sorted(ss | hs):
        k = "USB2" if n in hs else "SuperSpeed"
        for (net, l), segs in B["segs"].items():
            if net != n:
                continue
            if l not in SIG:
                other_layers[l] += sum(abs(b - a) for a, b, _ in segs)
                continue
            W, S = contract[l]
            mates = B["segs"].get((mate(n), l), [])
            for a, b, w in segs:
                L = abs(b - a)
                if L < 1e-6:
                    continue
                u = (b - a) / L
                N = max(1, int(L / STEP)); dl = L / N
                cand = [(c, d, w2) for c, d, w2 in mates
                        if abs(d - c) > 1e-6 and abs(((d - c) / abs(d - c) * u.conjugate()).imag) <= PAR]
                for i in range(N):
                    x = a + u * (i + .5) * dl
                    best = None
                    for c, d, w2 in cand:
                        v = d - c; M = abs(v)
                        q = ((x - c) * v.conjugate()).real / M ** 2
                        if not 0 <= q <= 1:
                            continue
                        g = abs(x - (c + q * v)) - (w + w2) / 2
                        if best is None or abs(g - S) < abs(best - S):
                            best = g
                    key = (k, l)
                    out[key]["mm"] += dl
                    wok = abs(w - W) < WTOL
                    if best is not None and wok and abs(best - S) <= GTOL:
                        out[key]["contract"] += dl
                    elif best is not None and best <= REACH:
                        out[key]["coupled_off_geometry"] += dl
                    else:
                        out[key]["no_mate_within_0.40"] += dl
                    hist[key][("%.3f" % w, "none" if best is None or best > REACH else "%.2f" % best)] += dl
                    nr = under(B, NEAR[l], x.real, x.imag)
                    out[key]["near_GND" if nr == "GND" else "near_no_copper" if nr is None else "near_other_net"] += dl
                    if nr not in ("GND", None):
                        out[key]["near_net:" + nr] += dl
                    if l in FAR:
                        fr = under(B, FAR[l], x.real, x.imag)
                        out[key]["far_GND" if fr == "GND" else "far_no_copper" if fr is None else "far_power_or_other"] += dl
    return out, hist, other_layers


def main():
    args = sys.argv[1:]
    board = args[0]
    old = args[args.index("--old") + 1] if "--old" in args else None
    jout = args[args.index("--json") + 1] if "--json" in args else None
    geo = json.load(open(os.path.join(DESIGN, "si-geometry.json")))
    contract = {}
    for grp in ("outer", "inner"):
        for l in geo[grp]["layers"]:
            contract[l] = (geo[grp]["width_mm"], geo[grp]["gap_mm"])
    kept = {}
    if "B.Cu" not in contract:                     # two-press construction: the contract names F.Cu only; B.Cu copper keeps 0.30 / 0.17
        contract["B.Cu"] = kept["B.Cu"] = (0.30, 0.17)
    res = {"contract_from_si_geometry": {l: list(v) for l, v in contract.items()}, "layers_judged_against_the_previous_outer_geometry": sorted(kept), "boards": {}}
    print("# Contract check (TOOL: board geometry; nothing here is an impedance or signal-quality result)\n")
    print(f"Contract geometry (si-geometry.json, `{geo['stackup_name']}`): outer F.Cu/B.Cu {contract['F.Cu'][0]} / {contract['F.Cu'][1]} mm, "
          f"inner In2/In5 {contract['In2.Cu'][0]} / {contract['In2.Cu'][1]} mm (width / gap). Sample step {STEP} mm; width +-{WTOL}, gap +-{GTOL} mm.\n")
    if kept: print("B.Cu is not named by the contract of this construction; its pair copper is judged against 0.30 / 0.17 mm, the geometry it keeps.\n")
    loaded = {}
    for tag, path in (("old", old), ("new", board)):
        if not path:
            continue
        B = load(path); loaded[tag] = B
        out, hist, other = census(B, contract)
        res["boards"][tag] = {"sha256": B["sha"], "census": {f"{k[0]}|{k[1]}": dict(v) for k, v in out.items()},
                              "pair_copper_on_other_layers_mm": dict(other), "arcs": B["arcs"]}
        print(f"## {tag.upper()} board sha256 {B['sha']}\n")
        print("| Class | Layer | Pair copper mm | At contract geometry mm | % | Coupled, off geometry mm | No mate within 0.40 mm | Nearest plane GND mm | Nearest plane: no copper mm | Nearest plane: other net mm | Far plane not GND mm |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        tot = collections.Counter()
        for k in ("SuperSpeed", "USB2"):
            sub = collections.Counter()
            for l in SIG:
                v = out.get((k, l))
                if not v:
                    continue
                far = v["far_no_copper"] + v["far_power_or_other"] if l in FAR else None
                print(f"| {k} | {l} | {v['mm']:.1f} | {v['contract']:.1f} | {100 * v['contract'] / v['mm']:.1f} | {v['coupled_off_geometry']:.1f} | "
                      f"{v['no_mate_within_0.40']:.1f} | {v['near_GND']:.1f} | {v['near_no_copper']:.1f} | {v['near_other_net']:.1f} | "
                      f"{'n/a (one plane)' if far is None else '%.1f' % far} |")
                for kk in ("mm", "contract", "coupled_off_geometry", "no_mate_within_0.40", "near_GND", "near_no_copper", "near_other_net"):
                    sub[kk] += v[kk]; tot[kk] += v[kk]
            if sub["mm"]:
                print(f"| **{k}** | **all** | **{sub['mm']:.1f}** | **{sub['contract']:.1f}** | **{100 * sub['contract'] / sub['mm']:.1f}** | {sub['coupled_off_geometry']:.1f} | "
                      f"{sub['no_mate_within_0.40']:.1f} | {sub['near_GND']:.1f} | {sub['near_no_copper']:.1f} | {sub['near_other_net']:.1f} | |")
        res["boards"][tag]["total"] = dict(tot)
        print(f"| **all pairs** | **all** | **{tot['mm']:.1f}** | **{tot['contract']:.1f}** | **{100 * tot['contract'] / tot['mm']:.1f}** | {tot['coupled_off_geometry']:.1f} | "
              f"{tot['no_mate_within_0.40']:.1f} | {tot['near_GND']:.1f} | {tot['near_no_copper']:.1f} | {tot['near_other_net']:.1f} | |")
        notgnd = tot["near_no_copper"] + tot["near_other_net"]
        print(f"\nPair copper whose nearest plane is not solid GND at the sample point: **{notgnd:.1f} mm of {tot['mm']:.1f} mm "
              f"({100 * notgnd / tot['mm']:.2f} %)**. Pair copper on layers other than the four signal layers: "
              f"{sum(other.values()):.1f} mm. Track arcs in the board: {B['arcs']} (arcs are not sampled).")
        nets = collections.Counter()
        for v in out.values():
            for kk, mm in v.items():
                if kk.startswith("near_net:"):
                    nets[kk[9:]] += mm
        if nets:
            print("Nearest-plane copper that is not GND, by net: " + ", ".join(f"{n} {mm:.1f} mm" for n, mm in nets.most_common()))
        print("\nMost common (width, gap) per layer, mm of pair copper:")
        for k in ("SuperSpeed", "USB2"):
            for l in SIG:
                h = hist.get((k, l))
                if h:
                    print(f"- {k} {l}: " + "; ".join(f"w {w} gap {g}: {mm:.1f}" for (w, g), mm in h.most_common(5)))
        print()
    if old:
        O, N = loaded["old"]["fp"], loaded["new"]["fp"]
        print("## Connector positions and mounting holes, old against new\n")
        print("| Ref | Footprint (new) | Old x, y, rot | New x, y, rot | Moved mm |")
        print("|---|---|---|---|---|")
        moved = {}
        for ref in sorted((r for r in N if re.match(r"J\d+$", r)), key=lambda r: int(r[1:])):
            o, n = O.get(ref), N[ref]
            d = math.hypot(n["x"] - o["x"], n["y"] - o["y"]) if o else float("nan")
            moved[ref] = d
            print(f"| {ref} | {n['lib']} | {o['x']:.3f}, {o['y']:.3f}, {o['rot']:.0f} | {n['x']:.3f}, {n['y']:.3f}, {n['rot']:.0f} | {d:.3f} |")
        ho = collections.Counter((O[r]["lib"], tuple(O[r]["drills"])) for r in O if re.match(r"H\d+$", r))
        hn = collections.Counter((N[r]["lib"], tuple(N[r]["drills"])) for r in N if re.match(r"H\d+$", r))
        hm = sum(1 for r in N if re.match(r"H\d+$", r) and r in O and (abs(N[r]["x"] - O[r]["x"]) > 1e-6 or abs(N[r]["y"] - O[r]["y"]) > 1e-6))
        print(f"\nMounting holes old: {dict(ho)}; new: {dict(hn)}; holes whose centre moved: {hm}.")
        others = sorted(r for r in N if r in O and not re.match(r"(J|H)\d+$", r)
                        and (abs(N[r]["x"] - O[r]["x"]) > 1e-6 or abs(N[r]["y"] - O[r]["y"]) > 1e-6 or N[r]["rot"] != O[r]["rot"]))
        print(f"Other parts moved or rotated: {len(others)} of {len(N)} ({', '.join(others[:40])}{' ...' if len(others) > 40 else ''}).")
        print(f"Parts only in old: {sorted(set(O) - set(N))}; only in new: {sorted(set(N) - set(O))}.")
        res["connectors_moved_mm"] = moved
        res["holes"] = {"old": {f"{k[0]} drill {list(k[1])}": v for k, v in ho.items()}, "new": {f"{k[0]} drill {list(k[1])}": v for k, v in hn.items()}}
        res["other_parts_moved"] = others
    print("\n## Do the three statements of the pair geometry agree?\n")
    pro = json.load(open(os.path.join(DESIGN, "T1004625-Orin-Camera-Connection.kicad_pro")))
    cls = {c["name"]: c for c in pro["net_settings"]["classes"]}
    rows = [("si-geometry.json outer", geo["outer"]["width_mm"], geo["outer"]["gap_mm"]),
            ("si-geometry.json inner", geo["inner"]["width_mm"], geo["inner"]["gap_mm"])]
    for c in ("USB3_SS_90R", "USB2_HS_90R"):
        rows.append((f".kicad_pro net class {c} (one value for all layers)", cls[c]["diff_pair_width"], cls[c]["diff_pair_gap"]))
    sj = os.path.join(DESIGN, "stackup", "STACKUP.json")
    if os.path.exists(sj):
        gj = json.load(open(sj)).get("geometry_90ohm", {})
        for k in ("outer", "inner"):
            if k in gj:
                rows.append((f"stackup/STACKUP.json geometry_90ohm {k}", gj[k].get("width_mm"), gj[k].get("gap_mm")))
    for r in rows:
        print(f"- {r[0]}: width {r[1]}, gap {r[2]}")
    res["geometry_statements"] = [list(map(str, r)) for r in rows]
    if jout:
        json.dump(res, open(jout, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
