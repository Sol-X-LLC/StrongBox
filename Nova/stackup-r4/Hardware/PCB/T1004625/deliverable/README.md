# T1004625 KiCad 10 deliverable

**Design data only. Not released for fabrication. Nothing has been built or measured.**

> **Default board on this branch: `e64ade02d51bd133e25f00ca29557363cdd5b5fa125a0bbcef060d36acae33ec`**, working construction
> R4B (rows `22b3a378...`: R4 materials, two press cycles, 16 blind vias from the top layer to In2; the second press
> cycle is ASSUMED, no board maker has been asked). Against the previous default board `49fd5eef...` it carries:
> the six downstream ports J3 to J8 on HD3SS3212 + TUSB321AI, the via-stub transform (0 of 24 SuperSpeed vias over
> 0.38 mm), the impedance centring and the R4B pair widths. Rule checks 0 / 0 / 0 / 0, also with the nine default-off
> check types switched on (`../audit/promotion-e64ade02/`).
>
> **Upstream ports J1 / J2 are pending:** they are still USB-C with the HD3SS3220 on this board. The decided change to a
> USB 3 Standard-B receptacle without a multiplexer is on another branch and is not merged. The Standard-A files under
> `../sim/openems/rogers-R4/usb-a/` and `../tools/r4_usba_swap.*` are a superseded option, off by default, never composed.
>
> The generated status block below, `BOARD-HASH-MAP.md`, `FAB-READINESS-GAPS.md` and `PR-PACKET.md` still describe the
> earlier board `982745b4...` on construction R4. Where they differ, `../sysml/trace.csv` and
> `../audit/promotion-e64ade02/PROMOTION.md` are current. Simulation, calculation and file checks only.

<!-- board-status:begin (written by deliverable/r4_docs.py) -->
Stackup: Rogers RO4003C + RO4450F, working construction R4 (`../stackup/STACKUP.md`), not confirmed by any fabricator.
Export classification (EAR 9A515 / ITAR) is unresolved: do not send any of these files to a fabricator,
assembler or outside service until counsel has classified the design. Open items: `FAB-READINESS-GAPS.md`.
Rule checks are 0 / 0 / 0 / 0 with 4 ERC and 5 DRC check types switched off (`gates/GATES.txt`); the count with all types on
(23, gap 43) was taken on an earlier board and is not re-run on this one.

Board of this package: `982745b4...`, construction R4 (rows `bf458058...`), made from board `f0d31c22...` by `tools/r4_push.py` (pairs and power
tracks moved apart for crosstalk and spacing; pair length mismatch unchanged) and `tools/r4_snap_ends.py`. Change record (`checks/copper-unchanged.txt`, TOOL): tracks changed on 31 nets, of which not pair nets: +3V3_A +3V3_B J4_ID_N J5_ID_N VBUS_J4 VBUS_J5 VBUS_J7; vias 0 removed, 0 added; rule areas 0 removed, 0 added; footprint values changed 0.
Pair copper (TOOL, `r4-fix-census.json`, counted per leg): 4130 leg-mm on 72 pairs; 61.6 % of ALL pair copper is at the target width and gap (67.7 % of the coupled part alone); 800 leg-mm (19.4 %) is in no in-band geometry (close necks, loose stretches, uncoupled fan-out).
Solved nominal impedance per geometry (CALCULATED, `stackup/pair-ladder.json`, rows `bf458058...`): outer target 0.3 / 0.17 mm = 89.06 ohm; compact 0.21 / 0.11 mm = 89.53 ohm; compact 0.15 / 0.1 mm = 95.39 ohm; compact 0.145 / 0.1 mm = 96.25 ohm; outer neck 0.14 / 0.11 mm = 100.68 ohm; inner target 0.16 / 0.125 mm = 89.38 ohm; inner neck 0.11 / 0.13 mm = 103.27 ohm. Window 81..99 ohm. Outside the window at nominal: 0.14 / 0.11 mm = 100.68 ohm, 0.11 / 0.13 mm = 103.27 ohm. Tolerance corners are solved for the target geometries only (all-worst corner FAILS); for the compact and neck geometries they are UNMEASURED.
Intra-pair length after matching (TOOL, `skew-report.md`): SuperSpeed worst 0.053 mm over 48 channels; USB2 worst 0.063 mm over 16 channels; budget 0.12 mm.
Pair to power track, 0.6 mm construction distance: FAIL (`tools/pair_neighbour_check.py`, record `../stackup/pair-neighbour-record.json`).
Less than 100 % of the pair copper at the target geometry is a FAIL against the owner's 90 ohm wording, with these numbers.
R4 is a WORKING construction: no fabricator has confirmed it, Rogers technical-service review is owed (`R4-AUDIT-NOTES.txt`).
Construction R1 (`../stackup/rogers-R1/`) and the Isola 370HR FR-4 stackup (`../stackup/comparison-370HR/`, NONCOMPLIANT / comparison-only) are kept for comparison.
<!-- board-status:end -->

