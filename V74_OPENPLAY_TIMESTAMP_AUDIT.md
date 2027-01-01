# V74 OpenPlay Timestamp and Point-in-Time Audit
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: PREMATCH_AVAILABILITY_UNVERIFIED

## Documented time fields
The data dictionary documents:
- `matches.date`: match date;
- `matches.kickoff`: kickoff time as given by source (local time);
- `matches.scraped_at`: when the match page was saved (UTC);
- event `minute`, `second`, `expanded_minute`, and `period`: in-match event timing.

No documented `source_published_at_utc` or `source_updated_at_utc` field was identified in the reviewed schema.

## Interpretation
`scraped_at` is a capture time for a match page. It is not evidence that the source data was available before kickoff. For a historical match event dataset, a scrape performed after the match is expected to contain post-match events and final outcomes. The README also describes OpenPlay as a static snapshot, with 2025/26 complete and 2026/27 not included.

Therefore:
- `scraped_at` must not be relabelled as source publication time;
- `first_seen_at_utc` may only be set from a real, independently observed first capture in our own pipeline;
- `snapshot_captured_at_utc` may record our actual download time, not a historical source observation time;
- `match_kickoff_utc` must be normalized from source date, local kickoff and verified venue timezone;
- `source_published_at_utc` and `source_updated_at_utc` remain MISSING unless supplied by source evidence.

## Point-in-time decision
Historical OpenPlay event/xG rows cannot be used as pre-match features for their own matches. The dataset can only be considered for post-match evaluation, descriptive analysis, or carefully designed historical training where the feature construction uses only earlier matches and the rights gate is cleared. It does not establish 100 genuine historical pre-match snapshots.

Status: `PREMATCH_AVAILABILITY_UNVERIFIED`.
