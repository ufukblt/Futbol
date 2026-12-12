# V47 — Five-league normalized source integration live
Updated: 2026-12-12

## End-to-end run
- Daily pipeline run #43 completed SUCCESS: https://github.com/ufukblt/Futbol/actions/runs/48971959303
- Source collector/adapter test run #27 completed SUCCESS: https://github.com/ufukblt/Futbol/actions/runs/48971948527
- Source quality test run #28 completed SUCCESS: https://github.com/ufukblt/Futbol/actions/runs/48971959306

## Normalized output from the live run
- Fixture/match rows: 1,752 across all five leagues (full 2026/27 league schedules/results represented by current Open-Matchday files).
- League counts: Premier League 380; La Liga 380; Bundesliga 306; Serie A 380; Ligue 1 306.
- Observation rows: 11,126.
- Orphan observations: 0.
- Missing/invalid timezone-aware observation timestamps: 0.
- ESPN exact reconciliation: 90/90 eligible fixtures matched (Premier League 27; La Liga 19; Bundesliga 17; Serie A 19; Ligue 1 8). The ESPN reconciliation window is the upcoming 15-day schedule window; 1,662 other season rows are outside that reconciliation window and are labelled NOT_IN_RECONCILIATION_WINDOW, not unmatched.
- Completed-match home shots coverage across the full season table: Premier League 140/380 (36.84%); La Liga 151/380 (39.74%); Bundesliga 108/306 (35.29%); Serie A 140/380 (36.84%); Ligue 1 117/306 (38.24%). These are current Open-Matchday results rows, not xG.
- Current snapshot freshness for the mapped Open-Matchday match statistics: FRESH under the configured 168-hour threshold.
- The ESPN quality denominator is scoped to the explicit reconciliation eligibility column, so the report correctly shows 100% within the eligible 15-day set rather than dividing by all season fixtures.

## Output files
- `normalized_data/normalized_fixtures.csv`
- `normalized_data/normalized_observations.csv`
- `normalized_data/expected_source_field_matrix.csv`
- `normalized_data/adapter_manifest.json`
- `normalized_data/source_quality_report.json`

## Data not yet connected / hard blockers
- PitchAPI xG/xGA, shots-level analytics and predicted/confirmed lineup observations remain 0% in this normalized dataset. The PitchAPI collector exists, but no live secret-backed collection has been verified.
- StrikerAPI odds, odds movement, lineups and availability remain 0%; no StrikerAPI live credentials/response snapshots were used in this run.
- Manual injury/suspension and probable-lineup evidence remains 0%; the validation template exists but no sourced records were submitted.
- No missing field is imputed. StrikerAPI squad absence is not converted into an injury diagnosis.
- The current public repository still requires a careful third-party raw-data storage/licensing review before secret-backed API raw payloads are persisted or published.
- The 529-match canonical workbook was not changed; Form, xG and Harman remain separate. No new source fields are promoted into model calculations. Model remains HOLD / research-validation.

## Method boundary
- Primary fixture/result rows come from Open-Matchday snapshots and preserve their source retrieval time and SHA-256.
- ESPN event IDs/kickoff cross-checks are attached only from the existing exact league-scoped reconciliation output marked MATCHED. ESPN coverage is evaluated only against the reconciliation-eligible set.
- Stable match keys are league-scoped hashes of primary date/home/away labels. No fuzzy joins or guessed cross-source IDs are permitted.
- Open-Matchday kickoff values are converted using the repository's documented fixed UTC+1 convention; ESPN kickoff is retained separately as an observation rather than silently overwriting the primary value.
- Coverage and freshness reports describe data presence only; they do not certify accuracy or model eligibility.
