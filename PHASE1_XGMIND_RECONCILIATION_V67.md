# V67 — XGMind source reconciliation

**Status: PARTIALLY_FIXED / UNVERIFIED**  
Audit date: 2027-01-01 (Europe/Istanbul)

## Verified live database facts
Read-only queries against Supabase project `lkxrcrwvcloqdlwyvbdv` found:
- `xgmind_public_archive_match_xg`: 7,756 rows and 7,756 distinct IDs.
- `xgmind_public_archive_quarantine`: 918 rows; all quarantine rows join through the declared FK to the match table (the FK enforces this).
- Non-quarantined rows: 6,838.
- All 7,756 rows currently share one source snapshot SHA-256: `3f6e59cbbc220a038b0a96d2c53768bf2b6c081e586c22e5d35467293205a9bd`.
- All share Git blob `06e9640c4842ea5b03409990e42a27c827f79c5f` and commit `49e9e666764c8c9013d47b2539e7e46d281c3ef5`.
- `source_updated_at` is identical for all rows: 2026-12-31 20:30:47 UTC (2027-01-01 04:30:47 Istanbul).
- `ingested_at` ranges from 2026-12-13 16:31:55 UTC to 2027-01-01 11:00:38 UTC (19:00:38 Istanbul).
- 71 rows were ingested after 2026-12-27 00:00 UTC. This is not proof that these are exactly the 72-row difference from the earlier report; one additional row may have been ingested before that cutoff or the previous count used a different snapshot.

## Findings
The current table's common snapshot provenance means the database alone cannot reconstruct the previous 7,684-row state. The previous count's exact query, cutoff, and row-ID list have not yet been recovered. The 72-row difference therefore remains **UNVERIFIED**, not explained.

The extra quarantine row also remains unresolved. The current quarantine table has 918 rows; the prior report stated 917. A complete comparison against the earlier row-ID set is required.

## Hash qualification
The schema enforces SHA-256/ Git SHA string shapes, and current values are populated. This audit did not recompute each hash against retained raw source bytes. Format validity is not content integrity. No claim of byte-level hash verification is made.

## Timestamp qualification
`source_updated_at` is a provider/source update field, not independently demonstrated to be the time the data was observed by this system. `ingested_at` is the local ingestion timestamp. They must not be conflated.

## Safe next action
Recover the historical query/export or prior snapshot manifest that produced 7,684 / 917, compare canonical row IDs, and produce a 72-row + quarantine delta ledger. Do not mutate source rows or quarantine records. No Supabase writes were made.