## What is here

| Path | What |
|---|---|
| `make_deliverable.sh`, `kd_tools.py` | the one command that regenerates everything below from the board and schematic |
| `regen_tree.sh`, `tree_tools.py` | keep the tree itself in KiCad 10 format: regenerate schematic / symbols from the sources, check format and byte-for-byte replay, board title block, footprint id pinning, zip verification |
| `contract_check.py`, `contract/` | pair width / gap census per layer and reference-plane check of the routed board against the stackup contract (the stored `contract/` comparison is from an earlier routing: history) |
| `BOARD-HASH-MAP.md`, `conversion-evidence/`, `title-block-old-vs-new.svg`, `board-change-old-vs-new.svg` (`change_picture.py`) | which board hash carries which copper and stackup; before / after proof of the KiCad 10 conversion and the title-block step |
| `T1004625-kicad10-deliverable.zip` (+ `.zip.sha256`) | the whole package in one file |
| `MANIFEST.tsv` | sha256 and size of every file in the package (written last, also inside the zip; the zip also has `MANIFEST.sha256` for `sha256sum -c`) |
| `gates/`, `checks/`, `docs/` | rule-check reports, format / library / 3D-model checks, stackup table, fab notes |
| `PR-PACKET.md` | ready-to-paste pull-request description |
| `FAB-READINESS-GAPS.md` | every gap to a board that could be ordered, with owner and next step |

Inside the zip (folder `T1004625-kicad10-deliverable/`):

| Folder | Contents |
|---|---|
| `kicad10-project/` | `.kicad_pro`, `.kicad_sch`, `.kicad_pcb`, `T1004625.kicad_sym`, `T1004625.pretty/`, `sym-lib-table`, `fp-lib-table` |
| `gerbers/` | 8 copper layers, mask, paste and silkscreen both sides, board edge (Gerber X2, 4.6 mm) and the Gerber job file |
| `drill/` | Excellon PTH and NPTH (mm, decimal), drill maps (PDF), drill report |
| `ipc2581/`, `odb/` | IPC-2581 revision C (XML) and ODB++ (zip) |
| `netlist/` | IPC-D-356 bare-board test netlist; KiCad netlist of the schematic |
| `assembly/` | pick-and-place (CSV, mm, front / back, fitted parts; one file with all parts), `bom.csv` from `generate_bom.py`, the schematic's own BOM export used as cross-check |
| `docs/` | schematic PDF, fab drawing with notes and stackup table, all-layer plot, assembly plots, `STACKUP-TABLE.md`, `FAB-NOTES.txt`, board statistics |
| `3d/` | STEP of the board with the parts whose models exist (see gaps: connectors and hubs have no model) |
| `gates/` | ERC and DRC reports (JSON and text), `GATES.txt`, rule sources and hashes, zone-fill proof |
| `checks/` | KiCad-format proof of the tree and of the package copy, library and 3D-model check, contract check, conversion evidence, build log, the scripts used |

## Open the project in KiCad 10

1. Install KiCad 10.0 (10.0.9 was used). KiCad 9 cannot open the board: it is format 20260206.
2. Open `T1004625-Orin-Camera-Connection.kicad_pro` in the design folder (one level up): the tree itself is the
   KiCad 10 project. Or unzip and open `kicad10-project/T1004625-Orin-Camera-Connection.kicad_pro`: same bytes.
3. Symbols and the six project footprints (five are used on the board) come from the project folder (`${KIPRJMOD}`). The other 22
   footprints are standard KiCad 10 library parts and are stored in full inside the board, so the board opens
   without any library. The standard footprint and 3D-model libraries are needed only to re-sync footprints
   or to see part bodies in the 3D view.

