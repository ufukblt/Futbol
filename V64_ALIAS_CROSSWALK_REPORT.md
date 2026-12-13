# V64 Team Alias Crosswalk Report

The source-scoped alias registry is `team_alias_registry_v64.json`. All accepted mappings are league- and provider-specific. Canonical target keys are shared across equivalent source names; no fuzzy matching is used for acceptance.

## 2026/27 roster crosswalk

| League | OpenFootball | Open-Matchday | ESPN observed roster |
|---|---:|---:|---:|
| Premier League | 20/20 | 20/20 | 20/20 |
| La Liga | 20/20 | 20/20 | 20/20 |
| Bundesliga | 18/18 | 18/18 | 18/18 |
| Serie A | 20/20 | 20/20 | 20/20 |
| Ligue 1 | 18/18 | 18/18 unique teams | 16/18 |
| **Total** | **96/96** | **96/96** | **94/96** |

OpenFootball and Open-Matchday canonical team ID sets match across all five league rosters. ESPN aliases are a subset of the Open-Matchday canonical set. ESPN did not expose AJ Auxerre and Toulouse FC in the persisted 15-day comparison window; these remain UNKNOWN and are not inferred.

## Identity and freshness limitations
- OpenFootball roster aliases are derived from upstream 2026/27 files with upstream commit `e6744429ee395bc86f247348c6184bb08d4eb361`, dated 2026-09-22. This is identity crosswalk evidence only; the snapshot is stale under the 72-hour data gate.
- Alias roster coverage does not establish current fixtures/results or score agreement.
- Strict Open-Matchday ↔ ESPN reconciliation matched 90/90 records in the current comparison window: PL 27, La Liga 19, Bundesliga 17, Serie A 19, Ligue 1 8. It validates fixture identity/kickoff only, not score correctness.
- The other 1,662 fixtures are outside the persisted ESPN comparison window, not confirmed mismatches.

## Controls
- Source-specific and league-specific alias maps.
- Normalized duplicate alias keys are rejected.
- Unknown aliases remain unmatched.
- Canonical match IDs preserve league, season, UTC kickoff and home/away direction.
- No source overwrites another.

## Validation
Latest PR CI run 49041340541 passed 167 Python tests and strict source QA. The crosswalk tests verify full roster counts, canonical ID consistency, source scope and normalized collision rejection. This does not prove current OpenFootball result freshness or full-season ESPN availability.
