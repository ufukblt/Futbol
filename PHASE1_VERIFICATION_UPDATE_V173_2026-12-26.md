# Phase 1 Verification Update V173 — 2026-12-26

## Executive decision

**Phase 1 remains HOLD. Phase 2 is not authorized.**

This update records the direct 60-day PitchAPI shot-xG integrity audit. It uses the latest immutable match snapshot per canonical provider match ID, not the stale canonical row when a later snapshot exists.

## 1. 60-day coverage

Window: 2026-10-27 through 2026-12-26 (inclusive).

The completed PitchAPI ingestion run (run ID 64) reported:
- 357 fixtures encountered.
- 350 accepted match rows.
- 7 rejected with `SHOT_DATA_UNAVAILABLE`; all seven diagnostics had `data.periods = null`.
- League counts among accepted rows: Bundesliga 63, La Liga 73, Ligue 1 54, Premier League 80, Serie A 80.

The seven rejected provider match IDs are:
`m_38RvUl`, `m_1R9McR`, `m_0or3DK`, `m_24ElGY`, `m_2Pe5Oq`, `m_3l5m57`, `m_393ypd`.

They were not inserted into the current match table, match snapshots, shot snapshots or match quarantine table. Their IDs and payload-shape diagnostics remain in the immutable `pitchapi_ingestion_runs` metadata. They are excluded from model features and are not counted as successful coverage.

## 2. Exact-hash shot-level audit

A direct Supabase audit selected the latest observation for each match across `pitchapi_match_xg` and `pitchapi_match_xg_snapshots`, then joined only shot rows with the exact selected `shot_payload_sha256`. Repeated shot observations were deduplicated by provider match ID + exact payload hash + shot key.

| Integrity check | Result |
|---|---:|
| Latest match versions | 350 |
| Valid shot + match SHA-256 pairs | 350/350 |
| Exact-hash shot payloads present | 350/350 |
| Shot-count parity | 350/350 |
| Home/away xG-sum parity | 350/350 |
| Unique shot rows after deduplication | 10,138 |
| Null shot xG values | 0 |
| Negative shot xG values | 0 |
| Conflicting shot-key signatures | 0 |
| Unknown-team shot rows | 0 |
| Maximum home xG delta | 0.000000 |
| Maximum away xG delta | 0.000000 |

Per-league audit:

| League | Matches | Unique shots | Home xG (match / shots) | Away xG (match / shots) |
|---|---:|---:|---:|---:|
| Bundesliga | 63 | 1,997 | 121.31 / 121.31 | 110.26 / 110.26 |
| La Liga | 73 | 2,055 | 129.94 / 129.94 | 99.40 / 99.40 |
| Ligue 1 | 54 | 1,483 | 93.86 / 93.86 | 70.64 / 70.64 |
| Premier League | 80 | 2,276 | 149.76 / 149.76 | 108.31 / 108.31 |
| Serie A | 80 | 2,327 | 130.84 / 130.84 | 114.03 / 114.03 |

The latest accepted match version for all 350 records came from the append-only snapshot history. This matters: a direct query of the canonical current-state table alone showed 21 older hash versions without matching shot rows. The V9 history reader and this audit correctly select the latest exact-hash snapshot; the older records remain preserved and are not rewritten.

Repeated observations were deduplicated without any conflicting shot-key signatures. The 10,138 count represents unique shot rows, not repeated ingestion observations.

## 3. Relationship to the 26 revised payloads

The 26 revised PitchAPI match payloads were separately checked in V171:
- 26/26 latest versions passed exact-hash shot-count and xG-sum validation.
- 713 latest-version shots were included in that revision-specific check.
- 0 unresolved payload conflicts remained in the V9 history reader.
- The six pre-existing forecast locks that reference revised hashes remain quarantined pending lock-level historical audit.

The 60-day audit above includes the latest selected versions, including those 26 revisions.

## 4. Release interpretation

The shot-level integrity condition for the 350 accepted matches passes. This does not mean all 357 encountered fixtures are usable: seven remain rejected due to missing period-level shot data.

The result does not clear PitchAPI for betting integration, redistribution or commercial model training. Internal-only rights restrictions remain in force. The audit also does not create new prospective locks or prove pre-match availability for the historical source rows.

## 5. Phase 1 status

Completed:
1. Latest-version exact-hash selection and validation.
2. 350/350 60-day accepted-match shot-count and xG-sum checks.
3. 10,138 unique shot rows checked; no null/negative xG or conflicting shot keys.
4. Seven unavailable-payload matches remain excluded with diagnostics preserved.

Still open:
1. Audit the six quarantined forecast locks separately; do not reactivate automatically.
2. Obtain written PitchAPI betting-integration and upstream-rights clarification.
3. Establish confirmed-lineup, injury and availability source coverage across all five leagues.
4. Resolve XGMind upstream rights and record-level point-in-time evidence.
5. Reach at least 100 new, rights-cleared prospective immutable locks across the five leagues.
6. Complete independent walk-forward and calibration acceptance.

**Final status: HOLD.** The 60-day shot-xG integrity audit passes for 350 accepted matches. Seven missing-period payloads remain excluded. No model promotion or Phase 2 transition is authorized.
