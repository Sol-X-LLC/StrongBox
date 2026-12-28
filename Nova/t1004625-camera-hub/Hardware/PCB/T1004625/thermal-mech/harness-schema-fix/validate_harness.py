#!/usr/bin/env python3
"""Validate a .harness/harness.json: published JSON Schema + the rules the schema cannot check
(editing guide: unique ids, resolving references, positions) + connector-part invariants.
usage: validate_harness.py harness.json v1.json   (schema: docs.harness.design/files/harness/schema/v1.json)
This is NOT an import into the harness.design app."""
import json, sys
from collections import Counter
import jsonschema

doc = json.load(open(sys.argv[1])); schema = json.load(open(sys.argv[2]))
errs = []
V = jsonschema.validators.validator_for(schema)
V.check_schema(schema)
se = sorted(V(schema).iter_errors(doc), key=lambda e: list(map(str, e.absolute_path)))
kinds = Counter()
for e in se:
    kinds[("/".join("*" if isinstance(p, int) else p for p in e.absolute_path), e.message[:100])] += 1
print(f"schema errors: {len(se)}")
for (p, m), n in kinds.most_common():
    print(f"  {n} x {p}: {m}")

ids = []
def walk(o):
    if isinstance(o, dict):
        if "id" in o and "handle" not in o: ids.append(o["id"])
        for k, v in o.items():
            if k not in ("source", "target"): walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
walk(doc)
errs += [f"duplicate id {i}" for i, n in Counter(ids).items() if n > 1]

handles = {}
for c in doc.get("connectors", []):
    handles[c["id"]] = {x["id"] for x in c["cavities"]} | ({c["shell"]["id"]} if "shell" in c else set())
for s in doc.get("splices", []): handles[s["id"]] = {"Splice"}
parts = {p["id"]: p for k, v in doc.items() if k.endswith("Parts") for p in v}
conductors = list(doc.get("wires", []))
for cab in doc.get("cables", []):
    conductors += cab["cores"] + ([cab["shield"]] if "shield" in cab else [])
    cp = parts.get(cab.get("partId"))
    if cab.get("partId") and not cp: errs.append(f"{cab['id']}: missing part")
    if cp:
        a = [(c["color"]) for c in cab["cores"]]; b = [c["color"] for c in cp["cores"]]
        if a != b: errs.append(f"{cab['id']}: core count/colour differs from cable part {a} vs {b}")
        if ("shield" in cab) != bool(cp.get("shielded")): errs.append(f"{cab['id']}: shield vs part.shielded mismatch")
used = Counter()
for w in conductors:
    for end in ("source", "target"):
        pt = w.get(end)
        if pt is None:
            if not (w["color"] == "Shield" and end == "target"): errs.append(f"{w['id']}: no {end}")
            continue
        if pt["handle"] not in handles.get(pt["id"], ()): errs.append(f"{w['id']}: dangling {end} {pt}")
        used[pt["handle"]] += 1
for c in doc.get("connectors", []):
    if not ("schematicPosition" in c or "layoutPosition" in c): errs.append(f"{c['id']}: no position")
    p = parts.get(c.get("partId"))
    if p:
        if p["numberOfCavities"] != len(c["cavities"]): errs.append(f"{c['id']}: cavity count != part")
        if p["hasShell"] != ("shell" in c): errs.append(f"{c['id']}: shell != part.hasShell")
nodes = {c["id"] for c in doc.get("connectors", [])}
for b in doc.get("bundles", []):
    if b["sourceId"] not in nodes or b["targetId"] not in nodes: errs.append(f"{b['id']}: dangling bundle")
unwired = [x["id"] for c in doc.get("connectors", []) for x in c["cavities"]
           if x["id"] not in used and not x.get("notConnected")]
print(f"rule errors: {len(errs)}")
for e in errs: print("  " + e)
print(f"connectors={len(doc.get('connectors', []))} cables={len(doc.get('cables', []))} "
      f"conductors(wires+cores+shields)={len(conductors)} splices={len(doc.get('splices', []))} unique_ids={len(set(ids))}")
print(f"unwired cavities not marked N/C: {unwired}")
print("free-plan limit 100 connections (ToS): " + ("EXCEEDED" if len(conductors) > 100 else "ok")
      + " (counting every conductor; the app's exact counting rule is not verified)")
sys.exit(1 if se or errs else 0)