## Regenerate

    docker run --rm -v "$PWD":/w -w /w/Hardware/PCB/T1004625 kicad/kicad:10.0 \
        bash deliverable/make_deliverable.sh deliverable/package

(or run the script in any KiCad 10.0.x environment with python3). About 75 s on 4 cores. It works on a scratch
copy and never edits the design files. It stops without writing a manifest or zip if a KiCad file of the project
is not in the running KiCad's format, if the board lacks the title block or the stackup of `stackup/STACKUP.json`,
if ERC, DRC, unconnected items or schematic parity are not all 0, if the stackup check fails, if the BOM disagrees with the schematic or
if any export fails. `STACKUP_JSON=path` compares the board stackup against a stackup definition
(default `../stackup/STACKUP.json`).

## How a KiCad 9 file is told from a KiCad 10 file

The `generator_version "10.0"` text proves nothing: any script can write it (this project's generator did, on
KiCad 9 format files, until 27 Dec 2026). The format is the `(version N)` date token on the first lines:

| File | KiCad 9.0 writes | KiCad 10.0.9 writes |
|---|---|---|
| `.kicad_pcb`, `.kicad_mod` | 20241229 | 20260206 |
| `.kicad_sch` | 20250114 | 20260306 |
| `.kicad_sym` | 20241209 | 20251024 |

`make_deliverable.sh` does not trust a table: it re-saves a copy with the running KiCad
(`kicad-cli pcb|sch|sym|fp upgrade --force`), reads the token KiCad wrote and compares it and the bytes with the
input (`checks/format-check.tsv`). A file is KiCad 10 format when its token equals the re-saved token; the board
is in addition byte-identical after the round trip. `.kicad_pro` and the library tables are JSON / table
version 3 / 7 in both releases and are proven only by loading.

## Reproducibility

Run twice on the same inputs: files that carry no clock time are byte-identical; files into which KiCad writes
the creation time differ in those lines only (Gerbers, drill files, drill maps, PDFs, IPC-2581, ODB++, STEP,
rule-check reports, statistics, KiCad netlist). The list from a double run is in the run report. The zip is
built with sorted names and fixed timestamps, so equal inputs give an equal zip. `MANIFEST.tsv` binds each
package to the board sha256 and git commit it was made from.

Pick-and-place coordinates use KiCad's page origin with Y negative upward-positive convention as exported
(no drill/place origin is set on the board); agree the origin with the assembler before use.

## Keeping the tree in KiCad 10 format

    deliverable/regen_tree.sh --check     # exit 0: tree == what the sources regenerate, every project file KiCad 10

`generate_kicad.py` composes the schematic and symbol library as text, saves them through `kicad-cli` 10.0.x in a
scratch directory and checks the tokens before anything reaches the tree. The project footprints carry pinned
ids and the generator loads an id-free copy in creation order, so `routes.json` + `placement.json` still replay
to the committed board byte for byte once `stackup/apply_stackup.py` and the title-block step have run
(`regen_tree.sh` runs all three and never overwrites the board). After adding a footprint that has no stored ids:
`python3 deliverable/tree_tools.py fp-pin T1004625.pretty T1004625.pretty`. A footprint edited in the KiCad
footprint editor gets random ids for new items; the replay check then reports the board as different and the
board has to be regenerated and re-proved.

Verify a package: `python3 deliverable/tree_tools.py verify-zip deliverable/T1004625-kicad10-deliverable.zip`
(every file against both manifests), or unzip and run `sha256sum -c MANIFEST.sha256` in the folder.


## Hardware gate on the SI ledger

`si/design-evidence.json` is re-bound to the committed board by `deliverable/rebind_ledger.py` (only what was
re-run on this board: the two rule-check runs, the rule-check claim and the pair-copper claim; claims taken on
earlier boards stay on their old board hash and are reported STALE). Gate G15 of the ledger reads the
unpacked package: unzip `T1004625-kicad10-deliverable.zip` and rename its top folder to `deliverable/package`
(ignored by git) before running `pcb_gate.py check si/design-evidence.json --board <board>`.
The full gate output is `deliverable/pcb_gate-si-ledger.txt`. FAIL and UNMEASURED rows are open work, not noise.
