# V168 — Private lineup evidence reconciliation

Audit date: 2026-12-17  
Phase 1: OPEN / HOLD

## Supabase evidence checked

The private `pitchapi_lineup_snapshots` table currently contains 24 immutable snapshot rows across 6 distinct fixtures:

| League | Distinct fixtures | Snapshot rows |
|---|---:|---:|
| Premier League | 1 | 6 |
| La Liga | 1 | 6 |
| Bundesliga | 1 | 1 |
| Serie A | 3 | 11 |
| Ligue 1 | 0 | 0 |
| **Total** | **6** | **24** |

Further checks:
- All 6 fixtures have one distinct `lineup_payload_sha256` across their repeated snapshots; the repeated polls did not capture a changed lineup payload.
- No fixture has both home and away lineups marked confirmed.
- The sample covers only 4 of the 5 target leagues; Ligue 1 has no rows.
- These are predicted lineup snapshots, not confirmed team sheets.
- Repeated snapshots are not independent fixtures and must not be counted as separate observations in accuracy or calibration metrics.

## Interpretation

The PitchAPI sample is useful evidence that pre-kickoff predicted lineup snapshots can be stored with source IDs, observation times and payload hashes. It is not enough to estimate provider accuracy, train a probable-XI model, or claim five-league lineup coverage.

The earlier registry count of 16 rows across 4 fixtures was stale. The current count is 24 rows across 6 fixtures. The source registry was corrected without modifying the underlying snapshots.

## Next controls

1. Keep fixture-level sample size separate from snapshot-row count.
2. Compare each predicted XI with the eventual confirmed XI for the same fixture, using the earliest pre-kickoff snapshot and the final pre-kickoff snapshot as separate time horizons.
3. Do not count repeated identical payload hashes as independent predictions.
4. Add Ligue 1 coverage only after a real source payload is observed and hashed.
5. Do not infer injury status from missing predicted players.
6. Keep PitchAPI separate from StrikerAPI and LeagueSpy; rights for commercial betting use remain unresolved.
7. Reduce repeated polling where no payload change is observed, but preserve the first and last observation times needed to measure prediction revisions.

No model coefficients, canonical workbook rows, forecast locks, or audit records were changed.
