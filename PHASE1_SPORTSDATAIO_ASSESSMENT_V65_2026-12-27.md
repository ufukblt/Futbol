# SportsDataIO suitability assessment — V65
Research date: 2026-12-27 (Europe/Istanbul, UTC+3)
Project: Five-league football prediction infrastructure (PL, La Liga, Bundesliga, Serie A, Ligue 1)
Decision: NOT APPROVED as a production source yet; strong commercial candidate for lineups/injuries, but cost and xG limitations remain.

## Executive verdict

SportsDataIO is technically relevant to the project's lineup and injury gap. Its public soccer documentation explicitly lists injury coverage for all five target leagues and documents projected/confirmed XI feeds. Confirmed lineups are reported in the Box Score endpoint roughly 10 minutes to 1 hour before kickoff. The data dictionary exposes starter/bench status, player IDs, pitch positions, injury status, injury body part, injury start date and record update timestamps.

However, SportsDataIO is not a free production solution for this project:
- Its free 30-day trial is scrambled/test data. The provider explicitly says trial data is intentionally inaccurate and cannot be used for analysis or production.
- Its self-serve Discovery Lab is for personal/non-commercial use, but its current listed sports exclude soccer.
- Real soccer production data requires a custom commercial license and quote. Pricing depends on competitions, feeds, historical/live requirements and use case; no public fixed price is published.
- SportsDataIO says commercial licenses can permit model training and betting analytics, but only when the exact feeds and use case are included in the individual agreement.
- Raw feed resale/redistribution is prohibited; data retention after contract termination depends on negotiated agreement terms.
- Public soccer data dictionary and API documentation contain no xG / Expected Goals field (searches for both terms returned no match). Therefore, do not assume it supplies shot-level xG, penalty/non-penalty xG, open-play/set-piece xG or xGA. Written confirmation is required if xG is commercially available as a custom feed.

## Five-league field fit

| Project requirement | Publicly documented status | Assessment |
|---|---|---|
| Premier League injuries | Explicitly listed | Positive |
| La Liga injuries | Explicitly listed as Primera División | Positive |
| Bundesliga injuries | Explicitly listed | Positive |
| Serie A injuries | Explicitly listed | Positive |
| Ligue 1 injuries | Explicitly listed | Positive |
| Projected lineups | Listed as available daily where supported | Promising; confirm exact season/competition coverage |
| Confirmed starting XI | Listed; Box Score, around 10–60 minutes pre-kickoff | Strong fit if coverage and timestamps are proven |
| Bench/substitutes | Lineup schema includes Starter, Bench and Substitute In | Positive |
| Injury status | Questionable / Out documented | Useful but limited taxonomy |
| Injury details | Body part and start date; InjuryNotes explicitly not yet supported/null | Partial |
| Suspension | PlayerGame has Suspension boolean and SuspensionReason | Useful, verify feed availability before kickoff |
| xG / xGA | No xG/Expected Goals fields found in public soccer dictionary/API docs | Not established |
| Shot-level xG | Not found in public schema | Not established |
| Odds | Pre-game and in-play feeds advertised | Potential fit; exact leagues, books, timestamps and historical line movement need quote/validation |
| Historical data | Historical/Vault products exist; beyond previous season can be requested | Paid/custom; depth, fields and point-in-time snapshots not guaranteed publicly |
| API timestamps | Data dictionary includes Updated / UpdatedUtc; UTC game dates and some US Eastern update timestamps | Useful, but actual publication/first-seen timestamp semantics must be confirmed |

## Licensing assessment

SportsDataIO's official licensing FAQ says:
- Commercial licenses can allow data ingestion, caching and storage.
- Commercial licenses can authorize statistical/ML models, projections and analytics, subject to the exact use case and feeds.
- Betting analytics, modeling and decision-support are supported use cases, subject to license scope.
- Raw feed resale/redistribution is not allowed.
- Post-termination retention rights are negotiated in the individual contract.
- Attribution is a standard commercial-license requirement.
- Commercial terms can apply to individuals operating commercially; company registration is not required.

For this project, a written quote and contract must explicitly cover:
1. Personal/private model research vs any betting-related use (including whether predictions are used to place bets).
2. Five named competitions and 2026/27 season.
3. Confirmed and projected lineups, injury and suspension feeds, player/team statistics, odds if needed, and historical/Vault scope.
4. Permission to store raw API payloads and immutable pre-match snapshots in private GitHub/Supabase storage.
5. Permission to use the feeds for model training, walk-forward validation, derived score probabilities and internal analytics.
6. Whether data and derived model artifacts may be retained after termination, and for how long.
7. Whether timestamps prove first publication/availability, not merely last update.
8. Any underlying league/rightsholder restrictions passed through to the customer.

Do not rely on general marketing claims as the license grant. The signed agreement controls.

## Cost and access

- Public pricing is quote-based; price varies by leagues, feeds, data timing/history and use case.
- API usage volume is not the pricing driver; commercial licenses advertise unlimited calls.
- Typical license terms are season-long for a single sport or 12 months when multiple sports are licensed.
- The free trial is useful to build parsers and validate response shapes only; its scrambled records must never enter training, backtests or prospective locks.
- Discovery Lab's current personal-use sports list does not include soccer, so it does not solve our no-cost need.

## V65 decision and next step

Classification:
- Lineups/injuries: COMMERCIAL CANDIDATE — COVERAGE PROMISING, CONTRACT AND LIVE DATA VALIDATION REQUIRED.
- xG: NOT ESTABLISHED — DO NOT COUNT.
- Historical point-in-time snapshots: NOT ESTABLISHED — REQUIRE VAULT/ARCHIVE SPECIFICATION AND FIRST-SEEN TIMESTAMP PROOF.
- Free production use: NOT AVAILABLE / NOT ESTABLISHED.
- Betting/model rights: POSSIBLE UNDER CUSTOM COMMERCIAL LICENSE — NOT GRANTED BY TRIAL.

Recommendation:
Do not add SportsDataIO as a required dependency and do not wait for it to complete Phase 1. Keep free-source work moving. If the project is willing to consider a paid source, request a written five-league quote for lineup + injury + suspension feeds first, separately priced from odds and historical data. Ask for a real-data evaluation sample before purchase and verify at least one full matchweek across all five leagues. Only after contract review and payload-level tests should it be registered as an approved provider.

## Official sources reviewed

- Soccer coverage: https://sportsdata.io/developers/coverages/soccer
- Soccer workflow guide: https://sportsdata.io/developers/workflow-guide/soccer
- Soccer data dictionary: https://sportsdata.io/developers/data-dictionary/soccer
- Soccer API documentation: https://sportsdata.io/developers/api-documentation/soccer
- Data rights and licensing FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- Pricing: https://sportsdata.io/pricing
- Developer access methods: https://sportsdata.io/developers
- Soccer free trial: https://sportsdata.io/cart/free-trial/soccer
- Soccer confirmed coverage (2025 page): https://sportsdata.io/soccer-confirmed-coverage

## Important limitation

This is a review of public documentation, not a live API payload audit or legal opinion. No API key was used; no real or scrambled data was ingested. The provider's exact 2026/27 lineup/injury availability, historical point-in-time depth, xG availability and individual quote remain unverified.
