# V77 BSD Point-in-Time Audit

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v77/bsd-independent-validation-20270102

## Status: PARTIAL IMPLEMENTATION / PROSPECTIVE EVIDENCE NOT STARTED

V77 now records collector retrieval time and hashes the exact HTTP response body bytes. The private runner stores raw bodies temporarily and deletes them after execution.

Still missing:
- repeated captures of identical upcoming fixtures;
- append-only revision history across runs;
- explicit per-field provider updated_at and last_update_at extraction into sanitized metrics;
- proof of upstream publication/first-seen time;
- 30 consecutive days of prospective capture.

BSD last_update_at must not be treated as bookmaker publication time. A capture before kickoff proves only that BSD returned the value at the capture time.
No historical PIT records may be backfilled from current responses.
