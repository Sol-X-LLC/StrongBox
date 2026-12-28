#!/usr/bin/env python3
"""tree_tools.py - keep the T1004625 design tree itself in KiCad 10 format, reproducibly.

  tree_tools.py fp-pin SRC.pretty DST.pretty     (needs KiCad 10 pcbnew) one-time conversion of a
        footprint library that has no stored ids (KiCad 9 text) into KiCad 10 format with PINNED ids
  tree_tools.py fp-replay SRC.pretty DST.pretty  (pure Python) the copy generate_kicad.py loads
  tree_tools.py title-block BOARD [--check]      (pure Python) idempotent board title block
  tree_tools.py same-except-title OLD NEW        (pure Python) exit 0 only if the boards are byte-identical
        outside the title block (proof that a title-block step changed no copper and no stackup)
  tree_tools.py verify-zip PACKAGE.zip           (pure Python) every file against the manifest in the zip
  tree_tools.py format-check DIR                 (needs kicad-cli 10.0.x) exit 1 unless every KiCad
        file in DIR (deliverable/ excluded) is already in the running KiCad's format AND stable

Why footprint ids are pinned. generate_kicad.py replays routes.json into a board whose ids come from
KiCad's seeded id generator (KIID). A footprint file with no stored ids takes one id per item from that
generator, in the order KiCad creates the items. KiCad 10 stores ids in the footprint file, and a
footprint loaded with stored ids takes a different number of ids from the generator, which shifts every
later id on the board (measured: 177,648 differing lines). So the KiCad 10 footprints in the tree carry
ids that encode each item's position in the original creation order (uuid5 of "t1004625/<file>/<rank>"),
and the generator loads an id-free copy with the items put back in that order (fp-replay). Result: the
tree holds only KiCad 10 format files and the board still replays byte for byte.
A footprint edited in KiCad gets fresh random ids for new items: fp-replay puts those last and says so;
the byte-for-byte replay then needs the board to be regenerated and re-proved.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path

SEED = 1004625                      # generate_kicad.py: pcbnew.KIID.SeedGenerator(1004625)
UUID_RE = re.compile(r'\(uuid "([0-9a-f-]{36})"\)')
STEM = "T1004625-Orin-Camera-Connection"

TITLE = {                           # matches the schematic title block (generate_kicad.py): same rev, date,
    # company; the schematic's one-line title is split so it fits the title box of the board sheet
    "title": "T1004625 Orin Camera Connection",
    "date": "2026-12-25",
    "rev": "B-PRELIM",
    "company": "StrongBox / Lunar Lander GNC",
    "comment 1": "PRELIMINARY - NOT FOR FABRICATION",
    "comment 2": "dual CYUSB3314-88LTXS USB 3 hub",
    "comment 3": "NOT fabrication-ready. See Notes.md.",
}


def pinned(fname, rank):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"t1004625/{fname}/{rank}"))


# ------------------------------------------------------------------ footprints
def cmd_fp_pin(args):
    import pcbnew
    src, dst = Path(args[0]), Path(args[1])
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.kicad_mod")):
        if UUID_RE.search(f.read_text(encoding="utf-8")):
            if f.resolve() != (dst / f.name).resolve():
                shutil.copy(f, dst / f.name)
            print(f"fp-pin: {f.name}: already has stored ids, kept")
            continue
        pcbnew.KIID.SeedGenerator(SEED)
        fp = pcbnew.FootprintLoad(str(src), f.stem)
        assert fp, f
        tmp = tempfile.mkdtemp()
        lib = os.path.join(tmp, "pin.pretty")
        os.makedirs(lib)
        pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(lib, fp)
        text = (Path(lib) / f.name).read_text(encoding="utf-8")
        ids = UUID_RE.findall(text)
        pcbnew.KIID.SeedGenerator(SEED)
        seq = {pcbnew.KIID().AsString(): i for i in range(20 * len(ids) + 200)}
        missing = [u for u in ids if u not in seq]
        if missing or len(set(ids)) != len(ids):
            raise SystemExit(f"fp-pin: {f.name}: {len(missing)} ids are not from the seeded sequence; cannot pin")
        rank = {u: k for k, u in enumerate(sorted(ids, key=seq.get))}
        text = UUID_RE.sub(lambda m: '(uuid "%s")' % pinned(f.name, rank[m.group(1)]), text)
        (dst / f.name).write_text(text, encoding="utf-8")
        shutil.rmtree(tmp)
        print(f"fp-pin: {f.name}: {len(ids)} ids pinned to creation order")
    return 0


def split_children(text):
    """KiCad 10 pretty-printed footprint -> (head line, [top-level child blocks], tail)."""
    lines = text.split("\n")
    head, kids, cur = lines[0], [], None
    for ln in lines[1:]:
        if ln.startswith("\t(") :
            cur = [ln]; kids.append(cur)
        elif ln.startswith("\t") and cur is not None:
            cur.append(ln)
        else:
            cur = None
            if ln.strip() not in (")", ""):
                raise SystemExit("fp-replay: unexpected line in footprint file: %r" % ln[:60])
    return head, ["\n".join(k) for k in kids]


def replay_text(fname, text):
    head, kids = split_children(text)
    n = len(UUID_RE.findall(text))
    rank = {pinned(fname, k): k for k in range(n)}
    slots, items, foreign = [], [], 0
    for i, k in enumerate(kids):
        ids = UUID_RE.findall(k)
        if not ids:
            continue
        if len(ids) != 1:
            raise SystemExit(f"fp-replay: {fname}: an item carries {len(ids)} ids; pinning assumes 1")
        r = rank.get(ids[0])
        if r is None:
            foreign += 1; r = n + i
        slots.append(i); items.append((r, k))
    for i, (_r, k) in zip(slots, sorted(items, key=lambda t: t[0])):
        kids[i] = re.sub(r'\n\t*\(uuid "[0-9a-f-]{36}"\)', "", k)
    return head + "\n" + "\n".join(kids) + "\n)\n", foreign


def make_replay(src, dst):
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    msgs = []
    for f in sorted(src.glob("*.kicad_mod")):
        out, foreign = replay_text(f.name, f.read_text(encoding="utf-8"))
        (dst / f.name).write_text(out, encoding="utf-8")
        if foreign:
            msgs.append(f"{f.name}: {foreign} item(s) with ids that are not pinned (footprint edited in KiCad): "
                        "board replay is no longer byte-for-byte for this footprint")
    return msgs


def cmd_fp_replay(args):
    for m in make_replay(args[0], args[1]):
        print("fp-replay: WARNING " + m)
    return 0


# ------------------------------------------------------------------ board title block
def span(s, start):
    d, i, instr = 0, start, False
    while i < len(s):
        c = s[i]
        if instr:
            if c == "\\": i += 1
            elif c == '"': instr = False
        elif c == '"': instr = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return start, i + 1
        i += 1
    raise SystemExit("unbalanced s-expression")


def title_block_text():
    q = lambda v: '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    rows = ["\t(title_block"]
    for k, v in TITLE.items():
        rows.append(f"\t\t({k} {q(v)})")
    rows.append("\t)")
    return "\n".join(rows) + "\n"


def cmd_title_block(args):
    """Insert or replace (title_block ...) after (paper ...). Text transform: nothing else is touched."""
    check = "--check" in args
    path = Path([a for a in args if not a.startswith("--")][0])
    s = path.read_bytes().decode("utf-8")
    before = hashlib.sha256(s.encode()).hexdigest()
    want = title_block_text()
    m = re.search(r"^\t\(title_block\b", s, re.M)
    if m:
        a, b = span(s, m.start() + 1)
        new = s[:m.start()] + want + s[b:].lstrip("\n")
    else:
        p = re.search(r'^\t\(paper [^\n]*\)\n', s, re.M)
        if not p:
            raise SystemExit("title-block: no (paper ...) line in the board header")
        new = s[:p.end()] + want + s[p.end():]
    after = hashlib.sha256(new.encode()).hexdigest()
    if new == s:
        print(f"title-block: unchanged {path.name} {before}")
        return 0
    if check:
        print(f"title-block: WOULD CHANGE {path.name} {before} -> {after}")
        return 1
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(new.encode("utf-8"))
    os.replace(tmp, path)
    print(f"title-block: wrote {path.name} {before} -> {after}")
    return 0


# ------------------------------------------------------------------ tree format check (fails closed)
def cmd_format_check(args):
    root = Path(args[0]).resolve()
    kv = subprocess.run(["kicad-cli", "version"], capture_output=True, text=True).stdout.strip()
    if not kv.startswith("10.0."):
        print(f"format-check: needs kicad-cli 10.0.x, found '{kv or 'none'}'"); return 2
    every = [p for p in sorted(root.rglob("*"))
             if p.suffix in (".kicad_pcb", ".kicad_sch", ".kicad_sym", ".kicad_mod") and p.is_file()]
    # the project = the KiCad files beside the .kicad_pro and its library folder; other folders hold other boards
    files = [p for p in every if len(p.relative_to(root).parts) == 1
             or (len(p.relative_to(root).parts) == 2 and p.parent.suffix == ".pretty")]
    outside = [p for p in every if p not in files and "deliverable" not in p.relative_to(root).parts]
    tmp = Path(tempfile.mkdtemp())
    for name in ("sym-lib-table", "fp-lib-table"):
        if (root / name).exists(): shutil.copy(root / name, tmp / name)
    for p in root.glob("*.kicad_pro"): shutil.copy(p, tmp / p.name)
    for p in files:
        q = tmp / p.relative_to(root); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy(p, q)
    def run(*a):
        r = subprocess.run(["kicad-cli", *a], cwd=tmp, capture_output=True, text=True)
        if r.returncode: raise SystemExit(f"format-check: kicad-cli {' '.join(a)} failed: {r.stderr[-300:]}")
    for q in sorted(tmp.glob("*.kicad_pcb")): run("pcb", "upgrade", "--force", q.name)
    for q in sorted(tmp.glob("*.kicad_sch")): run("sch", "upgrade", "--force", q.name)
    for q in sorted(tmp.glob("*.kicad_sym")): run("sym", "upgrade", "--force", q.name)
    for q in sorted(tmp.glob("*.pretty")): run("fp", "upgrade", "--force", q.name)
    tok = lambda p: (re.search(r"\(version (\d+)\)", p.read_text(encoding="utf-8", errors="replace")[:4000]) or [0, ""])[1]
    gen = lambda p: (re.search(r'\(generator_version "([^"]*)"\)', p.read_text(encoding="utf-8", errors="replace")[:4000]) or [0, "-"])[1]
    bad = 0
    print("file\ttoken_in_tree\tgenerator_version\ttoken_written_by_kicad_%s\tbytes_changed_by_resave\tverdict" % kv)
    for p in files:
        rel = p.relative_to(root); q = tmp / rel
        same = p.read_bytes() == q.read_bytes()
        ok = same and tok(p) == tok(q)
        bad += not ok
        print(f"{rel}\t{tok(p)}\t{gen(p)}\t{tok(q)}\t{'no' if same else 'yes'}\t"
              + ("KICAD10-FORMAT (byte-identical after load + re-save)" if ok else "NOT in the running KiCad's format"))
    print(f"# files checked: {len(files)}; files not in the running KiCad's format: {bad}")
    if outside:
        print(f"# NOT part of this project and NOT checked or converted here ({len(outside)} KiCad files in other folders; "
              "token shown as stored): " + "; ".join(f"{p.relative_to(root)} {tok(p)}" for p in outside))
    shutil.rmtree(tmp)
    return 1 if bad or not files else 0


def strip_title(s):
    m = re.search(r"^\t\(title_block\b", s, re.M)
    if not m:
        return s
    _a, b = span(s, m.start() + 1)
    return s[:m.start()] + s[b:].lstrip("\n")


def cmd_same_except_title(args):
    """exit 0 only if two boards are byte-identical once the (title_block ...) block is removed from both:
    copper, zones, footprints, rules and stackup are then identical by construction."""
    a, b = (Path(x).read_bytes().decode("utf-8") for x in args[:2])
    ha, hb = (hashlib.sha256(x.encode()).hexdigest() for x in (a, b))
    sa, sb = strip_title(a), strip_title(b)
    same = sa == sb
    print(f"A {ha}\nB {hb}\nwithout title block: A {hashlib.sha256(sa.encode()).hexdigest()} B {hashlib.sha256(sb.encode()).hexdigest()}")
    print("SAME-EXCEPT-TITLE: " + ("PASS (every byte outside the title block is identical: copper, zones, footprints, "
          "setup and stackup unchanged)" if same else "FAIL (the boards differ outside the title block)"))
    return 0 if same else 1


def cmd_verify_zip(args):
    """every file in the zip against the MANIFEST.tsv inside it; exit 1 on any mismatch, missing or extra file."""
    import zipfile
    z = zipfile.ZipFile(args[0])
    names = [n for n in z.namelist() if not n.endswith("/")]
    top = names[0].split("/")[0]
    man = z.read(f"{top}/MANIFEST.tsv").decode()
    want = {}
    for ln in man.splitlines():
        if ln.startswith("#") or not ln.strip() or ln.startswith("sha256\t") or ln.startswith("file\t"):
            continue
        parts = ln.split("\t")
        h = [x for x in parts if re.fullmatch(r"[0-9a-f]{64}", x)]
        f = [x for x in parts if "/" in x or "." in x and not re.fullmatch(r"[0-9a-f]{64}|\d+", x)]
        if h and f:
            want[f[0]] = h[0]
    bad = 0
    for n in names:
        rel = n[len(top) + 1:]
        if rel in ("MANIFEST.tsv", "MANIFEST.sha256"):
            continue
        got = hashlib.sha256(z.read(n)).hexdigest()
        if want.pop(rel, None) != got:
            print(f"MISMATCH or not in manifest: {rel}"); bad += 1
    for rel in want:
        print(f"in manifest, missing from zip: {rel}"); bad += 1
    if f"{top}/MANIFEST.sha256" in names:       # the plain sha256sum manifest lists every other file, MANIFEST.tsv included
        listed = dict(reversed(ln.split(None, 1)) for ln in z.read(f"{top}/MANIFEST.sha256").decode().splitlines() if ln.strip())
        for n in names:
            rel = n[len(top) + 1:]
            if rel != "MANIFEST.sha256" and listed.pop(rel.strip(), None) != hashlib.sha256(z.read(n)).hexdigest():
                print(f"MANIFEST.sha256 mismatch or not listed: {rel}"); bad += 1
        for rel in listed:
            print(f"in MANIFEST.sha256, missing from zip: {rel}"); bad += 1
    zsha = hashlib.sha256(Path(args[0]).read_bytes()).hexdigest()
    print(f"zip sha256 {zsha}; files checked against the manifest(s): {len(names) - 1}; problems: {bad}")
    print("VERIFY-ZIP: " + ("PASS" if not bad and len(names) > 1 else "FAIL"))
    return 1 if bad or len(names) <= 1 else 0


CMDS = {"same-except-title": cmd_same_except_title, "verify-zip": cmd_verify_zip, "fp-pin": cmd_fp_pin, "fp-replay": cmd_fp_replay, "title-block": cmd_title_block, "format-check": cmd_format_check}
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__); sys.exit(2)
    sys.exit(CMDS[sys.argv[1]](sys.argv[2:]))
