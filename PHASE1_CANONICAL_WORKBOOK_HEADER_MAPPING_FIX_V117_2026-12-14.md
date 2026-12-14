# PHASE 1 — Canonical workbook header mapping diagnosis and QA copy V117
Date: 2026-12-14

## Critical finding resolved without changing the canonical workbook
Original file: 2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx
Original SHA-256: 20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2

Initial value-range audit suggested all 303 standard probabilities were invalid. Deeper validation established the underlying numbers were correctly calculated but five column headers were displaced.

### Verified actual layout
- F/G: Standard expected home/away goals.
- H/I/J: Standard 1X2 probabilities.
- K/L: 120-day weighted expected home/away goals.
- M/N/O: 120-day weighted 1X2 probabilities.

### Independent numerical check
- All 303 rows: H/I/J are within [0,1], sum to 1 within 0.01, and match independent Poisson probabilities derived from F/G.
- All 303 rows: M/N/O are within [0,1], sum to 1 within 0.01, and match independent Poisson probabilities derived from K/L.
- Maximum absolute probability error: standard 0.000000995; 120-day 0.000000830.
- Separate control-period probability sheet: 91/91 rows already passed raw and calibrated range/sum checks.

### Safe correction created
New QA copy: 2026_27_Futbol_Model_Merkezi_v11_HEADER_FIXED_QA_COPY.xlsx
QA copy SHA-256: 18352679d84cce4bca0099cae629bf4728031263cf07c7c717cc07fc008ac0f3
Only H1:L1 labels on Zaman_Duyarli_Tahminler were corrected:
Old: 120g Ev Gol | 120g Dep Gol | Standart 1 | Standart X | Standart 2
New: Standart 1 | Standart X | Standart 2 | 120g Ev Gol | 120g Dep Gol
No numeric data cells, formulas, model coefficients, scores or predictions were changed. A QA_Denetim_Notu sheet records source hash and correction details. The canonical source file remains unchanged.

## Remaining canonical workbook observations
- 529 matches, 5 target leagues, 0 duplicate fixture keys, 529 paired scores and xG.
- 503 Open-Matchday results; 26 supplemental xGTables/Sportmonks rows.
- Missing shot/SOT match rows: Bundesliga 7, La Liga 5, Ligue 1 6, Premier League 7, Serie A 4.
- Rights for the legacy xGTables/Sportmonks xG export remain unverified.

## Next priority
Continue source ingestion and provenance work: obtain independent rights-cleared xG/stat data; resolve OpenPlay release 404; retrieve and parse Football Charts coverage CSV; secure private workbook runner fetch; build genuine pre-kickoff observations and prospective locks. The 100-lock / minimum-20-per-league target and three chronological prospective windows per league remain unmet.

## Phase gate
Status remains ACTIVE / HOLD. This header-label correction does not close Phase 1 and does not justify model promotion.