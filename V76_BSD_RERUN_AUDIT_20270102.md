# V76 BSD rerun audit — 2027-01-02

## Executive result

A real authenticated BSD API probe completed successfully on the existing V65 workflow. This verifies that the repository's GitHub Actions environment had access to `BSD_API_KEY` and that the BSD API returned live responses for all five target competitions during this probe.

**This is provider connectivity and bounded data-shape evidence only. It is not Phase 1 acceptance, not proof of historical pre-match availability, and not approval to feed BSD data into the production model.**

## Latest completed successful run inspected

- Workflow: `BSD private five-league probe`
- Run ID: `52029583050`
- Run attempt: `2`
- Branch: `v65/autonomous-gap-closure-20261227`
- Head SHA: `0460c4c63dddd64de5647d13f15930ddf744b859`
- Job ID: `164805179994`
- Started: `2027-01-02 02:53:17` Istanbul (2027-01-01 23:53:17 UTC)
- Completed: `2027-01-02 02:54:08` Istanbul (2027-01-01 23:54:08 UTC)
- Result: `success`
- Artifact: `bsd-five-league-sanitized-summary`
- Artifact ID: `18433735369`
- Artifact SHA-256 (ZIP): `0ce135b7c2e1fad0a7218ee684b1f1cbb7f7129fa04d95bd5b641e9618ca45a6`
- Artifact size: 1,122 bytes; retention ends 2027-01-15 02:54:06 Istanbul.

The job log shows `BSD_API_KEY: ***`, confirming a non-empty secret was passed to the runner without exposing its value. The collector completed without API errors and the workflow deleted runner-local raw provider payloads after retaining only the sanitized summary.

## Request window and sample

The workflow was triggered as a pull-request run, so its manual inputs were blank and the workflow fallback selected:
- UTC date window: 2026-09-03 through 2026-12-31
- Status: `finished`
- Maximum events: 15
- Maximum events per league: 3
- Total event records inspected: 15

This was a historical finished-match sample, not a prospective pre-match snapshot.

## Dynamic league and season resolution

All five leagues resolved by country-scoped exact-name matching:

| Competition | Provider league ID | Season ID | Events returned by provider |
|---|---:|---:|---:|
| Premier League | 1 | 1058 | 161 |
| La Liga | 3 | 1307 | 142 |
| Bundesliga | 5 | 1091 | 117 |
| Serie A | 4 | 1375 | 140 |
| Ligue 1 | 6 | 1311 | 108 |

These IDs are observed provider identifiers, not permanent constants. The collector dynamically resolved them. The season detail objects were empty in the sanitized summary, so the year/season label itself still needs independent validation.

## Observed data coverage in the 15-match sample

| Check | Result |
|---|---:|
| Event details returned | 15/15 |
| Stats available | 15/15 |
| Non-empty shotmaps | 15/15 |
| Shots returned | 464 |
| Shots with non-null xG | 464/464 |
| Matches with match-level xG | 15/15 |
| Matches with shotmap xG | 15/15 |
| Matches with confirmed-lineup status available | 15/15 |
| Predicted lineups | 0 |
| Lineups missing/partial | 0 |
| Consensus odds available | 15/15 |
| Non-empty unavailable-player records | 0/15 |
| HTTP 429 responses | 0 |
| Collector errors | 0 |

The provider returned the shot fields `xg` and `xg_estimated`. No match in this small sample was flagged as containing estimated shot xG. This must not be generalized to all seasons or competitions.

## xG reconciliation

- Shotmap xG sum: 51.1892
- Match-level xG sum: 51.1100
- Sum of absolute per-match differences: 2.3034
- Matches with absolute difference <= 0.05: 8/15 (53.3%)

The near-equality of aggregate totals masks per-match differences. The 7/15 matches outside the 0.05 tolerance require investigation. Potential causes include provider calculation differences, shotmap completeness, timing/settlement, own goals, penalties, or different aggregation definitions; none is proven by this sample.

**Decision:** do not use this sample to calibrate or blend xG sources. Keep match-level and shot-level xG separate and preserve the provider's estimated/measured flag per observation.

## Limitations and unresolved gates

1. This sample is post-match finished data. It cannot prove that the same values existed before kickoff.
2. The workflow was on V65 and associated with PR #64; it was not a run of the V76 qualification branch.
3. The sample was capped at 3 matches per league, 15 total.
4. Provider season detail objects were empty in the sanitized result; verify 2026/27 season identity and date coverage from explicit season metadata.
5. The provider's odds `last_update_at` semantics are not upstream bookmaker publication timestamps; odds PIT remains unverified.
6. Unavailable-player data was empty for all 15 records. Empty must remain UNKNOWN/NOT RETURNED, not interpreted as no injuries.
7. Confirmed-lineup status availability does not establish pre-match lineup publication time or historical snapshot availability.
8. Upstream third-party rights and explicit permissibility for the intended betting use remain unresolved.
9. The sanitized artifact is retained temporarily. Raw payloads were intentionally not committed and were removed from the runner temp directory.

## Rerun status observed

- Run `52029583050`, attempt 2: completed successfully.
- Run `52029597645`: completed successfully, earlier attempt; separate artifact.
- Run `52029527814`, attempt 4: still showed `in_progress` when inspected; this is associated with PR #64. No artifact was available at that inspection time.
- Run `52029536194`, attempt 4: cancelled.
- Do not interpret a successful PR workflow as approval to merge PR #64. PR #64 remains unmerged under the project rules.

## Decision

**BSD = VERIFIED API CONNECTIVITY; CONDITIONAL RESEARCH CANDIDATE; NOT PRODUCTION-APPROVED.**

Next work should be a separate, V76-based, read-only/private probe with:
- explicit 2026/27 season metadata validation,
- a larger but bounded sample across all five leagues,
- independent xG reconciliation by match and side,
- measured/estimated/unknown xG stratification,
- availability/injury response-shape and missingness checks,
- no raw provider payloads in public Git history,
- no database writes and no model coefficient changes.

**Phase 1 remains HOLD.** No historical lock was created, no Supabase record was changed, no model was changed, no archive was modified, and neither PR #62 nor PR #64 was merged.
