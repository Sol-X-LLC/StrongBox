#!/usr/bin/env python3
"""usage: make_r4.py ../rogers-R1/STACKUP-ROGERS.json OUTDIR
Derive construction R4 (and the R6 core-cap alternative) from the R1 rows. Writes STACKUP-ROGERS-R4.json (status
"candidate") and STACKUP-ROGERS-R6.json. Design data only (ASSUMED / CALCULATED / VENDOR); nothing built or measured."""
import copy, hashlib, json, os, sys

def rows_hash(J):
    rows = [[l["name"], l["type"], l["t_mm"], l.get("material"), l.get("er"), l.get("df")] for l in J["layers"]]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()

R1 = json.load(open(sys.argv[1])); out = sys.argv[2]
L1 = {l["name"]: l for l in R1["layers"]}
PLY, CORE = L1["dielectric 1"], L1["dielectric 2"]

def ply(name, t, rng, note):
    l = copy.deepcopy(PLY)
    l.update(name=name, t_mm=t, t_range_mm=rng, t_as_supplied_mm=0.202, construction="2 x RO4450F, 0.004 in (0.101 mm) each as supplied", note=note,
             t_range_basis="Rogers supplied ply 0.102 +/-0.018 mm, two plies added linearly (+/-0.036 mm), after copper fill",
             evidence="ASSUMED pressed thickness over copper (fabricator confirmation owed); VENDOR as-supplied thickness, Dk, Df")
    return l

def core(name, note):
    l = copy.deepcopy(CORE)
    l.update(name=name, t_mm=0.203, t_tol_mm=0.025, construction="RO4003C 0.008 in core (+/-0.001 in)", note=note,
             source="Rogers RO4000 Series data sheet PUB 92-004, standard thicknesses 0.008 in (0.203 mm) +/-0.0010 in; sha256 51b920d8...")
    return l

def cu(name, function):
    l = copy.deepcopy(L1[name]); l["function"] = function
    return l

F_OUT = "signal + components: pairs as masked microstrip over %s GND (%s)"
def build(rid, diel, two):
    cus = {"F.Cu": F_OUT % ("In1", two["f"]), "In1.Cu": "GND plane, solid: reference for F.Cu; reference for In2", "In2.Cu": "signal: pairs as offset stripline between In1 GND and In3 GND",
           "In3.Cu": "GND plane, solid: reference for In2; return plane for the In4 power islands", "In4.Cu": "POWER, split islands. Rule: no differential pair copper on In5",
           "In5.Cu": "single-ended signals and power copper ONLY", "In6.Cu": "GND plane, solid: reference for B.Cu", "B.Cu": F_OUT % ("In6", two["f"])}
    layers = [copy.deepcopy(L1["F.Mask"]), cu("F.Cu", cus["F.Cu"])]
    for i, n in enumerate(("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu")):
        layers += [diel[i], cu(n, cus[n])]
    layers += [diel[6], cu("B.Cu", cus["B.Cu"]), copy.deepcopy(L1["B.Mask"])]
    return layers

r4 = build("R4", [
    ply("dielectric 1", 0.200, [0.164, 0.236], "foil-bonded outer: 0.202 minus fill of the In1 plane (copper fraction 0.90 assumed)"),
    core("dielectric 2", "In2 traces sit on this core"),
    ply("dielectric 3", 0.187, [0.147, 0.223], "0.202 minus fill of In2 (fraction 0.25 assumed) and In3 (0.90); low end covers In2 fraction 0.02"),
    core("dielectric 4", "In3 to In4"),
    ply("dielectric 5", 0.187, [0.147, 0.223], "as dielectric 3 (In4 to In5)"),
    core("dielectric 6", "In5 copper sits on this core"),
    ply("dielectric 7", 0.200, [0.164, 0.236], "as dielectric 1")], {"f": "two RO4450F plies"})
r6 = build("R6", [
    core("dielectric 1", "core-cap: F.Cu / In1"),
    ply("dielectric 2", 0.183, [0.143, 0.219], "In1 to In2"),
    core("dielectric 3", "core In2 / In3: near plane of the In2 pairs"),
    ply("dielectric 4", 0.199, [0.163, 0.235], "In3 to In4: planes on both sides of the bondply (Rogers asks to be contacted)"),
    core("dielectric 5", "core In4 / In5"),
    ply("dielectric 6", 0.185, [0.147, 0.221], "In5 to In6"),
    core("dielectric 7", "core-cap: In6 / B.Cu")], {"f": "one RO4003C 0.203 mm core"})

