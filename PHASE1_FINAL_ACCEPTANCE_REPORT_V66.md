# Phase 1 Final Acceptance Report V66

Date: 2027-01-01 (Europe/Istanbul)
Repository: ufukblt/Futbol
Audit branch: `v66/phase1-gap-audit-20270101`
Base commit: `123dfa3926b474a14485680bbe301c4ddb6747f9`

## Decision

**PHASE 1: HOLD — NOT COMPLETE.**
**PHASE 2: CLOSED.**

## Verified
- PR #64 remains open, draft and unmerged.
- Exact PR head regression workflow run `52036683443` completed successfully.
- Team identity CSV counts: 121 global teams, 342 aliases, 288 memberships across 2024/25, 2025/26 and 2026/27.
- XGMind live DB structural checks: 7,756 rows, 7,756 unique provider match IDs, 918 quarantined rows, 6,838 non-quarantined rows, no missing/invalid checked hashes, no missing source_updated_at, 19 complete source snapshot manifest rows.
- PitchAPI live DB structural checks: 394 current match-xG rows, 26 quarantined rows, 1,588 match snapshots, 23,142 shot snapshots; no invalid hash shapes or missing observed_at in those checked tables.
- Forecast locks: 504 unique rows, all strictly pre-kickoff, all record hash shapes valid.
- Football Charts pipeline table exists with RLS and has zero ingested rows.
- BSD bounded probe has 15/15 shotmaps and 445/445 measured non-null shot xG; xG aggregate reconciliation is only 9/15 within 0.05.

## Open blockers
1. XGMind live database 7,756/918/6,838 differs from main rights registry/report 7,684/917/6,767. Reconcile the 72-row and one-row delta to source snapshot, commit/blob, ingestion run and quarantine evidence.
2. XGMind upstream rights and record-level capture/observation time remain unresolved.
3. PitchAPI historic report cohorts do not yet reconcile to live DB totals. Reconstruct 447/26/713/775 and 403/6 claims by immutable IDs and ingestion runs. The live 587-lineup table has seven confirmed-both records: La Liga 3, Serie A 2, Premier League 2, Bundesliga 0, Ligue 1 0; all seven were observed before kickoff but remain historical and rights-excluded.
4. PitchAPI betting integration and upstream rights remain unresolved. Six individual forecast locks remain integrity-quarantined because their feature histories contain conflicting PitchAPI snapshot hashes; their lock record hashes match their integrity audit hashes, but that does not clear the conflicts.
5. BSD match-level xG aggregate discrepancy remains unresolved; upstream rights and prospective squad relevance remain open.
6. Team identity only covers three seasons; provider aliases remain missing for ESPN, PitchAPI, XGMind, 11footy and BSD.
7. Football Charts has zero ingested rows pending user-owned GitHub Actions secret.
8. Confirmed XI and structured injury/availability acceptance is not demonstrated for all five leagues.
9. Only 39 distinct rights-cleared Form V2 locks exist, across four leagues. There are zero eligible xG-only, Harman-only or combined locks. The 100-lock / 20-per-league gate fails.
10. Full same-match five-league Form/xG/Harman/Poisson walk-forward comparison with bootstrap intervals is not evidenced.

## Lock summary

| Model track | Current total | Rights-cleared eligible |
|---|---:|---:|
| Form V1 | 390 | 0 |
| Form V2 | 39 | 39 |
| PitchAPI full Form+xG+Harman | 75 | 0 |
| xG-only | Not evidenced as eligible | 0 |
| Harman-only | Not evidenced as eligible | 0 |
| Combined model | 75 | 0 |

Eligible Form V2 per league: Bundesliga 9; La Liga 10; Premier League 10; Serie A 10; Ligue 1 0.

## Changes and safety

The V66 audit branch was created from PR #64 head `123dfa3926b474a14485680bbe301c4ddb6747f9`. The eight requested audit deliverables are written to this branch. The XGMind source_rights_registry.csv row was also corrected on this branch to reflect live database counts, without changing its restricted rights status. No Supabase write or migration was run. No API key was requested. No main-branch update, PR merge, model coefficient change, historical lock change or canonical workbook change was made.

## Required next remediation

- Reconcile XGMind live row delta without deleting or rewriting history.
- Reconstruct PitchAPI historical cohorts from snapshot IDs and ingestion_run_id.
- Inspect each of the seven confirmed-both PitchAPI lineup snapshots by league and source rights.
- Audit rights decisions and full per-lock provenance.
- Keep disputed/uncleared providers quarantined.
- Activate Football Charts only when the user-owned secret is independently configured.
- Build a new, prospective lock cohort only from sources cleared for the intended private model use.
- Run the full model comparison only when common eligible data coverage exists.

No gate is waived. No synthetic, duplicated or backdated lock is counted.

**Final Phase 1 status: HOLD.**
