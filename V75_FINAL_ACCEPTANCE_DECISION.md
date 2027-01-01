# V75 Final Acceptance Decision
Date: 2027-01-02 (Europe/Istanbul, UTC+3)

## OpenPlay
Decision: C — RESEARCH CANDIDATE, NOT APPROVED.
- The public Python client clarifies the intended data repository and tag.
- The expected data repository and data-v0.1.0 release still return HTTP 404.
- The accessible Python package release has zero attached assets.
- Upstream WhoScored/Opta rights remain unresolved.
- Raw data quality, dataset hashes and point-in-time availability cannot be tested without original bytes.

## Open-Matchday
Decision: NOT APPROVED FOR THIS PROJECT'S PRODUCTION/BETTING MODEL.
- Five 2026/27 results CSVs were independently parsed from pinned upstream commit 50636d7ac71b48885728c395d62ecc861f0c5164.
- 764 rows: zero duplicate composite keys, zero missing date/home/away, zero invalid scores and zero full-time result mismatches.
- Only 36/764 matches (4.71%) had both home_xg and away_xg populated; Ligue 1 had 0/126.
- xG values present were finite and non-negative, but source-level xG provenance is unknown.
- 58 odds fixture rows across five leagues had update_utc before kickoff_utc. All shared one timestamp; source code establishing timestamp semantics was not found. Chronology is partially verified, authenticity of source observation is unverified.
- Dataset disclaimer limits use to informational/non-commercial purposes and retains upstream terms. Betting/commercial use is not cleared.

## Phase 1
Decision: HOLD.
- Current Supabase SELECT-only re-audit: 504 locks total; 504 have lock/cutoff/creation timestamps before kickoff.
- 39 OpenFootball CC0 rights-audit locks (10 PL, 10 La Liga, 9 Bundesliga, 10 Serie A, 0 Ligue 1) are the only free-only rights-cleared subset found in this query.
- Those 39 have no corresponding integrity-audit rows. They are not accepted as verified Phase 1 locks.
- 39 StrikerAPI locks are excluded because the source is paid.
- 390 Open-Matchday locks are marked NON_COMMERCIAL; excluded.
- Phase 1 eligible, integrity-verified lock count established by V75: 0.
- The 20-per-league threshold is not met.

## Safety
No main branch changes, no PR #62/#64 merge, no Supabase writes, no model changes, no archive/lock mutations, and no raw provider payloads committed.
