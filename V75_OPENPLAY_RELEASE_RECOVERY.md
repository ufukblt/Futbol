# V75 OpenPlay Release Recovery
Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: PARTIALLY_VERIFIED — data release unavailable

## New finding
The V74 investigation identified the wrong distribution endpoint as the immediate recovery path. The publisher's Python client repository is publicly reachable at https://github.com/nlbair/openplay-py. Its README identifies the data repository as https://github.com/nlbair/openplay. The client source sets:
- DATA_REPO = nlbair/openplay
- DATA_TAG = data-v0.1.0
- CHECKSUM_FILE = checksums.json

The client source therefore independently confirms the intended data repository, release tag and checksum filename. However, GitHub API lookup of nlbair/openplay and its data-v0.1.0 release returns HTTP 404. The repository lmmaster/openplay is a separate documentation repository and is not the data repository used by the client.

## Package release distinction
The accessible repository nlbair/openplay-py has a v0.1.0 package release, published 2026-11-03 20:48:43 Istanbul time. Its release has zero attached assets. This is a Python package release, not the missing data release. The Python package's PyPI distribution hashes must not be represented as hashes of football data.

## Recovery attempts
- GET https://api.github.com/repos/nlbair/openplay — HTTP 404.
- GET https://api.github.com/repos/nlbair/openplay/releases/tags/data-v0.1.0 — HTTP 404.
- GET https://api.github.com/repos/nlbair/openplay-py/releases/tags/v0.1.0 — success; zero assets.
- Inspected https://github.com/nlbair/openplay-py and its src/openplay/_data.py.
- Inspected https://github.com/lmmaster/openplay documentation repository.

## Result
The expected data release is still unavailable through the public GitHub endpoints checked. Do not download substitute data, guess an asset URL, or claim the release does not exist beyond the observed 404 responses.

## Next recovery action
Ask the maintainer to confirm whether the data repository is private, renamed, unpublished, or temporarily unavailable, and to provide the exact public release URL and checksum manifest. Do not send the request without user authorization.
