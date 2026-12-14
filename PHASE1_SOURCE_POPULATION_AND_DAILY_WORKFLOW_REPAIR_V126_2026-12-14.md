# V126 — Source population reconciliation and daily workflow repair
Audit date: 2026-12-14 UTC
Repository: ufukblt/Futbol
Status: PASS for source-population reconciliation and push-workflow guard; Phase 1 remains ACTIVE/HOLD.

## 1. XGMind full-source population reconciliation
The downloaded XGMind source file is broader than the five-league archive table and includes many competitions. Country + exact competition filtering reproduces the V123 five-league population exactly.

Source file:
- URL: https://raw.githubusercontent.com/ddzyx/xgmind-football-xg-dataset/main/data/european_football_xg_matches.csv
- Rows: 25,596
- Bytes: 4,363,069
- SHA-256: `705ea2c9d484356ec9b7afebb23986dfa075142d2b37a6a8781aa5c7518c2a9a`

Exact population split:
- Correct five target country/competition pairs: 6,719 rows.
- Same competition labels from other countries: 882 rows:
  - Brazil / Serie A: 825
  - Austria / Bundesliga: 51
  - Ukraine / Premier League: 6
- All other competitions: 17,995 rows.
- Total: 6,719 + 882 + 17,995 = 25,596.

The 6,719 exact target rows equal the V123 candidate-clean five-league total. The 882 same-label foreign rows equal the V123 quarantine count. Therefore:
- V123 raw archive: 7,601 = 6,719 target + 882 quarantined foreign rows.
- V123 candidate-clean: 6,719.
- The independent full-source download reproduces both populations exactly using country + competition, without fuzzy matching.

This is a strong row-population and quarantine reconciliation. It does not prove xG accuracy, upstream provenance, licensing rights, or point-in-time availability.

## 2. Historical result reconciliation remains as V125
See V125 for full independent result reconciliation, file hashes, league-by-league match counts, missing fixtures, playoffs excluded from regular-season denominators, and the Bundesliga administrative award exception.
- Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49312733825
- Artifact SHA-256: `496286ab85fe927c73a724325909ffefd9765a13d9736386c8fe19d0d4e7df77`

## 3. Daily snapshot workflow YAML repair
Root cause found in `.github/workflows/daily-free-snapshot.yml`:
- A plain YAML scalar used `run: echo "BSD_PROBE_HOLD: ..."`.
- The colon followed by a space inside the unquoted YAML scalar made the workflow invalid.
- The trigger-guard echo added during this repair had the same issue and was also converted to a block scalar.
- Both echo commands now use `run: |` block scalars.
- Explicit push path filters and a lightweight trigger guard were added. The full snapshot job remains restricted to schedule or manual dispatch; push events must not start data collection.

Verification:
- Daily workflow push guard: run 49313485628, completed SUCCESS.
  - `trigger_guard`: success.
  - `snapshot`: skipped as intended for a push event.
  - The workflow is now registered under the intended name, “Daily five-league free snapshot”, and has two visible jobs.
- Python regression tests: run 49313485520, completed SUCCESS.
- No API collection, private workbook fetch, or forecast lock was attempted by the push guard.

Important limitation:
- This proves YAML parsing, push guard routing and regression tests. It does not yet prove that the next scheduled/manual full snapshot completes. The full scheduled pipeline still needs a real execution check; private model storage remains a separate blocker.

## 4. Phase 1 decision
- XGMind five-league row population and 882-row foreign-label quarantine: PASS.
- Historical result/fixture identity reconciliation: PASS WITH EXPLICIT EXCEPTIONS (V125).
- XGMind xG accuracy and independent calibration: NOT YET VERIFIED.
- Upstream provenance and intended-use rights: NOT YET VERIFIED.
- Pre-kickoff observation timestamps: NOT YET VERIFIED.
- Canonical private workbook runner fetch and SHA-256 verification: NOT YET VERIFIED.
- 100 genuine prospective locks and three untouched chronological validation windows: NOT YET MET.
- Daily full scheduled snapshot execution: NOT YET VERIFIED.

No XGMind production promotion, no model coefficient changes, no source blending, no Phase 2/3 transition.
