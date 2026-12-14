# V151 — PitchAPI payload-version conflicts resolved against shot-level snapshots
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Finding: five changed payload hashes are real provider revisions
Querying the append-only public.pitchapi_match_xg_snapshots table identified five match IDs with two distinct shot payload hashes. The later observations were compared with the exact-hash shot rows in public.pitchapi_shot_xg_snapshots.

| League | Fixture | Earlier xG (H-A) | Latest xG (H-A) | Revision |
|---|---|---:|---:|---|
| Premier League | Sunderland – Nottingham Forest | 2.04–2.09 | 2.25–2.12 | xG changed |
| Premier League | Arsenal – AFC Bournemouth | 3.94–1.73 | 3.94–1.73 | shot payload changed; aggregates unchanged |
| Serie A | Inter – Torino | 2.68–1.13 | 2.83–1.12 | xG changed |
| Serie A | Lazio – Roma | 2.14–1.74 | 2.14–1.75 | away xG changed slightly |
| Ligue 1 | Lorient – Lille | 2.99–0.45 | 3.20–0.99 | xG changed materially |

All five latest hash versions have a matching shot snapshot set. After deduplicating repeated observations by provider_match_id + shot_payload_sha256 + shot_key:
- Shot counts match the match summary for all five latest versions.
- Home and away shot xG sums match the match-level xG exactly to the stored precision for all five latest versions.
- The older hash versions do not currently have corresponding shot-level payload rows, so the earlier shot-level detail is unavailable. Their summary snapshots remain preserved.

## Why raw sums initially appeared inflated
The shot table is append-only and the same shot payload may be observed repeatedly across ingestion runs. Summing every observation multiplies the xG total. The correct rule from V148 is mandatory: deduplicate by provider_match_id + shot_payload_sha256 + shot_key before summing. The corrected query returns exact xG parity for all five latest payload versions.

## Interpretation
- These are provider data revisions, not duplicate fixtures or score changes.
- The provider changed xG values for four of the five matches; one match had changed shot-payload hash but unchanged aggregate xG.
- Latest versions are internally consistent between shot and match xG.
- Older versions are not shot-auditable because their exact-hash shot rows are absent; do not reconstruct them from newer shots.
- Merge policy remains latest observed_at_utc per provider_match_id, while preserving the prior hashes and observations in the append-only snapshots table.

## Code and test status
V150 changes to merge_pitchapi_history.py now emit a sanitized conflict detail list containing match ID, each hash/source/observation time and the selected latest version. The associated test checks that the selected version is reported correctly.
Regression runs 49339866312, 49339879143 and 49339965504 completed successfully.

## Decisions
1. Keep latest-version selection for feature history only when its observed_at_utc precedes the target input cutoff.
2. Preserve all older snapshot rows; never overwrite or delete.
3. Do not use older hash rows as shot-level evidence when their corresponding shots are absent.
4. Keep all source versions and xG provider identity separate; no blending or coefficient changes.
5. Expand shot snapshot coverage for any future payload revisions, and continue using exact-hash reconciliation.

No new data source was promoted. No raw payloads were committed publicly. Phase 1 remains open.