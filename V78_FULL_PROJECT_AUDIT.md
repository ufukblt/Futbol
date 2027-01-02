# V78 Full Project Audit — Initial Evidence-Based Baseline

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: `v78/full-project-autonomous-completion-20270102`
Base: `v77/bsd-independent-validation-20270102`
Base commit: `abca2c09c0d183c0fa0a910eb22e7d14d903f6a8`

## Scope and safety

V78 was created as an isolated branch from V77. No main-branch changes, PR merges, Supabase writes, model coefficient changes, historical workbook edits, or historical lock mutations were performed during this baseline audit.

The repository contains a large accumulated evidence set, provider adapters, regression tests, multiple GitHub Actions workflows, a local offline model engine, and an append-only forecast locker. Existing documentation is not treated as proof unless tied to a concrete run or reproducible test.

## V77 authenticated BSD result — supersedes interim V77 reports

Run: [53220221009](https://github.com/ufukblt/Futbol/actions/runs/53220221009)
Commit: `abca2c09c0d183c0fa0a910eb22e7d14d903f6a8`
Job: `164808804133`
Conclusion: SUCCESS
Istanbul time: 2027-01-02 03:03:12–03:09:29 (UTC timestamps 00:03:12–00:09:29)

Observed in the sanitized run summary:
- Five-league dynamic mapping succeeded.
- 100 finished events were inspected, bounded to 20 per league.
- 511 raw response payloads were handled in runner-local temporary storage.
- 100/100 lineups had confirmed status available; predicted 0; missing/partial 0.
- 100/100 consensus odds were available.
- 96 team squad endpoints returned non-empty availability data.
- 2,941 player rows: 2,571 available, 302 injured, 42 doubtful, 26 suspended.
- 367 rows included injury type; 344 included expected return.
- 0 squad endpoint errors; no HTTP 429; collector error count 0.
- Team IDs missing: 0.
- 10 matches had estimated shot xG; measured/estimated/unknown flags must remain separate.
- The collector's exact HTTP response body hashing flag was true.
- Raw payload cleanup completed; only sanitized summary artifact retained.

Artifact: [18433083217](https://github.com/ufukblt/Futbol/actions/runs/53220221009/artifacts/18433083217), 9,805 bytes, 14-day retention, ZIP SHA-256 `60337cdc677273d3a7f5fedbbe2af49182ad06625a02e6f2b649e3e45fb9097b`.

Run #1 [53220161547](https://github.com/ufukblt/Futbol/actions/runs/53220161547) failed closed at season parsing; nested season parser fix in the above commit resolved the issue. The first failure was a safe validation failure, not evidence of provider outage.

## Interpretation and limitations

This successful run materially upgrades BSD from untested connectivity to a bounded authenticated five-league data-shape/coverage observation. It does NOT establish:
- that all 100 finished matches had measured xG (10 were estimated);
- match-level xG equals shotmap xG;
- injury/availability snapshots were available before kickoff;
- odds were observed at the upstream bookmaker publication time;
- historical point-in-time reproducibility;
- upstream third-party data rights or suitability for the intended betting-analysis use;
- 30-day prospective capture;
- eligibility for production or Phase 1 locks.

The sanitized summary reports `unavailable_players_known=0` and `unavailable_players_nonempty=0` at the event-level unavailable-player field, while the separate squad endpoint returned non-empty player statuses. These are different endpoints/semantics and must not be conflated.

## Existing architecture observed

- `offline_model_engine.py`: separate Form, xG and Harman50 research tracks; chronological same-day exclusion; independent Poisson score grids; provider-specific team-strength loaders and point-in-time filters.
- `forecast_locker.py`: exclusive-create append-only lock files, pre-kickoff timestamp gates, separate Form/xG/Harman keys, SHA-256 integrity and separate post-match audit.
- `python-regression-tests.yml`: broad unittest suite, OpenFootball multi-season validation, Deno type-check and compilation.
- Multiple provider workflows exist, including daily snapshot, PitchAPI, XGMind, OpenPlay, 11footy, ESPN, OpenLigaDB and BSD.

## Initial phase decisions

| Phase | Initial decision | Main reason |
|---|---|---|
| Phase 1 | NOT_ACCEPTED / HOLD | Historical integrity evidence exists, but source rights, PIT xG, current-season Bundesliga cluster validation and >=100 eligible rights-cleared prospective locks are not established by this audit. |
| Phase 2 | CONDITIONALLY_ACCEPTED for research only | Several providers have adapters and evidence; no unified source meets all fields, rights and PIT requirements. BSD is still quarantined. |
| Phase 3 | NOT_ACCEPTED | Existing Form baseline is reported, but fresh comparable three-window Form/xG/Harman validation and complete requested metrics are not available. |
| Phase 4 | PARTIALLY_IMPLEMENTED | Many workflows and utilities exist, but end-to-end reliable operation, backup/restore, monitoring, and >=100 verified prospective locks remain unproven. |

These are baseline decisions, not final closeout decisions. Detailed follow-up is required.

## V78 first regression findings and remediation

V78 isolated regression run [53221318743](https://github.com/ufukblt/Futbol/actions/runs/53221318743) exposed two pre-existing BSD collector test failures: test doubles returned the legacy three-item `request_json` tuple while the V77 collector expected four values including raw response bytes.

A compatibility path was added in V78:
- Four-item production responses continue hashing exact HTTP body bytes.
- Legacy three-item mocked responses are serialized deterministically and explicitly labelled `serialized_payload_fallback_not_wire_bytes`; they are never claimed as exact wire hashes.
- The collector still marks exact-body hashing only when the raw response bytes were actually supplied.

The same V78 run series added three tests for the forecast-lock hash verifier:
- Empty local public lock directory => `NOT_APPLICABLE_NO_LOCAL_LOCK_FILES`, decision HOLD, no false integrity failure.
- Valid lock => VERIFIED.
- Tampered lock => hard INTEGRITY_FAILURE.

This addresses the daily workflow failure observed in main run [53211802373](https://github.com/ufukblt/Futbol/actions/runs/53211802373): the private/remote lock pipeline produced no local public lock JSON files, and the verifier treated the empty local directory as an exit-code-1 failure despite reporting zero files checked. The V78 fix is isolated to V78; main was not changed.

## V78 isolated test result

Run [53221413807](https://github.com/ufukblt/Futbol/actions/runs/53221413807) — SUCCESS.
- Commit: `713d5e69fce18017ab016e5c4df6d4d7e5c32d95`
- 73 tests passed.
- Critical module compilation passed.
- Workflow provenance recorded at 2027-01-02 03:14:27 Istanbul.

Earlier V78 attempts failed before the compatibility patch and are retained as diagnostic evidence, not hidden.


## Full repository CI validation

The complete repository regression workflow was copied to an isolated V78 workflow and executed on V78 commit `d8fda99ff4b8f20b29b1d66bde511694492fcfca`.

Run [53221510131](https://github.com/ufukblt/Futbol/actions/runs/53221510131) completed SUCCESS. Provider collector tests, current Form-only audit batch preparation, pinned OpenFootball 2025/26 verification, five-league Form validation, multi-season 2014/15–2025/26 collection and validation, XGMind Edge Function type-check and Supabase integration script compilation all passed.

This validates the repository's existing regression/integration suite at that commit. It does not close the known Phase 1–4 data rights, prospective PIT, model completeness or production acceptance gates.
