# T1004625 SysML v2 requirements and traceability baseline

A **baseline**, not a finished model or verification matrix. Simulation and calculation only: nothing is measured
or built, and nothing here is fab-ready. A requirement is PASS or FAIL only when a result is bound to the Rogers
stackup rows hash, the board hash and an evidence file in this tree; everything else is UNMEASURED. Counts and
working assumptions: `TRACE-SUMMARY.md`.

| File | What it is |
|---|---|
| `data.py` | the only hand-written data: requirements, sources, evidence references, conflicts, verdict bindings |
| `build.py` | generator and checks (standard library). `build.py`, `build.py --check`, `build.py --selftest`, `build.py --drift` |
| `requirements.csv` | stable ID, "shall", source, status, parent, method, limit, verdict, hashes, evidence |
| `verdicts.tsv` | hand-written: one verdict per requirement with value, unit, evidence, missing evidence, owner |
| `trace.csv` | generated: one verdict row per requirement (168) |
| `prior-evidence.csv` | one line per requirement-to-earlier-result link, with the material label |
| `TRACE-SUMMARY.md` | counts by domain, assumptions, FAIL rows, rows another work stream may change |
| `check_trace.py` | fails on a PASS/FAIL row without an existing evidence file, or on files that disagree; `--selftest` |
| `inspect_board.py` | reads the board facts into `evidence/r4-inspection.json` (KiCad file parser) |
| `CONFLICTS-GAPS.md` | contradicting sources with who resolves them; requirements without evidence |
| `T1004625.sysml` | SysML v2 textual model (requirements, part decomposition, allocation, verification cases) |
| `FINALISATION.md` | when the model is finalised and what each lane hands back |
| `tools/check.sh` | reruns the checker with the three planted errors |
| `evidence/` | frozen copies of the earlier lanes' result tables (`repo-stated.tsv` line numbers are as of commit 595480c); `run:` means a coordinator run directory, not in this repo |
| `check-result.txt` | output of the OMG SysML v2 Pilot Implementation checker on the model and on a planted error |

Numbering has gaps (no PKG-09 or PKG-19); IDs are never reused. ID families: SI-01..SI-13 keep the meaning they have in the openEMS SI lane (R1..R9); PKG-01..08 follow the board
lane's package steps where they state a requirement. Statuses: `owner-stated` (prompt or owner correction),
`blaze-confirmed`, `inferred` (our choice, replaceable), `derived`.

**Sources are frozen at commit 9234c70** (`evidence/source-lines.json`): file and line numbers in the `source` column
mean that commit. Other lanes rewrote several of those documents afterwards; `build.py --drift` lists which lines.
Re-read them at finalisation.

**Audit checklist crosswalk.** `evidence/acceptance.md` (independent audit) numbers its STK/SI/THM/PKG rows
differently. Column `audit_checklist_ref` maps each of its rows to an ID here; quote audit rows as `ACC:<id>`.

**Limits changed by the audit** (old to new): SI-02 5.0 dB to 2.5 dB; SI-03 drops the -6 dB to 5 GHz clause;
SI-05 15 ps to 0.64/0.75 ps; SI-09 7.5 to 12.5 GHz; SI-12 100 ps to 6.7/7.8 ps; SI-15 80 % to 100 %.
Prior results were judged against the old limits and stay unbound.

STK-21..24 are REFERENCE limits from a standard nobody has imposed: an open owner decision (CF-16).

Checker (library path must be absolute): `tools/check.sh <dir>` or `java -cp jupyter-sysml-kernel-0.64.0-all.jar tools/Check.java <sysml.library dir> T1004625.sysml`
(Java 21; jar from the SysML-v2-Pilot-Implementation release 2026-10). It checks syntax and name/type semantics.
It does not check that any requirement is true or met.
