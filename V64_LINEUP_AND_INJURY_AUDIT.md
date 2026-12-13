# V64 Lineup and Injury Audit

- Current normalized source-quality snapshot (2026-12-12) has no verified confirmed/probable lineup or injury/availability observations.
- Historical 11footy absence rows were classified as inferred/unknown; they are not verified injuries or suspensions.
- The existing availability evidence validator requires timestamped source evidence and rejects evidence captured after kickoff.
- A lineup prediction must be tagged PROBABLE_LINEUP; confirmed team sheets require an official/verified source and a separate snapshot.
- No player-availability probability model is promoted because a complete, licensed, point-in-time dataset is unavailable.

**Status: NOT READY / UNKNOWN input.**


## V64 field and evidence contract

- confirmed_starting_xi: explicit confirmed team sheet, published and captured before kickoff.
- probable_starting_xi: explicitly predicted/probable; never relabel as confirmed.
- substitute, squad_member and unknown remain separate roles.
- confirmed_injured, confirmed_suspended, doubtful, illness_reported and returned_to_training require source URL and pre-kickoff timestamps.
- absent_from_squad is not an injury diagnosis. It normalizes to ABSENT_REASON_UNKNOWN.
- Missing, timezone-naive or post-kickoff evidence remains UNKNOWN.

### Provider coverage
- Official club/league releases are preferred for confirmed XI, injury and suspension. Store publication time and exact source URL.
- ESPN event summary/roster endpoints are a candidate for five league slugs (eng.1, esp.1, ger.1, ita.1, fra.1); each event response must prove whether it is a roster, predicted lineup or confirmed XI. No blanket license or complete coverage assumed.
- API-Football exposes lineups, injuries and sidelined endpoints; free tier 100 requests/day and season-limited; per-fixture coverage varies.
- StrikerAPI daily updated results may include completed-match lineups; this is historical, not future confirmed XI. get_availability is not an injury endpoint: squad absence may mean injured, suspended, ill or dropped.
- 11footy/OpenPlay historical lineups and minutes can support historical workload calculations, not live injury status.

### Minutes and rotation
Last-match minutes and last-five minutes use only matches with kickoff before target kickoff. Last-five total is UNKNOWN/PARTIAL with fewer than five prior rows. Rotation risk is a separate derived feature requiring verified European fixture schedule, rest interval, table/points context and available squad evidence; it is not inferred from an absence list.

### Implementation status
lineup_data_pipeline.py keeps confirmed/probable/substitute roles distinct and requires pre-kickoff publication and capture timestamps. injury_suspension_registry.py preserves explicit absence reasons and does not turn squad absence into injury. Real five-league lineup/injury payload coverage remains UNKNOWN until private probes are run.

## Phase 2 provenance hardening (2026-12-13)

The Phase 2 lineup normalizer now requires a source identifier and source URL in addition to timezone-aware publication and capture timestamps. Eligibility requires publication time <= collection time < kickoff. Confirmed and probable XI remain distinct roles; absent or untraceable source evidence remains UNKNOWN. The injury registry requires source ID, source URL and pre-kickoff publication/capture chronology.

Publication timestamp is mandatory for lineup and injury/availability evidence; a generic event_time is not treated as a publication timestamp. Collection time must follow publication time and remain strictly before kickoff.
