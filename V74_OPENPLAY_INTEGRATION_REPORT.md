# V74 OpenPlay Integration Report
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v74/openplay-source-validation-20270102
Base: V73 commit 8841564c8793df202265a6eaffd954986b2be219
Decision: CONDITIONAL / NOT APPROVED FOR PRODUCTION

## Executive finding
OpenPlay is a promising free historical event/xG snapshot on the publisher's description. It is not currently a verified primary source for this project's betting model or genuine pre-match forecast locks.

## Evidence summary
| Gate | Result | Reason |
|---|---|---|
| Free snapshot | PARTIAL PASS | README says free; actual release assets not retrieved |
| Five-league historical coverage | DOCUMENTED | README reports 2014/15–2025/26 coverage and high event coverage |
| Raw file integrity | UNVERIFIED | SHA-256 manifest and release bytes unavailable for recomputation |
| Schema/xG fields | DOCUMENTED | Detailed shots/events schemas exist |
| Raw xG quality | UNVERIFIED | No Parquet bytes to run numeric and reconciliation tests |
| Upstream rights | RIGHTS_UNVERIFIED | CC BY 4.0 repository statement, but underlying WhoScored/Opta feed rights not established |
| Private model training | RIGHTS_UNVERIFIED | Repository license statement does not establish upstream sublicensing authority |
| Betting-model use | RIGHTS_UNVERIFIED | No specific upstream evidence found |
| Source timestamps | PARTIAL | matches.scraped_at is documented, but is not a pre-match publication/observation timestamp |
| Historical PIT availability | PREMATCH_AVAILABILITY_UNVERIFIED | Static post-match event snapshot does not prove data existed before kickoff |
| Current 2026/27 live coverage | FAIL | README says 2026/27 is not included |

## Safe project action
No data ingestion, model integration, Supabase write, historical lock mutation, or public raw payload commit was performed. No changes were made to main, PR #62 or PR #64. The 529-match archive and existing model pipelines remain untouched.

No adapter was added because the license and point-in-time gates failed. Creating a production adapter before those gates clear would imply approval that the evidence does not support.

## What would change the decision
1. Obtain working release URLs and original bytes.
2. Independently recompute SHA-256 for all relevant assets.
3. Obtain upstream rights evidence covering private storage, model training and betting prediction use.
4. Demonstrate genuine pre-match snapshots with source-observation timestamps captured before kickoff. The current static historical release does not supply that proof.
5. Run five-league raw-data quality tests and reconcile publisher-declared totals.

## Phase 1 acceptance
OpenPlay does not satisfy the strict acceptance gate. Eligible new OpenPlay pre-match locks: 0. The project-wide target remains at least 100 rights-cleared real pre-match locks, at least 20 per league. Phase 1 remains HOLD; do not transition to Phase 2.
