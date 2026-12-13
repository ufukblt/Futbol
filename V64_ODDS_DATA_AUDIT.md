# V64 Odds Data Audit

- No verified timestamped opening/current/closing odds observations were present in the 2026-12-12 normalized source-quality report.
- football-data.co.uk is not cleared for commercial or AI model training use under its published policy.
- A free API quota is not equivalent to an open license; provider terms must explicitly permit intended retention and model use.
- No EV calculation is permitted without timestamped odds and a calibrated probability from the same pre-match information set.

**Status: ODDS UNKNOWN; EV DISABLED.**


## V64 provider comparison

- **StrikerAPI:** odds refresh hourly for matches in the next four days. 500 free credits/month; endpoint costs vary; rate limit 60/min, falling to 10/min below 100 credits. Existing collector supports date-wide snapshots and optional movement calls. One snapshot is not opening/closing history. Terms allow derived commercial products while account remains open but prohibit raw/bulk odds redistribution.
- **OddsRelay:** historical API documents opening/closing prices and timestamps, highs/lows and number of pre-kickoff moves. Archive starts 2026-10-17 UK & Ireland and 2026-11-16 in other listed regions. 14-day trial / 50,000 tokens. Starter/Pro self-serve plans are personal use only; business use, including internal use, requires Enterprise. Exact five-league/bookmaker coverage must be probed.
- **API-Football:** pre-match odds endpoint listed; free 100 requests/day and season-limited. Coverage varies by fixture/bookmaker/market. Capture snapshot timestamp; do not infer open/close from one response.
- **football-data.co.uk:** historical odds CSVs, but existing project review records personal/academic restrictions and no AI training/commercial clearance. Do not automate without written permission.

## Odds calculation rules

- Opening and closing odds are not synonyms for first and last snapshots observed by this collector.
- A single snapshot yields no movement percentage and no open/close claim.
- With two or more pre-kickoff snapshots, calculate only observed-window change: (last - first) / first * 100.
- True opening/closing prices require explicit provider history fields and timestamps at or before kickoff.
- No-vig 1X2 requires all 1/X/2 prices for the same bookmaker, market and timestamp; normalize reciprocal decimal odds by their sum.
- Over/under, BTTS and Asian handicap lines remain distinct market keys. No mixing across lines or bookmakers.
- Post-kickoff/in-play prices are excluded from pre-match features.

## Implementation status

odds_snapshot_pipeline.py rejects post-kickoff rows, distinguishes observed-window movement from true market opening/closing, and computes no-vig 1X2 only from complete markets. Real odds payloads, bookmaker coverage and licensed five-league coverage remain unverified.


## OddsRelay event-history semantics addendum (2026-12-13)

The current historical API exposes event change rows with timestamp, event_id, bookmaker, market, outcome, price and last_update; pagination uses limit/cursor, and meta.gaps must be inspected before treating a window as complete. Gzip is required for the historical raw-board endpoint. The normalizer maps the provider timestamp to observed/event time and requires the collector's own capture time separately. The provider event ID is retained; canonical fixture identity must come from a verified crosswalk, and no source-record ID is fabricated.

Important opening-price distinction: the daily closing file defines open_at/open_price as the first time an outcome was seen in the file's observation window. That window starts when the file opens for the day, not necessarily when the market first opened. close_at/close_price is the last price/change at or before kickoff. Therefore the daily file's open_price must be labelled provider-window/day-open, not global market opening. Only a separate event history that actually reaches market inception can substantiate true market opening. The closing endpoint can substantiate a provider-recorded pre-kickoff close.

Historical odds paid plans are personal-use only. Business use, including internal business use, requires an Enterprise contract. Region archive floors differ; UK/IE history begins 2026-10-17, while the additional listed regions begin 2026-11-16 and are bookmakers-only. The actual five-league/bookmaker/market coverage and archive completeness must be measured per event; do not extrapolate from the global catalogue.

Source: https://oddsrelay.io/docs/guides/historical-odds

### Phase 2 provenance and no-vig gate

Normalized odds are model-eligible only with source_id, a provider-native source_record_id or provider_event_id, bookmaker, market, outcome, decimal price and a strict observed_at <= collected_at < kickoff chronology and event_time <= collected_at < kickoff; event time and observation time are stored separately. The no-vig 1X2 function additionally requires one canonical fixture, one bookmaker, one provider source, one market, all three outcomes exactly once, and one shared observed timestamp. A complete 1/X/2 assembled from different snapshots is rejected. OddsRelay team-name outcomes are mapped to 1/2 only when an explicit fixture home/away crosswalk is supplied; exchange rows without bookmaker decimal price are not treated as decimal odds.

For OddsRelay event-history rows, the adapter now requires the response's meta.gaps to be supplied explicitly. Missing gap metadata or any non-empty gap list forces UNKNOWN/model_eligible=false; only an explicitly empty gap list is eligible. Exchange rows with back_price/lay_price and no bookmaker price remain excluded from bookmaker decimal-odds/no-vig calculations.

The OddsRelay closing-outcome mapper keeps open_at/open_price as provider-window/day-open metadata and close_at/close_price as the last pre-kickoff price. It never calls the daily open price a true market-opening line. If the daily closing archive is collected after kickoff, the row is audit-only and cannot enter pre-match model features; only a capture completed before kickoff can be model-eligible.
