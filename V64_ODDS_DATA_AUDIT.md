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


## Superseding odds rights and capture research — 2026-12-13

See `V64_DEEP_SOURCE_RESEARCH_2026-12-13.md`. Current official StrikerAPI docs describe hourly captures for next-four-day matches and 14–22 snapshots per match in top leagues, with `captured_at` null on some archive/final rows first fetched after kickoff. OddsRelay Terms effective 27 Oct 2026 require an Enterprise Order for Business/internal-business use; self-serve is personal use. No live bookmaker snapshot was collected; ODDS UNKNOWN and EV DISABLED remain unchanged.
