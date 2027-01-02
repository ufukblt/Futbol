# V77 BSD Implementation Audit

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v77/bsd-independent-validation-20270102
Base: V76

## Status: PARTIAL PASS / API EXECUTION PENDING

- V77 branch created from V76.
- Added an independent workflow: .github/workflows/v77-bsd-independent-validation.yml.
- Workflow checks out github.sha explicitly and uses BSD_API_KEY only from Actions Secrets.
- Missing secret now exits with code 2; it cannot be reported as a successful no-op.
- Collector now hashes the exact HTTP response body bytes rather than a JSON re-serialization.
- Collector now requires explicit current-season metadata: is_current=true and an explicit 2026/27 label/year. Missing or ambiguous metadata fails closed.
- Raw payloads remain in runner temp and are deleted by an always() cleanup step.
- Only sanitized summary is eligible for artifact upload.
- The workflow has manual workflow_dispatch only; no scheduled capture has been added.

## V65/V76 finding

The successful 15-match run was on V65 and used a pull_request merge ref. It is not evidence that V76 code ran. V77 creates a separate path to remove that ambiguity.

## Remaining implementation gaps

- No V77 authenticated run has yet been observed.
- Current collector does not yet independently validate season start/end date ranges against all fixtures.
- No 30-day prospective capture scheduler or append-only revision store exists.
- Injury endpoint coverage is not fully proven; squad availability is not equivalent to match-specific injuries.
- The collector's xG audit requires further side-level and penalty/non-penalty validation.
