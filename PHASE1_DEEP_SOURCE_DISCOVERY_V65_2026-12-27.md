# V65 Deep-source discovery — additional providers
Research date: 2026-12-27 (Europe/Istanbul, UTC+3)
Scope: five-league private football prediction model; free access, source rights, point-in-time evidence and field completeness.

## Executive finding

The earlier source map missed several candidates. Two are unusually broad:
- PitchAPI: a free key is advertised for all endpoints, all 77 leagues, 15,000 requests/day, including shot-level xG/xGOT, events and lineups. Its 11 Dec 2026 terms allow commercial use, internal research, model training and redistribution of returned data. But its football-data page explicitly says it is NOT a licensed feed for betting integration and says it does not grant rights to third-party competition data. This conflict must be clarified in writing for our private betting-model workflow before production approval.
- Bzzoiro Sports Data (BSD): advertises a free token API with match stats/xG/shotmaps, lineups, unavailable-player status, consensus odds and 110+ competitions. Its API data licence explicitly allows internal storage, historical snapshots, backtesting, model development and AI/ML training on all plans. However, the provider says it compiles data from public sources and third parties, disclaims third-party rights and all accuracy/timeliness/wagering suitability warranties, and makes the customer responsible for third-party rights and gambling law. Treat as a high-priority experimental candidate, not a trusted production source until raw payloads, coverage and lineage are audited.
- Injury Wire: strong five-league, as-published injury ledger for 2026/27, with sources and changes recorded. Reading is free, but bulk copying, building a service or regular exports require written permission/data agreement. Use it as a public verification reference only unless permission is granted.
- SportStatsAPI: free tier is unsuitable for this project at the end of 2026: non-commercial only, 100 requests/day through 31 Dec 2026, then 30/day from 1 Jan 2027, 3-day window, no lineups/injuries/stats/xG on free tier. Its FAQ says a private betting model for personal bets is permitted on Free, but paid endpoints are required for lineups/injuries/xG; Free plan terms still prohibit commercial products.

## 1. PitchAPI — priority candidate, rights clarification required

### Publicly documented offer
- Free: €0, no card, no expiry; 15,000 requests/day, 600/minute, 60/minute for live snapshot.
- 77 competitions; all endpoints on free tier; current and previous season (2025/26 and 2026/27 at research time).
- Shot endpoint: each shot has xG, xGOT, coordinates, situation (open play, set piece, corner, free kick, penalty), on-target/blocked flags and goalkeeper.
- 45 endpoints: matches, shots, lineups, events, momentum, player/team stats and advanced analytics.
- Paid Pro (€4.99/month + VAT) adds older archive from 2021 where held, live push/webhooks; Data (€9.99/month + VAT) adds bulk exports.
- No odds in current free tier; planned Odds tier is on a waitlist.

### License text vs betting use
Terms updated 11 Dec 2026 state that users may use API data for commercial products, internal tools, research, publishing and redistribution, without attribution or field-of-use restriction. The same terms say the provider claims no ownership over third-party competition data.
However, the product FAQ explicitly says the API is not a licensed feed for broadcast or betting integration. This is materially ambiguous for a private model used to inform the user's own betting decisions. Do not resolve the ambiguity in our favour. Ask the provider in writing whether internal private model training, prospective pre-match locks and private betting decisions are allowed, and whether upstream competition-data restrictions are cleared.

### Quality/acceptance checks
- The existing repository already has PitchAPI evidence: 447 unique matches, 26 revisions, 713 shot rows in the revised cohort, 60-day sample with 357 fixtures (350 accepted, 7 rejected for null shot periods), 10,138 accepted unique shots and 775/775 raw payload hashes verified; six old locks remain quarantined.
- These integrity checks do not prove the newly published free-plan entitlement or upstream betting rights. Keep existing source register as INTERNAL_RESEARCH_ONLY / RIGHTS_CLARIFICATION_PENDING.
- Validate 2026/27 coverage per each target league, endpoint field null rates, exact fixture joins, and pre-kickoff capture. updated_at or a current API response is not proof of historical first availability.
- Compare PitchAPI xG with its own shot sum only. Never substitute XGMind/11footy/OpenPlay values.

Sources:
- https://pitchapi.dev/free-football-api
- https://pitchapi.dev/pricing
- https://pitchapi.dev/xg-api
- https://pitchapi.dev/terms
- https://pitchapi.dev/football-data-api

## 2. Bzzoiro Sports Data (BSD) — broad experimental candidate

### Publicly documented offer
- Free football API token; documentation says 110+ competitions.
- Fixtures, results, stats, xG, shot maps, player statistics, lineups, injuries/suspensions/doubtful players, odds and forecasts are advertised.
- The free football page claims 467,861+ matches, 15 years of history, 161+ bookmakers and xG shot maps for 3,500+ matches.
- API licence permits internal storage, historical snapshots, research, backtesting, model development/evaluation, AI/ML training and derived outputs.
- Raw data resale/mirroring/redistribution as a standalone dataset is prohibited.
- Free odds endpoint returns consensus prices; bookmaker-level comparison requires the paid Football Unlimited add-on.

