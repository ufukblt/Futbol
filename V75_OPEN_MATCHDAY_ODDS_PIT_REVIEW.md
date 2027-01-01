# V75 Open-Matchday Odds Snapshot and PIT Review
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Upstream immutable ref: 50636d7ac71b48885728c395d62ecc861f0c5164

## Observed odds_fixtures files

| League | Rows | Unique match IDs | update_utc present | update_utc before kickoff |
|---|---:|---:|---:|---:|
| Premier League | 20 | 20 | 20 | 20 |
| La Liga | 10 | 10 | 10 | 10 |
| Bundesliga | 1 | 1 | 1 | 1 |
| Serie A | 20 | 20 | 20 | 20 |
| Ligue 1 | 7 | 7 | 7 | 7 |
| **Total** | **58** | **58** | **58** | **58** |

All 58 rows show update_utc = 2027-01-01T06:10:48Z, which is 2027-01-01 09:10:48 Europe/Istanbul. Each corresponding kickoff_utc is later than update_utc. The source build_summary.json has generated_utc = 2027-01-01T06:10:33Z (09:10:33 Istanbul), 15 seconds before the odds update_utc field.

## Interpretation — candidate evidence only
This is a promising lead: a stable match_id, kickoff_utc, update_utc, bookmaker count and odds fields exist, and all sampled update_utc values precede the scheduled kickoff. However:
- No build/source code was found in the upstream repository tree to establish exactly how update_utc is assigned.
- The same timestamp appears on every row, 15 seconds after build_summary generation. It may represent the aggregator's build/snapshot time rather than the provider's original observation time or first_seen time.
- No archived prior versions were inspected to establish immutable historical snapshots.
- No source observation receipt, provider timestamp or raw API response was available to corroborate the timestamp.
- The disclaimer expressly restricts the dataset to informational/non-commercial use and says upstream provider terms apply.

Therefore classify update_utc as a publisher-supplied snapshot/update timestamp that is chronologically before kickoff in this particular snapshot, but not yet a fully authenticated provider observation timestamp. PIT status: PARTIALLY_VERIFIED for chronology; UNVERIFIED for timestamp semantics and rights.

## Strict conclusion
Do not use these odds rows to create Phase 1 forecast locks or model features. They are not eligible until timestamp semantics and rights are clarified in writing and upstream source permissions are established. No historic locks were created or backfilled.
