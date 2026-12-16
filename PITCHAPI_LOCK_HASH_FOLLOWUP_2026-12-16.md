# PitchAPI lock hash follow-up — 2026-12-16

## Why the nine existing private PitchAPI hashes cannot be recomputed from the database export

The nine `pitchapi-free-` records are stored in Supabase but their original per-record JSON lock payloads were not retained in the public repository. The ingestion table stores timestamps as PostgreSQL `timestamptz` values. A direct timestamp inspection shows precision normalization: for example, the original lock metadata records an input cutoff of `2026-12-13T17:32:46.987878+00:00`, while the database timestamp is returned as `2026-12-13T17:32:46.987000+00:00`. Since the canonical record hash includes the timestamp string, the original hash cannot be independently reconstructed from the normalized database row. Re-hashing a reconstructed row would be a different payload and would not constitute verification.

This is a retention/serialization evidence gap, not proof that the nine hashes are wrong. Their 64-character format and database immutability are separate checks; neither substitutes for recomputation from original canonical bytes.

## Forward control implemented

A new verifier, `verify_pitchapi_lock_payload_hashes.py`, recalculates each `record_sha256` directly from the original lock objects in the temporary `forecast_locks.json` payload, before that payload is sent to Supabase. The PitchAPI workflow now runs this verifier immediately before private ingestion and fails closed on any mismatch.

- Verifier script commit: `aca000154248b29a7428aea054be0dcc588002e7`
- Workflow integration commit: `7ec0119805524a8267a849b42d1fe36e062e5d3c`
- Python regression workflow run `49892997029`: success.
- PitchAPI workflow push-trigger was skipped by its existing commit-message guard; this did not collect new provider data or exercise a live lock payload. The verifier will run on the next scheduled or explicitly dispatched eligible PitchAPI collection that creates at least one lock.

## Integrity policy

- Do not claim the nine historic PitchAPI rows have passed cryptographic recomputation.
- Do not rewrite, delete, or replace any immutable historical row.
- Preserve the original payload hash before timestamp/database normalization for all new PitchAPI locks.
- Keep the 390/390 public lock-file recomputation result distinct from the nine private PitchAPI rows.