### Material risks and gaps
- Provider says data is compiled from public sources, third-party providers and its own calculations; it does not claim affiliation or rights from leagues, broadcasters, clubs or bookmakers.
- The licence explicitly leaves third-party IP/database rights and gambling-law compliance to the user.
- It disclaims accuracy, completeness, timeliness and wagering suitability warranties. Liability for free users is capped at $100.
- Lineups endpoint distinguishes confirmed, predicted and unavailable; docs say it starts polling about 75 minutes pre-kickoff and official sheets usually appear in final 45 minutes. Never count predicted XI as confirmed.
- Historical confirmed lineups are incomplete: provider's 15 Aug 2026 sample says 98.6% for 2026, 69% for 2025, 8% for 2024, 3% for 2023 and effectively none before 2022.
- Odds feed free tier is consensus only. updated_at is when BSD last observed the quote, not necessarily when it moved. Snapshot feed refreshes at 15-minute intervals; closing fields are missing for around one-third of pre-match lines.
- Public documentation is new/rapidly changing. We have not authenticated an account, queried live event payloads or independently tested the 110+ league claim.

### Decision
EXPERIMENTAL_CANDIDATE — DO NOT COUNT FOR PHASE 1 LOCKS YET.
If tested, isolate in its own namespace, store the exact terms version, raw payload, source updated_at, our observed_at, kickoff and SHA-256. Require source provenance, per-league coverage and real pre-match availability checks before use. Ask provider to identify upstream data licensors and confirm permission for this user's private betting-model training and prospective locks.

Sources:
- https://sports.bzzoiro.com/free-football-api/
- https://sports.bzzoiro.com/docs/football/
- https://sports.bzzoiro.com/docs/football/events/
- https://sports.bzzoiro.com/docs/football/odds-predictions/
- https://sports.bzzoiro.com/docs/api-license/
- https://sports.bzzoiro.com/docs/authentication/

## 3. Injury Wire — best injury-news reference found

### Publicly documented offer
- Premier League, La Liga, Serie A, Bundesliga and Ligue 1 2026/27.
- Records injuries as published; status and expected-return changes are logged; each record links to the source.
- Uses club statements, manager press conferences and established media. A status changes when confirmed by club/manager/player or reported by two independent outlets; single-source reports are labelled.
- Updates several times daily for Premier League and La Liga; three times weekly for Serie A, Bundesliga and Ligue 1.
- Tracks injury/body area, contact/non-contact, start/return date, days out, matches missed and recurrence where known.

### Rights/access
- Free to read and link to; short attributed quotes are permitted.
- Terms prohibit copying injury lists or data in bulk, republishing, or building another service without written permission.
- Data exports are offered under a commercial data agreement.

### Decision
PUBLIC_REFERENCE_ONLY — BULK/API INGEST NOT APPROVED WITHOUT WRITTEN PERMISSION.
Use it to independently check club/manager announcements and validate injury-source discovery, but do not scrape the database into the model.

Sources:
- https://injurywire.com/data/
- https://injurywire.com/terms/
- https://www.injurywire.com/expert-blog/injury-data-for-broadcasters-and-analysts/

## 4. SportStatsAPI — not suitable for our free five-feature pipeline

- Free tier supports fixtures/results/tables/basic details only, not lineups, injuries, match stats or xG.
- 100 requests/day until 31 Dec 2026; from 1 Jan 2027 it falls to 30 requests/day and only matches from three days back to three days ahead, with no live scores.
- Free is non-commercial and requires visible attribution. FAQ allows a private betting model for the user's own bets as a non-commercial personal project, but it does not include the features we need.
- Paid plans allow model/prediction products and factual-record retention, but third-party rights still apply.
Decision: exclude as a primary source; may be a tiny fixture cross-check only if needed.

Sources:
- https://sportstatsapi.com/developers/free-football-api/
- https://sportstatsapi.com/legal/terms/
- https://sportstatsapi.com/faq/

## 5. Immediate research and engineering order

1. Keep PitchAPI as its own existing provider; update its legal review with the 11 Dec 2026 terms and request written clarification on internal betting-model use. Do not automatically unquarantine the six historic locks.
2. Add BSD as a quarantined experimental provider. Once the user adds a private API token in GitHub Actions secrets, run a low-volume coverage probe across all five league IDs and 2026/27; no key should be pasted into chat or committed.
3. For BSD, test fixture completeness, match-level xG vs shot-level sum, lineups status, unavailable_players semantics, odds fields and capture timestamps on one complete matchweek per league. Store raw snapshots privately and independently.
4. Contact Injury Wire for written permission to receive a free/low-cost research export; no scraping/bulk copying while permission is absent.
5. Keep OpenFootball, Football Charts, OpenPlay, 11footy, XGMind and open-matchday separate. Preserve all rights labels.
6. Do not count any source records toward 100 eligible locks until legal scope, provider-specific fixture IDs, true pre-kickoff timestamps, payload hashes and immutable append-only storage all pass.

## Final status

These discoveries improve the free-source options materially, but do not yet close Phase 1:
- PitchAPI: free xG/lineups API technically promising; betting-integration permission ambiguous.
- BSD: unusually comprehensive free candidate with model-training rights in its own terms; upstream rights, provenance and actual field quality unverified.
- Injury Wire: high-quality time-stamped injury source; bulk data requires permission.
- SportStatsAPI: free tier too limited and rate-restricted from 2027.

Phase 1 remains HOLD; no Phase 2 transition is authorized.
