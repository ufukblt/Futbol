# V78 Test Results — Initial Baseline

Date: 2027-01-02 (Europe/Istanbul, UTC+3)

## Completed external test
V77 BSD workflow run 53220221009: SUCCESS.
- Commit: `abca2c09c0d183c0fa0a910eb22e7d14d903f6a8`
- Job: `164808804133`
- All workflow steps completed successfully, including secret guard, bounded collection, sanitized summary upload and raw payload cleanup.
- Artifact ID: `18433083217`.

## Failed then corrected
V77 run 53220161547 failed closed on nested season response parsing. The parser fix was committed and the second run passed.

## Not yet run in V78
No V78-specific full regression workflow has completed at the time of this baseline report. Existing test files and CI workflow have been inspected; do not treat earlier CI runs as a V78 commit validation.

## Required
Run V78-specific regression tests for BSD collector, forecast locker, offline model engine and team identity registry. Then run full repository regression and inspect all failures.

## V78 isolated regression gate — successful

Run: [53221413807](https://github.com/ufukblt/Futbol/actions/runs/53221413807)
Commit: `713d5e69fce18017ab016e5c4df6d4d7e5c32d95`
Istanbul completion time: 2027-01-02 03:14:27
Result: SUCCESS
- 73 tests passed across BSD collector, forecast locker, offline model engine, team identity registry and forecast-lock hash verifier.
- Critical module Python compilation passed.
- V78 workflow checked out the exact commit SHA.

## V78 failures retained as evidence

- Run 53221318743 failed with two BSD collector test errors due to legacy three-value mocks after the collector began returning exact raw HTTP bytes as a fourth value.
- Run 53221376666 reproduced the same failure.
- V78 commit 713d5e69fce18017ab016e5c4df6d4d7e5c32d95 added a compatibility adapter. Exact wire hashes remain distinguished from serialized mock payload hashes.
- Run 53221361641 exercised the empty-lock verifier change before the collector fix and failed only on the two BSD mock errors.

The first successful V78 regression gate proves the targeted 73 tests and compile step passed. It is not the full repository regression suite and not a live provider/model acceptance.


## Full repository regression suite — successful

Run: [53221510131](https://github.com/ufukblt/Futbol/actions/runs/53221510131)
Commit tested: `d8fda99ff4b8f20b29b1d66bde511694492fcfca`
Result: SUCCESS
All steps completed:
- Full provider collector regression test command.
- Form-only audit batch hash/timestamp preparation.
- Pinned 2025/26 OpenFootball result verification.
- Five-league 2025/26 Form history validation.
- Pinned OpenFootball multi-season collection 2014/15–2025/26.
- Multi-season validation with indivisible date clusters.
- Sanitized public CC0 evidence retention.
- Deno setup and XGMind archive Edge Function type-check.
- Supabase integration script compilation.

This is strong repository regression evidence, but does not prove current live data rights, prospective PIT xG, production prediction quality or end-to-end lock acceptance.
