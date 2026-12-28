#!/usr/bin/env python3
"""Re-bind sysml/verdicts.tsv from board 49fd5eef (construction R4) to the composed board e64ade02 (construction R4B).
Run from the design directory after audit/promotion-e64ade02/, sim/openems/rogers-R4/integrated/ and
sim/openfoam/results-r4b-composed/ exist. Idempotent: always starts from the verdicts at the commit given as argument.
usage: rebind.py <git commit that holds the 49fd5eef verdicts>
Rule used: a row is PASS or FAIL only if it was re-read or re-run on e64ade02, or does not depend on the board or the
stackup rows. A PASS that would rest on the upstream ports J1 / J2 reads UNMEASURED: those ports are pending a connector
change on another branch. Simulation, calculation and file checks only; nothing built or measured."""
import csv, io, json, re, subprocess, sys
BASE = sys.argv[1]
OLD, NEW = "49fd5eef1ddced6e050883526c8bb141023b36e6884852bee164ffb441f20cd8", "e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec"
ROWS_OLD, ROWS_NEW = "bf4580588b7c96ca767f9fa332f6c4438bcd0472abd927f0a56bfcbab875bfc6", "22b3a37849be0a51f4186c0dd65acafa94619f5752eae43e2aec33abf3ea6e9d"
A = "audit/promotion-e64ade02/"
I = "sim/openems/rogers-R4/integrated/"
REQ = I + "as-built/REQUIREMENTS-R4B.md"
SUM = I + "summary.json"
TH = "sim/openfoam/results-r4b-composed/"
STK = "stackup/STACKUP.json"
R4B = "sim/openems/rogers-R4/z-centre/R4B.md"
INSP = "sysml/evidence/r4-inspection.json"
LANE = "integration"
UP = "upstream ports J1 / J2 after the connector change (pending on another branch)"
text = subprocess.check_output(["git", "show", BASE + ":Hardware/PCB/T1004625/sysml/verdicts.tsv"], text=True)
rows = list(csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE))
keys = list(rows[0]); R = {r["id"]: r for r in rows}
WAS = {r["id"]: (r["verdict"], r["value"], r["unit"]) for r in rows}
assert open("sysml/evidence/r4-inspection.json").read().count(NEW) == 1
insp = json.load(open(INSP)); S = json.load(open(SUM)); sj = json.load(open(STK)); assert sj["rows_sha256"] == ROWS_NEW
req = open(REQ).read(); assert NEW[:8] in req and ROWS_NEW[:8] in req
def reqrow(i): return [c.strip() for c in next(l for l in req.splitlines() if l.startswith("| %s |" % i)).split("|")]

def put(i, verdict=None, value=None, unit=None, evidence=None, text=None, owner=None, lane=LANE):
    r = R[i]
    for k, v in (("verdict", verdict), ("value", value), ("unit", unit), ("evidence", evidence), ("source_lane", lane), ("note", text), ("owner", owner)):
        if v is not None: r[k] = v
def was(i): v, val, u = WAS[i]; return "on board 49fd5eef this row was %s (%s%s)" % (v, val, " " + u if u else "")
def unm(i, missing, owner, evidence="", keep=""):
    put(i, "UNMEASURED", "", "", evidence, "missing: " + missing + (("; " + keep) if keep else "") + "; " + was(i), owner)
def carry(i, why): R[i]["note"] = re.sub(r"; carried to 49fd5eef: [^;]*", "", R[i]["note"]).strip("; ") + ("; " if R[i]["note"] else "") + why; R[i]["source_lane"] = R[i]["source_lane"] or LANE

