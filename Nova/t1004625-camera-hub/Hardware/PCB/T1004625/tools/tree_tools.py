#!/usr/bin/env python3
"""tree_tools.py - keep the T1004625 design tree in KiCad 10 format (ported from fable/stackup-sim-20261226).

  tree_tools.py fp-pin SRC.pretty DST.pretty     (needs KiCad 10 pcbnew) one-time conversion of a
        footprint library that has no stored ids (KiCad 9 text) into KiCad 10 format with PINNED ids
  tree_tools.py fp-replay SRC.pretty DST.pretty  (pure Python) the copy generate_kicad.py loads
  tree_tools.py format-check DIR                 (needs kicad-cli 10.0.x) exit 1 unless every KiCad
        file of the project in DIR is already in the running KiCad's format AND stable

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

SEED = 1004625                     # generate_kicad.py: pcbnew.KIID.SeedGenerator(1004625)
UUID_RE = re.compile(r'\(uuid "([0-9a-f-]{36})"\)')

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


CMDS = {"fp-pin": cmd_fp_pin, "fp-replay": cmd_fp_replay, "format-check": cmd_format_check}
if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__); sys.exit(2)
    sys.exit(CMDS[sys.argv[1]](sys.argv[2:]))
