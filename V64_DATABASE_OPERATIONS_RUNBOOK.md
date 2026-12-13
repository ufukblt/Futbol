# V64 SQLite Operations Runbook — Phase 1

**Purpose:** prepare a safe owner-controlled deployment path. This document is not evidence that a persistent database has been deployed.

## 1. Deployment boundary

- Do not store raw provider feeds, credentials, the canonical workbook or private model inputs in this public GitHub repository or public CI artifacts.
- Deploy only on an owner-controlled private host or private encrypted storage with filesystem access controls and a documented recovery owner.
- Keep the Library canonical 529-match workbook and immutable forecast archive as separate protected source artifacts. Database import must remain additive and provenance-preserving.
- Use a dedicated service account with least-privilege read/write access to the database directory; do not expose SQLite over a public network share.

## 2. Pre-deployment checks

1. Pin the reviewed repository commit and Python dependency versions.
2. Create a private data directory with owner-only permissions (for example, directory mode 0700 and database/manifest mode 0600 on POSIX hosts).
3. Run initialize_database() against a new path and confirm all migration checksums are recorded.
4. Import a copy of the normalized source snapshot; retain source hashes, capture times, license fields and NULLs for missing observations.
5. Run PRAGMA integrity_check and PRAGMA foreign_key_check; both must pass before enabling scheduled ingestion.
6. Confirm database and backup directories are excluded from source control and public artifact uploads.

## 3. Backup operation

Use the SQLite online backup API helper; do not copy an active .sqlite file with a plain filesystem copy while writes may be in progress.

```python
from v64_database import backup_database

result = backup_database(
    "/private/v64/data/futbol.sqlite",
    "/private/v64/backups/futbol-YYYYMMDD-HHMMSS.sqlite",
)
print(result["sha256"], result["integrity"])
```

- Store the returned SHA-256, backup filename, UTC completion time, source database identity and migration version in a protected manifest separate from the backup storage location.
- Encrypt backups at rest and in transit. Restrict read access to the database owner and designated recovery operator.
- Keep more than one independent backup generation; a single backup is not a recovery strategy. Define retention and off-site policy before production use.
- Alert on missed backup, failed integrity check, hash mismatch, insufficient storage or unexpected database growth.

## 4. Restore rehearsal

Restore to a new, empty path first. Never rehearse over the live database.

```python
from v64_database import restore_database

result = restore_database(
    "/private/v64/backups/futbol-YYYYMMDD-HHMMSS.sqlite",
    "/private/v64/restore-test/futbol-restored.sqlite",
    expected_sha256="<64-character digest from separately protected manifest>",
)
print(result["sha256"], result["integrity"])
```

Then verify:

- PRAGMA integrity_check returns ok.
- PRAGMA foreign_key_check returns no rows.
- schema_migrations contains the expected ordered migration names and checksums.
- Row counts by table and latest source snapshot timestamps match the manifest/backup inventory.
- A sample of fixture, result, xG, odds, lineup and prediction-lock provenance links resolves correctly.
- Historical predictions and lock hashes remain unchanged; do not re-run prediction generation as part of restore validation.

Record restore duration, restored backup SHA-256, row-count comparison, integrity results, operator and UTC time. Destroy the test restore securely after sign-off if it contains restricted provider data.

## 5. Scheduling and monitoring

A production scheduler must run on the owner-controlled host, not a public GitHub Actions runner. Choose cadence based on ingestion frequency and recovery-point objectives; a daily backup is a reasonable initial baseline only if the database is not being updated more frequently than the recovery plan can tolerate. Add a periodic restore rehearsal (at least quarterly as a starting policy) and after migration changes.

## 6. Acceptance gate — still OPEN

Production database/backup operations are not complete until all are evidenced:

- private persistent host and access controls confirmed;
- actual source snapshot imported and counts/provenance validated;
- encrypted scheduled backups running with independent manifests;
- at least one restore rehearsal from a scheduled backup into a separate destination;
- integrity, foreign-key, migration checksum, row-count and forecast-lock checks pass;
- recovery owner and retention policy documented.

CI tests using temporary directories prove code behavior only. They do not satisfy this operational gate.
