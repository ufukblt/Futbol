# V65 GitHub Actions workflow security audit

Audit date: 2026-12-27, Europe/Istanbul (UTC+3). Scope: all 34 workflow YAML files in .github/workflows/ on phase1/v65-gap-closure.

## Direct main-branch writes found

| Workflow | Before V65 | V65 branch change | Istanbul schedule |
|---|---|---|---|
| daily-free-snapshot.yml | contents: write; committed hash-only source evidence to main on every scheduled run | contents: read; removed git commit/push; hash-only evidence uploaded as 30-day Actions artifact | 4× daily: 02:25, 08:25, 14:25, 20:25 |
| pitchapi-live-verification.yml | contents: write; pushed sanitized aggregate pipeline status to main; had an undefined root reference and empty-window guard defect | contents: read; no git commit/push; sanitized summary uploaded as 30-day artifact; fixed root and no-match/no-completed-match guards | Daily 06:15 |
| openplay-release-audit.yml | contents: write; committed sanitized OpenPlay aggregate audit to main | contents: read; removed git commit/push; JSON/Markdown summary uploaded as Actions artifact | Push/manual only |
| phase1-11footy-release-audit.yml | contents: write despite only publishing a sanitized artifact | Reduced to contents: read | Push/manual only |

The V65 branch has no workflow git push/git commit to main except the pre-existing emergency sanitizer described below. No new direct main-branch commits were made by this audit.

## Existing security-sanitizer exception

phase1-sanitize-public-data.yml still has contents: write and direct main push. Its purpose is to remove raw provider exports, XGMind scorecards, forecast locks and post-match audit values from the public branch. It is push/manual-triggered, not scheduled. It was deliberately not modified: disabling it without an approved replacement could leave private or raw data exposed on public main. Treat it as an emergency privacy safeguard and review it separately.

## Scheduled read-only/append-only workflows

| Workflow | Cron UTC | Istanbul local | Notes |
|---|---:|---:|---|
| pitchapi-live-verification.yml | 03:15 | 06:15 | Daily; current main version still has old direct-main-write behavior until PR #63 is merged |
| xgmind-public-archive-ingest.yml | 03:17 | 06:17 | Daily; separate XGMind provider namespace |
| pitchapi-lineup-snapshots.yml | 03:45, 09:45, 15:45, 21:45 | 06:45, 12:45, 18:45, 00:45 | Four daily snapshots; no direct main write |
| football-charts-form-ingest.yml | 06:25 | 09:25 | Free Form-only source; safe skip if API secret absent; append-only private Supabase |
| daily-free-snapshot.yml | 05:25, 11:25, 17:25, 23:25 | 08:25, 14:25, 20:25, 02:25 | V65 branch now artifact-only; main remains unchanged until merge |
| private-strikerapi-results-fixtures.yml | 06:15 on day 1 | 09:15 on day 1 | Main still has a monthly schedule; V65 branch removes schedule and gates calls behind ENABLE_STRIKERAPI_PAID_CALLS=true. Whether the main secret is configured was not assumed. |

All other workflow YAMLs were scanned for git push, git commit, contents: write, schedule and cron directives. No other direct main push or write permission was found in the scanned workflow set.

## Branch-only limitation

PR #63 is still a draft and is not merged. Therefore the changes above are currently only on phase1/v65-gap-closure. Main's old daily snapshot and PitchAPI workflow direct-main-write behavior and monthly StrikerAPI schedule remain active until a reviewed PR is merged. No main change was made to bypass the user's explicit branch/PR rule.

## Validation

- test_pitchapi_live_workflow_guards.py verifies the PitchAPI and daily snapshot workflows have read-only contents permissions, no git push/commit to main, and upload sanitized artifacts.
- It also verifies OpenPlay release audit is artifact-only and 11footy audit is read-only.
- phase1-v65-team-identity-tests.yml runs these static safety tests on changes to the relevant workflow files.
- The emergency sanitizer is documented as an exception and intentionally not asserted to be read-only.
