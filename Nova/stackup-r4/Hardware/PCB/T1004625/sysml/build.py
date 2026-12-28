#!/usr/bin/env python3
"""Generate the requirements baseline from sysml/data.py. Standard library only.

  build.py             write the outputs, MANIFEST.sha256 last
  build.py --check     exit 1 if any committed output differs from a fresh generation
  build.py --selftest  prove that planted errors are rejected
  build.py --drift     list cited source lines that other work has since reworded
Fails closed: an unresolved source or evidence reference, an unaccounted evidence row, an unknown
parent or a verdict bound to the wrong stackup or board hash stops the build with nothing written.
"""
import ast, collections, copy, csv, hashlib, io, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
DESIGN = HERE.parent
FAMILIES = ("SYS", "STK", "SI", "SIM", "THM", "PWR", "MECH", "HAR", "PKG")
STATUSES = ("owner-stated", "blaze-confirmed", "inferred", "derived")
METHODS = {"analysis": "analyze", "simulation": "analyze", "inspection": "inspect", "test": "test"}
MATERIAL = {"370HR": "FR-4 370HR: NONCOMPLIANT material, comparison-only",
            "RO4003C-original": "superseded Rogers rows (not R1): not bound",
            "n/a": "material not stated: not bound to the target board"}


class Bad(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Bad(msg)


def refs(spec, files):
    """'TR:2,21-24 FS:3' -> [('TR', 2), ...]"""
    out = []
    for tok in spec.split():
        alias, _, rows = tok.partition(":")
        need(alias in files, f"unknown evidence alias {tok}")
        for part in rows.split(","):
            a, _, b = part.partition("-")
            out += [(alias, n) for n in range(int(a), int(b or a) + 1)]
    return out


def load_evidence(data):
    ev = {}
    for alias, rel in data["evidence_files"].items():
        rows = list(csv.reader(io.StringIO((HERE / rel).read_text()), delimiter="\t", quoting=csv.QUOTE_NONE))
        head = rows[0]
        for n, r in enumerate(rows[1:], 2):
            need(len(r) == len(head), f"{rel}:{n} has {len(r)} fields, expected {len(head)}")
            d = dict(zip(head, (x.strip().strip('"').replace('""', '"') for x in r)))
            if alias == "RS":
                d = {"topic": d["area"], "requirement_text": d["requirement_text"], "value_with_unit": "",
                     "verdict": "stated only", "stackup": "n/a",
                     "evidence_path": d["repo_file:line"].replace("Hardware/PCB/T1004625/", "") + " @595480c"}
            ev[(alias, n)] = d
    return ev


def snapshot():
    return json.loads((HERE / "evidence/source-lines.json").read_text())


def source(tok, data):
    """Sources resolve against lines frozen at one commit, because other lanes keep rewriting the documents."""
    snap = snapshot()
    if tok.startswith("ACC:"):
        need(tok[4:] in acceptance_ids(), f"no audit checklist row {tok[4:]}")
        return f"audit checklist {tok[4:]} (evidence/acceptance.md)"
    if tok.startswith("MSG:"):
        need(tok[4:] in data["messages"], f"unknown message {tok}")
        return f"message {tok[4:]} ({data['messages'][tok[4:]][0]})"
    hit = snap["lines"].get(tok)
    need(hit, f"source {tok} is not in evidence/source-lines.json")
    if tok.startswith("PRD#"):
        return f"OWN-PRD.md:{hit['line']} ({tok[4:]}) @{snap['commit']}"
    return f"{tok} @{snap['commit']}"


def drift():
    """Cited lines whose text is no longer in the working tree. A report, not a failure."""
    out = []
    for tok, hit in snapshot()["lines"].items():
        rel = "OWN-PRD.md" if tok.startswith("PRD#") else tok.rsplit(":", 1)[0]
        f = DESIGN / rel
        now = f.read_text(errors="replace").replace("Barklee", "owner").splitlines() if f.is_file() else []
        if hit["text"] not in now:
            out.append(tok)
    return out


def acceptance_ids():
    return set(re.findall(r"^\| ((?:STK|SI|THM|PKG|WRP|SYS)-\d\d) \|", (HERE / "evidence/acceptance.md").read_text(), re.M))


def sources(spec, data):
    # "INF:Input voltage" holds a space, so split before each known prefix or path
    toks, inferred = [], (HERE / "evidence/inferred-choices.md").read_text()
    for t in re.split(r" (?=PRD#|MSG:|INF:|ACC:|[\w./-]+:\d)", spec):
        if t.startswith("INF:"):
            need(f"| {t[4:]} |" in inferred, f"no inferred decision '{t[4:]}'")
            toks.append(f"inferred choice '{t[4:]}' (evidence/inferred-choices.md)")
        else:
            toks.append(source(t, data))
    return toks


def validate(data, ev):
    reqs, ids = [], [r[0] for r in data["requirements"]]
    need(len(ids) == len(set(ids)), "duplicate requirement id")
    used = collections.Counter()
    for r in data["requirements"]:
        need(len(r) == 10, f"{r[0]}: expected 10 fields")
        rid, parent, status, method, dep, shall, limit, lsrc, src, evid = r
        fam = rid.split("-")[0]
        need(fam in FAMILIES, f"{rid}: unknown family")
        need(not parent or parent in ids, f"{rid}: unknown parent {parent}")
        need(status in STATUSES and method in METHODS, f"{rid}: bad status or method")
        need(" shall " in shall and limit and lsrc and src, f"{rid}: needs shall, limit, limit source and source")
        rr = refs(evid, data["evidence_files"])
        for k in rr:
            need(k in ev, f"{rid}: evidence {k[0]}:{k[1]} does not exist")
            used[k] += 1
        reqs.append(dict(id=rid, family=fam, parent=parent, status=status, method=method, dep=dep, shall=shall,
                         limit=limit, limit_source=lsrc, sources=sources(src, data), refs=rr))
    parents = {r["id"]: r["parent"] for r in reqs}
    for rid in ids:
        seen, p = set(), rid
        while p:
            need(p not in seen, f"{rid}: parent cycle")
            seen.add(p)
            p = parents[p]
    unmapped = {}
    for spec, why in data["unmapped"].items():
        for k in refs(spec, data["evidence_files"]):
            need(k in ev and not used[k], f"unmapped {k} missing or also referenced")
            unmapped[k] = why
    lost = sorted(k for k in ev if not used[k] and k not in unmapped)
    need(not lost, "evidence rows with no requirement and no reason: " + ", ".join(f"{a}:{n}" for a, n in lost))
    cross = collections.defaultdict(list)
    need(set(data["acceptance"]) == acceptance_ids(), "crosswalk and audit checklist differ: "
         + " ".join(sorted(set(data["acceptance"]) ^ acceptance_ids())))
    for acc, mine in data["acceptance"].items():
        for rid in mine.split():
            need(rid in ids, f"crosswalk {acc}: unknown requirement {rid}")
            cross[rid].append(acc)
    for r in reqs:
        r["acc"] = " ".join(cross[r["id"]])
    t, bound = data["target"], {}
    rows = verdict_rows()
    need([x["id"] for x in rows] and sorted(x["id"] for x in rows) == sorted(ids), "verdicts.tsv must hold every requirement exactly once")
    meta = {x["id"]: x for x in rows}
    for x in rows:
        need(x["verdict"] in ("PASS", "FAIL", "UNMEASURED"), f"{x['id']}: unknown verdict")
        for path in filter(None, x["evidence"].split(";")):
            need((DESIGN / path).is_file() or path == "sysml/trace.csv", f"{x['id']}: evidence {path} is not in the design dir")
        if x["verdict"] == "UNMEASURED":
            need(x["note"].startswith("missing: ") and x["owner"], f"{x['id']}: UNMEASURED needs the missing evidence and an owner")
        else:
            need(x["source_lane"], f"{x['id']}: {x['verdict']} needs a source lane")
    for r in reqs:
        r["meta"] = meta[r["id"]]
    tsv = [(x["id"], x["verdict"], x["value"], x["unit"], t["stackup_rows_sha256"], t["board_sha256"], x["evidence"])
           for x in rows if x["verdict"] != "UNMEASURED"]
    for b in tsv + list(data["bindings"]):
        need(len(b) == 7, "binding needs 7 fields")
        rid, verdict, value, unit, rows, board, path = b
        need(rid in ids and verdict in ("PASS", "FAIL"), f"binding {rid}: bad id or verdict")
        need(rows == t["stackup_rows_sha256"], f"binding {rid}: stackup rows hash is not the target")
        need(board == t["board_sha256"], f"binding {rid}: board hash is not the target")
        need(value and unit and path and all((DESIGN / p).is_file() or p == "sysml/trace.csv" for p in path.split(";")),
             f"binding {rid}: needs value, unit and an evidence file in the design dir")
        need(rid not in bound, f"binding {rid}: bound twice")
        bound[rid] = b
    return reqs, unmapped, bound


def verdict_rows():
    with open(HERE / "verdicts.tsv", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def material(row):
    s = row["stackup"]
    return MATERIAL.get(s, "candidate Rogers construction: not bound")


def word(v):
    m = re.match(r'"?(PASS|FAIL|PARTIAL|UNMEASURED|improved)', v)
    return m.group(1) if m else "no verdict"


def table(rows):
    s = io.StringIO()
    csv.writer(s, lineterminator="\n").writerows(rows)
    return s.getvalue()


def ident(rid):
    return rid.replace("-", "_").lower()


def q(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("*/", "* /")


def model(reqs, target):
    kids = collections.defaultdict(list)
    for r in reqs:
        kids[r["parent"]].append(r)
    path = {}
    L = ["// GENERATED by build.py from data.py. Do not edit.",
         "// No 'satisfy' statement on purpose: the model is not finalised (FINALISATION.md). The Verdict attributes",
         "// record simulation, calculation and file-inspection results; 'allocate' records where each requirement lands.",
         "package T1004625 {", "    private import ScalarValues::*;", "    private import VerificationCases::*;",
         "    metadata def Verdict { attribute result : String; attribute valueText : String; attribute evidence : String; attribute boardSha256 : String; attribute stackupRowsSha256 : String; attribute noteText : String; attribute owner : String; attribute pendingLane : String; attribute assumption : String; }",
         "    metadata def Provenance { attribute status : String; attribute source : String; attribute limitText : String; }",
         "    part def VisionSystem { part halfA : RedundantHalf; part halfB : RedundantHalf; }",
         "    part def RedundantHalf { part board : CameraHubBoard; part harness : Harness; part enclosure : Enclosure; part camera : Camera[6]; part orin : Orin; }",
         "    part def CameraHubBoard { part hub : Hub[2]; }",
         "    part def Harness; part def Enclosure; part def Camera; part def Hub; part def Orin;",
         "    part vision : VisionSystem;",
         "    package Definitions {"]
    for r in reqs:
        n = ident(r["id"]).upper()
        L += [f"        requirement def <'{r['id']}'> {n} {{", f"            doc /* {r['shall'].replace('*/', '* /')} */",
              f"            @Provenance {{ status = \"{r['status']}\"; source = \"{q('; '.join(r['sources']))}\"; limitText = \"{q(r['limit'])}\"; }}",
              verdict_line(r["meta"], target),
              "        }"]
    L += ["    }", "    package Specification {", "        private import Definitions::*;", "        requirement <'SPEC'> spec {"]

    def emit(r, prefix, depth):
        pad, n = "    " * depth, ident(r["id"])
        path[r["id"]] = f"{prefix}.{n}"
        if kids[r["id"]]:
            L.append(f"{pad}requirement {n} : {n.upper()} {{")
            for k in kids[r["id"]]:
                emit(k, path[r["id"]], depth + 1)
            L.append(pad + "}")
        else:
            L.append(f"{pad}requirement {n} : {n.upper()};")

    for r in kids[""]:
        emit(r, "Specification::spec", 3)
    L += ["        }", "    }", "    package Allocation {"]
    where = {"STK": "board", "SI": "board", "SIM": "board", "PKG": "board", "PWR": "board", "HAR": "harness",
             "MECH": "enclosure", "THM": "enclosure"}
    for r in reqs:
        tgt = "vision" if r["family"] == "SYS" else f"vision.halfA.{where[r['family']]}"
        L.append(f"        allocate {path[r['id']]} to {tgt};")
    L += ["    }", "    package Verification {"]
    for r in reqs:
        n = ident(r["id"])
        L += [f"        verification def <'VER-{r['id']}'> Verify_{n.upper()} {{", "            subject half : RedundantHalf;",
              f"            objective {{ verify {path[r['id']]}; }}",
              f"            metadata VerificationCases::VerificationMethod {{ kind = VerificationMethodKind::{METHODS[r['method']]}; }}",
              "        }"]
    L += ["    }", "}"]
    return "\n".join(L) + "\n"


def verdict_line(m, t):
    value = f"{m['value']} {m['unit']}".strip()
    return (f"            @Verdict {{ result = \"{m['verdict']}\"; valueText = \"{q(value)}\"; evidence = \"{q(m['evidence'])}\"; "
            f"boardSha256 = \"{t['board_sha256']}\"; stackupRowsSha256 = \"{t['stackup_rows_sha256']}\"; noteText = \"{q(m['note'])}\"; "
            f"owner = \"{q(m['owner'])}\"; pendingLane = \"{m['pending_lane']}\"; assumption = \"{m['assumption']}\"; }}")


ASSUMPTIONS = (
    ("A-THERM-1", "Design target: vehicle plate <= 63 C with 10 K part margin (all-parts-in-rating limit about 73 C). A +85 C plate and 900 mA on six ports at once are not treated as hard requirements; their FAIL numbers stay (18 parts over at +85 C; 11 over at 900 mA, limit 65.4 C)."),
    ("A-BROW-1", "Keep the 150 x 140 mm board with the necked breakout; no widening."),
    ("A-STUB-1", "Remove via stubs by re-plan / re-route; no back-drill."),
    ("A-HOLES-1", "Apply the 36-hole hub footprint (applied on this board)."),
    ("A-LOCK-1", "Screw lock by enclosure-thread floating port plates (variant A); board unchanged."),
)


def trace_summary(data, reqs, bound):
    t = data["target"]
    rows = [r["meta"] for r in reqs]
    fam = {r["id"]: r["family"] for r in reqs}
    S = ["# Verdict trace summary (generated by build.py, do not edit)", "",
         "Simulation, calculation and file inspection only. Nothing is built or measured; not fabrication-ready.",
         "No vendor or fabricator step is taken or implied by any row.", "",
         f"Binding: board sha256 `{t['board_sha256']}`, stackup rows sha256 `{t['stackup_rows_sha256']}` ({t['stackup_id']}, working construction).", "",
         "| Domain | Requirements | Before PASS / FAIL / UNMEASURED | After PASS / FAIL / UNMEASURED | Rows another lane may change |",
         "|---|---|---|---|---|"]
    tot = collections.Counter()
    for f in FAMILIES:
        m = [x for x in rows if fam[x["id"]] == f]
        c = collections.Counter(x["verdict"] for x in m)
        tot += c
        S.append(f"| {f} | {len(m)} | 0 / 0 / {len(m)} | {c['PASS']} / {c['FAIL']} / {c['UNMEASURED']} | {sum(bool(x['pending_lane']) for x in m)} |")
    S += [f"| **all** | **{len(rows)}** | 0 / 0 / {len(rows)} | **{tot['PASS']} / {tot['FAIL']} / {tot['UNMEASURED']}** | {sum(bool(x['pending_lane']) for x in rows)} |",
          "", "A PASS is nominal unless the row says otherwise; many rest on 2D solvers, published ratings or file inspection.",
          "", "## Working decisions recorded as assumptions", "",
          "Decided by the project owner on 2026-12-27, reversible, **not confirmed by the requirement owner**.", "",
          "| ID | Assumption | Rows |", "|---|---|---|"]
    for a, text in ASSUMPTIONS:
        S.append(f"| {a} | {text} | {' '.join(x['id'] for x in rows if a in x['assumption'].split()) or '-'} |")
    S += ["", "## FAIL rows", "", "| ID | Value | Unit | Note |", "|---|---|---|---|"]
    S += [f"| {x['id']} | {x['value']} | {x['unit']} | {x['note']} |" for x in rows if x["verdict"] == "FAIL"]
    S += ["", "## Rows awaiting another lane (`pending_lane`)", ""]
    for lane in ("3d-si", "boardfix", "model-audit"):
        S.append(f"- **{lane}**: {' '.join(x['id'] for x in rows if lane in x['pending_lane'].split()) or 'none'}")
    return "\n".join(S) + "\n"


def generate(data):
    ev = load_evidence(data)
    reqs, unmapped, bound = validate(data, ev)
    t = data["target"]
    out, main, trace = {}, [], []
    main.append(["id", "family", "parent", "shall", "status", "verification_method", "limit", "limit_source", "source",
                 "verdict", "value", "unit", "stackup_rows_sha256", "board_sha256", "evidence_path",
                 "prior_evidence_refs", "prior_results_not_bound", "audit_checklist_ref",
                 "source_lane", "note", "owner", "pending_lane", "assumption"])
    for r in reqs:
        b = bound.get(r["id"])
        tally = collections.Counter(f"{word(ev[k]['verdict'])} [{material(ev[k]).split(':')[0]}]" for k in r["refs"] if k[0] != "RS")
        main.append([r["id"], r["family"], r["parent"], r["shall"], r["status"], r["method"], r["limit"], r["limit_source"],
                     "; ".join(r["sources"]), b[1] if b else "UNMEASURED", b[2] if b else "", b[3] if b else "",
                     t["stackup_rows_sha256"] if r["dep"] or b else "n/a (material-independent)", b[5] if b else t["board_sha256"],
                     r["meta"]["evidence"], " ".join(f"{a}:{n}" for a, n in r["refs"]),
                     "; ".join(f"{v} x{c}" for v, c in sorted(tally.items())), r["acc"]]
                    + [r["meta"][k] for k in ("source_lane", "note", "owner", "pending_lane", "assumption")])
    trace.append(["requirement", "ref", "topic", "prior_text", "prior_verdict", "material_label", "value", "evidence_path"])
    for r in reqs:
        for k in r["refs"]:
            e = ev[k]
            trace.append([r["id"], f"{k[0]}:{k[1]}", e["topic"], e["requirement_text"], e["verdict"], material(e),
                          e["value_with_unit"], e["evidence_path"]])
    out["requirements.csv"] = table(main)
    out["prior-evidence.csv"] = table(trace)
    keys = ["id", "family", "verdict", "value", "unit", "limit", "evidence_path", "board_sha256", "stackup_rows_sha256",
            "source_lane", "note", "owner", "pending_lane", "assumption"]
    head = main[0]
    out["trace.csv"] = table([keys] + [[row[head.index(k)] for k in keys] for row in main[1:]])
    out["TRACE-SUMMARY.md"] = trace_summary(data, reqs, bound)

    G = ["# Conflicts and gaps (generated by build.py, do not edit)", "",
         f"Target binding: stackup rows `{t['stackup_rows_sha256']}` ({t['stackup_id']}), board `{t['board_sha256']}` ({t['board_ref']}). No other board is accepted.", "",
         "Verdicts come from `verdicts.tsv`; counts are in `TRACE-SUMMARY.md`. The prior-result lists below describe earlier, unbound results.", "",
         "## Conflicting sources", "", "| ID | Topic | Side A | Side B | Resolving authority | State | Requirements |", "|---|---|---|---|---|---|---|"]
    ids = {r["id"] for r in reqs}
    for c in data["conflicts"]:
        need(all(x in ids for x in c[6].split()), f"{c[0]}: unknown requirement")
        G.append("| " + " | ".join(c) + " |")

    def lst(title, items):
        G.extend(["", f"## {title} ({len(items)} of {len(reqs)} requirements)", "", ", ".join(items) or "none"])

    real = {r["id"]: [ev[k] for k in r["refs"] if k[0] != "RS"] for r in reqs}
    lst("No prior result at all (only a statement, or nothing)", [i for i, e in real.items() if not e])
    lst("Prior results exist only on FR-4 370HR (noncompliant material)", [i for i, e in real.items() if e and all(x["stackup"] == "370HR" for x in e)])
    lst("At least one prior FAIL (any stackup, not bound)", [i for i, e in real.items() if any(word(x["verdict"]) == "FAIL" for x in e)])
    G += ["", f"## Evidence rows with no requirement ({len(unmapped)} of {len(ev)} rows)", ""]
    G += [f"- {k[0]}:{k[1]} {ev[k]['topic']}: {why}" for k, why in sorted(unmapped.items())]
    out["CONFLICTS-GAPS.md"] = "\n".join(G) + "\n"
    out["T1004625.sysml"] = model(reqs, target=data["target"])
    counts = dict(sorted(collections.Counter(r["family"] for r in reqs).items()))
    summary = (f"requirements={len(reqs)} families={counts} evidence_rows={len(ev)} unmapped={len(unmapped)} "
               f"conflicts={len(data['conflicts'])} bound_verdicts={len(bound)}")
    return out, summary


def manifest(out):
    names = sorted(set(out) | {"data.py", "build.py", "README.md", "FINALISATION.md", "tools/Check.java", "evidence/inferred-choices.md", "evidence/acceptance.md",
                              "evidence/source-lines.json",
                              "check-result.txt", "tools/check.sh", "verdicts.tsv", "check_trace.py", "inspect_board.py",
                              "evidence/r4-inspection.json", "evidence/enclosure-trace.csv"}
                   | {str(p.relative_to(HERE)) for p in (HERE / "evidence").glob("*.tsv")})
    return "".join(f"{hashlib.sha256(out[n].encode() if n in out else (HERE / n).read_bytes()).hexdigest()}  {n}\n" for n in names)


def selftest(data):
    def rejected(name, mutate):
        d = copy.deepcopy(data)
        mutate(d)
        try:
            generate(d)
        except Bad as e:
            print(f"ok rejected {name}: {str(e)[:110]}")
            return True
        print(f"FAILED to reject {name}")
        return False

    t = data["target"]
    cases = {
        "missing evidence row": lambda d: d["requirements"].__setitem__(0, d["requirements"][0][:9] + ("TR:999",)),
        "orphaned evidence row": lambda d: d["unmapped"].pop("TR:84"),
        "unknown parent": lambda d: d["requirements"].__setitem__(1, ("SYS-02", "SYS-99") + d["requirements"][1][2:]),
        "source line never frozen": lambda d: d["requirements"].__setitem__(0, d["requirements"][0][:8] + ("skew-report.md:999", "")),
        "audit row left unmapped": lambda d: d["acceptance"].pop("STK-14"),
        "bad PRD reference": lambda d: d["requirements"].__setitem__(0, d["requirements"][0][:8] + ("PRD#Z-9", "")),
        "verdict on FR-4 rows hash": lambda d: d["bindings"].append(("SI-01", "PASS", "88.8", "ohm", "0" * 64, t["board_sha256"], "OWN-PRD.md")),
        "verdict on wrong board": lambda d: d["bindings"].append(("SI-01", "PASS", "88.8", "ohm", t["stackup_rows_sha256"], "0" * 64, "OWN-PRD.md")),
    }
    return all([rejected(n, m) for n, m in cases.items()])


def main():
    data = ast.literal_eval((HERE / "data.py").read_text())
    if "--drift" in sys.argv:
        gone = drift()
        print(f"{len(gone)} of {len(snapshot()['lines'])} cited lines reworded or removed since {snapshot()['commit']}: {' '.join(gone) or 'none'}")
        return 0
    try:
        out, summary = generate(data)
        if "--selftest" in sys.argv:
            return 0 if selftest(data) else 1
        out["MANIFEST.sha256"] = None
        man = manifest({k: v for k, v in out.items() if v is not None})
        out["MANIFEST.sha256"] = man
        if "--check" in sys.argv:
            stale = [n for n, v in out.items() if not (HERE / n).is_file() or (HERE / n).read_text() != v]
            print(f"{'STALE ' + ' '.join(stale) if stale else 'up to date'}; {summary}")
            return 1 if stale else 0
        for n, v in out.items():  # MANIFEST is last in the dict
            (HERE / n).write_text(v)
        print("written; " + summary)
        return 0
    except Bad as e:
        print(f"REJECTED: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
