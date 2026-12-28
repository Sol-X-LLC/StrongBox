"""design.py -> bom.csv (per board and combined)."""
import csv, os, sys, collections
from design import BOARDS
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for name, fn in BOARDS.items():
    g = collections.defaultdict(list)
    for p in fn().parts:
        g[(p["value"], p["mpn"], p["fp"])].append(p["ref"])
    for (val, mpn, fp), refs in sorted(g.items(), key=lambda kv: kv[1][0]):
        flag = ""
        if "DNP" in val: flag = "DNP"
        elif any(k in mpn for k in ("PLACEHOLDER", "TBD", "OPEN")): flag = "PLACEHOLDER/TBD"
        elif "not AEC" in mpn or "not flight" in mpn: flag = "NOT QUALIFIED"
        elif fp.startswith(("TestPoint", "MountingHole")): flag = "PCB FEATURE"
        elif mpn.startswith(("X7R", "Generic")): flag = "GENERIC (MPN not selected)"
        rows.append(dict(board=name, qty=len(refs), refs=" ".join(refs), value=val, mpn=mpn, footprint=fp, status=flag))
with open(os.path.join(root, "bom.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "BOM lines", sum(r["qty"] for r in rows), "placements")
