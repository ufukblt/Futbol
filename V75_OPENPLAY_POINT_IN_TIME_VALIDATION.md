# V75 OpenPlay Point-in-Time Validation
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: PREMATCH_AVAILABILITY_UNVERIFIED

The client package exposes historical matches/events/shots and a static data release. No documented historical source publication or first-observed timestamp was found in the inspected client interface. V74 documents matches.scraped_at as a page capture time, not source publication time.

Required fields remain distinct:
- match_kickoff_utc
- source_published_at_utc
- source_updated_at_utc
- first_seen_at_utc
- snapshot_captured_at_utc

Do not infer pre-match availability from scraped_at, release date, file modification time or today's download time. Do not use a match's own post-match event data as its pre-match features. Historical data may only be used for subsequent-match features when the feature's observation time is demonstrably before the subsequent match's cutoff and the rights gate is cleared.

Eligible OpenPlay pre-match locks added by V75: 0.
