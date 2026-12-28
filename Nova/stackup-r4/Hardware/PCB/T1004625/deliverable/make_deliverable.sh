#!/usr/bin/env bash
# T1004625 KiCad 10 deliverable: one command regenerates everything from the board + schematic.
#
#   deliverable/make_deliverable.sh [OUT_DIR]        (default OUT_DIR: deliverable/package)
#
# Run it in a KiCad 10.0.x environment (docker image kicad/kicad:10.0; python3 present). It never
# edits the design files: everything is done on a scratch copy. It FAILS CLOSED: if ERC, DRC,
# unconnected or schematic parity is not 0, if the stackup check fails, or if any export fails, no
# MANIFEST and no zip are written and the exit code is non-zero.
#
# Environment (all optional):
#   KICAD10_3DMODEL_DIR  directory of the stock KiCad 10 3D models. If unset, the models the board
#                        references are fetched into a cache from the KiCad library repository
#                        (FETCH_3D=0 turns that off: the STEP then has the board and no parts).
#   STACKUP_JSON         stackup definition to compare the board against
#                        (default: ../stackup/STACKUP.json if it exists).
#   KEEP_WORK=1          keep the scratch directory.
#
# The outputs are design data only. Nothing here makes the board ready to fabricate: see
# FAB-READINESS-GAPS.md. Export classification (EAR 9A515 / ITAR) is unresolved: no file leaves
# the project for a fabricator, assembler or any outside service before counsel settles it.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(dirname "$HERE")"
P=T1004625-Orin-Camera-Connection
OUT="${1:-$HERE/package}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac
PKG=T1004625-kicad10-deliverable
T="$HERE/kd_tools.py"
export LC_ALL=C TZ=UTC

say() { printf '\n=== %s\n' "$*"; }
die() { echo "FAIL: $*" >&2; exit 1; }

KV="$(kicad-cli version 2>/dev/null || true)"
case "$KV" in 10.0.*) ;; *) die "needs kicad-cli 10.0.x, found '${KV:-none}'" ;; esac

W="$(mktemp -d)"
[ "${KEEP_WORK:-0}" = 1 ] || trap 'rm -rf "$W"' EXIT
S="$W/$PKG"                      # staging: moved to OUT only when everything passed
mkdir -p "$S"/{kicad10-project,gates,gerbers,drill,netlist,ipc2581,odb,assembly,docs,3d,checks}
LOG="$S/checks/build-log.txt"
GIT_HEAD="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
BOARD_SHA="$(sha256sum "$SRC/$P.kicad_pcb" | cut -d' ' -f1)"
SCH_SHA="$(sha256sum "$SRC/$P.kicad_sch" | cut -d' ' -f1)"
{ echo "kicad-cli $KV"; echo "git HEAD $GIT_HEAD"; echo "board sha256 $BOARD_SHA"; echo "schematic sha256 (in tree) $SCH_SHA"; } | tee "$LOG"
run() { echo "+ $*" >> "$LOG"; "$@" >> "$LOG" 2>&1 || die "command failed: $* (see log tail below)$(printf '\n'; tail -n 15 "$LOG")"; }

# ---------------------------------------------------------------- 0. the tree itself (fail closed)
say "0. Tree checks: KiCad 10 format of every in-tree KiCad file, scripted board steps applied"
python3 "$HERE/tree_tools.py" format-check "$SRC" > "$S/checks/tree-format-check.tsv" \
  || { cat "$S/checks/tree-format-check.tsv"; die "a KiCad file in the tree is not in the running KiCad's format (regenerate: deliverable/regen_tree.sh --write; footprints: tree_tools.py fp-pin)"; }
tail -n 1 "$S/checks/tree-format-check.tsv"
python3 "$HERE/tree_tools.py" title-block "$SRC/$P.kicad_pcb" --check | tee -a "$LOG" \
  || die "board title block missing or different: run deliverable/tree_tools.py title-block on the board"
if [ -f "$SRC/stackup/apply_stackup.py" ]; then
  ( cd "$SRC" && python3 stackup/apply_stackup.py --check ) >> "$LOG" 2>&1 \
    || die "stackup/apply_stackup.py --check says the board stackup is not the one in stackup/STACKUP.json"
  echo "stackup: apply_stackup.py --check passes (board carries stackup/STACKUP.json)" | tee -a "$LOG"
fi

python3 "$HERE/in5_rule.py" "$SRC/$P.kicad_pcb" "$SRC/$P.kicad_pro" > "$S/checks/in5-rule.txt" \
  || { cat "$S/checks/in5-rule.txt"; die "stackup rule R1-IN5 (no differential pair copper on In5.Cu) not met"; }
python3 "$HERE/in5_rule.py" --selftest "$SRC/$P.kicad_pcb" "$SRC/$P.kicad_pro" >> "$S/checks/in5-rule.txt" \
  || die "in5_rule.py selftest did not fire"
tail -n 2 "$S/checks/in5-rule.txt"

# ---------------------------------------------------------------- 1. project copy, KiCad 10 re-save
say "1. Project copy and KiCad $KV load + re-save"
mkdir -p "$W/orig" "$W/src"
for f in "$P.kicad_pcb" "$P.kicad_sch" "$P.kicad_pro" sym-lib-table fp-lib-table; do
  [ -f "$SRC/$f" ] || die "missing project file $f"
  cp "$SRC/$f" "$W/orig/"
