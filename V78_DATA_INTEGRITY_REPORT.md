# V78 Data Integrity Report — Baseline

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: PARTIAL

## BSD V77
- Exact HTTP response body hash coverage flag: true.
- 511 raw payloads were processed privately.
- Raw runner-local payload cleanup succeeded.
- Sanitized artifact ZIP SHA-256: `60337cdc677273d3a7f5fedbbe2af49182ad06625a02e6f2b649e3e45fb9097b`.
- 100 finished events sampled.
- Ten matches contained estimated shot xG; these must not be silently included in measured-xG cohorts.
- Match-level vs shotmap xG reconciliation is not fully accepted; per-side discrepancy analysis and provider definitions remain necessary.

## Historical assets
Historical workbook, prior lock records, manifests and provider snapshots remain immutable. The current V78 branch does not rewrite them.

## Next integrity work
Independently recompute any accessible artifact hashes, compare raw-byte hash manifests where retained privately, inspect duplicate event/shot IDs, verify timezone handling and audit missing/null semantics. Never infer missing as zero.
