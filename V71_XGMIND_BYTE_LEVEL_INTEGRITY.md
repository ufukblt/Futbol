# V71 XGMind Byte-Level Integrity
## Live database verification
- Rows: 7,756.
- Quarantine: 918.
- Manifest rows: 19.
- Distinct snapshot SHA in current match table: 1.
- Distinct Git blob SHA: 1.
- Distinct Git commit SHA: 1.
- Missing source_updated_at: 0.
- Current lineage: snapshot `3f6e59cbbc220a038b0a96d2c53768bf2b6c081e586c22e5d35467293205a9bd`; blob `06e9640c4842ea5b03409990e42a27c827f79c5f`; commit `49e9e666764c8c9013d47d2539e7e46d281c3ef5`.
- Source updated: 2027-01-01 04:30:47 Istanbul.
- Ingested: 2026-12-13 19:31:55 to 2027-01-01 14:00:38 Istanbul.

## Limitation
Database stores row-level match_payload_sha256 and a snapshot manifest, but the original byte-exact raw payload object was not available in the retrieved records. Recomputing SHA-256 over normalized JSON would not prove byte-level identity. Byte-level hash validation is therefore **UNVERIFIED**. Preserve all rows and the 918 quarantine records. Do not combine with 11footy.
