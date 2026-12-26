# V65 — Independent source research update
Date: 2026-12-27 (Europe/Istanbul, UTC+3)
Repository branch: `v65/autonomous-gap-closure-20261227`
Status: research findings only; no new provider data ingested and no rights assumptions promoted to VERIFIED.

## Executive decision

1. Keep Football Charts as the preferred no-cost Form-only candidate. Its published free tier supports all 100 listed leagues and the current + previous season, with 25 REST requests/day without a key (or 200/day with a verified free key). The provider describes the free tier as personal/research use with attribution and prohibits raw-data redistribution. It does not provide lineups, injuries or xG on the free tier. Do not treat this as a complete five-feature source.
2. Add OpenLigaDB as a secondary results/fixture cross-check candidate only. Its data is ODbL 1.0, which allows commercial use subject to attribution and share-alike if a modified database is publicly redistributed. However, the operator says data is community-entered, not editorially reviewed, coverage/completeness varies, and no immutable historical snapshots or change history are available. Its API terms request low-frequency polling, caching, a descriptive User-Agent and backoff. Do not use it as a point-in-time pre-match snapshot source or as the sole source of truth.
3. Do not promote API-Football free data into betting-model locks yet. Its public pricing advertises 100 requests/day and lineup/injury endpoints; documentation says lineups may appear 20–40 minutes before kickoff and injuries update every four hours. Its terms explicitly warn that betting-platform use may require additional licenses from competition/rightsholders, and the provider does not grant those competition rights. The free tier's 2026/27 coverage and written betting/model-training permission remain unverified. Keep it in research-only status unless coverage and rights are confirmed in writing.
4. Football-data.org free tier is useful for basic fixtures/results/tables (12 competitions, 10 calls/minute), but the published free tier does not include lineups; lineups/substitutions appear in a paid tier. No explicit permission for betting-model training or point-in-time snapshots was established in this review. Keep it as a possible secondary fixture/results cross-check, not a production feature source.
5. SportsDataIO documents confirmed lineups and injuries across the five target leagues, but no no-cost plan/rights grant for this project was established. Treat as paid/permission-required, not a free dependency.

## Provider matrix

| Provider | Free access / coverage evidence | Useful fields | Rights / integrity finding | V65 decision |
|---|---|---|---|---|
| Football Charts | No-key REST 25/day; free key 200/day after email verification; 100 leagues; current + previous season | Fixtures, results, tables, goal timing, model probabilities | Personal/research use with attribution; raw redistribution prohibited; no free xG, lineup or injury fields | Candidate for isolated Form-only prospective snapshots |
| OpenLigaDB | Free API without registration; league/season coverage varies | Fixtures, results, tables and match scores | ODbL 1.0; attribution; share-alike on public redistribution of modified database; community-entered; no immutable snapshots | Secondary results cross-check only |
| API-Football | Free plan advertises 100 requests/day; feature availability varies by competition/season | Fixtures, lineups, injuries, statistics | Betting/platform use may need additional rights-holder licenses; provider does not grant competition commercial rights | Research-only until 2026/27 coverage and written permissions verified |
| football-data.org | Free plan: 12 competitions, delayed scores/schedules, 10 calls/minute | Fixtures, results, tables | No explicit project-specific model/betting permission or immutable snapshot facility established | Secondary fixture/results candidate only |
| SportsDataIO | Docs list all five target leagues for injuries; commercial API | Confirmed XI, injury status/details | No free entitlement or project-specific rights approval established | Not a free solution |

## Implementation implications

- Do not merge provider datasets. Each source remains in its own namespace and ingestion ledger.
- Keep source publication time, observed time, ingestion time, match kickoff and timezone separately.
- A live/current API response is not evidence that the same value was available before kickoff. Only a captured, timestamped payload can qualify for a prospective lock.
- Keep confirmed XI separate from predicted XI. Keep injury, suspension, questionable, unavailable and unknown as distinct statuses.
- Never infer a missing injury or lineup as a negative/healthy status.
- Do not count any of these sources toward the 100-lock gate until source rights, exact fixture identity, pre-kickoff cutoff, payload hash, provider coverage and append-only lock tests pass.
- Continue using OpenLigaDB only as an independent result reconciliation source; its lack of immutable snapshots prevents it from proving historical pre-match knowledge.
- Preserve existing XGMind, 11footy and OpenPlay isolation. This research does not change their approval status.

## Official provider references reviewed

- Football Charts developer/pricing: https://www.football-charts.com/developers
- Football Charts pricing: https://www.football-charts.com/football-api-pricing
- OpenLigaDB API terms: https://openligadb.de/en/terms-of-use
- OpenLigaDB data license: https://openleaguedb.net/en/license
- API-Football pricing: https://www.api-football.com/pricing
- API-Football terms: https://www.api-football.com/terms
- API-Football documentation: https://www.api-football.com/documentation-v3
- football-data.org pricing: https://www.football-data.org/pricing
- football-data.org API policies: https://docs.football-data.org/general/v4/policies.html
- SportsDataIO soccer workflow guide: https://sportsdata.io/developers/workflow-guide/soccer

## Outstanding evidence

- Obtain written confirmation from each candidate provider/rightsholder for private model training and betting-related use where the public terms do not clearly grant it.
- Verify actual 2026/27 coverage and endpoint behavior through permitted API calls, without scraping or bypassing authentication.
- Test OpenLigaDB season/league completeness against official fixtures before accepting any reconciliation.
- Implement a true point-in-time capture process before any source is allowed to create a pre-match lock.
