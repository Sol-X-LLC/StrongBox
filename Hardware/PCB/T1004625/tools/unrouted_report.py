#!/usr/bin/env python3
"""Write unrouted-nets.md from KiCad's DRC / ERC JSON reports: every open item is listed.
usage: unrouted_report.py drc.json erc.json"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
drc, erc = (json.load(open(f)) for f in sys.argv[1:3])
nerc = sum(len(s.get("violations", [])) for s in erc.get("sheets", []))
par = drc.get("schematic_parity", [])
opens = collections.defaultdict(list)
for u in drc["unconnected_items"]:
    net = re.search(r"\[(.*?)\]", u["items"][0]["description"])
    ends = " to ".join(f"{i['description'].split(' on ')[0].split(', length')[0]} at ({i['pos']['x']:.2f}, {i['pos']['y']:.2f})"
                       for i in u["items"])
    opens[net.group(1) if net else "?"].append(ends)
n = len(drc["unconnected_items"])
out = ["# T1004625 unrouted nets (KiCad 10.0.9 DRC on the committed board)", "",
       f"DRC: **{len(drc['violations'])} violations, {n} unconnected items** on {len(opens)} nets. "
       f"ERC: {nerc} violations. Schematic parity issues: {len(par)}."
       + ("" if not n else " The board cannot work until these are routed."), ""]
if n:
    out += ["Cause for every item below: the scripted router (route.py + tools/complete_nets.py) found no path that "
            "KiCad DRC accepts within its time bound; the two ends are given so they can be closed by hand.", "",
            "| Net | Items | Open between |", "|---|---|---|"]
    out += [f"| `{k}` | {len(v)} | {'; '.join(v)} |" for k, v in sorted(opens.items())]
open(f"{HERE}/unrouted-nets.md", "w").write("\n".join(out) + "\n")
print(out[2])
for v in drc["violations"][:10] + par[:10]:
    print("  ", v["type"], v["description"])
