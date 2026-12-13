# Phase 1 remediation — V81
Date: 2026-12-14 (Türkiye)
Status: HOLD — automated code checks pass; lineup database ingestion and model validation evidence are still missing.

## Scope decision
- Continuous/live xG collection is not a Phase 1 completion dependency. Existing historical xG datasets remain separate by provider and license.
- Phase 1 lineup priority is pre-match predicted and confirmed starting XIs for the five target leagues.
- No missing lineup or xG values may be imputed or represented as observed data.

## Changes in V81
- The PitchAPI lineup workflow now exits visibly with a failure when it has fixture rejections but zero eligible lineups. A genuinely empty upcoming-fixture window remains a successful no-op. This prevents a green workflow from concealing a lineup collection outage.
- Existing validation remains: only upcoming fixtures, pre-kickoff observation, provider confirmation flags retained independently, exactly 11 unique starters per side, raw payload SHA-256 checks, and append-only database writes.
- Workflow continues on four daily UTC schedule slots: 03:45, 09:45, 15:45, 21:45.

## Verification
- Commit: 06a3f721a8e47a5ebe4a46a741a0d4e1aa8fe140
- Python regression workflow run: 49172629908 — SUCCESS.
- All steps passed: checkout, dependency installation, provider collector regression tests, and Supabase integration script compilation.
- Supabase verification after the code change: lineup rows = 0; lineup ingestion runs = 0; forecast locks = 9.
- Therefore, no actual lineup provider ingestion has yet been proven by a successful scheduled run.

## Remaining closure gates
1. A scheduled lineup run must produce real normalized rows and a completed Supabase ingestion run, or produce an evidence-backed reason why no target fixtures are available.
2. Verify predicted and confirmed counts separately and confirm all confirmed-both rows have 11 unique starters per side and pre-kickoff timestamps.
3. Audit the 9 existing locks; 5 were already past kickoff at the previous audit and cannot be counted as prospective validation cases.
4. Complete chronological holdout evaluation for Form, historical xG, and Harman independently. Do not merge their test results.
5. Record final Phase 1 pass/fail evidence in the closure report.

## Explicit non-claims
- No claim that Phase 1 is complete.
- No claim that lineups have been ingested.
- No claim that the 100-lock prospective target or chronological validation is complete.
- No claim that continuous/live xG is required.