ab, cu = S["as-built"], S["customer"]
CASES = ("nominal", "corner_thin", "corner_thick", "zvia30", "zvia60")
def worst(top, grp, side): return max(top[c][grp][side + "_worst"][0] for c in CASES)
def over(top, grp, side): return max(top[c][grp][side + "_over"] for c in CASES)
ds_il = max(ab[c]["downstream_24"]["il_worst_db"][0] for c in CASES)
chan = json.load(open(I + "as-built/requirements.json"))["channels"]
ss = [c for c in chan if not c["channel"].startswith("USB2")]; u2 = [c for c in chan if c["channel"].startswith("USB2")]
dn = lambda cs: [c for c in cs if re.search(r"J[3-8]", c["channel"])]
out = lambda c: c["share_pct"]["coupled_out_of_band"] + c["share_pct"]["uncoupled"]
xt = json.load(open(I + "as-built/nets-nominal.json"))["crosstalk"]["cases"]
xs = [c for c in xt if not (c["a"].endswith(("_D", "DP", "DM")) )]
g = sj["geometry_90ohm"]; th = sj["thickness_mm"]

# ---- stackup rows: construction R4B
put("STK-01", "PASS", "8 layers, %.4f nominal with solder mask (window 1.44 to 1.76)" % th["sum_with_mask"], "mm", STK + ";" + R4B, "nominal only; the all-worst corner fails (STK-17)")
put("STK-02", evidence=STK + ";" + INSP, text="materials re-read on e64ade02")
unm("STK-03", "a fill check of the In2 to In3 bondply opening over the 0.040 mm plated In2 copper of construction R4B", "stackup lane", R4B)
put("STK-05", evidence=STK, text="material property, same materials on R4B")
put("STK-09", "FAIL", "not mirror-symmetric on R4B: F.Cu 0.065 against B.Cu 0.043, In2 0.040 against In5 0.018, bondply In2-In3 0.1815 against In4-In5 0.187", "mm", STK + ";" + R4B,
    "the blind-via sub-assembly is plated once more than the rest; bow and twist not assessed; the board inspection file compares the material order only and still says symmetric", "stackup lane")
put("STK-11", evidence=STK, text="material property; the R4B solve uses the same Dk values")
put("STK-12", "PASS", "8.3 through vias against 10:1; blind vias 2.63", "ratio", R4B, "no board maker has confirmed a capability figure")
put("STK-17", "FAIL", "all-worst %s to %s against 1.44 to 1.76 (root-sum-square %s to %s passes)" % (th["all_worst_mm"][0], th["all_worst_mm"][1], th["rss_mm"][0], th["rss_mm"][1]), "mm", R4B + ";" + STK, "")
put("STK-18", "FAIL", "all-worst %s to %s outer, %s to %s inner against 81 to 99 (root-sum-square %s to %s / %s to %s passes)" % (*g["outer"]["all_worst"], *g["inner"]["all_worst"], *g["outer"]["rss"], *g["inner"]["rss"]), "ohm", R4B + ";" + STK, "R4B target geometry F.Cu 0.28 / 0.19, In2 0.135 / 0.15")
unm("STK-20", "a recount on e64ade02", "stackup lane", "")
dmin = min(l["t_mm"] for l in sj["layers"] if l["type"] in ("prepreg", "core"))
put("STK-21", "PASS", "%s minimum designed (reference standard, not imposed)" % dmin, "mm", STK, "")
put("STK-22", "PASS", "0.1415 minimum as manufactured, assumed range (reference)", "mm", R4B, "")
put("STK-23", "PASS", "two plies in every opening (reference)", "sheets", STK + ";" + R4B, "press sequence of R4B")
put("STK-24", "FAIL", "8.3 against 7 (reference standard, not adopted)", "ratio", R4B, "")
put("STK-25", "FAIL", "In2 finishes at 0.040 (0.5 oz foil plus the blind-via plating); the other inner layers are 0.018", "mm", STK + ";" + R4B,
    "the fill margin of the In2 to In3 opening is the open check of STK-03", "stackup lane")
unm("STK-26", "the CU4000 LoPro case on the R4B rows (R4B is solved with CU4000 only)", "stackup lane", R4B)

# ---- 2D cascade on e64ade02, rows 22b3a378, TI S-parameter file on the six converted ports
put("SI-01", "FAIL", "%.1f-%.1f percent of each SuperSpeed channel outside 81-99 ohm; tolerance corners all-worst %s-%s" % (min(map(out, ss)), max(map(out, ss)), g["outer"]["all_worst"][0], g["outer"]["all_worst"][1]), "percent / ohm", REQ,
    "target geometry alone solves %s / %s ohm nominal on R4B" % (g["outer"]["zdiff_ohm"], g["inner"]["zdiff_ohm"]))