done
cp "$SRC"/*.kicad_sym "$W/orig/"
cp -r "$SRC"/*.pretty "$W/orig/"
[ -f "$SRC/$P.kicad_dru" ] && cp "$SRC/$P.kicad_dru" "$W/orig/"
cp -r "$W/orig/." "$S/kicad10-project/"
(
  cd "$S/kicad10-project"
  run kicad-cli pcb upgrade --force "$P.kicad_pcb"
  run kicad-cli sch upgrade --force "$P.kicad_sch"
  for s in *.kicad_sym; do run kicad-cli sym upgrade --force "$s"; done
  for d in *.pretty; do run kicad-cli fp upgrade --force "$d"; done
  rm -f ./*.kicad_prl ./*-bak ./*.bak ./*.lck fp-info-cache
)
# KiCad gives the items of an old-format footprint fresh random ids on upgrade; make them reproducible.
python3 "$T" fix-uuids "$W/orig" "$S/kicad10-project" >> "$LOG"
python3 "$T" format-check "$W/orig" "$S/kicad10-project" | tee "$S/checks/format-check.tsv"
# The re-saved project must itself be stable: a second re-save changes nothing.
cp -r "$S/kicad10-project" "$W/second"
(
  cd "$W/second"
  run kicad-cli pcb upgrade --force "$P.kicad_pcb"
  run kicad-cli sch upgrade --force "$P.kicad_sch"
  for s in *.kicad_sym; do run kicad-cli sym upgrade --force "$s"; done
  for d in *.pretty; do run kicad-cli fp upgrade --force "$d"; done
  rm -f ./*.kicad_prl
)
if diff -r "$S/kicad10-project" "$W/second" > "$W/second.diff"; then
  echo "re-save stability: second load + re-save in KiCad $KV changes 0 bytes" | tee -a "$S/checks/format-check.tsv"
else
  cat "$W/second.diff" | head -20; die "KiCad-10 project copy is not stable under re-save"
fi
cmp -s "$W/orig/$P.kicad_pcb" "$S/kicad10-project/$P.kicad_pcb" \
  && echo "board file: re-save is byte-identical to the design board ($BOARD_SHA)" | tee -a "$S/checks/format-check.tsv" \
  || echo "board file: re-save CHANGED bytes: the board in kicad10-project/ is the re-saved one" | tee -a "$S/checks/format-check.tsv"
# The schematic re-save must not change the design: same netlist before and after.
run kicad-cli sch export netlist --format kicadsexpr -o "$W/net-orig.net" "$W/orig/$P.kicad_sch"
run kicad-cli sch export netlist --format kicadsexpr -o "$S/netlist/$P.net" "$S/kicad10-project/$P.kicad_sch"
rm -f "$W/orig"/*.kicad_prl "$S/kicad10-project"/*.kicad_prl
sed -i -E "s#\\(source \"[^\"]*/($P\\.kicad_sch)\"\\)#(source \"\\1\")#" "$W/net-orig.net" "$S/netlist/$P.net"   # no scratch path in the netlist
strip_net() { grep -v -E '^\s*\((date|source|tool) ' "$1" | sed -E 's/\(tstamps? [^)]*\)//g'; }
if diff <(strip_net "$W/net-orig.net") <(strip_net "$S/netlist/$P.net") > "$W/net.diff"; then
  echo "schematic re-save: netlist identical before and after (dates and source path ignored)" | tee -a "$S/checks/format-check.tsv"
else
  head -20 "$W/net.diff"; die "schematic re-save changed the netlist"
fi
PRJ="$S/kicad10-project"

# ---------------------------------------------------------------- 2. libraries, 3D models, paths
say "2. Libraries, 3D models, absolute paths"
STOCK_FP="${KICAD10_FOOTPRINT_DIR:-/usr/share/kicad/footprints}"
if [ -z "${KICAD10_3DMODEL_DIR:-}" ] || [ ! -d "${KICAD10_3DMODEL_DIR:-/nonexistent}" ]; then
  CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/t1004625-3dmodels"
  mkdir -p "$CACHE"
  export KICAD10_3DMODEL_DIR="$CACHE"
  if [ "${FETCH_3D:-1}" = 1 ]; then
    python3 - "$PRJ/$P.kicad_pcb" "$CACHE" "$KV" > "$S/checks/3d-models-fetched.tsv" <<'PY' || true
import hashlib, re, sys, urllib.request
from pathlib import Path
board, cache, kv = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
models = sorted(set(re.findall(r'\(model "\$\{KICAD10_3DMODEL_DIR\}/([^"]+)"', Path(board).read_text())))
print("model\tsource_ref\tsha256\tbytes\tstate")
for m in models:
    dst = cache / m
    state, ref = "cached", "-"
    if not dst.exists():
        errs = []
        for ref in (kv, "10.0.0", "master"):
            url = f"https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/{ref}/{m}"
            try:
                data = urllib.request.urlopen(url, timeout=60).read()
            except Exception as e:
                errs.append(f"{ref}: {getattr(e, 'code', type(e).__name__)}")
                state = ("NOT IN THE STOCK KiCad 3D LIBRARY (" if all(x.endswith("404") for x in errs)
                         else "MISSING, fetch failed (") + ", ".join(errs) + ")"
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            (dst.parent / (dst.name + ".ref")).write_text(ref)
            state = "fetched"
            break
    if dst.exists():
        r = dst.parent / (dst.name + ".ref")
        ref = r.read_text() if r.exists() else ref
        b = dst.read_bytes()
        print(f"{m}\t{ref}\t{hashlib.sha256(b).hexdigest()}\t{len(b)}\t{state}")
    else:
        print(f"{m}\t-\t-\t-\t{state}")
