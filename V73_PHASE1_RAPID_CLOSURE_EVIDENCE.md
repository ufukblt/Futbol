# V73 Phase 1 Rapid Closure — Evidence Update
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Branch: v73/phase1-rapid-closure-20270102
Base: V72 head 76243af6dbce246ec8fb2a5cb4efcbfa9d1aab96
Decision: PHASE 1 HOLD

## New evidence: source times embedded in snapshot IDs
A read-only Supabase audit parsed the timestamp component embedded in the existing source_snapshot_ids for Form V1 locks. This corrects the earlier V71/V72 wording that said the 390 Form V1 locks had no explicit source observation time:
- Open-Matchday: 390/390 locks have a timestamp-bearing snapshot ID; all 390 timestamps precede input_cutoff_utc.
- ESPN: 390/390 locks have a timestamp-bearing snapshot ID; all 390 timestamps precede input_cutoff_utc.
- Open-Matchday observed-time range: 2026-12-14 18:44:16.363151Z to 2026-12-16 18:10:17.126628Z (Istanbul: 21:44:16.363151 to 21:10:17.126628 next dates).
- ESPN observed-time range: 2026-12-14 18:44:16.859925Z to 2026-12-16 18:10:18.889965Z (Istanbul: 21:44:16.859925 to 21:10:18.889965 next dates).
- Each provider has 390 references across 390 distinct Form V1 locks.

Interpretation: the snapshot-ID timestamp is useful source-time evidence and proves ordering against each lock's input cutoff. It does not by itself prove the source payload bytes, provider's original publication time, or SHA-256 recomputation. Do not upgrade these rows to fully eligible based only on this correction.

## Existing lock population and gates
- Total locks: 504 (Form V1 390, Form V2 39, PitchAPI combined 75).
- All 504 lock/cutoff/creation timestamps precede kickoff.
- Form V2 references StrikerAPI and remains excluded because it is paid.
- PitchAPI records remain excluded from the betting model under the provider terms restriction.
- The 390 Form V1 locks now have timestamp-bearing Open-Matchday and ESPN IDs, but Open-Matchday's current registry entry is non-commercial / not approved for model training, and ESPN source rights for this use remain unverified.
- Eligible lock count remains 0 under the strict license + source-time + identity + hash + pre-kickoff acceptance rule. This is a conservative gate, not a claim that timestamps are absent.

## BSD workflow blocker
- Both hardened BSD workflow YAML files exist on V71, not on main's complete 369-entry tree.
- GitHub Actions metadata/tree inconsistency remains unresolved.
- Workflows use workflow_dispatch. No workflow run ID or artifact exists; connected GitHub actions do not expose a dispatch operation.
- Because the workflows are absent from the default branch, a branch-only workflow_dispatch cannot be treated as runnable/verified. Main must not be changed under current safety rules.
- BSD_API_KEY presence remains unverified. Do not request, reveal, or commit the secret.
- Static review confirms bounded sample caps (60 total / 12 per league), fail-closed missing-secret and missing-summary checks, sanitized-summary artifact only, and raw payload cleanup. Static review is not execution evidence.

## XGMind
- Existing Supabase state remains 7,756 rows, 918 quarantined, 19 manifests.
- Snapshot/blob/commit lineage and 64-character hash fields exist. Original raw bytes are still unavailable for independent SHA-256 recomputation. Byte-level integrity remains UNVERIFIED.
- Preserve all XGMind rows, quarantine records, manifests and historical hashes.

## Immediate next actions
1. Obtain an approved, free source whose terms explicitly permit the user's private model use and whose source observation timestamps and raw snapshot hashes can be retained.
2. For the current 390 Form V1 locks, preserve the timestamp evidence but keep model-training rights and payload/hash verification as separate gates.
3. Resolve the BSD workflow default-branch registration only through a safe, separately authorized change; then dispatch one bounded run and verify run conclusion + sanitized artifact.
4. Locate the exact XGMind source bytes before attempting byte-level hash recomputation.

## Safety and scope
Supabase SELECT only. No main-branch write. No PR merge. No paid provider call. No forecast, model, 529-match archive, XGMind archive or hash mutation. No raw provider payload published.

## Acceptance
Phase 1 remains HOLD. The source-time audit is improved, but the five-league target of at least 100 rights-cleared real pre-match locks (20 per league) is not met. No Phase 2 transition.
