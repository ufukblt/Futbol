# PHASE 1 — V85: PitchAPI quota root-cause and rights recheck
Date: 2026-12-14
Status: HOLD — no source promotion, no Phase 2.

## 1. Actual PitchAPI 429 evidence (run 49177747527)
Fetched GitHub Actions job logs for job 151283090508. The run failed on its FIRST request:
`GET /v1/date/{date}?status=upcoming`
at 2026-12-13T23:17:14Z. Provider returned:
- HTTP 429
- `DAILY_QUOTA_EXCEEDED`
- `Retry-After: 6164` seconds
- message: daily limit 15,000 reached; reset 00:00 UTC.

The collector did not get as far as enumerating fixtures or requesting a single `/matches/{id}/lineups` endpoint. Thus this failed attempt spent no successful detail requests in that run. The 15,000 requests had already been consumed before the first fixture-list call. This does NOT prove the scheduled lineup workflow itself consumed the daily quota.

## 2. Workflow consumer audit
Inspected every workflow in `.github/workflows/` that references `PITCHAPI_API_KEY`:
- `pitchapi-lineup-snapshots.yml`: recurring 4x/day; `summary,lineups`; 3 UTC calendar dates (today through +2 days); date listing plus per-match detail calls.
- `pitchapi-live-verification.yml`: manual only, no cron; summary + shots.
- `private-provider-probe.yml`: manual only; can collect all default endpoints if manually dispatched.
- no second recurring workflow using the same key found.
- daily-free-snapshot uses other sources, not PitchAPI.
- StrikerAPI workflows use a different key.

Conclusion: scheduled internal consumers do not explain the full quota exhaustion. Plausible causes remain manual dispatches, another application using the same key, or an untracked consumer outside this repo. Secret values cannot be read, and no key-level usage dashboard data was available. Root cause remains UNKNOWN.

## 3. Collector inefficiency found — change deliberately deferred
Current `pitchapi_collector.py` calls the date endpoint once per day, then calls every selected detail endpoint for every target-league fixture returned, without checking kickoff proximity. The scheduled workflow asks for both `summary` and `lineups` on every upcoming fixture in the three-day calendar window, four times per day.

Potential improvement: use fixture kickoff timestamps to restrict lineup detail calls to a rolling pre-match window (e.g. <=48 hours, matching provider's documented prediction availability), and avoid repeat summary calls if they are not needed by lineup validation.
Do NOT implement until the actual kickoff field and timezone shape are verified from a real successful raw date response and unit tests are added. Current workflow did not retain a successful response artifact from the 429 run. No speculative schema changes.

## 4. PitchAPI official terms recheck — important correction to prior audit
Official terms page now exists and is dated 2026-12-11:
https://pitchapi.dev/terms
It says API use is permitted for commercial products, internal tools, research, publishing, and redistribution of returned data; it states no field-of-use restriction and no restriction on derivative works. It also disclaims availability/field/endpoint continuity.
Official pricing:
https://pitchapi.dev/pricing
Free: 15,000 requests/day, 600/min, current + previous season.
Official lineups docs:
https://pitchapi.dev/docs/lineups
Predicted lineup available up to about 48 hours pre-kickoff; `confirmed:false` denotes predicted; confirmed true near kickoff or after match.

Rights decision:
- Correct previous statement: it is no longer accurate to say PitchAPI has no terms page.
- Vendor terms support commercial use and redistribution of the data it returns.
- Terms do not explicitly mention machine-learning/model training, and do not explain upstream data provenance or warranties. No legal conclusion that upstream rights are cleared.
- Keep PitchAPI as conditional/limited candidate pending written clarification of upstream rights and model-training permission, but do not discard solely because no terms exist.
- Do not publish raw provider payloads to public GitHub; current workflow uses temporary storage and Supabase append-only ingestion.

## 5. Latest operational state
Latest GitHub Actions list checked at 2026-12-14T07:00Z:
- Python regression test run 49223555634 succeeded.
- No newer PitchAPI lineup run was present in latest 30 runs at check time.
Supabase recheck:
- lineup rows: 0
- forecast locks: 9
No new pre-match XI has been ingested. Do not count 9 locks as closure: target remains 100 genuine prospective locks, minimum 20 per league, with source timestamp/provenance and chronological evaluation gates.

## 6. Next executable sequence
1. Inspect the first scheduled lineup run after the quota reset (next expected scheduled trigger is 2026-12-14 09:45 UTC / 12:45 Türkiye); inspect provider quota headers and run result.
2. If date endpoint still returns 429, pause automated retries and investigate every external app using the same key; do not hammer provider.
3. If it succeeds, capture a private sanitized shape sample to establish kickoff field name/timezone; do not expose API key or raw response publicly.
4. Add tested rolling 48-hour lineup filter and quota-budget guard only after schema is known.
5. Ask PitchAPI in writing to confirm upstream data rights and permission for model training/derived training datasets.
6. Keep Big Balls blocked until its terms are final; StatsBomb historical-only for this five-league prospective lineup objective; keep source datasets separate.

## Phase 1 gate
Still HOLD. Phase 2 remains blocked. No synthetic timestamps, no retroactive forecast locks, no provider mixing, no coefficient changes.
