# Hash and manifest audit — V68
**Status: PARTIALLY VERIFIED / UNVERIFIED**

Repository Git tree exposes object SHAs for V67 report files and identity ledgers. V67 commit d77da824b3695ed1d400fd53d1d18b4e23d99791 is the V68 branch base. The repository's public API can verify recorded commit/blob metadata, but this pass did not materialize and recompute every SHA256SUMS file against checkout bytes.

Supabase hash columns have shape constraints; populated SHA fields are not proof of payload integrity. XGMind raw source bytes and PitchAPI raw payloads were not available for complete byte-level recomputation. V67's common XGMind source tuple is consistent in DB records but not independently validated against source file bytes.

No manifest was rewritten. No mismatch was silently corrected. Critical raw-payload hashes remain UNVERIFIED.
