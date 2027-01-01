# V70 BSD Technical QA
Status: UNVERIFIED pending fresh provider runs

## Existing V69 evidence (not a V70 rerun)
Prior bounded sample:
- Five league IDs resolved; 2026/27 season IDs resolved.
- Upcoming sample: 25/25 details and stats, 25/25 consensus odds; 13 predicted lineups, 12 missing/partial, zero confirmed XIs.
- Historical sample: 15/15 shotmaps; 445/445 shot rows had non-null measured xG; 15/15 match aggregates.
- Match aggregate vs shotmap: 9/15 within 0.05; sum absolute discrepancy 2.2572.
- Minute series vs shotmap: 15/15 within 0.05; total absolute difference 0.0120.
- Repeated shot keys in 10/15 matches (16 repeated rows/keys); semantics unresolved. No deduplication justified.

## V70 disposition
No fresh BSD workflow execution was available in the connected GitHub tool. Therefore no new five-league or historical sample is claimed.

## Required next tests
1. Run bounded historical sample and verify per league, measured/estimated/null xG, duplicate-key semantics, shotmap/minute-series/match-aggregate parity, retrieval/correction lag.
2. Run upcoming five-league sample and verify league/season IDs, freshness, rate-limit headers, event coverage, lineups and missingness.
3. Preserve raw payloads privately; retain only sanitized summaries and cryptographic hashes where permitted.
4. Obtain written licence clarification for personal betting-informed predictions before any production feature use.

No xG fields are inferred or imputed. UNKNOWN/MISSING/UNVERIFIED remain explicit.
