# V134 — Primary probable XI provider selection
Audit date: 2026-12-14 UTC
Status: SELECTED FOR SOURCE TRACK; access/rights still pending; Phase 1 remains ACTIVE/HOLD

## Decision

**Select LeagueSpy as the primary probable starting XI source for all five target leagues.**

Official references:
- API and sample JSON: https://leaguespy.com/api
- Competition coverage: https://leaguespy.com/api/coverage

## Why LeagueSpy wins

1. Official coverage table lists the exact five target top divisions as Early in the Essential plan:
   - England — Premier League
   - Spain — La Liga
   - Italy — Serie A
   - Germany — Bundesliga
   - France — Ligue 1
2. Essential and Professional provide probable lineups 48 hours before kickoff; Real-Time plan provides up to 7 days before kickoff.
3. API exposes predicted/confirmed distinction (`is_confirmed`), formation, XI, start probability, expected minutes, missing and returning players.
4. API sample includes provider `updated_at`, allowing a genuine pre-kickoff snapshot gate.
5. Official page reports approximately 9 of 11 starters correct several days before kickoff in the big five. This remains a provider-reported figure, not an independently reproduced result.
6. Coverage page states 37 competitions in Essential, 82 in Professional and 248 in Real-Time. Essential updates every 12 hours, Professional every 3 hours, Real-Time as events happen.

## Why not Sportmonks as primary

Sportmonks Expected Lineups is technically strong and exposes player-level predicted starter/candidate objects. However, its add-on is €159/month paid yearly or €199/month paid monthly on top of Growth/Pro Football API plans. Published accuracy varies by league (EPL 84%, La Liga 75%, Bundesliga 87%, Serie A 87%); a Ligue 1-specific accuracy figure was not present in the inspected source. This makes it a more expensive secondary candidate, not the first choice for the present task.

Official references:
- https://www.sportmonks.com/football-api/expected-lineups-api/
- https://www.sportmonks.com/blogs/premium-expected-lineups/

## Activation status — not falsely marked complete

- LeagueSpy public documentation and five-league plan coverage verified.
- No LeagueSpy API key/account connected.
- API commercial price is on request; Essential tier price not public.
- No written permission yet for our internal model training, commercial use, betting-related use, storage or derived-data retention.
- No live authenticated payload has yet been fetched.
- Therefore source is selected, but ingestion/model feature activation is pending access and rights clarification.

## Implementation decision

Use LeagueSpy as the single primary probable-XI provider track. Keep Sportsgambler as manual secondary cross-check only, not a second model input. Do not use Likely Lineups as an independent provider because its site says it derives fixtures/lineups from API-Football.

For every LeagueSpy snapshot preserve:
`provider=leaguespy`, provider fixture ID, local canonical match ID crosswalk, provider player ID/name, team ID, formation, start probability, expected minutes, missing/returning status, `updated_at`, local `retrieved_at_utc`, kickoff UTC, and SHA-256.
Reject any snapshot with `updated_at >= kickoff_utc` or `retrieved_at_utc >= kickoff_utc` from pre-match feature use. Keep predicted XI separate from confirmed XI. Never infer injury-free status from absence of a missing-player row.

## Next execution

1. Request LeagueSpy Essential plan/demo for five named competitions and ask price for API access.
2. Obtain written rights clarification for private model training, retention of snapshots, commercial/betting-related use and redistribution (redistribution is not needed for current internal pipeline).
3. Once credentials are legitimately available, add a quota-aware collector and run a five-league live test.
4. Accumulate genuine pre-kickoff snapshots and score against official lineups per league. No coefficient change before validation.

No user secret/key is assumed or generated. No model coefficients changed. Phase 1 remains ACTIVE/HOLD.
