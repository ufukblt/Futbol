# V66 Remediation Log

Date: 2027-01-01 Europe/Istanbul
Branch: `v66/phase1-gap-audit-20270101`
Base: `123dfa3926b474a14485680bbe301c4ddb6747f9`

## Completed in this V66 audit pass

1. Created an isolated V66 branch from the exact PR #64 head. No main or PR #64 mutation.
2. Read the complete PR #64 metadata, changed-file list and diff. PR #64 remains open/draft and unmerged.
3. Retrieved the exact-head GitHub Actions run: `52036683443`, Python regression tests, completed/success.
4. Connected read-only to the active Supabase project and inspected public table schemas, RLS flags, migrations and Edge Function inventory.
5. Recalculated live XGMind row/hash/quarantine aggregates with read-only SQL.
6. Recalculated live PitchAPI active/quarantine/snapshot/lineup aggregates with read-only SQL.
7. Recalculated live forecast-lock and rights-audit counts by model and league.
8. Reconciled the three team identity CSV row counts and source groups.
9. Created the V66 evidence, source-rights, provider coverage, lock qualification, walk-forward and final acceptance documents on this isolated branch.

## Findings requiring follow-up

### XGMind live/report delta
- Live current table: 7,756 rows; report/registry: 7,684.
- Live quarantine: 918; report/registry: 917.
- Live non-quarantined rows: 6,838; report: 6,767.
- Difference is 72 additional current rows and one additional quarantine row relative to the reported cohort. Do not delete or rewrite anything.
- All 7,756 current rows have structurally valid source snapshot SHA-256, match payload SHA-256 and Git blob SHA-1; all have source_updated_at.
- Snapshot history contains 145,577 rows across 7,756 provider match IDs. Manifest has 19 unique source hashes and complete Git commit/blob fields.
- Source updated time is not a substitute for record-level observed/captured time.
- Next safe action: reconcile the 72 rows and quarantine delta to the exact source file snapshot, Git commit/blob and append-only ingestion run. If source version cannot be identified, preserve records and mark UNVERIFIED.

### PitchAPI live/report delta
- Live active match-xG rows: 394; quarantined: 26.
- Live match snapshots: 1,588 rows / 467 distinct match IDs.
- Live shot snapshots: 23,142 rows / 370 distinct match IDs.
- Live lineup snapshots: 587 rows / 86 distinct matches / 7 confirmed-both / 580 predicted.
- The earlier report's 447 records, 713 selected-revision shots, 775/775 60-day hashes and 403 lineup snapshots cannot be reproduced from current table counts without exact cohort definitions.
- Seven confirmed-both records were individually enumerated: La Liga 3, Serie A 2, Premier League 2, Bundesliga 0, Ligue 1 0. All seven observed_at timestamps precede kickoff by approximately 3m46s–39m13s. Next safe action: group by ingestion_run_id and observed_at_utc to reproduce historic cohorts; audit player identity and rights. These seven are historical and rights-excluded.

### Forecast locks
- Live 504 rows, unique IDs, pre-kickoff timestamps and valid hash shapes.
- 390 Form V1 remain excluded.
- 39 Form V2 have two rights-clear source audit decisions each (OpenFootball + StrikerAPI), and represent 39 distinct locks across four leagues only.
- 75 PitchAPI full-model locks are not rights-cleared.
- Six integrity-audit rows were inspected individually. All six are QUARANTINED for FEATURE_HISTORY_CONTAINS_CONFLICTING_PITCHAPI_SNAPSHOT_HASHES. Their locked record hashes match the audit hashes, but the feature-history conflicts remain. Affected IDs and conflicting provider match IDs are recorded in PHASE1_LOCK_QUALIFICATION_V66.md. None was reactivated.
- Next safe action: keep all existing locks immutable. Do not count historical locks or add backdated rows. Start a new prospective cohort only after source/rights and canonical identity requirements are met.

### Provider and source work
- BSD remains quarantined due to xG aggregate discrepancy and unresolved upstream rights.
- Football Charts has zero ingested rows; its user-owned secret is required for a real five-league run.
- Team identity registry has three seasons and lacks most provider-specific aliases.
- No full five-league point-in-time confirmed lineup/injury source is accepted.
- No complete same-match Form/xG/Harman/Poisson walk-forward comparison is evidenced.

## No destructive or external actions

- No Supabase writes or migrations.
- No API key access, display, request or modification.
- No paid API calls or subscriptions.
- No PR merge.
- No main branch change.
- No changes to canonical workbook, forecasts, source payloads or model coefficients.

## V66 result

The audit documents have been committed to the V66 isolated branch. The XGMind row in source_rights_registry.csv was also corrected to reflect live database counts (7,756 / 918 / 6,838) while retaining its restricted rights/provenance status. No underlying source rows were changed. Other identified differences require source-level provenance reconciliation rather than safe blind edits. Phase 1 remains HOLD.
