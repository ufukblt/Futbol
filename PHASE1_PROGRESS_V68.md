# Phase 1 progress — V68 live PIT probe preparation

**Date:** 2026-12-13  
**Status:** HOLD — a private, credit-aware five-league source-validation workflow is now prepared and registered. It has not yet been run against a live API key.

## What changed

### 1. Automated target fixture preparation
`prepare_pit_targets.py` selects one upcoming fixture per target league only when:
- the fixture is scheduled and not completed;
- an ESPN event ID exists from the existing cross-source reconciliation;
- kickoff time is timezone-aware and at least 15 minutes in the future;
- both team names are present and not the same.

It refuses to continue if any of the five leagues lacks a qualifying fixture or the selected slate repeats a club.

### 2. Five-league source preflight
`strikerapi_pit_preflight.py` calls `get_data_status` once for each of the five leagues and:
- requires the events dataset to report `fresh` in all five leagues;
- reads the provider's `X-Credits-Remaining` response header;
- blocks if the header is absent;
- calculates a dynamic sample size from the actual remaining balance;
- reserves up to 20 credits for ten exact team schedule queries and up to 400 credits for 40 shot-event pulls.

At a fresh 500-credit allowance, the full planned probe uses at most 425 credits: 5 status calls + 20 schedule calls + 400 shot-event calls. When fewer credits remain, the sample is reduced to one, two or three venue matches per club; below 120 remaining after preflight, it holds.

### 3. Live balance enforcement
The schedule crosswalk and shot collector now inspect `X-Credits-Remaining` after successful calls and stop before another request if the balance cannot cover it. HTTP 402 also stops the shot collector. Successful but malformed HTTP responses still count against the budget, preventing accidental overspend.

### 4. Private workflow
The registered GitHub Actions workflow is:
[Private StrikerAPI PIT xG source probe](https://github.com/ufukblt/Futbol/blob/main/.github/workflows/private-strikerapi-pit-probe.yml)

It:
- runs only by manual dispatch;
- uses the `STRIKERAPI_API_KEY` Actions secret;
- builds fixture targets from independent Open-Matchday and ESPN snapshots;
- runs exact team schedule crosswalk and league-only PIT shot collection;
- publishes only non-identifying coverage counts by league;
- deletes temporary provider responses, xG values, team identities and intermediate files;
- never commits raw provider data or match-level xG.

The workflow is registered and active. It has not been live-dispatched because the secret is not available to this assistant. No live provider call or data coverage is claimed.

## Verification

The Python regression workflow passed **106 tests**:
https://github.com/ufukblt/Futbol/actions/runs/49116053499

This includes:
- exact fixture selection and reconciliation gates;
- five-league events freshness and credit calculation;
- provider credit-header handling;
- team-targeted schedule queries;
- null and empty PIT xG handling;
- no substitution of ordinary xG for PIT xG;
- fail-closed handling of paginated responses;
- no credit overrun on malformed responses;
- independent Form/xG/Harman and forecast-lock regression tests.

The new private PIT workflow is registered and active in GitHub Actions. The 106 passing tests verify code behaviour with mocked responses; they do not verify the live provider account.

## Remaining Phase 1 gates

1. Add `STRIKERAPI_API_KEY` privately in GitHub Actions and manually dispatch the PIT probe.
2. Review the five-league event freshness, exact team crosswalk and actual shot-level PIT completeness report.
3. Establish a private durable storage destination for model inputs; public repository storage and public Actions artifacts are not used for provider data.
4. Connect approved private PIT inputs to the canonical workbook/offline engine without replacing missing values or mixing model tracks.
5. Start immutable pre-kickoff locks and separate post-match audits.
6. Accumulate at least 100 eligible prospective matches across multiple time windows before any performance claim or model promotion.

## Decision

V68 completes the automation preparation and regression gates for the live PIT source probe. It does **not** complete Phase 1: no live provider coverage, private durable ingestion or prospective scorecard cohort has yet been established.
