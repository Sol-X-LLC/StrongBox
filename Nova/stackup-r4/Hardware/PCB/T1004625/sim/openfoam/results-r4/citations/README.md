# Part rating citations for the R4 thermal results

Calculation and document checks only. Nothing is built or measured.

| File | What it is |
|---|---|
| `ratings-citations.csv` | per part number: rating, kind (Ta / Tj / Tc), manufacturer document URL, revision, page, quoted line, PDF sha256, status. The data sheets themselves are not stored here. Some manufacturer URLs are read through a web archive copy; the URL says so. |
| `parts-cited.csv` | every part in the thermal model re-judged against the cited rating (design load; 0, +70, +85 C plate) |
| `verdicts-cited.csv` | the thermal verdict table before and after citation, with the working-target reading |
| `cite.py`, `reeval.py` | the scripts that built the three tables (`cite.py` needs the downloaded PDFs and `pdftotext`) |

Findings:

- No thermal table verdict changed: 31 UNMEASURED / 18 FAIL / 7 PASS before and after. The part-level checks are now cited.
- One crystal part number (Y1, Y2) has no manufacturer data sheet found: NOT-FOUND, UNMEASURED.
- The hub data sheet cited by the BOM (002-11899) states both -40..+105 C (p41, p44) and ambient -40..+85 C with
  junction <= 125 C (p45). The hub rows stay UNMEASURED or fail-closed on this until the maker answers.
- Working target (assumption A-THERM-1, not confirmed by the requirement owner): plate <= 63 C with 10 K margin.
  If the hubs may take 105 C ambient, the warmest-plate rows meet it (by 0.1 K on the mesh-corrected row, THM-15-MESH)
  except the conservative bound row THM-15-BOUND (61.8 C). With 85 C hub ambient it is not met.
- The +85 C plate and 900 mA-on-six-ports rows keep their FAIL results. They are cases the project owner does not
  treat as hard requirements; they are not passes.
