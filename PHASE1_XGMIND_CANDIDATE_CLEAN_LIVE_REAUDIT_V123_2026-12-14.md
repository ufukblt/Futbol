# V123 — XGMind candidate-clean live database re-audit
Date: 2026-12-14
Project: ufukblt/Futbol
Database: Supabase project lkxrcrwvcloqdlwyvbdv

## Scope
Read-only re-audit of the current raw XGMind archive excluding rows in public.xgmind_public_archive_quarantine. No source data, quarantine rows, views, grants, or model coefficients were modified.

## Current counts
- Raw archive: 7,601 rows.
- Quarantined known foreign-competition rows: 882.
- Candidate-clean population: 6,719 rows.
- Candidate-clean league counts:
  - Germany / Bundesliga: 1,170
  - Spain / La Liga: 1,469
  - France / Ligue 1: 1,198
  - England / Premier League: 1,432
  - Italy / Serie A: 1,450

## Live structural checks on the 6,719 candidate rows
All checks returned zero failures:
- Duplicate composite match keys (country, league, season_year, match_date, home_team, away_team): 0 groups.
- Missing home/away xG pairs: 0 rows.
- Missing or malformed source_snapshot_sha256: 0 rows.
- Missing or malformed match_payload_sha256: 0 rows.
- Future-dated matches: 0 rows.
- Missing country or league_code: 0 rows.

These results establish structural consistency only. They do not establish that every historical match belongs to the named official competition, that xG values are accurate, or that the source's claimed license/training rights are valid.

## Season coverage observed in live database
Counts are candidate-clean rows, with both xG values present in every row:
| League | 2022 partial | 2023 | 2024 | 2025 | 2026 as of 2026-11-08 |
| Premier League | 193 | 380 | 380 | 379 | 100 |
| La Liga | 211 | 380 | 380 | 379 | 119 |
| Bundesliga | 171 | 306 | 306 | 306 | 81 |
| Serie A | 201 | 380 | 379 | 380 | 110 |
| Ligue 1 | 190 | 306 | 306 | 306 | 90 |

Important: season_year 2022 is partial and starts in January 2023; do not treat it as a complete 2022/23 season. 2026 is a partial 2026/27 season, not a full-season count. One or two missing fixtures in several full-season groups require match-level reconciliation against official schedules before claiming complete coverage.

## Team/competition authenticity gate
- 2026/27 team roster verification previously matched 500/500 candidate rows to official team membership using exact team-name joins.
- This only validates 2026/27 club membership, not earlier seasons or every match's competition assignment.
- Do not extrapolate the 2026/27 roster result backwards.
- Do not remove additional rows based on fuzzy name matching. Build explicit season-specific team aliases and official membership crosswalks first.

## Provider and licensing gate
- Public XGMind repository states CC BY 4.0 and describes a 30-day lagged archive, but upstream data provenance and the exact rights chain remain unverified.
- Historical match records are not proven to have been captured before kickoff. source_updated_at is not a substitute for observed_at_utc.
- XGMind is not approved as a production pre-match input or commercial model-training source yet.

## Practical decision
Keep the candidate-clean view restricted and separate from all approved model input tables. It may be used for controlled, non-production structural/benchmark QA only, subject to rights review. Do not blend XGMind with Football Charts, PitchAPI, StrikerAPI or other xG providers.

## Next remediation
1. Obtain the official match lists for every league-season from 2022/23 through 2026/27.
2. Create explicit season-specific official team aliases and match crosswalks.
3. Reconcile missing/extra fixtures one by one; quarantine only with an explicit evidence-backed reason.
4. Obtain written confirmation of source provenance, CC BY 4.0 chain, model-training permission, commercial use, retention and redistribution.
5. In parallel, continue Football Charts team-xG and odds ingestion only within the plan's verified usage rights; use StrikerAPI for prospective shot-level capture only after a real key and successful capture test.

## Phase status
XGMind candidate archive: STRUCTURALLY PASSED, COMPETITION AUTHENTICITY PARTIALLY VERIFIED, RIGHTS UNVERIFIED, PRE-KICKOFF TIMING UNVERIFIED.
Phase 1 remains OPEN.
