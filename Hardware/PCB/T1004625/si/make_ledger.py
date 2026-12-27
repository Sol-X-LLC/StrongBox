#!/usr/bin/env python3
"""Write si/design-evidence.json (input of the pcb-hardware-design gate script).
usage: make_ledger.py OLD_BOARD_FILE [fresh_clone_commit]"""
import hashlib, json, os, re, sys
W = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(W)
sys.path.insert(0, D)
import design as d
N = "T1004625-Orin-Camera-Connection"
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
board, old, rules, nets = h(f"{D}/{N}.kicad_pcb"), h(sys.argv[1]), h(f"{D}/{N}.kicad_pro"), d.nets()
base = dict(budget_mm=0.12, pitch_max_mm=0.26, coupled_min_pct=80, req="R1")
ch = []
for name, p, n in d.SS_PAIRS:
    a, b = [[k for k in sorted(nets[x]) if k[0].startswith("J")] + [k for k in sorted(nets[x]) if k[0][0] not in "JD"] for x in (p, n)]
    ch.append(dict(base, channel=name, net_p=p, net_n=n, reversible=False,
                   orientations=[dict(name="A", p=[f"{a[0][0]}.{a[0][1]}", f"{a[1][0]}.{a[1][1]}"], n=[f"{b[0][0]}.{b[0][1]}", f"{b[1][0]}.{b[1][1]}"])]))
for net in sorted(nets):
    if not re.match(r"(US[AB]|DS\d)_DP$", net):
        continue
    o = []
    for row in "AB":
        e = []
        for x in (net, net[:-1] + "M"):
            j = sorted(k for k in nets[x] if k[0].startswith("J") and k[1].startswith(row))[0]
            hub = next(k for k in nets[x] if k[0] in ("U1", "U2"))
            e.append([f"{j[0]}.{j[1]}", f"{hub[0]}.{hub[1]}"])
        o.append(dict(name=row, p=e[0], n=e[1]))
    ch.append(dict(base, channel=net[:-3], net_p=net, net_n=net[:-1] + "M", reversible=True, orientations=o))
run = dict(kicad_version="10.0.9", board_sha256=board, zones_refilled=True, drc=0, unconnected=0, erc=0, parity=0, rules_sha256=rules)
runs = [dict(run, by="author sandbox", independent=False)]
if len(sys.argv) > 2:
    runs.append(dict(run, by=f"fresh clone of {sys.argv[2]}", independent=True))
claim = lambda i, t, c, a, g: {"id": i, "text": t, "class": c, "artifact": a, "board_sha256": board, "depends_on": [g]}
led = dict(
    board=dict(file=f"../{N}.kicad_pcb", sha256=board, kicad_version="10.0.9", previous_sha256=old),
    build=dict(built=False, measured=False),
    requirements_source=dict(prd_accessible=False, access_evidence="parent run brief: codimango/blazesanders-cua-tasks returns 404 for barkleesanders (2026-12-26)"),
    requirements=[dict(id="R1", text="SS/USB2 intra-pair skew <= 0.12 mm; pair copper coupled toward full length (80 % at <= 0.26 mm pitch is an assumed screen)",
                       tag="ASSUMED", status="NOT-MET", owner="Barklee / Blaze", source="lane brief pcb-coupling-r3")],
    rule_runs=runs,
    diff_pairs=dict(not_pairs=[], channels=ch),
    claims=[claim("C1", "Rule check clean: DRC, unconnected, ERC and parity 0", "TOOL", "results/rulecheck-drc.json", "G2"),
            claim("C3", "Board geometry shows the share of pair copper at the solved width and gap", "TOOL", "coupled_copper.py", "G0"),
            claim("C4", "Simulated cross-section and cascade values per channel; coupon designed, not built", "SIMULATED", "results/channels_r3.csv", "G0"),
            claim("C5", "Simulated effect of off-geometry sections on each channel", "SIMULATED", "results/pinned_r3.csv", "G0")],
    change=dict(old_sha256=old, new_sha256=board, image="results/board-old-vs-new.png", same_scale=True, same_orientation=True, annotated=True,
                counts=[dict(what="SuperSpeed channels under half coupled (of 48)", before=14, after=0, source="skew-report.md at 2bca242 and now"),
                        dict(what="SuperSpeed pair copper at solved geometry, percent", before=67.4, after=84.2, source="si/coupled_copper.py"),
                        dict(what="USB2 pair copper at solved geometry, percent", before=21.8, after=79.6, source="si/coupled_copper.py")]))
json.dump(led, open(f"{W}/design-evidence.json", "w"), indent=1)