unm("SI-02", UP, "SI owner", REQ + ";" + SUM, "the 24 downstream channels read %.2f dB worst with ply and via sweeps against 2.5" % ds_il)
unm("SI-03", UP, "SI owner", REQ + ";" + SUM,
    "the 24 downstream channels: %d over -10 dB at nominal and in the ply and via sweeps, worst %.2f near side / %.2f far side (2D cascade, TI S-parameter file for the switch, margin about 0.5 dB); "
    "as built with USB-C and the upstream multiplexers: %d of 32 nominal (worst %.2f), %d of 32 in the sweeps (worst %.2f); 28 channels without an upstream multiplexer (present connector model as a stand-in): %d of 28 nominal, %d in the sweeps (worst %.2f)"
    % (over(ab, "downstream_24", "near") + over(ab, "downstream_24", "far"), worst(ab, "downstream_24", "near"), worst(ab, "downstream_24", "far"),
       ab["nominal"]["all"]["near_over"] + ab["nominal"]["all"]["far_over"], max(ab["nominal"]["all"]["near_worst"][0], ab["nominal"]["all"]["far_worst"][0]),
       max(over(ab, "all", "near"), over(ab, "all", "far")), max(worst(ab, "all", "near"), worst(ab, "all", "far")),
       cu["nominal"]["post_ruling_28"]["near_over"] + cu["nominal"]["post_ruling_28"]["far_over"], max(over(cu, "post_ruling_28", "near"), over(cu, "post_ruling_28", "far")), max(worst(cu, "post_ruling_28", "near"), worst(cu, "post_ruling_28", "far"))))
sk = open("skew-report.md").read()
m1 = re.search(r"SuperSpeed: .*?worst ([0-9.]+) mm", sk)[1]; m2 = re.search(r"USB2: .*?worst ([0-9.]+) mm", sk)[1]
unm("SI-04", UP, "SI owner", "skew-report.md", "as built, all channels: %s SuperSpeed / %s USB2 worst against 0.12 mm" % (m1, m2))
unm("SI-05", UP, "SI owner", REQ, "the 24 downstream channels read %.2f ps worst; as built, all 32: %.2f ps (limit 0.626 / 0.752)" % (max(abs(c["skew_ps"]) for c in dn(ss)), max(abs(c["skew_ps"]) for c in ss)))
c0 = xs[0]
put("SI-06", "FAIL", "%s beside %s edge gap %s against 0.70" % (c0["a"], c0["b"], c0["min_edge_gap_mm"]), "mm", REQ, "limit 0.70 mm; closest long parallel SuperSpeed run of the cascade list")
unm("SI-07", UP, "SI owner", REQ, "downstream couples: worst %.1f dB (%s beside %s) against the requirement's -34 and against the tighter working limit -37 (no margin at -37; that limit is borrowed from the mated-connector mask)" % (c0["judged_db"], c0["a"], c0["b"]))
v = json.load(open(I + "as-built/nets-nominal.json"))["census"]["vias"]
put("SI-08", "FAIL", "SuperSpeed %d of %d signal vias over 0.38 (16 blind vias top layer to In2, two pairs moved to the bottom layer); USB 2.0 %d of %d over, max %.3f" % (v["SS"]["over_0p38mm"], v["SS"]["count"], v["USB2"]["over_0p38mm"], v["USB2"]["count"], v["USB2"]["max_stub_mm"]), "mm",
    REQ + ";" + A + "precheck-r4b.txt", "the remaining failure is the USB 2.0 pair vias, which were not re-planned; second press cycle for the blind vias is ASSUMED, no board maker asked; no back-drill", "routing owner")
