import json, sys, collections
d = sys.argv[1]
def count(v):
    c = collections.Counter((x["severity"], x["type"]) for x in v)
    return {"%s:%s" % k: n for k, n in sorted(c.items())}
e = json.load(open(d + "/erc.json"))
ev = [x for s in e["sheets"] for x in s["violations"]]
r = json.load(open(d + "/drc.json"))
s = {"erc_total": len(ev), "erc": count(ev), "drc_violations": count(r["violations"]),
     "drc_unconnected": len(r["unconnected_items"]), "schematic_parity": count(r.get("schematic_parity", []))}
print(json.dumps(s))
json.dump(s, open(d + "/check_summary.json", "w"), indent=1)