PY
    sed -i 's/\tfetched$/\tpresent/; s/\tcached$/\tpresent/' "$S/checks/3d-models-fetched.tsv"
  fi
fi
python3 "$T" libcheck "$PRJ" "$STOCK_FP" "$KICAD10_3DMODEL_DIR" > "$S/checks/library-check.md" \
  || { tail -n 20 "$S/checks/library-check.md"; die "library check failed"; }
sed -i "s#$KICAD10_3DMODEL_DIR#\${KICAD10_3DMODEL_DIR}#g; s#$PRJ#\${KIPRJMOD}#g" "$S/checks/library-check.md"
tail -n 2 "$S/checks/library-check.md"

# ---------------------------------------------------------------- 3. gates (fail closed)
say "3. Rule checks on the KiCad-10 project copy (zones refilled; nothing loosened)"
cp "$PRJ/$P.kicad_pcb" "$W/before-refill.kicad_pcb"
set +e
kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$S/gates/erc.json" "$PRJ/$P.kicad_sch" >> "$LOG" 2>&1; ERC_RC=$?
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --save-board --exit-code-violations \
  --format json -o "$S/gates/drc.json" "$PRJ/$P.kicad_pcb" >> "$LOG" 2>&1; DRC_RC=$?
set -e
kicad-cli sch erc --severity-all --format report -o "$S/gates/erc.rpt" "$PRJ/$P.kicad_sch" >> "$LOG" 2>&1 || true
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --format report -o "$S/gates/drc.rpt" "$PRJ/$P.kicad_pcb" >> "$LOG" 2>&1 || true
rm -f "$PRJ"/*.kicad_prl
if cmp -s "$W/before-refill.kicad_pcb" "$PRJ/$P.kicad_pcb"; then
  echo "zone fill: refill + save in KiCad $KV changed 0 bytes: the stored copper fills are current" | tee "$S/gates/zone-fill.txt"
else
  echo "zone fill: refill CHANGED the board ($(diff "$W/before-refill.kicad_pcb" "$PRJ/$P.kicad_pcb" | grep -c '^[<>]') lines): the stored fills were stale; outputs below use the refilled copy, which is the geometry the rule check saw" | tee "$S/gates/zone-fill.txt"
fi
{ echo "ERC exit code $ERC_RC; DRC exit code $DRC_RC"; python3 "$T" gates "$S/gates/erc.json" "$S/gates/drc.json"; } | tee "$S/gates/GATES.txt" \
  || true
grep -q '^GATES: PASS' "$S/gates/GATES.txt" || die "rule checks are not all 0: no deliverable written"
[ "$ERC_RC" = 0 ] && [ "$DRC_RC" = 0 ] || die "ERC/DRC exit code non-zero"
{ echo "project rule sources (hashes, so a relaxed rule shows):"
  ( cd "$PRJ" && sha256sum "$P.kicad_pro" $(ls *.kicad_dru 2>/dev/null) )
  python3 - "$PRJ/$P.kicad_pro" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
ds = d["board"]["design_settings"]
print("board rule_severities overrides:", json.dumps(ds.get("rule_severities")))
print("board drc_exclusions:", json.dumps(ds.get("drc_exclusions")))
print("erc rule_severities overrides:", json.dumps(d.get("erc", {}).get("rule_severities")))
print("erc_exclusions:", json.dumps(d.get("erc", {}).get("erc_exclusions")))
print("board constraints:", json.dumps(ds.get("rules"), sort_keys=True))
print("net classes:", "; ".join(f"{c['name']}: track {c['track_width']} clearance {c['clearance']} "
      f"dp {c['diff_pair_width']}/{c['diff_pair_gap']} via {c['via_diameter']}/{c['via_drill']}"
      for c in d["net_settings"]["classes"]))
print("netclass patterns:", len(d["net_settings"].get("netclass_patterns") or []))
print("text variables:", json.dumps(d.get("text_variables")))
PY
  echo "custom rule file (.kicad_dru): $(ls "$PRJ"/*.kicad_dru 2>/dev/null | wc -l) file(s)"
} > "$S/gates/rules.txt"

# ---------------------------------------------------------------- 4. stackup
say "4. Stackup table and thickness check"
SJ="${STACKUP_JSON:-$SRC/stackup/STACKUP.json}"
python3 "$T" stackup "$PRJ/$P.kicad_pcb" --json "$SJ" --md "$S/docs/STACKUP-TABLE.md" --csv "$S/docs/stackup-table.csv" \
  || die "stackup check failed (see docs/STACKUP-TABLE.md in the scratch dir: $(tail -n 5 "$S/docs/STACKUP-TABLE.md"))"
[ -f "$SJ" ] && cp "$SJ" "$S/docs/STACKUP.json"
python3 - "$S/docs/STACKUP.json" "$S/docs/STACKUP-TABLE.md" "$BOARD_SHA" <<'PY'
import json, sys
jp, mp, sha = sys.argv[1:4]
d = json.load(open(jp)); was = d.get("board_sha256_solved_against")
if was and was != sha:
    note = ("The stackup rows were solved against board sha256 %s. This package is board sha256 %s. The rows are "
            "carried unchanged (the stackup check above passes on this board); no field solve was repeated." % (was, sha))
    d["package_board_sha256"], d["package_board_note"] = sha, note
    json.dump(d, open(jp, "w"), indent=1)
    open(mp, "a").write("\n## Which board this table belongs to\n\n" + note + "\n")
PY
if grep -q '"rows_sha256": "37776ac2' "$SJ"; then
  { printf '\n## Review findings on construction R1\n\n```\n'; cat "$HERE/R1-AUDIT-NOTES.txt"; printf '```\n'; } >> "$S/docs/STACKUP-TABLE.md"
elif grep -q '"id": "R4"' "$SJ"; then
  ROWS8="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["rows_sha256"][:8])' "$SJ")"
  grep -q "rows $ROWS8" "$HERE/R4-AUDIT-NOTES.txt" 2>/dev/null \
    || die "deliverable/R4-AUDIT-NOTES.txt is missing or not for rows $ROWS8: run deliverable/r4_docs.py (tools/r4_apply.sh does)"
  [ -f "$SRC/r4-widen-report.json" ] && [ -f "$SRC/stackup/pair-ladder.json" ] || die "R4 board without r4-widen-report.json / stackup/pair-ladder.json"
  python3 - "$SRC/r4-apply.json" "$BOARD_SHA" <<'PY' || die "r4-apply.json is not for this board: run tools/r4_apply.sh"
import json, sys
sys.exit(0 if json.load(open(sys.argv[1]))["board_after_sha256"] == sys.argv[2] else 1)
PY
  { printf '\n## Review notes on construction R4\n\n```\n'; cat "$HERE/R4-AUDIT-NOTES.txt"; printf '```\n'; } >> "$S/docs/STACKUP-TABLE.md"
elif grep -q '"id": "R4B"' "$SJ"; then
  [ -f "$SRC/sim/openems/rogers-R4/z-centre/R4B.md" ] || die "construction R4B without its notes (sim/openems/rogers-R4/z-centre/R4B.md)"
  { printf '\n## Notes on construction R4B (two press cycles, blind vias from the top layer to In2)\n\n```\n'; cat "$SRC/sim/openems/rogers-R4/z-centre/R4B.md"; printf '```\n'; } >> "$S/docs/STACKUP-TABLE.md"
elif grep -q 'RO4003C' "$SJ"; then
  die "stackup rows changed: no review-notes file for these rows (deliverable/R1-AUDIT-NOTES.txt, deliverable/R4-AUDIT-NOTES.txt)"
fi
# Material requirement: the owner requires Rogers RO4003C + RO4450F. Any other stackup gets the banner on the
# stackup table and the fab notes (and so on the fab drawing). Fail closed: the banner is dropped only when the
# board's own STACKUP property names both Rogers materials.
BANNER=""
if ! grep -E '^\s*\(property "STACKUP" "[^"]*RO4003C[^"]*RO4450F' "$PRJ/$P.kicad_pcb" > /dev/null; then
  BANNER="$(cat "$HERE/NONCOMPLIANT-BANNER.txt")"
  { printf '> **%s**\n\n' "$BANNER"; cat "$S/docs/STACKUP-TABLE.md"; } > "$W/st.md" && mv "$W/st.md" "$S/docs/STACKUP-TABLE.md"
  cp "$HERE/NONCOMPLIANT-BANNER.txt" "$S/NONCOMPLIANT-BANNER.txt"
  say "   stackup is not the required Rogers RO4003C + RO4450F: NONCOMPLIANT / COMPARISON-ONLY banner written"
fi

# ---------------------------------------------------------------- 5. fabrication outputs
say "5. Gerbers, drill, netlists, IPC-2581, ODB++"
CU=F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu
run kicad-cli pcb export gerbers -o "$S/gerbers/" --layers "$CU,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts" \
  --precision 6 --subtract-soldermask "$PRJ/$P.kicad_pcb"
ls "$S/gerbers"/*.gbrjob > /dev/null 2>&1 || die "no Gerber job file was written"
[ "$(ls "$S/gerbers" | grep -v -c gbrjob)" = 15 ] || die "expected 15 Gerber layers, got: $(ls "$S/gerbers")"
run kicad-cli pcb export drill -o "$S/drill/" --format excellon --excellon-units mm --excellon-zeros-format decimal \
  --excellon-separate-th --drill-origin absolute --generate-map --map-format pdf \
  --generate-report --report-path "$S/drill/$P-drill-report.txt" "$PRJ/$P.kicad_pcb"
ls "$S/drill"/*PTH.drl > /dev/null || die "no PTH drill file"
run kicad-cli pcb export ipcd356 -o "$S/netlist/$P.d356" "$PRJ/$P.kicad_pcb"
run kicad-cli pcb export ipc2581 -o "$S/ipc2581/$P-ipc2581c.xml" --version C --units mm --precision 6 \
  --bom-col-mfg-pn MPN "$PRJ/$P.kicad_pcb"
run kicad-cli pcb export odb -o "$S/odb/$P-odb.zip" --compression zip --units mm "$PRJ/$P.kicad_pcb"
run kicad-cli pcb export stats --format report -o "$S/docs/board-statistics.txt" "$PRJ/$P.kicad_pcb"

say "6. Assembly: pick-and-place and BOM (single source: generate_bom.py)"
for side in front back; do
  run kicad-cli pcb export pos --format csv --units mm --side $side --exclude-dnp -o "$S/assembly/$P-pos-$side.csv" "$PRJ/$P.kicad_pcb"
done
run kicad-cli pcb export pos --format csv --units mm --side both -o "$S/assembly/$P-pos-all-including-dnp.csv" "$PRJ/$P.kicad_pcb"
# The BOM comes from the repo's one generator, run on a scratch copy of its inputs.
mkdir -p "$W/bom"
for f in generate_bom.py "$P.kicad_sch" "$P.kicad_pcb" harness.json bom-mpn.csv bom-stock.csv bom-datasheets.csv; do cp "$SRC/$f" "$W/bom/"; done
( cd "$W/bom" && python3 generate_bom.py ) > "$S/assembly/bom-generator-log.txt" 2>&1 || die "generate_bom.py failed: $(tail -n 5 "$S/assembly/bom-generator-log.txt")"
cp "$W/bom/bom.csv" "$S/assembly/bom.csv"
if cmp -s "$W/bom/bom.csv" "$SRC/bom.csv"; then
  echo "in-tree bom.csv: CURRENT (equal to the generator output; generate_bom.py --check would pass)" | tee -a "$S/assembly/bom-generator-log.txt"
else
  echo "in-tree bom.csv: STALE ($(diff "$W/bom/bom.csv" "$SRC/bom.csv" | grep -c '^[<>]') differing lines against the generator output; generate_bom.py --check fails). The bom.csv in this package is the generator output." | tee -a "$S/assembly/bom-generator-log.txt"
fi
run kicad-cli sch export bom -o "$S/assembly/bom-schematic-raw.csv" --fields 'Reference,Value,Footprint,MPN,${DNP}' \
  --labels 'Reference,Value,Footprint,MPN,DNP' --ref-range-delimiter '' "$PRJ/$P.kicad_sch"
rm -f "$PRJ"/*.kicad_prl
python3 "$T" bomcheck "$S/assembly/bom.csv" "$S/assembly/bom-schematic-raw.csv" | tee -a "$S/assembly/bom-generator-log.txt"
grep -q '^BOMCHECK: PASS' "$S/assembly/bom-generator-log.txt" || die "generator BOM disagrees with the schematic"

say "7. Drawings: schematic PDF, fab drawing with stackup table, layer and assembly plots"
run kicad-cli sch export pdf -o "$S/docs/$P-schematic.pdf" "$PRJ/$P.kicad_sch"
rm -f "$PRJ"/*.kicad_prl
python3 - "$PRJ/$P.kicad_pro" "$S/docs/STACKUP-TABLE.md" "$BOARD_SHA" "$GIT_HEAD" "$KV" "$BANNER" "$SJ" "$SRC" > "$S/docs/FAB-NOTES.txt" <<'PY'
import json, re, sys, textwrap
pro, md, sha, head, kv, banner = sys.argv[1:7]
r = json.load(open(pro))["board"]["design_settings"]["rules"]
t = open(md).read()
g = lambda rx: (re.search(rx, t) or [None, "?"])[1]
sj = json.load(open(sys.argv[7]))
src = sys.argv[8]
r4 = []
b4 = sj.get("id") == "R4B"
nblind = len(re.findall(r"^\t\(via blind", open(pro[:-len(".kicad_pro")] + ".kicad_pcb").read(), re.M))
if sj.get("id") in ("R4", "R4B"):
    lad = json.load(open(src + "/stackup/pair-ladder.json")); wr = json.load(open(src + "/r4-widen-report.json"))
    gg, th = sj["geometry_90ohm"], sj["thickness_mm"]
    L = {l["name"]: l for l in sj["layers"]}
    rg = lambda r: "%g/%g mm %s ohm" % (r["width_mm"], r["gap_mm"], r["zdiff_ohm"])
    o, i = lad["outer"]["rungs"], lad["inner"]["rungs"]
    pc = lambda k: "%.1f %%" % (100.0 * wr[k] / wr["coupled_mm"])
    if b4: co, ci = dict(all_worst=gg["outer"]["all_worst"], all_worst_verdict="FAIL"), dict(all_worst=gg["inner"]["all_worst"])
    else: co, ci = gg["outer"]["corners_ohm"]["published"], gg["inner"]["corners_ohm"]["published"]
    r4 = [
 "   MATERIAL IS A REQUIREMENT: Rogers RO4003C cores and Rogers RO4450F bondply only. No FR-4, no hybrid,",
 "   no equivalent substitution. A change of core thickness, ply count or press sequence needs written",
 "   approval of the design owner and a re-solve of the 90 ohm geometry.",
 "3a. Construction R4: one press cycle, RO4003C cores %s mm, two RO4450F plies in each of the" % " / ".join("%.3f" % l["t_mm"] for l in sj["layers"] if l["type"] == "core"),
 "   four bondply openings. Pressed bondply thickness over etched copper is the designer's ESTIMATE; the fabricator states it.",
 "   PROPOSED (not agreed): pressed dielectric F-In1 and In6-B %.3f +/-0.015 mm; In2-In3 %.3f +/-0.015 mm." % (L["dielectric 1"]["t_mm"], L["dielectric 3"]["t_mm"]),
 "3b. Rogers RO4400 bondply fabrication guidelines apply (press cycle, storage and shelf life, bake before",
 "   reflow). NOT agreed with any fabricator. No differential pair copper on In5.Cu (stackup rule IN5).",
 "3c. WORKING construction, not confirmed by any fabricator. Rogers technical-service review is owed before",
 "   release (more than six metal layers; Rogers PUB 92-005). Outer foil: Rogers CU4000, as the stackup rows carry",
 "   it (CU4000 LoPro is not chosen: about +0.009 mm per outer side). A foil change needs a re-solve.",
 "3d. Finished thickness all-worst %s..%s mm against 1.44..1.76 mm: %s. Signal layers 0.5 oz only." % (th["all_worst_mm"][0], th["all_worst_mm"][1], th["all_worst_verdict"]),
 "   All outer pads sit on RO4450F bondply: judge connector retention; full solder fill of the J1-J8 shell slots and J9-J11 pins.",
 "   90 ohm target geometry, nominal: outer %s, inner %s ohm. Published-tolerance all-worst corner: outer %s..%s," % (gg["outer"]["zdiff_ohm"], gg["inner"]["zdiff_ohm"], co["all_worst"][0], co["all_worst"][1]),
 "   inner %s..%s ohm: %s against 81..99 ohm." % (ci["all_worst"][0], ci["all_worst"][1], co["all_worst_verdict"]),
 "3e. OPEN OWNER DECISION: via aspect %.1f against 7 in ECSS-Q-ST-70-12C (reference only). Solder mask and" % (th["sum_with_mask"] / 0.20),
 "   legend ink not selected; mask over pair conductors 0.010..0.025 mm, never absent (PROPOSED).",
    ]
    imp = [
 "4. Controlled impedance: 90 ohm +/-10 % differential on F.Cu, In2.Cu and B.Cu (classes USB3_SS_90R, USB2_HS_90R),",
 "   TDR on coupon. PROPOSED finished line width %.3f +/-0.010 mm outer, %.3f +/-0.008 mm inner; finished outer copper" % (o[0]["width_mm"], i[0]["width_mm"]),
 "   0.038..0.048 mm; the fabricator may adjust pair width by up to +/-0.020 mm to centre the coupon and must report it.",
 "   Tolerances NOT agreed with any fabricator. Coupon is not on this board outline.",
 "4a. NOT ALL PAIR COPPER IS AT THE TARGET GEOMETRY. Of %.0f mm coupled pair length: %s target, %s compact," % (wr["coupled_mm"], pc("wide_mm"), pc("compact_mm")),
 "   %s at the routed neck; %.0f mm more is uncoupled fan-out at pads and vias. Solved nominal (2D, CALCULATED):" % (pc("neck_mm"), wr["fan_mm"]),
    ] + textwrap.wrap("outer " + "; ".join("%s %s" % (r["role"], rg(r)) for r in o) + ". Inner " + "; ".join("%s %s" % (r["role"], rg(r)) for r in i)
                      + ". Tolerance corners of the compact and neck geometries: UNMEASURED. Per-pair lengths: r4-widen-report.json (in checks/).", 104, initial_indent="   ", subsequent_indent="   ")
if b4:
    k = next(n for n, x in enumerate(r4) if x.startswith("3a. Construction R4: one press cycle"))
    r4[k:k + 1] = [
 "3a. Construction R4B: TWO press cycles (sequence in docs/STACKUP.json, press_sequence), RO4003C cores %s mm," % " / ".join("%.3f" % l["t_mm"] for l in sj["layers"] if l["type"] == "core"),
 "   two RO4450F plies in each of the",
    ]
    r4.insert(k + 3, "   Second press cycle, blind-hole plating, fill and cap are ASSUMED: no fabricator has been asked.")
    co = dict(all_worst=gg["outer"]["all_worst"], all_worst_verdict="FAIL" if gg["outer"]["all_worst"][0] < 81 or gg["outer"]["all_worst"][1] > 99 else "PASS")
    imp = [
 "4. Controlled impedance: 90 ohm +/-10 % differential on F.Cu, In2.Cu and B.Cu (classes USB3_SS_90R, USB2_HS_90R),",
 "   TDR on coupon. Target geometry on R4B (2D, CALCULATED): F.Cu %g / %g mm = %s ohm; In2.Cu %g / %g mm = %s ohm;" % (gg["outer"]["width_mm"], gg["outer"]["gap_mm"], gg["outer"]["zdiff_ohm"], gg["inner"]["width_mm"], gg["inner"]["gap_mm"], gg["inner"]["zdiff_ohm"]),
 "   B.Cu keeps 0.3 / 0.17 mm. Tolerances NOT agreed with any fabricator. Coupon is not on this board outline.",
 "4a. NOT ALL PAIR COPPER IS AT THE TARGET GEOMETRY: the share per class is in the geometry pre-check of this board",
 "   (audit/ in the design directory). Tolerance corners: root-sum-square outer %s..%s, inner %s..%s ohm; all-worst FAIL (line 3d)." % (gg["outer"]["rss"][0], gg["outer"]["rss"][1], gg["inner"]["rss"][0], gg["inner"]["rss"][1]),
    ]
rogers = r4 or [
 "   MATERIAL IS A REQUIREMENT: Rogers RO4003C cores and Rogers RO4450F bondply only. No FR-4, no hybrid,",
 "   no equivalent substitution. A change of core thickness, ply count or press sequence needs written",
 "   approval of the design owner and a re-solve of the 90 ohm geometry.",
 "3a. One press cycle, foil-bonded outers, RO4003C cores 0.305 / 0.406 / 0.305 mm, four single RO4450F",
 "   plies. Pressed bondply thickness over etched copper is the designer's ESTIMATE; the fabricator states it.",
 "3b. Rogers RO4400 bondply fabrication guidelines apply (press cycle, storage and shelf life, bake before",
 "   reflow). NOT agreed with any fabricator. No differential pair copper on In5.Cu (rule R1-IN5).",
 "3c. WORKING construction, not confirmed by any fabricator. Rogers technical-service review is owed before",
 "   release (more than six metal layers, single bondply plies at about 750 psi; Rogers PUB 92-005). Outer foil: Rogers CU4000",
 "   or CU4000 LoPro, NOT chosen (+0.009 mm per outer side). Outgassing data for RO4450F is vendor only.",
 "3d. RO4450F ply 0.102 +/-0.018 mm: openings over copper inner 0.064..0.104, outer 0.081..0.117 mm; finished",
 "   all-worst 1.374..1.816 mm, outside 1.44..1.76 mm at both ends. Inner copper 0.5 oz ONLY.",
 "   All outer pads sit on RO4450F bondply (peel 0.70 N/mm, RO4003C 1.05 N/mm): judge connector retention.",
 "   90 ohm nominal passes (86.5 outer / 90.8 inner); tolerance corners FAIL 81..99 ohm.",
 "3e. OPEN OWNER DECISION: fails ECSS-Q-ST-70-12C (reference) two-ply, 0.100 mm and via aspect <=7.",
 "   Solder mask and legend ink not selected.",
]
notes = (textwrap.wrap(banner, 100) if banner else []) + [
 "STATUS: design data only. NOT released for fabrication. Nothing has been built or measured.",
 "EXPORT CONTROL: classification (EAR 9A515 / ITAR) is UNRESOLVED. Do not send these files to any",
 "  fabricator, assembler or outside service until counsel has classified the design.",
 f"1. Board: T1004625 Orin Camera Connection, 8 copper layers, 150 x 140 mm outline on Edge.Cuts.",
 f"2. Finished thickness 1.6 mm nominal +-10 % (stored stackup sums to {g(r'what KiCad calls board thickness.: ([0-9.]+) mm')} mm incl. solder mask).",
 "   Pressed thicknesses and the stackup itself are NOT confirmed by any fabricator.",
]  + textwrap.wrap(f"3. Stackup: {g(r'Board property STACKUP: (.*)')}. Table at right.", 108, subsequent_indent="   ") + (rogers if "RO4003C" in sj.get("material_family", "") else [
 "   Materials per table; equivalents only with written approval of the design owner."]) + [
] + (imp if r4 else [
 "4. Controlled impedance: 90 ohm differential on the USB pairs (classes USB3_SS_90R, USB2_HS_90R).",
 "   Geometry and solver values: stackup/ and docs/STACKUP-TABLE.md. Tolerance NOT yet agreed.",
 "   Impedance coupon and TDR report required; coupon is not on this board outline.",
]) + [
 f"5. Copper finish: {g(r'Copper finish: ([^;]*);')}. Solder mask both sides, vias tented. Silkscreen both sides.",
 f"6. Design rules used: min track {r['min_track_width']} mm, min clearance {r['min_clearance']} mm, min via",
 f"   diameter {r['min_via_diameter']} mm, min drill {r['min_through_hole_diameter']} mm, annular {r['min_via_annular_width']} mm, hole-to-hole",
 f"   {r['min_hole_to_hole']} mm, copper to edge {r['min_copper_edge_clearance']} mm. These are advanced-capability values:",
 "   a fabricator DFM review has NOT been done.",
 ("7. Vias: through vias and %d blind vias from F.Cu to In2.Cu (drill %s mm, depth %s mm). No buried or micro vias." % (nblind, sj["blind_vias"]["drill_mm"], sj["blind_vias"]["depth_mm"])
  if nblind else "7. All vias are through vias (no blind, buried or micro vias). No back-drilling is specified."),
] + (["   No back-drilling is specified."] if nblind else []) + [
] + ([
 "7a. Rule checks in gates/ are with 4 ERC and 5 DRC check types switched off (gates/GATES.txt).",
] + (["   With all nine switched on, this board also gave ERC 0 / DRC 0 / unconnected 0 / parity 0."]
     if any(json.load(open(q)).get("board_sha256") == sha for q in __import__("glob").glob(src + "/audit/*/allon.json")) else
     ["   The count with all types on was NOT re-run on this board."])
 if r4 else [
 "7a. Rule checks 0/0/0/0 are with 4 ERC and 5 DRC check types switched off (gates/GATES.txt). With all on:",
 "   ERC 0; DRC 23 (21 track_not_centered_on_via, 2 footprint_type_mismatch).",
]) + [
 "8. IPC class, bow/twist, cleanliness, marking, test (IPC-D-356 netlist supplied), panel: NOT decided.",
 "9. Operating target 0..+125 C (floor 0 C per owner) is NOT met by all parts; see FAB-READINESS-GAPS.md.",
 f"Source: board sha256 {sha[:16]}..., git {head[:12]}, KiCad {kv}.",
]
print("\n".join(notes))
PY
python3 "$T" drawing "$PRJ/$P.kicad_pcb" "$W/$P-fabdrawing.kicad_pcb" --notes "$S/docs/FAB-NOTES.txt" \
  --stackup-csv "$S/docs/stackup-table.csv" --title-from "$PRJ/$P.kicad_sch" --x 162 >> "$LOG"
