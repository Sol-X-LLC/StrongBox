#!/usr/bin/env python3
"""gen_stackup_md.py - write stackup/STACKUP.md from stackup/STACKUP.json. Pure standard library."""
import hashlib, json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(f"{D}/stackup/STACKUP.json"))
rows = [[l["name"], l["type"], l["t_mm"], l.get("material"), l.get("er"), l.get("df")] for l in J["layers"]]
rows = [[r[0], r[1], r[2]] + ([None] * 3 if r[1] == "copper" else r[3:]) for r in rows]
h = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
assert h == J["rows_sha256"], "layer rows do not match rows_sha256"
board = hashlib.sha256(open(f"{D}/T1004625-Orin-Camera-Connection.kicad_pcb", "rb").read()).hexdigest()
g = J["geometry_90ohm"]
out = ["# T1004625 stackup: Rogers RO4003C core + RO4450F bondply, 8 layers, construction %s" % J["id"], "",
       "Status of STACKUP.json: **%s** as a WORKING construction: no fabricator has confirmed it. Nothing built or measured." % J["status"],
       "Export classification (EAR 9A515 / ITAR) is unresolved, counsel owed: nothing goes to a fabricator before that.", "",
       "- Board sha256: `%s`" % board, "- Layer rows sha256: `%s`" % h,
       "- Sum with mask %.3f mm; without mask %.3f mm; window %s mm." % (J["thickness_mm"]["sum_with_mask"], J["thickness_mm"]["sum_copper_dielectric"], J["thickness_mm"]["window_mm"]),
       "- Evidence class: %s" % J["evidence_class"], "",
       "| Layer | Type | Thickness mm | Material | Dk | Df |", "|---|---|---|---|---|---|"]
out += ["| %s | %s | %.3f | %s | %s | %s |" % tuple([r[0], r[1], r[2]] + [("-" if v is None else v) for v in r[3:]]) for r in rows]
out += ["", "## 90 ohm geometry (target width/gap, CALCULATED; other geometries on the board: pair-ladder.json and the review notes)", "",
        "| Where | Width mm | Gap mm | Zdiff ohm | Window ohm |", "|---|---|---|---|---|"]
for k in ("outer", "inner"):
    out.append("| %s (%s) | %s | %s | %s | %s |" % (k, ", ".join(g[k]["layers"]), g[k]["width_mm"], g[k]["gap_mm"], g[k]["zdiff_ohm"], g["window_ohm"]))
out += ["", g.get("note", ""), "", "## Rules", ""] + ["- %s: %s" % (r["id"], r["text"]) for r in J["rules"]]
out += ["", "## Review findings", "", "```", open(f"{D}/deliverable/%s-AUDIT-NOTES.txt" % ("R4" if J["id"] == "R4" else "R1")).read().rstrip(), "```"]
out += ["", "## Comparison only", "", "The Isola 370HR FR-4 set of the previous pass is NONCOMPLIANT / COMPARISON-ONLY: `comparison-370HR/`.",
        "Files still beside this one other than STACKUP.json, STACKUP.md, apply_stackup.py pair-ladder.json, rogers-R1/ and rogers-R4/ belong to that FR-4 pass.", ""]
open(f"{D}/stackup/STACKUP.md", "w").write("\n".join(out))
print("wrote stackup/STACKUP.md rows", h[:12], "board", board[:12])
