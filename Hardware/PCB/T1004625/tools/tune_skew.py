#!/usr/bin/env python3
"""Length-match every differential channel in routes.json (serpentines on the shorter side), judged by
skew_report.py's end-to-end measurement, then add ground return and thermal vias. Run finalize_routes.py
afterwards. usage: tune_skew.py"""
import json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import pcbnew
import generate_kicad as G
import route as R
import skew_report as S

T = pcbnew.ToMM
LID = {"F.Cu": pcbnew.F_Cu, "In2.Cu": pcbnew.In2_Cu, "In5.Cu": pcbnew.In5_Cu, "B.Cu": pcbnew.B_Cu}


def use(tracks, nets):
    for n in nets:
        S.segs[n] = []
    for ln, n, x1, y1, x2, y2, w in tracks:
        if n in nets:
            S.segs[n].append((LID[ln], (x1, y1), (x2, y2), w))


def main():
    r = json.load(open("routes.json"))
    board = pcbnew.LoadBoard(G.build("routes.json", quiet=True))
    router = R.Router(board)
    S.load(board)
    tracks, vias = r["tracks"], r["vias"]
    groups = {}                  # the two orientations of a USB2 pair share copper: tune them together
    for name, kind, parts in S.channels():
        groups.setdefault(tuple(parts), []).append((name, kind))
    before = after = 0
    for parts, chans in groups.items():
        nets = {n for pair in parts for n in pair}

        def measure():
            use(tracks, nets)
            return [S.totals(name, kind, list(parts)) for name, kind in chans]

        def excess(m):
            return sum(max(0.0, abs(a - b) - 0.10) for a, b in m if a is not None and b is not None)
        m = measure()
        if any(None in x for x in m):
            print("open", [c[0] for c in chans], m)
        before += sum(None not in x and abs(x[0] - x[1]) > S.BUDGET for x in m)
        for _ in range(30):
            score = excess(m)
            if score <= 0.001:
                break
            world, _ = R.geom_world(router, tracks, vias)
            worst = max((x for x in m if None not in x), key=lambda x: abs(x[0] - x[1]))
            done = False
            for side in ((0, 1) if worst[0] < worst[1] else (1, 0)):
                short = {pair[side] for pair in parts}
                idx = sorted((i for i, t in enumerate(tracks) if t[1] in short),
                             key=lambda i: -math.dist(tracks[i][2:4], tracks[i][4:6]))
                for frac in (1.0, 0.5, 0.25):
                    need = max(0.04, (abs(worst[0] - worst[1]) - 0.06) * frac)
                    for i in idx:
                        lname, net, x1, y1, x2, y2, wd = old = tracks[i]
                        pts, _g = R.bump(world, None, (T(x1), T(y1)), (T(x2), T(y2)), R.LNAME.index(lname), net, T(wd), need, 1.5)
                        if not pts:
                            continue
                        new = [[lname, net, G.mm(p[0]), G.mm(p[1]), G.mm(q[0]), G.mm(q[1]), wd] for p, q in zip(pts, pts[1:])]
                        new = [t for t in new if (t[2], t[3]) != (t[4], t[5])]
                        new[0][2], new[0][3], new[-1][4], new[-1][5] = x1, y1, x2, y2
                        tracks[i:i + 1] = new
                        trial = measure()
                        if excess(trial) < score - 0.01:
                            m, done = trial, True
                            break
                        tracks[i:i + len(new)] = [old]
                    if done:
                        break
                if done:
                    break
            if not done:
                break
        m = measure()
        for (name, _k), x in zip(chans, m):
            if None not in x and abs(x[0] - x[1]) > S.BUDGET:
                after += 1
                print(f"still over: {name} {abs(x[0] - x[1]):.3f} mm  (P {x[0]:.3f} N {x[1]:.3f})")
    extra, meta = R.extra_vias(router, tracks, vias)
    r.update(tracks=tracks, vias=sorted(vias + extra), meta=meta)
    json.dump(r, open("routes.json", "w"), separators=(",", ":"))
    print("channels over", S.BUDGET, "mm: before", before, "after", after, meta)


if __name__ == "__main__":
    main()
