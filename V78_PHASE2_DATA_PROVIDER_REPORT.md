# V78 Phase 2 Data Provider Report — Baseline

Date: 2027-01-02 (Europe/Istanbul, UTC+3)
Status: CONDITIONALLY_ACCEPTED for isolated research only; production NOT APPROVED.

## BSD V77 authenticated observation
See run 53220221009 and V78_FULL_PROJECT_AUDIT.md. The bounded sample covered 100 finished matches across five leagues, with 511 API responses, 96 non-empty squad endpoints and no 429/errors. Ten matches contained estimated shot xG. This is not prospective evidence.

## Provider isolation requirements
Keep independent namespaces, IDs, hashes, timestamp semantics and raw-to-normalized lineage for XGMind, 11footy, OpenPlay, BSD, PitchAPI, StatsBomb and other sources. Canonical fixture identity may be used for reconciliation only; provider values must not be silently blended.

## Existing documented candidates
- BSD: free API and research/model-training rights in BSD's own license; upstream rights and wagering-use suitability remain unresolved.
- Open-Matchday: broad five-league coverage but informational/non-commercial terms and advanced-field rollout limitations.
- 11footy: CC BY-NC 4.0; non-commercial restriction.
- Understat: shot-level xG and situation fields documented, but service availability and official API support are problematic.
- PitchAPI: documented commercial/model training language but betting integration/competition rights restrictions remain unresolved.
- Football-Data.co.uk: historical results/odds availability but restrictions on commercial/automated AI training use.
- StatsBomb Open Data: valuable open data, but competition/season scope is selective, not comprehensive current-season five-league coverage.
- ESPN, FBref, FotMob, SofaScore, WhoScored: useful public/consumer coverage; API, reuse and redistribution rights must be individually established before ingestion.

## Required provider matrix
A source-by-source and league-by-league matrix still needs fresh, independently reproducible coverage, freshness, field-level null rates, API quotas, timestamp semantics and rights evidence. Public pages or marketing claims alone do not establish production coverage.

## Decision
No source is promoted to production. BSD remains experimental/quarantined; its 100-match result is historical finished-match QA only. Phase 2 can continue in isolated research lanes.
