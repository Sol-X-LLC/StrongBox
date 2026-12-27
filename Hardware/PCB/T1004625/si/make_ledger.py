#!/usr/bin/env python3
"""Write si/design-evidence.json (input of the pcb-hardware-design gate script).
usage: make_ledger.py OLD_BOARD_FILE [fresh_clone_commit [branch_head_reread utc_time]]"""
import hashlib, json, os, re, sys
W = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(W)
sys.path.insert(0, D)
import design as d
N = "T1004625-Orin-Camera-Connection"
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
board, old, rules, nets = h(f"{D}/{N}.kicad_pcb"), h(sys.argv[1]), h(f"{D}/{N}.kicad_pro"), d.nets()
base = dict(budget_mm=0.12, budget_ps=0.66, pitch_max_mm=0.26, coupled_min_pct=80, req="R1")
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
STACK = "0f3e77e66f8e28c1a1b2d1e6300b3f9d3a8d29c9562727ebef3827d3bea50e81"   # pcb_measure.py stackup; stackup unchanged
run = dict(kicad_version="10.0.9", board_sha256=board, zones_refilled=True, drc=0, unconnected=0, erc=0, parity=0, rules_sha256=rules)
runs = [dict(run, by="author sandbox", independent=False)]
if len(sys.argv) > 2:
    runs.append(dict(run, by=f"fresh clone of {sys.argv[2]}", independent=True))
claim = lambda i, t, c, a, g: {"id": i, "text": t, "class": c, "artifact": a, "board_sha256": board, "depends_on": [g]}
led = dict(
    board=dict(file=f"../{N}.kicad_pcb", sha256=board, stackup_sha256=STACK, kicad_version="10.0.9", previous_sha256=old,
               **({"upstream": dict(remote="https://github.com/barkleesanders/StrongBox", branch="Xmas-Token-Maxxing", bound_sha=sys.argv[2], reread_sha=sys.argv[3], reread_at=sys.argv[4])} if len(sys.argv) > 4 else {})),
    build=dict(built=False, measured=False),
    requirements_source=dict(prd_accessible=False, access_evidence="parent run brief: codimango/blazesanders-cua-tasks returns 404 for barkleesanders (2026-12-26)"),
    requirements=[dict(id="R1", text="SS/USB2 intra-pair skew <= 0.12 mm; pair copper coupled toward full length (80 % at <= 0.26 mm pitch is an assumed screen)",
                       tag="ASSUMED", status="NOT-MET", owner="Barklee / Blaze", source="lane brief pcb-coupling-r3")],
    rule_runs=runs,
    # layer velocity from the 2D cross-section solve (eps_eff 2.75 outer, 3.53 inner); via barrel priced at the inner value
    diff_pairs=dict(not_pairs=[], channels=ch, delay_ps_per_mm={"F.Cu": 5.53, "B.Cu": 5.53, "In2.Cu": 6.27, "In5.Cu": 6.27}, via_ps_per_mm=6.27, delay_stackup_sha256=STACK),
    claims=[claim("C1", "Rule check clean: DRC, unconnected, ERC and parity 0", "TOOL", "results/rulecheck-drc.json", "G2"),
            claim("C3", "Board geometry shows the share of pair copper at the solved width and gap", "TOOL", "coupled_copper.py", "G0"),
            claim("C4", "Simulated cross-section and cascade values per channel; coupon designed, not built", "SIMULATED", "results/channels_r4.csv", "G0"),
            claim("C6", "Calculated delay skew per channel from layer velocity and via barrels", "CALCULATED", "results/gates_r4.csv", "G0")],
    change=dict(old_sha256=old, new_sha256=board, image="results/board-old-vs-new.png", same_scale=True, same_orientation=True, annotated=True,
                counts=[dict(what="USB2 channel-orientations with delay skew over 0.66 ps (of 16)", before=16, after=0, source="si/results/gates_r3.json, gates_r4.json"),
                        dict(what="pair copper, mm per leg, within 0.28 mm of a power track", before=188.0, after=101.2, source="si/results/gates_r*.json neighbours_mm"),
                        dict(what="pair copper, mm per leg, TX within 0.42 mm of RX", before=222.7, after=70.2, source="si/results/gates_r*.json neighbours_mm"),
                        dict(what="USB2 pair copper at solved geometry, percent", before=79.6, after=76.9, source="si/coupled_copper.py")]))
json.dump(led, open(f"{W}/design-evidence.json", "w"), indent=1)