unm("SI-09", UP, "SI owner", REQ, "as built no SuperSpeed signal via has a stub (longest %.3f mm), so no stub resonance exists on this board" % v["SS"]["max_stub_mm"])
r11 = reqrow("SI-11")
put("SI-10", "FAIL", re.sub(r" \(summed over all pair nets\)", "", r11[3]) + " against 0", "mm", REQ, "")
usb = [l.split("|") for l in req.splitlines() if l.startswith("| USB2_")]
unc = [float(c[6]) for c in usb]; oob = [float(c[5]) for c in usb]
put("SI-11", "FAIL", "USB2 channels %.1f-%.1f percent uncoupled and %.1f-%.1f percent coupled out of band" % (min(unc), max(unc), min(oob), max(oob)), "percent", REQ, "same rule as SI-01")
unm("SI-12", UP, "SI owner", REQ, "as built, all 8 pairs: %s" % reqrow("SI-07")[3].split(";")[0] + " against 6.52")
tg = [c["share_pct"]["target"] for c in ss]
put("SI-14", "FAIL", "out-of-window stretches remain (%.1f-%.1f percent of each SuperSpeed channel)" % (min(map(out, ss)), max(map(out, ss))), "percent", REQ, "no agreed per-channel reflection test; return loss: see SI-03")
put("SI-15", "FAIL", "%.1f-%.1f percent of each SuperSpeed channel at the R4B target geometry" % (min(tg), max(tg)), "percent", REQ + ";" + A + "precheck-r4b.txt", "the pre-check counts 59.2 percent of SuperSpeed and 68.0 percent of USB 2.0 pair copper at the class target width")
put("SI-16", "FAIL", "%d of %d pair signal vias have no ground via within 1.0; worst %s" % (insp["hs_vias_over_1mm_from_gnd"], insp["hs_signal_vias"], insp["hs_via_nearest_gnd_max_mm"]), "mm", INSP, "re-read on e64ade02")
pn = json.loads(next(l for l in open(A + "pair-neighbour.txt") if l.startswith("{")))
put("SI-18", "FAIL", "%s leg-mm of pair within 0.6 of power copper, closest %s" % (pn["leg_mm_inside"]["0.6"], pn["lowest_mm"]), "leg-mm", A + "pair-neighbour.txt", "limit 0.76 mm; re-counted on e64ade02")
put("SIM-02", "PASS", "2D solver inputs carry rows 22b3a378 and board e64ade02", "hash", REQ, "2D only; the cascade now reads each via's own span")
unm("SIM-07", "a second field solver on the R4B rows (the R4 rows agreed within 0.2 and 1.3 percent; R4B is solved with one 2D solver)", "stackup lane", R4B)
carry("SIM-10", "the bias was solved on R4 outer rows (0.043 mm copper); R4B outer copper is 0.065 mm and was not re-solved; no outer-layer impedance PASS is issued from 3D")
for i in ("SI-22", "SIM-01", "SIM-09"):
    R[i]["note"] += "; 3D windows were solved on board 49fd5eef or earlier and are UNMEASURED ON THIS BOARD"

# ---- board facts re-read on e64ade02
for r in rows:
    if r["verdict"] != "UNMEASURED" and INSP in r["evidence"] and r["id"] not in ("STK-09", "STK-25", "SI-16", "STK-02"):
        carry(r["id"], "board facts re-read on e64ade02 (" + INSP + ")")
carry("PWR-10", "ports 3 to 8: the TUSB321AI controller presents Rp (the HD3SS3212 has no CC logic); ports 1 and 2: HD3SS3220")
unm("MECH-03", "the port pitch with the upstream connectors of the pending change", "enclosure lane", INSP, "as built the smallest pitch is %s mm against a 19.4 mm overmold" % insp["usb_min_pitch_mm"])
unm("HAR-10", "the upstream cable for the connector of the pending change (the downstream C-to-C part is listed)", "harness lane", "bom.csv")
carry("SYS-10", "cable list unchanged; the upstream cable type follows the pending connector change")