cp "$PRJ/$P.kicad_pro" "$W/$P-fabdrawing.kicad_pro"
# The board sits at the page origin; shift the drawing copy inside the A3 frame (pcbnew Python API).
python3 - "$W/$P-fabdrawing.kicad_pcb" >> "$LOG" 2>&1 <<'PY' || echo "note: could not shift the drawing copy inside the frame (pcbnew Python API unavailable); the drawing is plotted at the page origin" | tee -a "$LOG"
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
b.Move(pcbnew.VECTOR2I(pcbnew.FromMM(20), pcbnew.FromMM(22)))
pcbnew.SaveBoard(sys.argv[1], b)
print("drawing copy shifted by (20, 22) mm")
PY
run kicad-cli pcb export pdf -o "$S/docs/$P-fab-drawing.pdf" --layers Edge.Cuts,Dwgs.User,Cmts.User,F.Fab \
  --include-border-title --drill-shape-opt 2 --mode-single --black-and-white "$W/$P-fabdrawing.kicad_pcb"
run kicad-cli pcb export pdf -o "$S/docs/$P-layers.pdf" --layers "$CU,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS" \
  --common-layers Edge.Cuts --mode-multipage --black-and-white "$PRJ/$P.kicad_pcb"
run kicad-cli pcb export pdf -o "$S/docs/$P-assembly-front.pdf" --layers F.Fab,F.SilkS,Edge.Cuts --mode-single --black-and-white "$PRJ/$P.kicad_pcb"
run kicad-cli pcb export pdf -o "$S/docs/$P-assembly-back.pdf" --layers B.Fab,B.SilkS,Edge.Cuts --mirror --mode-single --black-and-white "$PRJ/$P.kicad_pcb"
rm -f "$PRJ"/*.kicad_prl "$W"/*.kicad_prl

say "8. STEP"
run kicad-cli pcb export step -o "$S/3d/$P.step" --force --subst-models --no-dnp "$PRJ/$P.kicad_pcb"
grep -i -E 'warning|could not|not found|error' "$LOG" | sort | uniq -c | sort -rn | head -40 > "$S/checks/export-warnings.txt" || true
rm -f "$PRJ"/*.kicad_prl "$PRJ"/fp-info-cache

# ---------------------------------------------------------------- 9. docs, manifest (last), zip
say "9. README, manifest (written last), zip"
for f in README.md FAB-READINESS-GAPS.md PR-PACKET.md BOARD-HASH-MAP.md; do [ -f "$HERE/$f" ] && cp "$HERE/$f" "$S/"; done
cp "$HERE/make_deliverable.sh" "$HERE/kd_tools.py" "$HERE/tree_tools.py" "$HERE/regen_tree.sh" "$HERE/in5_rule.py" "$HERE/copper_unchanged.py" "$HERE/checks/copper-unchanged.txt" "$HERE/R1-AUDIT-NOTES.txt" "$HERE/routing-old-vs-new.svg" "$HERE/board-change-old-vs-new.svg" "$HERE/change_picture.py" "$HERE/../tools/routefix_si.py" "$HERE/../tools/refill_zones.py" "$HERE/../tools/r4_envelope.py" "$HERE/../tools/r4_keepouts.py" "$S/checks/"
for f in "$HERE/R4-AUDIT-NOTES.txt" "$HERE/r4_docs.py" "$SRC/tools/r4_apply.sh" "$SRC/tools/r4_ladder.py" "$SRC/tools/r4_widen.py" "$SRC/tools/r4_tune.py" \
         "$SRC/tools/r4_netclasses.py" "$SRC/r4-apply.json" "$SRC/r4-widen-report.json" "$SRC/r4-tune-report.json" "$SRC/stackup/pair-ladder.json" "$SRC/skew-report.md"; do
  if grep -q '"id": "R4"' "$SJ" && [ -f "$f" ]; then cp "$f" "$S/checks/"; fi
done
[ -d "$HERE/conversion-evidence" ] && cp -r "$HERE/conversion-evidence" "$S/checks/conversion-evidence"
[ -f "$HERE/title-block-old-vs-new.svg" ] && cp "$HERE/title-block-old-vs-new.svg" "$S/docs/"
[ -d "$HERE/contract" ] && cp -r "$HERE/contract" "$S/checks/contract-old-vs-new"
# contract check of the routed board against the stackup contract (pure Python, board geometry only)
cp "$HERE/contract_check.py" "$S/checks/"
python3 "$HERE/contract_check.py" "$PRJ/$P.kicad_pcb" --json "$S/checks/contract-check.json" > "$S/docs/CONTRACT-CHECK.md" \
  || die "contract_check.py failed"
find "$S" -type f -empty -name '*.txt' -path '*/checks/*' -delete
python3 "$T" manifest "$S" "$S/MANIFEST.tsv" --header "kicad-cli $KV" --header "git HEAD $GIT_HEAD" \
  --header "design board sha256 $BOARD_SHA" --header "design schematic sha256 (in tree; format per checks/tree-format-check.tsv) $SCH_SHA" \
  --header "NOT released for fabrication; export classification unresolved"
# second manifest in plain sha256sum format, written after everything else (MANIFEST.tsv included):
#   cd <package> && sha256sum -c MANIFEST.sha256
( cd "$S" && find . -type f ! -name MANIFEST.sha256 | sed 's#^\./##' | sort | xargs -d '\n' sha256sum > MANIFEST.sha256 )
( cd "$S" && sha256sum -c --quiet MANIFEST.sha256 ) || die "MANIFEST.sha256 does not verify"
mkdir -p "$(dirname "$OUT")"
rm -rf "$OUT" "$OUT.zip" "$OUT.zip.sha256"
cp -r "$S" "$OUT"
# the zip's top-level folder is the output directory's name
python3 "$T" zip "$OUT" "$OUT.zip" | tee "$OUT.zip.sha256"
echo
echo "DELIVERABLE WRITTEN: $OUT ($(grep -c -v '^#' "$OUT/MANIFEST.tsv") files) and $OUT.zip"
echo "Gates: $(grep '^GATES' "$OUT/gates/GATES.txt"). Not released for fabrication: see FAB-READINESS-GAPS.md."
