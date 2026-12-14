# V133 — Five-league probable starting XI source discovery
Audit date: 2026-12-14 UTC
Status: PHASE 1 ACTIVE / HOLD; source candidates identified, not yet ingested

## Main result: LeagueSpy

LeagueSpy is the strongest direct candidate found for the requested probable starting XI feature.

Official API page: https://leaguespy.com/api
Turkish page: https://leaguespy.com/tr/api
Subscription: https://leaguespy.com/subscription

Documented features:
- Predicted XI for fixtures, not merely confirmed lineup.
- Per-player start probability, expected minutes, formation, missing and returning players.
- API sample includes fixture updated_at and lineup.is_confirmed=false.
- Advertises 248 competitions in 69 countries; states lineups days before kickoff in 107 competitions.
- Specifically advertises about 9 of 11 starters correct several days before kickoff in the big five leagues. This is the provider's own claim, not independently audited by us.
- API access and price are by request. Consumer subscription page lists €99 for 30 days; predicted XI is not included in free access. API tier prices are on request.
- Update tiers: Essential every 12 hours / 37 competitions; Professional every 3 hours / 82 competitions; Real-Time updates as they happen.
- No connected API key, sample match fetch, training rights, commercial/betting permission or redistribution grant has been verified.

Decision: PRIMARY PROBABLE-XI CANDIDATE. It meets the feature need at the documentation level. It is not yet an activated feed. Request a demo/key and written rights clarification; if no access is affordable, retain it as a source to consult manually.

## Secondary source: Sportsgambler

Public lineup hub: https://www.sportsgambler.com/lineups/football/

Navigation explicitly provides lineup sections for:
- Premier League
- La Liga
- Serie A
- Bundesliga
- Ligue 1

The site says it publishes predicted and expected lineups ahead of kickoff and uses analyst research, team news, injuries, lineups and odds. Its disclaimer says completeness, reliability and timeliness are not guaranteed. No API or historical pre-kickoff snapshots verified; no automated access or model-training permission verified.

Decision: SECONDARY WEB REFERENCE. Useful as a human-readable cross-check; no automated scraping or model training until terms and rights are reviewed.

## Narrow source: Likely Lineups

Website: https://likelylineups.com/

- Premier League only; advertises all 380 fixtures.
- Claims predicted XIs are derived from recent actual league starting elevens, excluding cup/European fixtures and removing injured/suspended players.
- States likely XI is available from 14 days before kickoff and replaced by official XI when announced.
- States fixtures, lineups and results come from API-Football.

Decision: PL-ONLY SECONDARY CHECK. Not independent from API-Football for fixture/lineup source lineage; do not count as an independent provider.

## Integration rules for the probable-XI feature

1. Store each source's predicted XI separately from official confirmed XI.
2. Preserve source name, provider fixture ID, player ID/name, formation, start probability, source update timestamp, local retrieval timestamp, and snapshot hash.
3. Only use a probable XI snapshot retrieved before kickoff; a post-kickoff copy is invalid as a pre-match feature.
4. Keep predicted, confirmed, missing, doubtful, suspended and returning statuses distinct.
5. Never treat an empty injury feed as evidence of player availability.
6. Do not merge LeagueSpy, Sportsgambler, Likely Lineups, API-Football, Highlightly, ESPN or PitchAPI provider identities.
7. No coefficient changes. First accumulate and compare snapshots against official team sheets across all five leagues.

## Outcome

A credible documented five-league probable-XI source has been found: LeagueSpy. A public five-league editorial reference is also available at Sportsgambler. This satisfies source discovery, not production activation. Rights and access remain separate gates.