# ---- package
put("PKG-03", "PASS", "board stackup equals rows 22b3a378 (construction R4B)", "hash", REQ + ";" + STK, "stackup/STACKUP.json is the R4B rows file; the tool check passes on e64ade02")
gt = json.load(open(A + "gates.json")); assert gt["board_sha256"] == NEW and not any(gt["project_settings"].values())
put("PKG-05", "PASS", "ERC / DRC / unconnected / parity 0 / 0 / 0 / 0, 0 exclusions; also 0 / 0 / 0 / 0 with the nine default-off check types on", "count", A + "gates.json;deliverable/gates/GATES.txt", "re-run on e64ade02; on 49fd5eef the all-types-on run gave 24 warnings")
pk = open(A + "package-check.txt").read(); n = re.search(r"manifest\(s\): (\d+); problems: (\d+)", pk); assert "VERIFY-ZIP: PASS" in pk
put("PKG-06", "PASS", "Gerbers, drill, IPC-2581, ODB++, D-356, placement, documents, hashed manifest; %s files checked against the manifest, %s problems" % (n[1], n[2]), "files", "deliverable/MANIFEST.tsv;" + A + "package-check.txt", "rebuilt on e64ade02")
put("PKG-07", "PASS", "stackup table, ENIG, tented vias; through vias and 16 blind vias from F.Cu to In2 stated", "notes", "deliverable/docs/FAB-NOTES.txt", "the via line follows the board")
unm("PKG-08", "the evidence ledger re-bound to e64ade02 (the ledger in the tree is bound to an earlier board)", "board lane", "deliverable/pcb_gate-si-ledger.txt")
bom = list(csv.DictReader(open("bom.csv", newline="")))
nparts = sum(len(r["refs"].split()) for r in bom if r["section"] == "board"); nompn = sum(1 for r in bom if r["section"] == "board" and not r["mpn"].strip())
put("PKG-12", "PASS", "%d board parts, %d without MPN; generator check exit 0" % (nparts, nompn), "parts", "bom.csv;generate_bom.py;" + A + "package-check.txt", "HD3SS3212IRKSR and TUSB321AIRWBR on ports 3 to 8; stock and lifecycle of the two new parts not checked")
fn = open("deliverable/docs/FAB-NOTES.txt").read()
need = ("not confirmed by any fabricator", "ESTIMATE", "technical-service review is owed", "CU4000", "oupon", "UNRESOLVED")
put("PKG-27", "PASS" if all(k in fn for k in need) else "FAIL", "all six statements present in the fab notes" if all(k in fn for k in need) else "missing: " + ", ".join(k for k in need if k not in fn), "text", "deliverable/docs/FAB-NOTES.txt;deliverable/docs/STACKUP-TABLE.md", "text check only")
for i in ("STK-10", "PKG-04"):
    t = open("deliverable/checks/in5-rule.txt").read(); assert "PASS" in t
    carry(i, "re-run on e64ade02 by the package build")
for i in ("PKG-02", "PKG-17", "PKG-20", "PKG-26", "THM-08", "THM-26", "THM-27", "PWR-01", "PWR-03", "SIM-05", "SIM-06", "SYS-13", "SYS-14"):
    carry(i, "does not depend on the board change" if i not in ("PKG-17", "PKG-26", "SYS-13", "SYS-14") else "re-run on e64ade02")

# ---- thermal: cases solved on e64ade02 with the corrected model input (or UNMEASURED ON THIS BOARD)
exec(open(TH + "bind_thermal.py").read())

for r in rows:
    r["note"] = re.sub(r"; carried to 49fd5eef: [^;]*", "", r["note"])
    assert r["verdict"] in ("PASS", "FAIL", "UNMEASURED") and not r["pending_lane"], r["id"]
with open("sysml/verdicts.tsv", "w", newline="") as f:
    f.write("\t".join(keys) + "\n")
    for r in rows:
        assert not any("\t" in r[k] or "\n" in r[k] for k in keys), r["id"]
        f.write("\t".join(r[k] for k in keys) + "\n")
for path, pairs in (("sysml/data.py", ((OLD, NEW), (ROWS_OLD, ROWS_NEW), ("'stackup_id': 'R4'", "'stackup_id': 'R4B'"))),
                    ("sysml/build.py", (("(R4, working construction)", "({t['stackup_id']}, working construction)"),))):
    s = open(path).read()
    for a, b in pairs: s = s.replace(a, b)
    open(path, "w").write(s)
import collections
print(collections.Counter(r["verdict"] for r in rows))
