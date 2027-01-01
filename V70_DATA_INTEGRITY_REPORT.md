# V70 Data Integrity Report
Status: PARTIALLY VERIFIED

## XGMind
Live counts: 7,756 match rows; 918 quarantined; 19 manifest rows. Prior V67/V68 reports record one common snapshot/blob/commit tuple and format-only hash validation. V70 has not recomputed hashes from raw payload bytes. Byte-level integrity remains UNVERIFIED. Previous 7,684 baseline and exact 72-row delta cannot be independently reconstructed from current rows alone.

## PitchAPI
Live counts: match_xg 394; match snapshots 1,588; shot snapshots 23,142; lineup snapshots 659; ingestion runs 95. Latest lineup runs 94 and 95 added 35 and 37 rows respectively. No raw-payload byte-level rehash was performed.

## Archive protection
No write operation was executed. The 529-match workbook/archive was not modified by V70.

## Required
Recompute hashes from exact retained bytes if available; otherwise mark UNVERIFIED. Preserve quarantined and historical records. Never deduplicate repeated BSD shot keys until provider semantics are proven.
