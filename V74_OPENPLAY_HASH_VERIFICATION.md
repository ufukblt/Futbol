# V74 OpenPlay Hash Verification
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: UNVERIFIED — RELEASE BYTES NOT RETRIEVED

## Documented integrity mechanism
README states that release files have SHA-256 values in `checksums.json` and `SHA256SUMS.txt`. The README describes 125 event Parquet files plus match, lineup, player/team stats, shots and dimension files.

## Audit result
The reviewed `lmmaster/openplay` Git tree contains only documentation, license and ignore files; no release payload or checksum manifest was present in that tree. README links release downloads to `nlbair/openplay`, but the connected GitHub fetch returned 404 for that repository/release endpoint during this audit. As a result, no original data bytes or checksum manifest were available to independently recompute SHA-256.

No data file was downloaded or committed to the Futbol repository. No checksum value is asserted as verified.

## Required follow-up
1. Obtain the exact working release/tag and asset URLs from the maintainer.
2. Download the original assets without transformation.
3. Compute SHA-256 over the actual bytes.
4. Compare each result with the publisher's checksum manifest.
5. Record filename, URL, byte length, digest, release tag, Git commit, league/season mapping and capture time.
6. Keep the data outside the public repository unless redistribution rights are independently cleared.

Status remains `UNVERIFIED`.
