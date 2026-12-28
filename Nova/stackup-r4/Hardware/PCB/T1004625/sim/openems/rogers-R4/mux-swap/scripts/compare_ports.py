"""sicmp.py <si dir base board> <si dir new board> <ports> : per channel before (HD3SS3220, base copper) -> after."""
import json, sys, re
base, new, ports = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
def load(d, m, c="nominal"):
    j = json.load(open("%s/%s/%s/nets.json" % (d, m, c))); return {x["channel"]: x for x in j["channels"] if not x["usb2"]}, j["board_sha256"]
(b, bs), (n, ns), (o, _) = load(base, "hd3ss3220"), load(new, "hd3ss3212_s4p"), load(new, "hd3ss3220")
sk = lambda x: next(v for k, v in x.items() if k.startswith("skew_ps"))
row = lambda x: "%6.2f / %6.2f / %5.2f / %5.2f" % (x["sdd11_worst_db_to_2p5GHz"][0], x["sdd22_worst_db_to_2p5GHz"][0], -x["sdd21_db"]["2.5GHz"], sk(x) if not isinstance(sk(x), dict) else list(sk(x).values())[0])
out = dict(base_board=bs, new_board=ns, ports=ports, channels={})
print("board %s -> %s ; SDD11 / SDD22 worst dB to 2.5 GHz / IL dB at 2.5 GHz / skew ps" % (bs[:8], ns[:8]))
for ch in b:
    m = re.search(r"J(\d)", ch); conv = m and m.group(1) in ports
    if conv: print("%-22s before %s | new copper, old part %s | new copper, new part %s" % (ch, row(b[ch]), row(o[ch]), row(n[ch])))
    out["channels"][ch] = dict(converted=bool(conv), before=row(b[ch]), after=row(n[ch]))
cnt = lambda d, k: sum(1 for x in d.values() if x[k][0] > -10)
skw = lambda d: max(abs(sk(x)) if not isinstance(sk(x), dict) else 0 for x in d.values())
for tag, d in (("before", b), ("after", n)):
    out[tag] = dict(sdd11_over=cnt(d, "sdd11_worst_db_to_2p5GHz"), sdd22_over=cnt(d, "sdd22_worst_db_to_2p5GHz"), sdd11_worst=max(x["sdd11_worst_db_to_2p5GHz"][0] for x in d.values()), sdd22_worst=max(x["sdd22_worst_db_to_2p5GHz"][0] for x in d.values()), skew_worst_ps=skw(d), il_worst=max(-x["sdd21_db"]["2.5GHz"] for x in d.values()))
    print(tag, out[tag])
json.dump(out, open(sys.argv[4], "w"), indent=1) if len(sys.argv) > 4 else None
