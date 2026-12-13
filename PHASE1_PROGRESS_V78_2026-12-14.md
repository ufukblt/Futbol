# PHASE 1 progress — V78
Date: 2026-12-14 (Türkiye)

## Gate status
**HOLD** — no Phase 2 transition.

## Verified work in this update
- Added raw manifest SHA-256/byte-count verification to PitchAPI xG and lineup workflows.
- Added tests for valid payloads, mismatched hashes, missing payloads, and duplicate manifest keys.
- Added the previously omitted PitchAPI lineup normalizer tests to the regression suite.
- Added SHA-256 and byte-count verification for ESPN event-summary snapshots before extracting lineups.
- GitHub regression run \`49168404414\` succeeded after the ESPN hash-verification tests were added.
- Daily five-league ESPN snapshot run \`49168394271\` succeeded after the new extractor guard was added.

## 1. Real lineups
Latest daily ESPN run:
- \`confirmed_lineup_matches = 0\`
- \`NOT_PRE_KICKOFF = 4\`
- \`OUTSIDE_CONFIRMATION_WINDOW = 4\`
- No hash-integrity rejection was reported.
- PitchAPI Supabase lineup table remains at 0 rows.

This is a successful collection/extraction workflow, not a successful lineup data capture. The collector's next scheduled refreshes must be checked again when fixtures are within the 12-hour confirmation window. Until then, lineups remain UNKNOWN.

## 2. Shot-level xG
Latest Supabase counts:
- 1,786 shot rows across 61 distinct matches.
- Bundesliga: 11 matches / 363 shots.
- La Liga: 14 matches / 370 shots.
- Ligue 1: 11 matches / 317 shots.
- Premier League: 12 matches / 352 shots.
- Serie A: 13 matches / 384 shots.

Coverage is recent 7-day data only. The separate 60-day collection produced 400 match-level rows and no shot-level rows. The 60-day shot gap remains open.

## 3. Raw payload hash verification
New collections will now fail closed before normalization if any raw payload is missing, has a bad SHA-256, has a byte-count mismatch, or has a duplicate manifest key.
Historical PitchAPI raw payload files from earlier runs were deleted after ingestion. Their old stored hash values cannot be recomputed without original bytes; only format checks remain possible for those historical rows.
The next PitchAPI scheduled runs are the first live verification of the new raw-manifest gate.

## 4. Prospective locks
Supabase still has 9 immutable locks / 100 target:
- Bundesliga: 1 / 20 (19 remaining)
- La Liga: 2 / 20 (18 remaining)
- Ligue 1: 1 / 20 (19 remaining)
- Premier League: 2 / 20 (18 remaining)
- Serie A: 3 / 20 (17 remaining)

91 genuine new pre-kickoff locks remain. Five of the existing nine had already passed kickoff at the last check; four were still upcoming. Historical locks remain frozen. Do not fabricate or backdate records to meet the target.

## Next scheduled checks (Türkiye time)
- PitchAPI xG: 06:15.
- PitchAPI lineup: 06:45.
- ESPN daily snapshot: next run 02:25, then 08:25, 14:25, 20:25; confirm lineups only when within the 12-hour window.

## Current conclusion
The integrity controls and regression coverage are now in place and tested. Actual lineup capture, 60-day shot-level xG coverage, historical raw-payload rehashing, and 91 additional prospective locks remain incomplete. Phase 1 remains HOLD.
