# V169 — Phase 1 final decision execution ledger

Date: 2026-12-17  
Repository: `ufukblt/Futbol`  
Status: Phase 1 remains OPEN / HOLD. Phase 2 remains closed.

## Decisions now in force

### A. Bundesliga historical results

**Selected path:** OpenLigaDB (ODbL 1.0) as a supplementary Bundesliga 2026/27 result source, with ESPN used only as an independent exact fixture/score cross-check.

- OpenLigaDB's official 2026 season league list identifies Bundesliga shortcut `bl1`.
- ODbL 1.0 permits commercial use with attribution and share-alike when redistributing a modified database.
- API terms request a few retrievals per day outside live matches and explicitly disclaim editorial verification, completeness and timeliness.
- OpenFootball's pinned 2026/27 Bundesliga file is not a sufficient current backfill: the pinned commit is dated 2026-09-21 and contains only an early-season partial set of completed results.
- No source rows are added to the canonical workbook. Only exact date/home/away/score matches agreeing between OpenLigaDB and ESPN may enter a temporary QA copy.
- Team-name variants are handled only through a small explicit crosswalk; no fuzzy matching. Unresolved identities and score conflicts remain quarantined.
- Added rows have no xG; xG and Harman fields remain null. Form-only validation may be rerun on the temporary QA copy.
- Same-day match clusters remain indivisible; minimum 20 per window is unchanged.

### B. xG / xGA

**Selected primary candidate:** StrikerAPI PIT shot-level xG, separate from XGMind, PitchAPI, 11footy and OpenPlay.

- Use `xg_point_in_time` for historical backtests.
- Do not substitute ordinary `xg` for PIT values.
- Derive team xGA from opponent shot PIT-xG only when all required shot rows are present.
- Keep penalty and non-penalty xG separate.
- Open-play/set-piece split stays UNKNOWN until the event taxonomy is verified.
- Never use target-match shots in that match's pre-kickoff feature set.
- Preserve source response hashes, model version and observation time.
- Keep 300 credits/month reserved for PIT-xG collection; lineup/availability probes must not consume this reserve.

### C. Lineups and player availability

- StrikerAPI `get_lineups` is the selected rights-cleared confirmed-team-sheet source, not a probable-XI source.
- `get_availability` is a recent matchday-squad absence signal, not an injury report.
- `get_squad` is roster membership, not fitness/availability evidence.
- No injury type or return date is inferred.
- PitchAPI predicted-XI evidence remains an independent internal-research track. Current verified table contains 24 snapshots across 6 unique fixtures in 4/5 leagues, 0 both-side confirmed; repeated identical hashes are not independent predictions.
- LeagueSpy remains a paid probable-XI candidate only; do not purchase or integrate without explicit price and written model-training/betting/storage rights.
- Build a separate model-estimated probable XI from historical confirmed lineups only after chronological evaluation; never label it confirmed.

### D. Prospective locks and audits

- 390 Form-only locks passed the local SHA-256 recomputation check.
- The 100-lock count is treated as numerically satisfied, but source-snapshot content and lock-level evidence remain subject to independent audit.
- The Form-only result audit pipeline is append-only. Never alter old locks or audit rows.
- A valid lock must have a real source snapshot, matching hash, retrieval/cutoff time before kickoff, and unique canonical match identity.

## Implementation state

| Work item | Status |
|---|---|
| StrikerAPI source-rights/PIT audit V166 | Merged |
| StrikerAPI lineup/availability audit V167 | Merged |
| StrikerAPI collector deduplication and squad option PR #29 | Merged; regression tests pass |
| PitchAPI lineup evidence reconciliation V168 | Merged |
| OpenLigaDB Bundesliga result collector, dual-source check and temporary QA-copy workflow | PR #31; automated tests running |
| Private-model-fetch OIDC allowlist for exact backfill workflow | Deployed, version 6 |
| Canonical workbook modification | None |
| Model coefficients / prediction locks / audits modified | None |

## Remaining acceptance gates

1. PR #31 regression tests must pass.
2. The private workflow must successfully fetch the canonical workbook with its pinned SHA-256.
3. OpenLigaDB and ESPN exact fixture/score reconciliation must produce a quantified verified supplement; unresolved aliases/conflicts stay out.
4. Temporary QA copy must be rerun through three-window validation and produce at least 20 matches per Bundesliga window without splitting date clusters.
5. xG/Harman historical windows must independently satisfy their own data completeness and PIT-rights requirements; Form-only rows do not count as xG evidence.
6. A separate credit-aware StrikerAPI lineup/availability ingestion path must preserve private payload hashes and append-only snapshots, without using the 300-credit PIT reserve.
7. Five-league probable-XI and injury/absence evidence must pass coverage and chronological accuracy checks.

No model promotion, coefficient change, canonical workbook replacement or Phase 2 transition is authorized by this ledger.
