# Phase 1 Verification Update V175 — 2026-12-26

## Executive decision

**All six original lock quarantine records remain unchanged. No lock was reactivated.**

This audit tests whether each lock's exact source hashes and shot-level xG evidence can be reconstructed as of its original input cutoff. It keeps technical integrity separate from source-use rights.

## 1. As-of-cutoff re-audit

For each lock:
1. Read the exact provider match IDs and 20 source hashes stored in the immutable lock.
2. Select the latest source version observed at or before the lock's original `input_cutoff_utc`.
3. Compare the locked source-hash set with the as-of source-hash set.
4. Join shot rows only on the exact selected `shot_payload_sha256`.
5. Compare shot counts, home/away counts, home/away xG sums and shot-key consistency.

### Results

| Lock cohort | Hash-set result | Exact shot/xG parity | Decision |
|---|---|---:|---|
| 26 Dec lock A | Exact match | 10/10 source matches | Technical as-of checks pass |
| 26 Dec lock B | Exact match | 10/10 source matches | Technical as-of checks pass |
| 19 Dec lock A | Exact match | 9/10 | Keep quarantined |
| 19 Dec lock B | Exact match | 6/10 | Keep quarantined |
| 19 Dec lock C | Exact match | 8/10 | Keep quarantined |
| 13 Dec lock | No source versions persisted at/before cutoff | 0/10 | Keep quarantined |

The two 26-Dec locks each reference 10 source matches and 20 hashes (shot + match payload). All 10 as-of versions were found, the locked hash set matched exactly, and every referenced match passed exact shot-count and home/away xG-sum parity. The latest source observations were 07:41:37 UTC and 07:41:45 UTC, both before their 07:43:15 UTC input cutoff. The locks contain 270 and 287 unique feature shots respectively.

The three 19-Dec locks have a matching as-of hash set, but exact shot-level parity is incomplete for one, four and two of their ten source matches. Those missing exact-hash shot details prevent a full shot-xG integrity pass.

The 13-Dec lock references 10 provider match IDs and 20 hashes, but the current append-only source tables contain no matching source versions observed at or before its original cutoff. Its recorded history manifest timestamp alone is not sufficient proof without the corresponding stored source rows.

## 2. Rights gate remains independent

Separate `forecast_lock_rights_audits` records show that all six locks are excluded from commercial Phase 1 lock counts:
- The 26-Dec locks have `UNVERIFIED_PUBLIC_ENDPOINT` source rights.
- The 19-Dec locks have `UNVERIFIED_PUBLIC_ENDPOINT` source rights.
- The 13-Dec lock includes `PITCHAPI_INTERNAL_ONLY` and `DERIVED_FROM_UNCLEARED_SOURCES` decisions.

Passing a technical hash audit does not grant provider rights. The two 26-Dec locks therefore remain in the original quarantine table and are not counted as rights-cleared prospective locks.

## 3. Immutable-record handling

- No forecast record was edited.
- No original quarantine audit row was updated or deleted.
- No lock was reactivated.
- The new findings are recorded in this report and in the source-rights registry.
- The six locks remain excluded from the 100-lock acceptance target.

## 4. Phase 1 status

The two 26-Dec locks now have sufficient technical evidence for a separate append-only status review, but not for commercial use. The three 19-Dec locks and one 13-Dec lock remain technically incomplete.

**Final status: HOLD.** All six locks remain quarantined and rights-excluded. No automatic reactivation is permitted.
