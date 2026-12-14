# V121 — OpenPlay release endpoint diagnosis (2026-12-14)

## Result
The V121 GitHub Actions diagnostic ran on commit `351a1bcc13b0734dd27d1a34332ba2e0b24d7faf`.

- Workflow run: https://github.com/ufukblt/Futbol/actions/runs/49288673109
- Job ID: 151650032090
- Job conclusion: success (diagnostic script completed and recorded HTTP responses)
- Repository tested: `nlbair/openplay`
- Tag tested: `data-v0.1.0`

All five independently probed URLs returned HTTP 404 from the GitHub Actions runner:

| Probe | Result |
|---|---|
| GitHub Releases API for tag | 404 |
| GitHub release page | 404 |
| `checksums.json` asset URL | 404 |
| `SHA256SUMS.txt` asset URL | 404 |
| Raw README at release tag | 404 |

This establishes that the current runner cannot resolve the configured repository/tag through GitHub's public endpoints. The prior V119 change removing the repository token was insufficient.

## Important distinction
The workflow job is green because the audit script catches the OpenPlay exception, records `openplay.status=BLOCKED`, and continues to the Football Charts audit. A successful workflow conclusion is not proof that OpenPlay files were downloaded.

## Next decision
Do not retry the same URL or fabricate data. Keep OpenPlay out of the verified dataset until the publisher's current public data repository, release tag, and downloadable asset URLs are independently confirmed. The web search index still exposes cached descriptions of the release, but cached search content is not proof that the release is currently retrievable.

## Source facts retained
The publisher's indexed release description reports a CC BY 4.0 data snapshot with 26,536 in-scope matches, 41.6 million events and 669,404 shots with xG. The indexed project README describes coverage through 2025/26 and says 2026/27 is not included. These are publisher claims, not a successful local retrieval or checksum verification.

## Status
- Endpoint diagnosis: COMPLETE.
- Data download: BLOCKED (404).
- Publisher checksum verification: NOT PERFORMED.
- Use in Phase 1 verified model inputs: NOT APPROVED.
