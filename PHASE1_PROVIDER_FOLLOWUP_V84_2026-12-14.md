# Phase 1 — provider follow-up and quota audit V84
Date: 2026-12-14
Status: HOLD

## New provider candidate: Big Balls Sports Data
Official product page: https://bigballsdata.com/soccer-api
Pricing: https://bigballsdata.com/pricing
Rate limits: https://bigballsdata.com/docs/rate-limits
Terms: https://bigballsdata.com/legal/terms
Coverage: https://bigballsdata.com/coverage

Claims visible on provider pages:
- Premier League, La Liga, Bundesliga, Serie A and Ligue 1 are listed.
- `GET /v1/stored/matches/{id}/lineups` is listed as a Free endpoint.
- Free plan is 1,000 requests/day and 100/minute; GitHub-linked accounts are advertised at 2,000/day.
- Free access is limited to the current season.
- Stored lineups are described as starting XI + bench when published.

Critical legal finding:
- The official Terms of Service page says its effective date is "pending public launch" and calls itself an "initial draft" that should be reviewed with legal counsel before relying on it for compliance.
- The draft terms prohibit raw-feed resale and say data completeness/accuracy/availability is not warranted.
- No explicit permission for model training, betting-related model use, or redistribution of derived training datasets was established in the inspected terms.
- Therefore this is NOT an approved source for production or model training. Do not send user data or use it for live production until provider publishes binding terms and upstream data rights are clarified.

Live API validation:
- Public marketing/docs pages were inspected.
- The live `/v1/coverage` API endpoint could not be reached through the available GitHub connector (it only accepts GitHub URLs).
- Authenticated lineup endpoint was not tested because no Big Balls API key is available in the project environment.
- No successful fixture or lineup payload has been observed. Candidate remains UNVERIFIED.

## StatsBomb Open Data exact coverage check
Official repository: https://github.com/hudl/open-data
Official `data/competitions.json` inspected.
- 1. Bundesliga: 2023/24 and 2015/16 seasons listed.
- La Liga: 2020/21 listed.
- No Premier League, Serie A or Ligue 1 entries were found in the inspected competition catalogue.
- Repository includes per-match lineups and events; source requests attribution to StatsBomb when publishing research.
Decision: useful historical research sample only; does not cover all five leagues and is not a prospective lineup feed.

## PitchAPI quota/workflow audit
Repository workflows inspected:
- `.github/workflows/pitchapi-lineup-snapshots.yml`: only recurring scheduled workflow found using `PITCHAPI_API_KEY`; four schedules daily at 03:45, 09:45, 15:45, 21:45 UTC. Each run collects date fixtures then summary + lineups per match.
- `.github/workflows/pitchapi-live-verification.yml`: manual workflow; no cron schedule remains. Collects summary + shots, not lineups.
- `.github/workflows/private-provider-probe.yml`: manual only; no schedule.
- `.github/workflows/daily-free-snapshot.yml`: does not use PitchAPI key.
- StrikerAPI workflows use a different key.
Conclusion: no second recurring PitchAPI consumer was found in the current workflow directory. Manual runs may still consume quota. Do not claim the quota issue is resolved. The failed lineup run (49177747527) failed at the initial provider request with HTTP 429 DAILY_QUOTA_EXCEEDED. No later lineup run appears in the latest 100 runs inspected after the V83 regression run.

## Next safe actions
1. Do not rerun PitchAPI during an unknown quota state; allow the next scheduled run and inspect logs first.
2. Before any manual provider test, use the smallest possible request window and only the lineup endpoint after obtaining a confirmed fixture ID from a no-cost schedule source.
3. Keep the PitchAPI xG workflow unscheduled.
4. Big Balls candidate stays blocked until its ToS becomes final and explicit model-training/upstream rights are confirmed; only then perform a one-fixture authenticated test.
5. StatsBomb stays historical-only and separate.
6. All successful records must retain source, match identity, retrieved_at_utc, pre-kickoff status, confirmed/predicted state, raw SHA-256, and per-side 11 unique starter validation.
7. No new forecast locks from retrospective or unverified data.

## Current closure state
- Supabase lineup rows: last verified 0.
- Forecast locks: last verified 9.
- Required genuine prospective locks: 100 total, minimum 20 per league.
- Phase 1 remains HOLD; Phase 2 blocked.
