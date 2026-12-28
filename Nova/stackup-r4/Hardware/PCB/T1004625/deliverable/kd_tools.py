#!/usr/bin/env python3
"""Helpers for make_deliverable.sh (T1004625 KiCad 10 deliverable). Standard library only.

Subcommands (each prints a report and exits non-zero on a failed check):
  tokens FILE...                       file-format tokens of KiCad files (TSV)
  fix-uuids ORIG_DIR RESAVED_DIR       reproducible ids in upgraded footprint files
  format-check ORIG_DIR RESAVED_DIR    which files are already KiCad-10 format (token equal to the
                                       token the running KiCad writes, and re-save byte-stable)
  libcheck PROJECT_DIR STOCK_FP_DIR MODEL_DIR   symbol / footprint / 3D-model resolution
  models BOARD                         list the distinct 3D model paths the board references
  stackup BOARD [--json STACKUP.json] --md OUT.md --csv OUT.csv   stackup table + thickness checks
  drawing BOARD OUT_BOARD --notes NOTES.txt --stackup-csv CSV --title-from SCH   fab-drawing copy
  gates ERC.json DRC.json              counts; non-zero exit unless every count is 0
  bomcheck BOM.csv KICAD_BOM.csv       generator BOM against the schematic's own BOM export
  manifest DIR OUT [--header K=V ...]  sha256 + size of every file under DIR (written last)
  zip DIR OUT.zip                      reproducible zip (sorted, fixed timestamps)
  compare MANIFEST_A MANIFEST_B        which files differ between two runs (determinism)
"""
import csv
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

