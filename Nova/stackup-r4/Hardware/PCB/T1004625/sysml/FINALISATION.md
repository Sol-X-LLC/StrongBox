# When the model and verification matrix get finalised

**After** the Rogers stackup, SI, thermal, 12 V power and edge-grip work converge on one board, and **before** any
fab release, package release or merge (owner timing decision, 2026-12-26). Finalising earlier would copy the design
back into the requirements.

Entry criteria, all of them:
1. Rogers stackup status `final`, one `rows_sha256`, one board sha256.
2. SI and thermal results re-run on that pair; FR-4 results stay labelled comparison-only.
3. 12 V input, 900 mA port and grip designs either on that board or recorded as not on it.
4. The ECSS reference question (CF-16) is answered by the owner.
4b. Open items in `CONFLICTS-GAPS.md` that need the owner or Blaze are decided or recorded as accepted risk.
5. Export classification is not needed to finalise the model; it is needed before any vendor or fab step.

What each lane hands back, per requirement ID, as one row in `bindings` in `data.py`:
`(id, PASS|FAIL, value, unit, stackup_rows_sha256, board_sha256, evidence path under the design dir)`.
No row means UNMEASURED. PASS needs the nominal value and the stated corner both inside the limit; a value within the
method's known error is marked MARGINAL in the value field (audit rules 0.2 and 0.3).

| Lane | Requirement IDs |
|---|---|
| stackup | STK-01..19, STK-21..26, SI-01, SI-10, PKG-21 |
| SI | SI-02..22, SIM-01..04, SIM-07, SIM-09..12, STK-18, STK-20 |
| thermal | THM-01..27, SIM-05, SIM-08 |
| board / package | PKG-01..08, PKG-10..18, PKG-20..30, STK-10 |
| power, grips, harness (no lane in this run) | PWR-01..19, MECH-01..10, HAR-01..10 |

Then: fill `verdicts.tsv`, run `build.py`, `check_trace.py` and the checker, and only then add `satisfy` statements for the PASS rows.
Current verdicts are recorded as `@Verdict` metadata; no `satisfy` statement exists yet.
