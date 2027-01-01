# V67 — Hash and manifest audit

**Status: PARTIALLY_VERIFIED**

XGMind schema and live records contain populated, format-constrained:
- source snapshot SHA-256
- Git blob SHA
- Git commit SHA
- source update timestamp

All 7,756 XGMind records currently point to the same source snapshot/blob/commit values. This establishes a consistent recorded mapping, not independent byte-level verification.

The previous V66 note reported a successful exact-head regression workflow on PR #64's head commit. That is not a V67 branch CI result and must not be represented as one.

A full SHA256SUMS recomputation against repository checkout bytes was not performed in this pass. Git commit/blob object verification and raw payload hash recomputation remain outstanding. No historical lock or manifest was altered.