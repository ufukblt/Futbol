# Phase 1 critical remediation — V80
Date: 2026-12-14 (Türkiye)
Status: HOLD. Critical code and scheduling fixes committed; real provider ingestion and coverage gates remain open.

## Changes applied
1. PitchAPI collector filter bug fixed. The requested fixture filter (`upcoming`, `played`, `all`) is now held in `fixture_status`; HTTP response code is stored separately as `http_status`. This prevents a 200 response from replacing the filter value on subsequent dates.
2. Collector now rejects unsupported fixture-status values before making network requests.
3. Added a two-day regression test that verifies `status=upcoming` is preserved on both date requests, plus an invalid-status test.
4. PitchAPI lineup workflow now runs four times daily at 03:45, 09:45, 15:45 and 21:45 UTC (06:45, 12:45, 18:45, 00:45 Türkiye). The earlier once-daily schedule was too sparse to reliably observe confirmed XIs close to kickoff.
5. Rebuilt the lineup workflow's OIDC ingestion Python heredoc after detecting literal newline escapes that made the embedded Python invalid. It now reports predicted and confirmed counts separately, and reports rejection reasons when no eligible lineup exists.
6. XGMind draft lock routine rejects inputs older than 14 days and uses the actual execution time for the immutable lock timestamp. No backdated locks.
7. Source-rights registry updated conservatively: PitchAPI Terms (2026-12-11) broadly permit commercial/internal use and redistribution of returned data, but its football-data-api page separately says it is not a licensed feed for betting integration. Until written clarification, use only for internal research/model evaluation; do not provide it as a bookmaker/platform feed. Underlying third-party competition rights remain separate.

## Automated evidence
- Python regression suite passed on commit `b140ab10a76485d9fc70ed1db312e11aed9bb2e3`, run `49170397629`.
- PitchAPI collector tests passed on commit `0cd1c198cb21f5b69560e46d1ce2922c112ca071`, run `49170312572`.
- Another full regression run for the latest rights-registry commit `eff1b8222b8ce45e9ce51bcf5c5e072a8b38fe46` was in progress at report time; do not claim it passed until it completes.
- GitHub reports the lineup workflow as active after the YAML repair. The next scheduled collection must still prove runtime success.

## Provider run diagnosis
The previous PitchAPI xG attempt (GitHub run `49167612412`, 2026-12-13 21:41 UTC) failed before ingestion because the free daily allowance was exhausted: HTTP 429 `DAILY_QUOTA_EXCEEDED`, Retry-After 11,908 seconds, reset at 00:00 UTC. Do not retry within that exhausted quota window. The next scheduled xG run is 03:15 UTC / 06:15 Türkiye, after reset.

## Current Supabase counts, re-queried 2026-12-14
- `pitchapi_match_xg_snapshots`: 855
- `pitchapi_shot_xg_snapshots`: 1,786
- `pitchapi_lineup_snapshots`: 0
- `football_forecast_locks`: 9
No new production xG, shot, lineup or forecast-lock rows were written by this remediation.

## Remaining gates
A. Scheduled PitchAPI xG run must pass manifest SHA-256/byte-count verification, produce real non-null shot xG and ingest both match and shot rows.
B. Scheduled lineup run must collect real predicted/confirmed records. Only confirmed-both XIs with 11 unique starters per side and pre-kickoff observation count as confirmed XI coverage.
C. Preserve raw payloads securely for repeat audits; current workflow verifies raw bytes before ingestion but deletes temporary payloads after the run. Historical deleted payloads cannot be rehashed.
D. Rebuild current, fresh (<=14-day) XGMind/PitchAPI-only drafts and create genuine prospective locks. Current V64 XGMind draft xG inputs are 15–23 days old and remain excluded.
E. Grow to 100 prospective locks, 20 per league, without backdating or fabrication.
F. Complete chronological holdout evaluation with Form, xG and Harman kept methodologically separate.

Phase 1 remains HOLD until all gates are supported by actual provider and database evidence.
