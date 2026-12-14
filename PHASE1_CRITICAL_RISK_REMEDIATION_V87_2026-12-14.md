# Phase 1 Critical Risk Remediation — V87
Date: 2026-12-14 UTC
Status: Phase 1 remains HOLD. No phase transition authorized.

## Scope
Remediation was limited to verified collector risks. Forecast history, model coefficients, source attribution, and existing lock rows were not changed.

## Risk 1 — Excessive lineup endpoint requests outside the useful pre-match window
Finding: the scheduled collector queries upcoming fixtures across today through +2 days. Before this change it requested lineup details for every selected-league fixture in that window, even where kickoff was more than 48 hours away.

Remediation:
- Added `--lineup-max-hours`.
- When enabled, it requires the summary endpoint and uses the match summary's `date` + `time_utc` fields to calculate a verified UTC kickoff.
- The collector requests `/lineups` only when kickoff is in the future and within the configured window.
- Unknown/unparseable kickoff timestamps fail closed: lineup request is skipped and a machine-readable error is written.
- Distant fixtures retain their summary record; no fixture is silently relabeled as having no lineup.
- Scheduled workflow now uses a 48-hour lineup window.
- This reduces lineup-detail calls, not the fixture date-index or summary calls. No unsupported claim is made about total API quota reduction.

## Risk 2 — Regression test initially exposed a time parser defect
The first test run failed because Python does not parse a standalone HH:MM:SS string as a datetime. Corrected the parser to combine the provider's separate date and UTC clock fields. Added tests for distant-fixture skip and fail-closed behavior when summary is absent.
- Final collector source commit: 63f10806f439697187532dffd72d93b2b3711097
- Regression tests: run 49235210645 — SUCCESS
- Source collector tests: run 49235210622 — SUCCESS
- Earlier failed runs are retained as audit history; they were superseded by the passing runs above.

## Risk 3 — Predicted XI accuracy cannot yet be proven
The existing ingestion validates 11 unique player IDs per side, source hashes, provider match identity, and pre-kickoff timestamps. That proves structural integrity, not that the predicted players match the official starting XI.
- Current stored lineups remain provider predictions unless both sides are explicitly marked confirmed.
- No official XI verification was fabricated or inferred from roster membership.
- Independent, club/league-published starting-XI evidence and player-by-player comparison remain an open validation gate.
- Existing workflow only ingests pre-kickoff snapshots; do not count post-kickoff lineup updates as pre-match evidence.

## Risk 4 — Prospective forecast lock coverage
Current lock audit:
- Premier League: 2 prospective locks
- La Liga: 2
- Bundesliga: 1
- Serie A: 3
- Ligue 1: 1
Total: 9 prospective locks.
Target remains at least 20 per league and 100 total. Existing locks were not edited or backfilled. This gate cannot be completed honestly without accumulating real future fixtures and immutable pre-kickoff forecasts.

## Risk 5 — League coverage of pre-match lineup snapshots
Latest DB query showed:
- Premier League: 2 pre-match snapshots
- La Liga: 2
- Serie A: 4
- Bundesliga: 0
- Ligue 1: 0
All currently stored rows were not confirmed on both sides in that query. This is not proof of final XI accuracy.

## Remaining Phase 1 blockers
1. Accumulate genuine prospective forecast locks to >=20 in each of five leagues.
2. Collect pre-kickoff confirmed lineup evidence and independently compare it with provider predictions.
3. Establish repeated prospective evaluation windows without post-kickoff leakage.
4. Complete league-by-league missingness and source-rights evidence, including written clarification where model-training permission is ambiguous.

## Guardrails preserved
- No fabricated historical timestamps or synthetic forecast locks.
- No post-kickoff data used as pre-kickoff inputs.
- Provider tracks remain separate.
- No model coefficient changes.
- Missing or unverified fields remain UNKNOWN.
- Phase 2/3 remain blocked until all closure gates are evidenced.

## Deployment note
The scheduled PitchAPI workflow was triggered by the workflow update and was pending at report creation. Its live execution result must be checked separately; passing unit tests do not prove provider/API runtime success.
