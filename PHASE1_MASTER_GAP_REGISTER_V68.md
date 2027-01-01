# V68 — Master gap register
Audit basis: V67 branch head d77da824b3695ed1d400fd53d1d18b4e23d99791; live Supabase read-only inspection; GitHub repository metadata/tree/PR inspection. All times below are Europe/Istanbul (UTC+3).

## Decision
**HOLD — Phase 1 is not complete.** No Phase 2 work was started.

## Verified baseline
- XGMind: 7,756 rows; 918 quarantined, all reason-coded `LEAGUE_COMPETITION_MISMATCH_KNOWN_FOREIGN_CLUB`; 6,838 outside quarantine. One current snapshot/blob/commit tuple across all rows; 19 manifest rows.
- PitchAPI: 394 match-xG rows in run 10; 26 match-xG quarantine rows; 1,588 match snapshots; 23,142 shot snapshots; 587 lineup snapshots (runs 14–93). Per-run groupings are available in the Supabase audit; previous report cohorts are not fully reconstructed.
- Forecast locks: 504 total (390 Form V1, 39 Form V2, 75 PitchAPI combined). Both input cutoff and lock time precede kickoff for all 504 in current SQL recheck. This does not prove every feature observation preceded cutoff.
- Rights decisions: current audit ledger contains 2,088 rows and multiple decisions per forecast; prior V66 qualified baseline remains 39 distinct Form V2 locks. Rights rows are not independent locks.
- Six PitchAPI integrity quarantines remain quarantined.
- V67 commit d77da824... is the verified base for this isolated V68 branch. Main remains untouched; PR #64 remains open; PR #62 not merged.

## Critical gaps
1. XGMind 7,684-to-7,756 delta (72 IDs) and 917-to-918 quarantine delta: **UNVERIFIED**; no prior ID-set snapshot recovered.
2. XGMind raw payload SHA-256 recomputation and independent Git blob/file-byte validation: **UNVERIFIED**.
3. PitchAPI 447/26/713/775 and 403/53/6 historic cohorts: **PARTIALLY_FIXED**; exact earlier row IDs and selected-shot cohort not fully recovered.
4. PitchAPI raw payload hashes and full temporal lineage: **UNVERIFIED**.
5. Full 504 lock source-observation temporal audit: **PARTIALLY_FIXED**; cutoff/lock inequalities pass, source observation cutoff not established for every feature.
6. Rights-cleared locks: 39 evidenced baseline; target 100 and 20 per league not met.
7. Model comparison: Form-only baseline exists; xG-only, Harman-only and common-sample combinations are not evidenced.
8. Provider rights and five-league field coverage: unresolved for key xG/lineup providers.
9. Team/provider identity history and all-season completeness: incomplete.
10. Byte-level manifest recomputation and V68 CI: not completed.

## Remediation performed
- Created isolated V68 branch from V67 head.
- Re-ran read-only Supabase checks for schema, counts, provenance, run IDs, timestamps, rights and integrity quarantine.
- Reconfirmed PR/main protection.
- No DB writes, paid calls, production promotions, protected archive/model changes or quarantine releases.

## Acceptance
All 20 Phase 1 gates are not met. HOLD. See companion reports for exact scope and limitations.
