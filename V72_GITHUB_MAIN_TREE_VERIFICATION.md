# V72 GitHub Main Tree Verification
Date: 2027-01-02 (Europe/Istanbul, UTC+3)

## Definitive result
Fetched the actual recursive Git tree for main commit `f33b2b02d3d53e9b03b2d2f066b67272ad8cdfa3`.
- Tree SHA: `504a274e23f4221d6958db354b68ede8763afc25`
- Tree response: `truncated=false`
- Entries: 369
- Neither `.github/workflows/bsd-historical-shotmap-probe.yml` nor `.github/workflows/bsd-private-five-league-probe.yml` exists in the actual main Git tree.
- The Actions workflow registry nevertheless returns active metadata for IDs 469734706 and 469730222 and HTML paths under main. This registry metadata is inconsistent with the authoritative recursive tree membership.
- Main branch protection API: `protected=false`; `protection.enabled=false`.

## Interpretation
The workflows were registered/visible to Actions at some earlier point, but their YAML definitions are not present in the current main tree. The prior V71 wording that left main membership unresolved is superseded by this direct tree check: **ABSENT FROM MAIN TREE**. V71 branch definitions remain separate and do not alter main.

## Actions run status
GitHub Actions runs query for branch `v71/phase1-remaining-gaps-closure-20270102` returned total_count 0. No run/artifact evidence. No workflow dispatch attempted through unsupported connector actions.