GEO = {"note": "R4 pair geometry. NOT the routed geometry of any board before the R4 re-route.", "target_ohm": 90, "tolerance_pct": 10, "window_ohm": [81, 99],
       "outer": {"layers": ["F.Cu", "B.Cu"], "type": "edge-coupled masked microstrip over two RO4450F plies", "width_mm": 0.30, "gap_mm": 0.17, "h_mm": 0.200, "t_mm": 0.043, "mask_mm": 0.02, "zdiff_ohm": 89.2, "tpd_ps_per_mm": 5.298},
       "inner": {"layers": ["In2.Cu"], "type": "edge-coupled offset stripline: trace on the 0.203 mm core, two RO4450F plies to In3", "width_mm": 0.16, "gap_mm": 0.125, "near_mm": 0.187, "far_mm": 0.203, "t_mm": 0.018, "zdiff_ohm": 89.7, "tpd_ps_per_mm": 6.270},
       "solver": "candidate values: one solver (finite volume, 2 um mesh); three-solver check pending"}

def doc(rid, layers, name, rules, owed):
    J = {k: copy.deepcopy(R1[k]) for k in ("schema", "rows_sha256_definition", "material_family", "f_GHz")}
    J["copper_pin"] = "PR #4 head bbe288087c05197c31b8a8c768a96b4ca4c94fec (rows only; pairs still need the R4 re-route)"
    J["replaces"] = "8L Isola 370HR high-Tg FR-4 (noncompliant with the Rogers requirement; kept for comparison only)"
    J.update(id=rid, status="candidate", name=name, layers=layers, kicad_board_thickness_mm=None, geometry_90ohm=copy.deepcopy(GEO), rules=rules, fabricator_confirmation_owed=owed,
             kicad_stackup_property="8L Rogers RO4003C core + RO4450F bondply, construction %s, %%.3f mm (1.6 nom +/-10 %%%%), single lamination; WORKING, pressed thickness ASSUMED, fabricator confirmation owed" % rid,
             evidence_class="CALCULATED (2D quasi-static field solvers); VENDOR (Rogers published core thickness, Dk, Df); ASSUMED (pressed bondply thickness, finished copper, mask, etch); nothing built or measured; WORKING construction, no fabricator has confirmed it",
             status_scope="Row values lanes may bind to for design work. Construction WORKING: no fabricator has confirmed it. Not a release for any fabrication.")
    tot = round(sum(l["t_mm"] for l in layers), 3)
    J["thickness_mm"] = {"sum_copper_dielectric": round(tot - 0.04, 3), "sum_with_mask": tot, "target": 1.6, "tolerance_pct": 10, "window_mm": [1.44, 1.76]}
    J["kicad_board_thickness_mm"] = tot
    J["kicad_stackup_property"] = J["kicad_stackup_property"] % tot
    J["rows_sha256"] = rows_hash(J)
    return J

common = [{"id": "IN5", "text": "No differential pair copper on In5.Cu (about one opening from split power In4)."},
          {"id": "CU", "text": "Signal layers 0.5 oz only."},
          {"id": "PAIR", "text": "Pairs F.Cu/B.Cu 0.30 / 0.17 mm, In2.Cu 0.16 / 0.125 mm width / gap; keep 0.6 mm from pair edge to any same-layer copper; solder mask over pairs never absent (0.010 to 0.025 mm)."}]
owed = ["Pressed thickness of two RO4450F plies on this copper pattern, one press cycle", "Rogers technical-service review: more than six metal layers (PUB 92-005 p.2)",
        "Finished line width, outer copper and mask tolerances; layer registration; 0.20 mm drill in this thickness", "All only after export classification (EAR 9A515 / ITAR, unresolved, counsel owed); no vendor has been contacted"]
J4 = doc("R4", r4, "8L Rogers RO4003C core + RO4450F bondply, construction R4: foil-bonded outers, one press cycle, three 0.203 mm cores, two RO4450F plies in every bondply opening",
         common + [{"id": "R4-FOIL", "text": "Outer foil: CU4000 (rows carry it). CU4000 LoPro adds about 0.009 mm and raises the outer pairs; changing foil needs a re-solve."}], owed)
J6 = doc("R6", r6, "8L Rogers core-cap alternative R6: four 0.203 mm RO4003C cores, two RO4450F plies in In1-In2, In3-In4, In5-In6", common,
         owed + ["Bondply between two planes (In3 to In4): Rogers asks to be contacted"])
J4["alternative"] = {"id": "R6", "file": "STACKUP-ROGERS-R6.json", "rows_sha256": J6["rows_sha256"], "why": "same pair geometry; puts every pad and both outer pair layers on RO4003C core; offer to a fabricator"}
os.makedirs(out, exist_ok=True)
for n, J in (("STACKUP-ROGERS-R4.json", J4), ("STACKUP-ROGERS-R6.json", J6)):
    json.dump(J, open(os.path.join(out, n) + ".tmp", "w"), indent=1); os.replace(os.path.join(out, n) + ".tmp", os.path.join(out, n))
    print(n, J["rows_sha256"], J["thickness_mm"]["sum_with_mask"])
