# BSD five-league re-test — V65
Research / engineering date: 2026-12-27 (Europe/Istanbul, UTC+3)
Status: **EXPERIMENTAL / QUARANTINED — live authenticated retest pending**

## What changed

The repository already contained `bsd_collector.py` and `test_bsd_collector.py`; the previous probe was not a clean source rejection. Its five-league mapping was pinned to a 2026-12-14 ID table. The old mapping assigned BSD league ID `15` to Germany, but the current BSD public league page for `/leagues/15/` identifies it as Switzerland's Super League. This proves that the static crosswalk was stale/wrong and could explain the prior missing season IDs and near-empty returns.

The collector now resolves each league at run time using `GET /api/v2/leagues/?country=<country>` and exact canonical-name matching. It fails closed if a league is missing or ambiguous, then requests `GET /api/v2/leagues/{id}/season/` and uses that current season ID for fixtures. No fuzzy matching or hardcoded league IDs remain.

## Collector and workflow changes

- Added dynamic country-scoped league resolution for England, Spain, Germany, Italy and France.
- Kept each BSD response in a provider-specific raw directory on the ephemeral GitHub runner only; each payload is SHA-256 hashed and has an observed UTC retrieval timestamp.
- Added explicit counts for known vs non-empty unavailable-player data; `null` is not treated as an empty injury list.
- Updated lineup handling to use BSD's documented `lineup_status` (`confirmed`, `predicted`, `unavailable`) and to count confirmed status only when a lineups payload is present. Predicted XI never counts as confirmed.
- Added estimated-xG match flag count and retained per-shot non-null xG field counts.
- Added `.github/workflows/bsd-private-five-league-probe.yml`, manually triggered with a bounded sample of up to five matches per league. It requires the private `BSD_API_KEY` Actions secret, retains only a sanitized summary artifact for 14 days, and deletes raw runner-local payloads at job end.
- Added `test_bsd_collector.py` to the PR regression suite and `bsd_collector.py` to the Python compilation step.
- Updated `source_rights_registry.csv`: BSD remains quarantined pending a new authenticated run and upstream-rights clarification.

## What still needs live verification

1. Exact league IDs and 2026/27 season IDs returned by the provider for all five countries.
2. Current and upcoming fixture counts, including correct pagination/coverage behaviour.
3. Shotmap depth: count shots per match, null xG, xG estimated flags, and compare shot-level sums to BSD match-level xG without assuming all shots carry xG.
4. Confirmed XI coverage and timing; `predicted` must remain separate. A captured confirmed lineup is eligible only if our own `observed_at_utc` is earlier than the actual kickoff.
5. `unavailable_players`: distinguish `null` (unknown/unavailable) from a known empty list and a populated list.
6. Odds: identify free consensus-only response, market and quote timestamp semantics; do not describe consensus prices as bookmaker-specific.
7. Compare fixtures/results against official sources; retain raw response hashes privately and report sanitized per-league QA only.

## Rights and model-use gate

BSD API Data License v4.0 (effective 2026-10-01) permits internal storage, historical snapshots, research, backtesting, model development/evaluation and AI/ML training. It prohibits resale, sublicensing, mirroring or redistribution of raw data as a standalone dataset/feed. The same licence says BSD compiles from public sources, third-party providers and its own calculations; it does not warrant that data is free of third-party rights, and places third-party IP/database and gambling-law compliance on the user. It also disclaims suitability for wagering or financial decisions.

Decision: the provider's own licence is promising for internal model R&D, but it does not establish the upstream rights chain. Do not promote BSD to production features or count it toward Phase 1's 100 eligible prospective locks until upstream provenance/use is clarified and all technical checks pass.

## Execution

The new workflow is in the V65 PR branch. It cannot make an authenticated request without `BSD_API_KEY`; the key must be stored only in GitHub Settings → Secrets and variables → Actions. Never paste the key into chat or commit it. Run the workflow after the branch is available for manual dispatch; suggested first run is a short upcoming window with `status=upcoming`, then a bounded finished window for shotmap depth.

## Preservation

No changes to `main`, the 529-match archive, existing source payloads, existing forecast locks, model coefficients, PR #62, or any other provider namespace. BSD remains isolated from PitchAPI, XGMind, 11footy, OpenPlay and xGTables.