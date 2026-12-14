# V144 — Canonical 529-match workbook re-verification
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Canonical file verified from Library
File: 2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU(1).xlsx
Bytes: 827,342
SHA-256: 20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2
Sheets: 74

## Fresh programmatic QA
Mac_Duzeyi:
- 529 match rows
- Premier League 107
- La Liga 124
- Bundesliga 88
- Serie A 114
- Ligue 1 96
- Duplicate canonical league/date/home/away keys: 0
- Missing paired home/away xG: 0
- Negative xG values: 0
- Missing final scores: 0
- Mean home xG 1.6784; mean away xG 1.3942 (descriptive only, not a model-quality score)

Related sheets:
- Mac_Butunlugu_Kontrol: 529 rows; previously verified all team-perspective controls OK.
- Zaman_Duyarli_Tahminler: 303 prediction rows.
- Takim_Gucu_Tahminleri: 303 prediction rows.
- WalkForward_Backtest: 1,155 prediction rows (385 fixtures × 3 separate models).

## Source limitation retained
The 529-match archive's xG source is identified as xGTables/Sportmonks in the previous audit. It is one provider track, not independent validation. The workbook is a canonical legacy archive; no external xG provider rows were joined in this audit and no values were changed.

## Consequence for new provider QA
The new source comparison must join on normalized league/date/home/away plus source match IDs as provenance. For each source, report:
- matched / unmatched fixtures;
- home and away xG availability;
- per-team xG and xGA/npxG differences;
- shot count and penalty separation;
- season and league coverage;
- provider timestamp and retrieval timestamp;
- duplicate and conflict rows.
Never overwrite the 529 original xG columns. Add independent side-by-side provider columns only after verified source files are actually available.

## Status
Canonical workbook file and hash verified. Structural QA passes. Independent second-provider comparison is still blocked because OpenPlay release assets and Footiqo full dataset have not been downloaded/received, and StrikerAPI has no connected API key/live response. No data values, coefficients or archived predictions changed.

## Season-overlap correction
The 529-match canonical workbook covers 2026/27 fixtures dated 2026-08-15 through 2026-11-21. OpenPlay v0.1.0 ends at 2025/26 and Footiqo's advertised free Big Five file is 2025/26. Therefore neither can directly match the 529 current-season fixtures by season. Their correct role is historical benchmarking / earlier-season model research, not a same-match 529-row parity test.

For direct current-season comparison, prioritize PitchAPI (existing 2026/27 private ingestion) and a future StrikerAPI authenticated response. XGMind current mirror may overlap some dates, but its rights/provenance and pre-kickoff gates remain unresolved. Do not claim an OpenPlay-vs-529 match parity test is possible with the current release.