NAME = "T1004625-Orin-Camera-Connection"
# Format tokens written by KiCad 9.0.x, for telling a KiCad 9 file from a KiCad 10 one.
# The KiCad 10 token is never hard-coded: it is read from a file re-saved by the running kicad-cli.
KICAD9_TOKENS = {"kicad_pcb": "20241229", "kicad_sch": "20250114", "kicad_sym": "20241209",
                 "kicad_mod": "20241229"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def head_tokens(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")[:4000]
    def one(rx):
        m = re.search(rx, text)
        return m.group(1) if m else ""
    return (one(r"\(version (\d+)\)"), one(r'\(generator "([^"]*)"\)'),
            one(r'\(generator_version "([^"]*)"\)'))


def kicad_files(root):
    root = Path(root)
    out = []
    for p in sorted(root.rglob("*")):
        if p.suffix in (".kicad_pcb", ".kicad_sch", ".kicad_sym", ".kicad_mod") and p.is_file():
            out.append(p)
    return out


def cmd_tokens(args):
    for f in args:
        v, g, gv = head_tokens(f)
        print(f"{f}\t{v}\t{g}\t{gv}")
    return 0


def cmd_format_check(args):
    orig, resaved = Path(args[0]), Path(args[1])
    bad = 0
    print("file\ttoken_in_tree\tgenerator_version_claimed\ttoken_written_by_running_kicad\t"
          "bytes_changed_by_resave\tverdict")
    for p in kicad_files(orig):
        rel = p.relative_to(orig)
        q = resaved / rel
        v, _g, gv = head_tokens(p)
        v2, _g2, _gv2 = head_tokens(q)
        same = p.read_bytes() == q.read_bytes()
        kind = p.suffix[1:]
        if v == v2 and same:
            verdict = "KICAD10-FORMAT (byte-identical after load + re-save)"
        elif v == v2:
            verdict = "KICAD10-TOKEN, re-save changes bytes (hand/generator formatting)"
            bad += 1
        elif v == KICAD9_TOKENS.get(kind):
            verdict = f"KICAD9-FORMAT (token {v} is the KiCad 9.0 {kind} format)"
            if gv.startswith("10"):
                verdict += '; generator_version says "%s": claim not backed by the format token' % gv
            bad += 1
        else:
            verdict = f"OLDER/OTHER-FORMAT (token {v}, running KiCad writes {v2})"
            bad += 1
        print(f"{rel}\t{v}\t{gv or '-'}\t{v2}\t{'no' if same else 'yes'}\t{verdict}")
    print(f"# files not already in the running KiCad's format: {bad}")
    return 0  # informational: the deliverable project is the re-saved copy


def cmd_fix_uuids(args):
    """Footprint files that had no ids before the upgrade get ids derived from file name + position."""
    import uuid
    orig, new = Path(args[0]), Path(args[1])
    for q in sorted(new.glob("*.pretty/*.kicad_mod")):
        o = orig / q.relative_to(new)
        if o.exists() and "(uuid " in o.read_text(encoding="utf-8"):
            continue  # ids already stored in the source footprint: keep them
        n = 0

        def sub(_m):
            nonlocal n
            n += 1
            return '(uuid "%s")' % uuid.uuid5(uuid.NAMESPACE_URL, f"t1004625/{q.name}/{n}")
        q.write_text(re.sub(r'\(uuid "[0-9a-f-]+"\)', sub, q.read_text(encoding="utf-8")), encoding="utf-8")
        print(f"fix-uuids: {q.name}: {n} ids made reproducible")
    return 0


# ---------------------------------------------------------------- s-expression helpers
def block(text, start):
    """Return the balanced (...) block starting at index start."""
    depth = 0
    in_str = False
    i = start
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced block")


def parse(text):
    """Tiny s-expression parser: lists of lists/strings."""
    tok = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', text)
    pos = 0

    def rd():
        nonlocal pos
        t = tok[pos]
        pos += 1
        if t == "(":
            lst = []
            while tok[pos] != ")":
                lst.append(rd())
            pos += 1
            return lst
        if t.startswith('"'):
            return t[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        return t
    return rd()


def read_stackup(board_path):
    text = Path(board_path).read_text(encoding="utf-8")
    i = text.index("(stackup")
    st = parse(block(text, i))
    layers = []
    extra = {}
    for item in st[1:]:
        if item[0] == "layer":
            d = {"name": item[1]}
            for kv in item[2:]:
                if isinstance(kv, list) and len(kv) >= 2:
                    d[kv[0]] = kv[1]
            layers.append(d)
        elif isinstance(item, list) and len(item) >= 2:
            extra[item[0]] = item[1]
    m = re.search(r"\(general\s*\(thickness ([0-9.]+)\)", text)
    general = float(m.group(1)) if m else None
    m = re.search(r'^\t\(property "STACKUP" "([^"]*)"', text, re.M)
    prop = m.group(1) if m else None
    return layers, extra, general, prop


def cmd_stackup(args):
    board = args[0]
    opt = dict(zip(args[1::2], args[2::2]))
    layers, extra, general, prop = read_stackup(board)
    rows = []
    cu = di = mask = 0.0
    n_cu = 0
    for L in layers:
        t = float(L["thickness"]) if "thickness" in L else None
        typ = L.get("type", "")
        if typ == "copper":
            cu += t
            n_cu += 1
        elif typ in ("core", "prepreg"):
            di += t
        elif "Mask" in typ and t is not None:
            mask += t
        rows.append([L["name"], typ, "" if t is None else f"{t:.3f}", L.get("material", ""),
                     L.get("epsilon_r", ""), L.get("loss_tangent", "")])
    total = cu + di + mask
    fails = []
    lines = ["# Stackup as stored in the board file (class TOOL: read from the .kicad_pcb)", "",
             f"Board: `{Path(board).name}` sha256 `{sha256(board)}`", "",
             "| # | Layer | Type | Thickness mm | Material | Dk | Df |", "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, 1):
        lines.append(f"| {n} | " + " | ".join(x if x else "-" for x in r) + " |")
    lines += ["",
              f"- Copper layers: {n_cu}",
              f"- Sum copper: {cu:.3f} mm; sum dielectric: {di:.3f} mm; sum solder mask: {mask:.3f} mm",
              f"- Sum copper + dielectric: {cu + di:.3f} mm",
              f"- Sum with solder mask (what KiCad calls board thickness): {total:.3f} mm",
              f"- `(general (thickness ...))` in the board: {general} mm",
              f"- Board property STACKUP: {prop}",
              f"- Copper finish: {extra.get('copper_finish', '-')}; dielectric constraints: "
              f"{extra.get('dielectric_constraints', '-')}"]
    if n_cu != 8:
        fails.append(f"copper layer count {n_cu} != 8")
    js = opt.get("--json")
    ref = json.loads(Path(js).read_text()) if js and Path(js).exists() else None
    target = float((ref or {}).get("thickness_mm", {}).get("target", 1.6))
    tol_pct = float((ref or {}).get("thickness_mm", {}).get("tolerance_pct", 10))
    lo, hi = target * (1 - tol_pct / 100), target * (1 + tol_pct / 100)
    dev = total - target
    thick_note = (f"stored stackup sums to {total:.3f} mm with solder mask ({cu + di:.3f} mm copper + dielectric): "
                  f"{dev:+.3f} mm ({dev / target * 100:+.2f} %) from the {target:g} mm nominal, inside the "
                  f"+-{tol_pct:g} % thickness tolerance ({lo:.2f}..{hi:.2f} mm)"
                  + ("" if abs(dev) <= 0.005 else f"; it is NOT arithmetically {target:g} mm"))
    lines.append(f"- Thickness against requirement: {thick_note}")
    if not lo <= total <= hi:
        fails.append(f"sum with mask {total:.3f} mm is outside {target:g} mm +-{tol_pct:g} % ({lo:.2f}..{hi:.2f} mm)")
    if general is None or abs(general - total) > 1e-6:
        fails.append(f"(general (thickness)) {general} != stackup sum with mask {total:.3f}")
    if ref is not None:
        lines += ["", f"## Comparison with {Path(js).name} (status: {ref.get('status')}; name: {ref.get('name')})", ""]
        want = {L["name"]: L for L in ref.get("layers", [])}
        have = {L["name"]: L for L in layers}
        cmp_rows = 0
        for name, w in want.items():
            h = have.get(name)
            if h is None:
                fails.append(f"{name}: in STACKUP.json, missing from board")
                continue
            cmp_rows += 1
            for jk, bk in (("t_mm", "thickness"), ("er", "epsilon_r"), ("df", "loss_tangent")):
                if jk in w and bk in h and abs(float(w[jk]) - float(h[bk])) > 1e-6:
                    fails.append(f"{name}: {bk} board {h[bk]} != STACKUP.json {w[jk]}")
                elif jk in w and bk not in h and w.get("type") != "copper" and jk == "t_mm":
                    fails.append(f"{name}: board has no {bk}, STACKUP.json has {w[jk]}")
            if "material" in w and h.get("material") and w["material"] != h["material"]:
                fails.append(f"{name}: material board '{h.get('material')}' != STACKUP.json '{w['material']}'")
        tm = ref.get("thickness_mm", {})
        if "sum_with_mask" in tm and abs(float(tm["sum_with_mask"]) - total) > 1e-6:
            fails.append(f"sum with mask board {total:.3f} != STACKUP.json {tm['sum_with_mask']}")
        if "kicad_board_thickness_mm" in ref and abs(float(ref["kicad_board_thickness_mm"]) - total) > 1e-6:
            fails.append(f"board thickness {total:.3f} != STACKUP.json kicad_board_thickness_mm {ref['kicad_board_thickness_mm']}")
        if ref.get("kicad_stackup_property") and prop != ref["kicad_stackup_property"]:
            fails.append(f"STACKUP property board '{prop}' != STACKUP.json '{ref['kicad_stackup_property']}'")
        solved = ref.get("board_sha256_solved_against")
        lines.append(f"- Layers compared: {cmp_rows}; STACKUP.json solved against board sha256 `{solved}`")
        g = ref.get("geometry_90ohm", {})
        for k in ("outer", "inner"):
            if k in g:
                x = g[k]
                lines.append(f"- 90-ohm geometry {k} ({', '.join(x.get('layers', []))}): width "
                             f"{x.get('width_mm')} mm, gap {x.get('gap_mm')} mm, cross-section solves to "
                             f"{x.get('zdiff_ohm')} ohm differential ({ref.get('evidence_class', 'CALCULATED')})")
    elif js:
        lines += ["", f"## Comparison with STACKUP.json: UNMEASURED ({js} not found)"]
    lines += ["", "## Checks", ""]
    lines += [f"- FAIL: {f}" for f in fails] or ["- PASS: 8 copper layers; " + thick_note + "; (general (thickness)) equals the stackup sum"
                                                 + ("; board stackup equals STACKUP.json" if js and Path(js).exists() else "")]
    Path(opt["--md"]).write_text("\n".join(lines) + "\n")
    with open(opt["--csv"], "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["layer", "type", "thickness_mm", "material", "dk", "df"])
        w.writerows(rows)
        w.writerow(["TOTAL copper+dielectric", "", f"{cu + di:.3f}", "", "", ""])
        w.writerow(["TOTAL with solder mask", "", f"{total:.3f}", "", "", ""])
    print("\n".join(lines[-(len(fails) or 1) - 1:]))
    return 1 if fails else 0


# ---------------------------------------------------------------- libraries and 3D models
def lib_table(path):
    out = {}
    if Path(path).exists():
        for m in re.finditer(r'\(lib\s*\(name "([^"]+)"\)\s*\(type "([^"]+)"\)\s*\(uri "([^"]+)"\)',
                             Path(path).read_text()):
            out[m.group(1)] = (m.group(2), m.group(3))
    return out


def cmd_models(args):
    text = Path(args[0]).read_text(encoding="utf-8")
    for m in sorted(set(re.findall(r'\(model "([^"]+)"', text))):
        print(m)
    return 0


def cmd_libcheck(args):
    proj, stock_fp, model_dir = Path(args[0]), Path(args[1]), Path(args[2])
    sch = (proj / f"{NAME}.kicad_sch").read_text(encoding="utf-8")
    pcb = (proj / f"{NAME}.kicad_pcb").read_text(encoding="utf-8")
    sym_t = lib_table(proj / "sym-lib-table")
    fp_t = lib_table(proj / "fp-lib-table")
    fails = []
    print("## Library tables (project)")
    for kind, t in (("symbol", sym_t), ("footprint", fp_t)):
        for n, (typ, uri) in t.items():
            p = Path(uri.replace("${KIPRJMOD}", str(proj)))
            ok = p.exists()
            absolute = not uri.startswith("${KIPRJMOD}")
            print(f"- {kind} lib `{n}` -> `{uri}` : {'present' if ok else 'MISSING'}"
                  f"{' (NOT project-relative)' if absolute else ''}")
            if not ok or absolute:
                fails.append(f"{kind} lib {n}: {uri}")
    # symbols
    used = sorted(set(re.findall(r'\(lib_id "([^"]+)"', sch)))
    print(f"\n## Schematic symbols: {len(used)} distinct lib_id, {sch.count('(lib_id "')} instances")
    libsyms = {}
    for n, (_typ, uri) in sym_t.items():
        p = Path(uri.replace("${KIPRJMOD}", str(proj)))
        if p.exists():
            libsyms[n] = set(re.findall(r'^\s*\(symbol "([^"]+)"', p.read_text(encoding="utf-8"), re.M))
    cached = set(re.findall(r'\(symbol "([^":]+:[^"]+)"', sch))
    stock_sym = []
    for lid in used:
        lib, _, name = lid.partition(":")
        if lib in libsyms:
            if name not in libsyms[lib]:
                fails.append(f"symbol {lid} not in project library")
                print(f"- MISSING in project lib: {lid}")
        else:
            stock_sym.append(lid)
        if lid not in cached:
            fails.append(f"symbol {lid} not cached in the schematic (lib_symbols)")
    print(f"- resolved from project library `{', '.join(libsyms)}`: {len(used) - len(stock_sym)}")
    print(f"- from non-project (global/stock) symbol libraries: {len(stock_sym)} {stock_sym}")
    print(f"- every used symbol is also embedded in the schematic's lib_symbols cache: "
          f"{'yes' if all(u in cached for u in used) else 'NO'}")
    # footprints
    fps = re.findall(r'^\t\(footprint "([^"]+)"', pcb, re.M)
    cnt = {}
    for f in fps:
        cnt[f] = cnt.get(f, 0) + 1
    print(f"\n## Board footprints: {len(cnt)} distinct, {len(fps)} instances "
          "(every footprint is stored in full inside the .kicad_pcb; libraries are needed only to re-sync)")
    stock = {}
    for fid in sorted(cnt):
        lib, _, name = fid.partition(":")
        if lib in fp_t:
            p = Path(fp_t[lib][1].replace("${KIPRJMOD}", str(proj))) / f"{name}.kicad_mod"
            where = "project"
        else:
            p = stock_fp / f"{lib}.pretty" / f"{name}.kicad_mod"
            where = "stock KiCad 10"
            stock.setdefault(lib, []).append(name)
        ok = p.exists()
        print(f"- {fid} x{cnt[fid]} : {where} : {'present' if ok else 'MISSING'}")
        if not ok:
            fails.append(f"footprint {fid} not found in {where} library")
    print("\n## Dependence on stock KiCad 10 libraries (not project-local)")
    for lib in sorted(stock):
        print(f"- footprint library `{lib}` ({len(stock[lib])} footprints: {', '.join(sorted(stock[lib]))})")
    unused = []
    for n, (_t, uri) in fp_t.items():
        d = Path(uri.replace("${KIPRJMOD}", str(proj)))
        for q in sorted(d.glob("*.kicad_mod")):
            if f"{n}:{q.stem}" not in cnt:
                unused.append(f"{n}:{q.stem}")
    print(f"\n- project-library footprints not used on the board: {unused or 'none'}")
    # 3D models
    print("\n## 3D models")
    fp_blocks = [m.start() for m in re.finditer(r'^\t\(footprint "', pcb, re.M)] + [len(pcb)]
    no_model = {}
    models = {}
    for a, b in zip(fp_blocks, fp_blocks[1:]):
        chunk = pcb[a:b]
        fid = re.match(r'\t\(footprint "([^"]+)"', chunk).group(1)
        ms = re.findall(r'\(model "([^"]+)"', chunk)
        if not ms:
            no_model[fid] = no_model.get(fid, 0) + 1
        for m in ms:
            models[m] = models.get(m, 0) + 1
    missing = 0
    for m in sorted(models):
        var = re.match(r"\$\{([A-Z0-9_]+)\}", m)
        p = Path(m.replace("${KICAD10_3DMODEL_DIR}", str(model_dir)).replace("${KIPRJMOD}", str(proj)))
        ok = p.exists()
        missing += 0 if ok else 1
        kind = ("stock KiCad 10 3D library" if var and var.group(1) == "KICAD10_3DMODEL_DIR" else
                "project" if var and var.group(1) == "KIPRJMOD" else "ABSOLUTE/OTHER PATH")
        if kind.startswith("ABS"):
            fails.append(f"3D model path not portable: {m}")
        print(f"- {m} x{models[m]} : {kind} : {'present in ' + str(model_dir) if ok else 'NOT PRESENT here'}")
    print(f"\n- distinct models referenced: {len(models)}; not present in this environment: {missing}")
    print(f"- footprints with NO 3D model assigned ({sum(no_model.values())} instances): "
          + "; ".join(f"{k} x{v}" for k, v in sorted(no_model.items())))
    # absolute paths
    print("\n## Absolute paths")
    hits = []
    for p in [proj / f"{NAME}.kicad_pcb", proj / f"{NAME}.kicad_sch", proj / f"{NAME}.kicad_pro",
              proj / "sym-lib-table", proj / "fp-lib-table"] + sorted(proj.glob("*.kicad_sym")) + \
            sorted(proj.glob("*.pretty/*.kicad_mod")):
        if p.exists():
            for m in re.finditer(r'"(/home/|/Users/|/tmp/|/root/|/mnt/|/Volumes/|[A-Za-z]:\\\\)[^"]*"',
                                 p.read_text(encoding="utf-8", errors="replace")):
                hits.append(f"{p.name}: {m.group(0)[:100]}")
    print(f"- absolute path strings found: {len(hits)} {hits[:10]}")
    fails += [f"absolute path {h}" for h in hits]
    print("\n## Result")
    for f in fails:
        print(f"- FAIL: {f}")
    if not fails:
        print("- PASS: every symbol and footprint resolves; lib tables are project-relative; no absolute paths")
    return 1 if fails else 0


# ---------------------------------------------------------------- fab drawing copy
def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def gr_text(n, s, x, y, size=1.6, layer="Dwgs.User", bold=False):
    uid = "d0000000-0000-4000-8000-%012x" % n
    th = size * (0.2 if bold else 0.12)
    return (f'\t(gr_text "{esc(s)}"\n\t\t(at {x:.3f} {y:.3f} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{uid}")\n'
            f'\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness {th:.3f})\n'
            f'\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t)\n')


def cmd_drawing(args):
    """Copy of the board with fab notes + stackup table on Dwgs.User and a title block. The copy is
    for plotting the drawing only: the design board is never changed by this command."""
    src, dst = args[0], args[1]
    opt = dict(zip(args[2::2], args[3::2]))
    text = Path(src).read_text(encoding="utf-8")
    notes = Path(opt["--notes"]).read_text().rstrip("\n").split("\n")
    rows = list(csv.reader(open(opt["--stackup-csv"])))
    sch = Path(opt["--title-from"]).read_text(encoding="utf-8")[:6000]
    tb = {}
    for k in ("title", "date", "rev", "company"):
        m = re.search(r'\(%s "([^"]*)"\)' % k, sch)
        tb[k] = m.group(1) if m else ""
    m = re.search(r'\(comment 1 "([^"]*)"\)', sch)
    tb["c1"] = m.group(1) if m else ""
    x0 = float(opt.get("--x", 160))
    items = []
    n = 1
    y = 2.0
    items.append(gr_text(n, "FABRICATION DRAWING - NOT RELEASED FOR FABRICATION", x0, y, 2.4, bold=True)); n += 1
    y += 5
    for line in notes:
        items.append(gr_text(n, line, x0, y, 1.5)); n += 1
        y += 2.7
    y += 3
    items.append(gr_text(n, "LAYER STACKUP (from the board file)", x0, y, 2.0, bold=True)); n += 1
    y += 4.5
    cols = [0, 46, 72, 98, 138, 152]
    for r in rows:
        for c, cell in zip(cols, r):
            if cell:
                items.append(gr_text(n, cell, x0 + c, y, 1.4)); n += 1
        y += 2.6
    title = ('\t(title_block\n\t\t(title "%s")\n\t\t(date "%s")\n\t\t(rev "%s")\n\t\t(company "%s")\n'
             '\t\t(comment 1 "%s")\n\t\t(comment 2 "Fab drawing generated by deliverable/make_deliverable.sh")\n\t)\n'
             % (esc(tb["title"]), esc(tb["date"]), esc(tb["rev"]), esc(tb["company"]), esc(tb["c1"])))
    if "(title_block" in text[:5000]:
        title = ""
    text, k = re.subn(r'^\t\(paper "[^"]*"\)\n', '\t(paper "A3")\n' + title, text, count=1, flags=re.M)
    if k != 1:
        print("FAIL: no (paper ...) line found")
        return 1
    end = text.rstrip().rfind("\n\t(embedded_fonts")
    if end < 0:
        end = text.rstrip().rfind(")")
    text = text[:end] + "\n" + "".join(items).rstrip("\n") + text[end:]
    Path(dst).write_text(text, encoding="utf-8")
    print(f"drawing copy: {dst}: {n - 1} text items, title block rev '{tb['rev']}'")
    return 0


# ---------------------------------------------------------------- gates
def cmd_gates(args):
    erc = json.loads(Path(args[0]).read_text())
    drc = json.loads(Path(args[1]).read_text())
    ev = [v for s in erc.get("sheets", []) for v in s.get("violations", [])]
    counts = {
        "ERC violations": len(ev),
        "DRC violations": len(drc.get("violations", [])),
        "DRC unconnected items": len(drc.get("unconnected_items", [])),
        "Schematic parity issues": len(drc.get("schematic_parity", [])),
    }
    excl = sum(1 for v in ev if v.get("excluded")) + sum(
        1 for k in ("violations", "unconnected_items", "schematic_parity") for v in drc.get(k, []) if v.get("excluded"))
    print(f"KiCad version (ERC report): {erc.get('kicad_version')}; (DRC report): {drc.get('kicad_version')}")
    for k, v in counts.items():
        print(f"{k}: {v}")
    print(f"Excluded (waived) items in the reports: {excl}")
    print(f"Severities included: ERC {erc.get('included_severities')}, DRC {drc.get('included_severities')}")
    print("ERC checks set to ignore: " + ", ".join(i.get("key", "?") for i in erc.get("ignored_checks", [])))
    print("DRC checks set to ignore: " + ", ".join(i.get("key", "?") for i in drc.get("ignored_checks", [])))
    bad = sum(counts.values()) + excl
    print("GATES: " + ("PASS (all 0, 0 exclusions)" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 2


def cmd_bomcheck(args):
    gen = list(csv.DictReader(open(args[0], newline="")))
    kic = list(csv.DictReader(open(args[1], newline="")))
    gen_refs = {}
    for r in gen:
        if r.get("section") == "board":
            for ref in r["refs"].split():
                gen_refs[ref] = r
    sch_refs = {r["Reference"]: r for r in kic if not r["Reference"].startswith("#")}
    only_sch = sorted(set(sch_refs) - set(gen_refs))
    only_gen = sorted(set(gen_refs) - set(sch_refs))
    not_purchased = [r for r in only_sch if sch_refs[r].get("Footprint", "").split(":")[0] in
                     ("TestPoint", "MountingHole", "Fiducial")]
    unexplained = [r for r in only_sch if r not in not_purchased]
    val_diff = [r for r in gen_refs if r in sch_refs and sch_refs[r]["Value"] not in gen_refs[r]["value"].split(" / ")]  # generator joins grouped values with " / "
    no_mpn = [r for r in gen if r.get("section") == "board" and not r.get("mpn")]
    print(f"generator BOM: {len(gen)} lines, board section {sum(1 for r in gen if r.get('section') == 'board')} "
          f"lines / {len(gen_refs)} parts")
    print(f"schematic (kicad-cli sch export bom): {len(sch_refs)} parts")
    print(f"in schematic, not purchased (test points / mounting holes): {len(not_purchased)}")
    print(f"in schematic but missing from generator BOM (unexplained): {len(unexplained)} {unexplained[:20]}")
    print(f"in generator BOM but not in schematic: {len(only_gen)} {only_gen[:20]}")
    print(f"value differs between the two: {len(val_diff)} {val_diff[:20]}")
    print(f"board BOM lines without an MPN: {len(no_mpn)} {[r['refs'][:40] for r in no_mpn]}")
    bad = len(unexplained) + len(only_gen) + len(val_diff)
    print("BOMCHECK: " + ("PASS (generator BOM agrees with the schematic)" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 2


# ---------------------------------------------------------------- manifest / zip / compare
def cmd_manifest(args):
    root, out = Path(args[0]), Path(args[1])
    hdr = [a for a in args[2:] if a != "--header"]
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.resolve() != out.resolve())
    total = 0
    lines = ["# T1004625 KiCad 10 deliverable manifest: sha256, size in bytes, path (relative to this file)"]
    lines += [f"# {h}" for h in hdr]
    body = []
    for p in files:
        size = p.stat().st_size
        total += size
        body.append(f"{sha256(p)}\t{size}\t{p.relative_to(root).as_posix()}")
    lines.append(f"# files: {len(files)}; total bytes: {total}")
    out.write_text("\n".join(lines + body) + "\n")
    print(f"manifest: {len(files)} files, {total} bytes -> {out}")
    return 0


def cmd_zip(args):
    root, out = Path(args[0]), Path(args[1])
    files = sorted(p for p in root.rglob("*") if p.is_file())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            zi = zipfile.ZipInfo(f"{root.name}/{p.relative_to(root).as_posix()}", date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes(), compresslevel=9)
    print(f"{sha256(out)}  {out.name}  ({out.stat().st_size} bytes, {len(files)} files)")
    return 0


def read_manifest(p):
    d = {}
    for line in Path(p).read_text().splitlines():
        if line and not line.startswith("#"):
            h, s, name = line.split("\t")
            d[name] = (h, s)
    return d


def cmd_compare(args):
    a, b = read_manifest(args[0]), read_manifest(args[1])
    same = sorted(n for n in a if n in b and a[n] == b[n])
    diff = sorted(n for n in a if n in b and a[n] != b[n])
    only = sorted(set(a) ^ set(b))
    print(f"identical in both runs: {len(same)} files")
    print(f"different between runs: {len(diff)} files")
    for n in diff:
        print(f"  DIFFERS {n} ({a[n][1]} vs {b[n][1]} bytes)")
    for n in only:
        print(f"  ONLY-IN-ONE {n}")
    return 0


CMDS = {"tokens": cmd_tokens, "fix-uuids": cmd_fix_uuids, "format-check": cmd_format_check, "libcheck": cmd_libcheck,
        "models": cmd_models, "stackup": cmd_stackup, "drawing": cmd_drawing, "gates": cmd_gates,
        "bomcheck": cmd_bomcheck, "manifest": cmd_manifest, "zip": cmd_zip, "compare": cmd_compare}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__)
        sys.exit(64)
    sys.exit(CMDS[sys.argv[1]](sys.argv[2:]))
