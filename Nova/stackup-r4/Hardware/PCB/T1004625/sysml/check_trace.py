#!/usr/bin/env python3
"""Consistency check of the verdict trace. Fails when a PASS or FAIL row has no evidence, or a path that does
not exist, and when trace.csv, requirements.csv and the SysML model disagree.

    python3 check_trace.py              check the files next to this script
    python3 check_trace.py --selftest   plant errors in a copy and require each one to be rejected

It checks that evidence exists and that the files agree. It does not check that the evidence proves the verdict.
"""
import ast
import csv
import hashlib
import pathlib
import re
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROWS = 168


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def check(design):
    s = design / "sysml"
    target = ast.literal_eval((s / "data.py").read_text())["target"]
    trace = read(s / "trace.csv")
    reqs = {r["id"]: r for r in read(s / "requirements.csv")}
    model = dict()
    blocks = re.split(r"(?=requirement def <'[A-Z]+-\d+'>)", (s / "T1004625.sysml").read_text())
    for b in blocks[1:]:
        rid = re.match(r"requirement def <'([A-Z]+-\d+)'>", b)[1]
        m = re.search(r'@Verdict \{ result = "(\w+)";.*?evidence = "([^"]*)";.*?boardSha256 = "(\w+)";', b)
        model[rid] = m.groups() if m else None
    bad = []
    ids = [r["id"] for r in trace]
    if len(ids) != ROWS or len(set(ids)) != ROWS or set(ids) != set(reqs) or set(ids) != set(model):
        bad.append(f"expected the same {ROWS} requirements in trace.csv ({len(set(ids))}), requirements.csv ({len(reqs)}) and the model ({len(model)})")
    for r in trace:
        rid, v = r["id"], r["verdict"]
        paths = [p for p in r["evidence_path"].split(";") if p]
        for p in paths:
            if not (design / p).is_file():
                bad.append(f"{rid}: evidence path {p} does not exist")
        if v in ("PASS", "FAIL"):
            if not paths:
                bad.append(f"{rid}: {v} without an evidence path")
            if not (r["value"] and r["unit"] and r["source_lane"]):
                bad.append(f"{rid}: {v} needs value, unit and source lane")
        elif v == "UNMEASURED":
            if not (r["note"].startswith("missing: ") and r["owner"]):
                bad.append(f"{rid}: UNMEASURED needs the missing evidence and an owner")
        else:
            bad.append(f"{rid}: unknown verdict {v}")
        if r["board_sha256"] != target["board_sha256"] or r["stackup_rows_sha256"] not in (target["stackup_rows_sha256"], "n/a (material-independent)"):
            bad.append(f"{rid}: not bound to the pinned board and stackup rows")
        q = reqs.get(rid)
        if q and (q["verdict"], q["evidence_path"]) != (v, r["evidence_path"]):
            bad.append(f"{rid}: trace.csv and requirements.csv disagree")
        m = model.get(rid)
        if not m or (m[0], m[1], m[2]) != (v, r["evidence_path"], target["board_sha256"]):
            bad.append(f"{rid}: trace.csv and the SysML model disagree")
    board = design / "T1004625-Orin-Camera-Connection.kicad_pcb"
    if board.is_file() and hashlib.sha256(board.read_bytes()).hexdigest() != target["board_sha256"]:
        bad.append("the board file is not the pinned board: every verdict is stale")
    return bad


def rewrite(path, rid, **change):
    rows = read(path)
    for r in rows:
        if r["id"] == rid:
            r.update(change)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def selftest():
    design = HERE.parent
    trace = read(HERE / "trace.csv")
    passed = next(r["id"] for r in trace if r["verdict"] == "PASS")
    open_row = next(r["id"] for r in trace if r["verdict"] == "UNMEASURED")

    def edit_model(d, rid):
        p = d / "sysml" / "T1004625.sysml"
        head, tail = p.read_text().split(f"requirement def <'{rid}'>", 1)
        p.write_text(head + f"requirement def <'{rid}'>" + tail.replace('result = "UNMEASURED"', 'result = "PASS"', 1))

    cases = {
        "PASS without an evidence path": lambda d: rewrite(d / "sysml" / "trace.csv", passed, evidence_path=""),
        "evidence path that does not exist": lambda d: rewrite(d / "sysml" / "trace.csv", passed, evidence_path="sysml/evidence/no-such-file.json"),
        "UNMEASURED row turned into PASS": lambda d: rewrite(d / "sysml" / "trace.csv", open_row, verdict="PASS", evidence_path=""),
        "wrong verdict in the model only": lambda d: edit_model(d, open_row),
        "another board hash": lambda d: rewrite(d / "sysml" / "trace.csv", passed, board_sha256="0" * 64),
        "UNMEASURED without an owner": lambda d: rewrite(d / "sysml" / "trace.csv", open_row, owner=""),
    }
    base = check(design)
    print("unmodified copy:", "accepted" if not base else f"REJECTED {base[:3]}")
    ok = not base
    for name, plant in cases.items():
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t) / "design"
            shutil.copytree(design, d, ignore=shutil.ignore_patterns("*.zip", "*.step", "__pycache__"))
            plant(d)
            found = check(d)
            print(f"planted {name}: {'caught: ' + found[0] if found else 'NOT CAUGHT'}")
            ok = ok and bool(found)
    return ok


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    problems = check(HERE.parent)
    print("\n".join(problems) or f"trace consistent: {ROWS} rows, every PASS/FAIL row has an evidence file")
    sys.exit(1 if problems else 0)
