# V148 — PitchAPI shot-level xG integrity and snapshot-version reconciliation
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Shot table inventory
Private Supabase public.pitchapi_shot_xg_snapshots:
- 2,358 append-only shot observations.
- 64 distinct provider match IDs.
- 1,881 distinct provider_match_id + shot_key identities.
- 477 repeated observations across later ingestion runs. Repeated groups have multiple observed_at timestamps but unchanged shot payload hashes; these are repeated snapshots, not distinct shots.
- 54 of the 64 match IDs also have a row in pitchapi_match_xg; 10 shot-only match IDs remain unmatched to the current match-summary table.

## Correct reconciliation method
The match-level xG row stores the SHA-256 of the exact shot payload used by the normalizer. Therefore a valid comparison must join on both provider_match_id AND shot_payload_sha256, then deduplicate by provider_match_id + shot_payload_sha256 + shot_key. Joining only on match ID mixes different snapshot versions and produces false discrepancies.

## Exact result
Among the 54 matches with both shot and match-summary records:
- 49 have a shot payload hash equal to the match-summary row.
- For all 49 same-hash matches, deduplicated shot count equals the match-level home_shots + away_shots exactly (49/49).
- For all 49 same-hash matches, home and away shot xG sums equal match-level xG exactly to four decimals (home MAE 0.0000, away MAE 0.0000; 49/49 both within 0.02).
- 5 matches have a different shot_payload_sha256 from the match-summary row. These are not comparable as a single snapshot. Keep them quarantined from shot-sum reconciliation until the exact matching snapshot version is available.
- 10 shot-only match IDs have no match-summary row in the current table; keep them as unmatched, not as complete match records.

## Operational rule
1. For any shot-to-match xG audit, join on provider_match_id + shot_payload_sha256.
2. Deduplicate repeated observations only within the same payload hash using provider_match_id + shot_payload_sha256 + shot_key.
3. Do not collapse different payload hashes into one shot set.
4. Preserve every observation timestamp and ingestion_run_id; repeated identical snapshots are evidence that the provider did not change, not extra shots.
5. Do not delete append-only historical observations.
6. Quarantine 5 snapshot-version mismatches and 10 shot-only IDs until their matching summary/crosswalk is resolved.

## Consequence
PitchAPI shot-level xG is internally consistent with its match-level xG on all 49 directly comparable same-hash fixtures. This validates the normalization and shot identity logic for those fixtures, not the provider's xG model accuracy or upstream rights. It does not resolve the material differences against canonical xGTables/Sportmonks (V147).

No model coefficients changed; no forecast values were overwritten; no new source was promoted to production.
