# V135 — Probable XI provider comparison and selection lock
Audit date: 2026-12-14
Phase: 1 ACTIVE / HOLD — no transition

## Decision retained

LeagueSpy remains the selected primary probable-XI provider. Its official coverage page lists Premier League, La Liga, Bundesliga, Serie A and Ligue 1 as Early in the Essential set (37 competitions total). The page states probable XI and absences are delivered 48 hours before kickoff for Essential/Professional, and up to 7 days before kickoff for Real-Time. The API response distinguishes predicted from confirmed lineups and provides player start probability, expected minutes, missing/returning players and an update timestamp.

Official sources:
- https://leaguespy.com/api
- https://leaguespy.com/api/coverage
- https://leaguespy.com/subscription

## Provider comparison

### 1. LeagueSpy — PRIMARY SELECTED
- All five target leagues appear in the official coverage list as early-lineup competitions.
- Essential: 37 competitions, every 12 hours, price on request.
- Professional: 82 competitions, every 3 hours, price on request.
- Real-Time: 248 competitions, event-driven, price on request.
- Public consumer subscription is €99 per 30 days, but the public subscription page says predicted lineups are not included in free access. API access is separately quoted.
- No API key/live response connected. Written permission for internal model training, data retention and commercial/betting-related use still required.
- Provider's accuracy claim (~9/11 several days before kickoff) is marketing/provider-reported, not independently reproduced by us.

### 2. Sportmonks — SECONDARY PAID BACKUP
- Expected Lineups add-on gives predicted XI, formation and bench candidates; API links expected players to fixture/team/player IDs.
- Add-on price: €159/month paid yearly or €199/month paid monthly, on top of Growth/Pro Football API plan. Growth starts at €79/month paid yearly or €99/month monthly; Pro starts at €199/month paid yearly or €249/month monthly.
- Expected lineups are generated from historic selections, squad lists, injuries/suspensions, tactics and news.
- Published provider accuracy figures include EPL 84%, La Liga 75%, Bundesliga 87%, Serie A 87%; the inspected accuracy page does not state a Ligue 1 figure.
- Exact five-league plan entitlement and written model-training/retention/betting rights remain unconfirmed.
- More expensive than LeagueSpy quote-led Essential route; therefore not primary.

Official sources:
- https://www.sportmonks.com/football-api/expected-lineups-api/
- https://www.sportmonks.com/football-api/plans-pricing/
- https://docs.sportmonks.com/v3/endpoints-and-entities/endpoints/premium-expected-lineups

### 3. Udagi Scout — WATCHLIST ONLY
- Public site demonstrates predicted XIs, player start percentages and confirmed lineup updates.
- Public marketing says predicted XIs are ready within hours of a team's previous match and confirmed lineups appear for most covered leagues.
- Site advertises a 5-day free trial.
- Current public evidence did not establish complete five-league coverage, a documented API, export rights, model-training rights or automated access permission.
- Not selected for ingestion.

Official source: https://udagiscout.com/

## Source separation / ingestion rules

- LeagueSpy and Sportmonks outputs remain independent provider observations.
- Never average or merge predicted XI outputs before source-level accuracy is measured.
- Keep predicted XI, confirmed XI and actual post-match XI as separate records.
- Persist provider IDs, canonical fixture crosswalk, player IDs, formation, start probability, expected minutes, missing/returning status, provider updated_at, local retrieved_at_utc, kickoff_utc and SHA-256.
- Reject pre-match feature use if provider updated_at or retrieval timestamp is at/after kickoff.
- Do not treat missing absence data as proof of availability.
- No model coefficients changed; no synthetic snapshots or locks created.

## Operational blocker

The next valid step is provider access/rights confirmation, not coding a collector against a public demo. We do not have a LeagueSpy key or authenticated live response. No user credentials were created or assumed. Ask the provider for:
1. Essential API price and exact five competitions in the package;
2. written permission for private model training and retaining timestamped snapshots;
3. commercial/betting-related internal model use;
4. rate limits, historical access and data deletion/retention terms.

## Status

- Primary probable-XI source: LeagueSpy selected.
- Secondary paid backup: Sportmonks registered.
- Udagi Scout: watchlist only.
- Live ingestion: NOT ACTIVE.
- Rights clearance: PENDING.
- Phase 1: ACTIVE / HOLD.
