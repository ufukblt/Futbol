# V75 OpenPlay SHA-256 Provenance
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: UNVERIFIED — no original data bytes

The openplay-py client source identifies checksums.json and validates downloaded files against SHA-256 values in that manifest. Its code computes SHA-256 over local file bytes before accepting cached/downloaded files.

This is evidence that the client implements a checksum verification mechanism. It is not evidence that any OpenPlay data file was retrieved or independently rehashed in this audit.

The v0.1.0 Python package release has no assets. PyPI hashes for the Python wheel/source distribution are package hashes, not dataset hashes.

Required data manifest fields:
source, release_tag, filename, download_url, byte_length, publisher_sha256, computed_sha256, hash_status, retrieved_at_utc, retrieved_at_istanbul, license_status.

No dataset hash is asserted as verified.
