#!/usr/bin/env python3
"""Pin-by-pin: lane A ballmap.json (datasheet Rev *T Fig13/Table4, qfn88_pin) vs generator cyusb3314_88qfn_pins.json vs
generated T1004625.kicad_sym CYUSB3314 symbol pins. usage: pincheck.py ballmap.json pins.json T1004625.kicad_sym out.md"""
import json, re, sys
bm, pj, sym, out = sys.argv[1:5]
balls = json.load(open(bm))["balls"]
pins = json.load(open(pj))["pins"]
norm = lambda s: re.sub(r"[^A-Z0-9]", "", s.upper().replace("VSS", "GND"))
ds = {}
for ball, v in balls.items():
    q = v.get("qfn88_pin")
    if q and str(q).isdigit():
        ds.setdefault(q, []).append((ball, v["name"], v.get("alt_function", "")))
txt = open(sym).read()
i = txt.find('symbol "CYUSB3314-88LTXI"')
j = txt.find('(symbol "', txt.find('symbol "CYUSB3314-88LTXI_1_1"') + 10)
while j != -1 and txt.startswith('(symbol "CYUSB3314', j):
    j = txt.find('(symbol "', j + 10)
body = txt[i:j if j != -1 else len(txt)]
symp = {}
for nm, num in re.findall(r'\(pin \S+ \S+ \(at[^)]*\) \(length [^)]*\) \(name "([^"]*)".*?\(number "([^"]*)"', body):
    symp[num] = nm
rows, bad = [], 0
for q in sorted(pins, key=lambda x: int(x) if x.isdigit() else 999):
    g = pins[q]
    d = ds.get(q, [])
    dsn = " / ".join(f"{b}:{n}" for b, n, _ in d) or "(no BGA ball)"
    alts = " ".join(norm(n) + " " + norm(a) for _, n, a in d)
    ok_ds = (not d) or any(norm(g) in norm(n) or norm(n) in norm(g) or norm(g) in norm(a) for _, n, a in d)
    s = symp.get(q, "MISSING")
    ok_sym = norm(s).startswith(norm(g)[:4]) or norm(g) in norm(s) or norm(s) in norm(g)
    st = "OK" if ok_ds and ok_sym else "CHECK"
    bad += st != "OK"
    rows.append(f"| {q} | {g} | {s} | {dsn} | {st} |")
hdr = ["| QFN pin | generator | KiCad symbol | datasheet BGA ball:name (lane A) | verdict |", "|---|---|---|---|---|"]
summ = f"pins in generator {len(pins)}, symbol pins found {len(symp)}, CHECK rows {bad}"
open(out, "w").write(summ + "\n\n" + "\n".join(hdr + rows) + "\n")
print(summ)
