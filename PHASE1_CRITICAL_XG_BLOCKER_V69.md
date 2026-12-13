# V69 — Critical xG source blocker: decision and resolution path

**Date:** 2026-12-13  
**Status:** HOLD — source discovery is complete enough to reject the apparent keyless alternatives. The remaining live-data blocker is account authentication, not a missing code path.

## Executive decision

Keep **StrikerAPI as the only candidate for live, shot-level point-in-time xG validation**. Its free tier and documented `xg_point_in_time` field make it the strongest candidate already integrated into the private probe. Do not silently substitute ordinary season-revalued xG for PIT xG.

No second source found in this review meets all of: free access, current five-league match-level xG, automated-use permission, and a defensible pre-kickoff/PIT timestamp.

## Alternatives checked and rejected for this use

| Source | What is available | Why it does not clear the live PIT gate |
|---|---|---|
| Football Charts | Free/keyless fixtures, results and tables; xG match statistics are paid-plan data | The free tier does not include per-match xG. Keyless access is capped and is not an xG solution. |
| OpenPlay | Large event/xG historical snapshot across the five leagues through 2025/26 | No 2026/27 live season; underlying-source provenance/rights still need separate review. Historical challenger only. |
| Understat | Public xG pages for major leagues | No open licence; automated access is disallowed by its published robots policy. Do not build a scraper. |
| FotMob | Public match xG display | Systematic automated collection is not permitted by its published terms/policy. Do not scrape. |
| PitchAPI | Free API tier advertises current shot-level xG | Provider explicitly says it is not a licensed feed for betting integration. Excluded from this betting-oriented workflow. |
| XG Mind public archive | CC BY 4.0 historical xG archive with 30-day distribution lag | Useful as a historical challenger/benchmark, not a current pre-match source. Its live API is a separate trial product and has not passed our rights/coverage review. |

## Primary source gate

StrikerAPI remains conditional, not approved. Before any model use, the private probe must verify:

1. The events dataset reports fresh for all five target leagues.
2. Exact team-scoped schedule reconciliation succeeds for all ten target clubs.
3. The returned event payloads contain usable non-null `xg_point_in_time` values for both teams.
4. Empty, paginated, malformed or incomplete responses remain missing/failed — never converted to zero or ordinary xG.
5. The actual five-league completeness report is reviewed before any ingestion or model promotion.

The existing private workflow enforces the first four conditions and publishes only aggregate coverage counts. It does not publish raw payloads or match-level xG.

## What is and is not resolved

**Resolved by code and tests**
- Private manual-dispatch workflow exists.
- Five-league freshness and credit preflight exists.
- Team-scoped fixture crosswalk and PIT collector are guarded against fuzzy matching, stale fields, pagination truncation and credit overruns.
- Regression tests passed 106 tests; the latest documentation commit's regression run also completed successfully.

**Still requires the account owner**
- A StrikerAPI account key must be created by the account owner and stored privately in GitHub Actions as `STRIKERAPI_API_KEY`.
- Then the owner must manually run **Actions → Private StrikerAPI PIT xG source probe → Run workflow**.

The key must never be pasted into chat, committed to the repository, or included in a public artifact. This assistant cannot create or retrieve the user's private provider credential or write GitHub secrets.

## If the key cannot be supplied

Do not replace PIT xG with a scraped website, paid-only free-tier endpoint, stale archive, or guessed value. Keep xG source fields missing and continue the Form model independently. A separately labelled locally estimated shot-quality proxy may be researched later, but it must not be named or scored as provider xG and must not enter the xG track until independently validated.

## References reviewed

- StrikerAPI official API and usage documentation: `get_events`, `list_games`, `get_data_status`, free credit limits and usage rights.
- Football Charts developer and xG pages: https://www.football-charts.com/developers and https://www.football-charts.com/xg-data
- OpenPlay dataset: https://github.com/nlbair/openplay
- XG Mind archive: https://github.com/ddzyx/xgmind-football-xg-dataset
- PitchAPI terms and API: https://pitchapi.dev/football-data-api

## Final gate

**Phase 1 remains HOLD.** Source discovery did not reveal a compliant, free, keyless live PIT xG source. The next meaningful event is a successful private StrikerAPI probe, not another code-only iteration. After that, private durable storage and immutable prospective locks remain separate gates.
