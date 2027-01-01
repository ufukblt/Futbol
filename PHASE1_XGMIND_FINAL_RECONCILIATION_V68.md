# XGMind final reconciliation — V68
**Status: UNVERIFIED / HOLD**

## Live table evidence
7,756 distinct primary-key rows; quarantine 918; non-quarantine 6,838. All 918 quarantine rows have the single reason `LEAGUE_COMPETITION_MISMATCH_KNOWN_FOREIGN_CLUB`. FK connects quarantine.source_row_id to match_xg.id.

All 7,756 rows currently share:
- snapshot SHA-256: `3f6e59cbbc220a038b0a96d2c53768bf2b6c081e586c22e5d35467293205a9bd`
- Git blob: `06e9640c4842ea5b03409990e42a27c827f79c5f`
- Git commit: `49e9e666764c8c9013d47b2539e7e46d281c3ef5`
- source_updated_at: 2027-01-01 04:30:47 Istanbul for every row.
- ingested_at range: 2026-12-13 19:31:55 to 2027-01-01 14:00:38 Istanbul.

Manifest table contains 19 source snapshot mappings. The table-level query shows one tuple in current rows, but does not prove that all rows were sourced from one original byte file or that older rows were re-bound later.

## Delta result
Previous V66/V67 count 7,684 / 917 quarantine; current 7,756 / 918. The delta is +72 total and +1 quarantine. No immutable prior 7,684-ID export, query result, or matching old manifest was recovered in the available repository evidence. The 72 IDs and extra quarantine ID therefore cannot be identified without inventing a baseline. The current quarantine reason is known; whether the additional row is the new one is not proven.

## Hash and timestamp
Hash formats are constrained by DB checks; this is not byte-level verification. Raw source bytes were not available in this audit context for SHA-256 recomputation. source_updated_at is not a system observation timestamp; ingested_at is local ingestion time. Point-in-time historical availability is not proven.

## Required safe resolution
Recover archived prior query/export or original source file from the exact V66 reporting time; compare ID sets and row payloads; recompute file and per-record hashes from bytes; independently fetch Git commit/blob object and compare content. Until then all delta claims remain UNVERIFIED. No source rows were modified.
