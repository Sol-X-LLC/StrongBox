"""Share of all pair copper in routes.json that runs at the solved 90 ohm geometry. usage (design dir):
python3 si/coupled_copper.py [routes.json] [-v]"""
import json, math, os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import design as D, generate_kicad as G
r = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "routes.json"))
seg = collections.defaultdict(list)
for l, n, x1, y1, x2, y2, w in r["tracks"]:
    seg[n, l].append((complex(x1, y1) / 1e6, complex(x2, y2) / 1e6, w / 1e6))
def mate(n):
    if n.endswith("_DP"): return n[:-1] + "M"
    if n.endswith("_DM"): return n[:-1] + "P"
    s = "_M" if n.endswith("_M") else ""
    b = n[:-2] if s else n
    return b[:-1] + {"P": "N", "N": "P"}[b[-1]] + s
pairnets = {x for _, a, b in D.SS_PAIRS for x in (a, b)} | {n for n in D.nets() if re.match(r"(US[AB]|DS\d)_D[PM]$", n)}
res = collections.defaultdict(lambda: [0, 0])
for n in sorted(pairnets):
    k = "USB2" if re.search(r"_D[PM]$", n) else "SS"
    for l in ("F.Cu", "In2.Cu", "In5.Cu", "B.Cu"):
        for a, b, w in seg.get((n, l), []):
            L = abs(b - a)
            if L < 1e-6: continue
            u = (b - a) / L; N = max(1, int(L / .05))
            for i in range(N):
                x = a + u * (i + .5) * L / N; good = False
                for c, d, w2 in seg.get((mate(n), l), []):
                    v = d - c; M = abs(v)
                    if M < 1e-6 or abs((v / M * u.conjugate()).imag) > .05: continue
                    q = ((x - c) * v.conjugate()).real / M ** 2
                    if not 0 <= q <= 1: continue
                    g = abs(x - (c + q * v)) - (w + w2) / 2
                    W, S = (.14, .11) if l in ("F.Cu", "B.Cu") else (.11, .13)
                    if abs(g - S) <= .011 and abs(w - W) < .001: good = True
                res[n][0] += L / N; res[n][1] += L / N * good
for k in ("SS", "USB2"):
    ks = [n for n in res if bool(re.search(r"_D[PM]$", n)) == (k == "USB2")]
    t = sum(res[n][0] for n in ks); g = sum(res[n][1] for n in ks)
    print(k, "total", round(t), "nominal", round(g), f"{100*g/t:.1f}%")
if "-v" in sys.argv:
    for n in sorted(res): print(n, round(res[n][0], 1), f"{100*res[n][1]/res[n][0]:.0f}%")
