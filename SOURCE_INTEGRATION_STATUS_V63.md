# V63 — Prospective forecast lock readiness gates

Date: 2026-12-13

## Scope

This is a feature branch based on the current main repository. It does not modify the canonical 529-match workbook, model weights, existing forecasts or production release decision.

## Changes

- All three source artifacts (Open-Matchday, ESPN and fixture reconciliation) must have timestamps.
- Source snapshots must be no more than 12 hours old; timestamps more than five minutes in the future are rejected.
- Reconciliation metadata must identify the exact ESPN and Open-Matchday snapshot timestamps used to build it.
- The lock payload now records SHA-256 references for the canonical workbook and all three source artifacts.
- Both teams must have at least 10 strictly pre-fixture matches in the same league.
- Each team's latest prior match must be no more than 14 days before kickoff.
- The xG model arm is eligible only when both xG values are present in each team's last five prior matches.
- Form, xG and Harman50 remain separate. Unavailable arms remain null; Harman50 is created only when both Form and xG are available.
- Skipped fixtures report prior-match counts, history age and the reason for rejection.
- The scheduled snapshot workflow is restricted to main; feature branches do not publish source snapshots or try to rebase data commits.

## Validation

- GitHub Actions Offline Model QA run: https://github.com/ufukblt/Futbol/actions/runs/49037308018
- Result: SUCCESS.
- Test suite: 50 tests passed.
- New checks include 10-match minimum, stale-history rejection, same-day/other-league exclusion and reconciliation/source timestamp mismatch rejection.

## Live data run

A feature-branch snapshot attempt completed all collection and normalization steps:

- Open-Matchday collection: SUCCESS.
- ESPN scoreboard collection: SUCCESS.
- ESPN summaries: SUCCESS.
- Fixture reconciliation: SUCCESS.
- Normalized source adapter: SUCCESS.
- Source quality report: SUCCESS.
- Existing-lock audit: SUCCESS.
- Forecast lock step: executed, but no private canonical workbook is available in the public runner, so no genuine lock was created.
- Final snapshot commit: FAILED during rebase because the feature branch and main had conflicting create_prospective_locks.py histories. No claim is made that the new snapshot was persisted.

The scheduled workflow is now guarded to run only on main, avoiding repeated data commits from this feature branch.

## Current release decision

**HOLD / RESEARCH ONLY.**

No live provider xG, confirmed lineups, injuries/suspensions or bookmaker odds were observed in the normalized layer. StrikerAPI and PitchAPI keys are not available to this run. The private canonical workbook is not installed in the public GitHub runner. No genuine prospective forecast locks were created.

The 50 passing tests prove local/mock logic only. They do not prove live API coverage, model accuracy or betting profitability.
