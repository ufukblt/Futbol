# V136 — Editorial probable-XI cross-check and RotoWire rights gate
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## Sports Mole — manual cross-check candidate
Current match-preview pages publish explicit possible starting XI sections plus team news. We verified examples across all five target leagues:
- Premier League: Hull City vs Tottenham, 12 Dec 2026: https://www.sportsmole.co.uk/football/spurs/preview/hull-city-vs-spurs-prediction-team-news-lineups_611074.html
- La Liga: Atletico Madrid vs Valencia, 11 Dec 2026: https://www.sportsmole.co.uk/football/atletico-madrid/race-for-the-la-liga-title/preview/atletico-vs-valencia-prediction-team-news-lineups_610999.html
- Bundesliga: FC Koln vs RB Leipzig: https://www.sportsmole.co.uk/football/fc-koln/preview/fc-koln-vs-rb-leipzig-prediction-team-news-lineups_610963.html
- Serie A: Atalanta vs Genoa, 12 Dec 2026: https://www.sportsmole.co.uk/football/atalanta-bc/preview/atalanta-vs-genoa-prediction-team-news-lineups_611064.html
- Ligue 1: Nice vs Lens, 9 Dec 2026: https://www.sportsmole.co.uk/football/nice/preview/nice-vs-lens-prediction-team-news-lineups_610859.html

Decision: manual analyst cross-check only. No API or structured data feed verified; no automated extraction, bulk storage, training, commercial use or redistribution permission verified. Do not scrape or build a dataset from these pages. This is an additional public editorial reference across all five leagues, not a machine-ingestion source.

## RotoWire — blocked
RotoWire public soccer lineup pages show projected XIs and its API documentation describes lineup status codes (C confirmed, P projected, X expected). However, its Terms say services are for personal, non-commercial use; automated collection/scraping/API use not expressly authorized is prohibited; archiving/reproduction/distribution is prohibited absent consent; and RotoWire Data is restricted from AI/ML use absent an authorized RotoWire AI integration.

Therefore RotoWire is NOT approved for our model, automated collector, historical archive or training. Revisit only if explicit written API, AI-training, retention and commercial/betting rights are granted.

Sources:
- Terms: https://aws-prod-web9.rotowire.com/termsandconditions.php
- API quick start: https://rotowire.readme.io/docs/quick-start
- EPL endpoint example: https://rotowire.readme.io/reference/get_soccer-epl-lineups-php
- Ligue 1 endpoint example: https://rotowire.readme.io/reference/get_soccer-ligue-lineups-php

## Active source hierarchy
1. LeagueSpy — selected primary probable-XI API candidate; five-league coverage shown; no key/live payload/rights grant yet.
2. Sportmonks — paid secondary API candidate; no access/rights confirmation yet.
3. Sports Mole — manual editorial cross-check only; not a feed.
4. Sportsgambler — manual secondary cross-check only; disclaimer limits reliability/timeliness.
5. RotoWire — blocked pending explicit written authorization.
6. Likely Lineups — EPL-only, API-Football-derived, not independent.

## Next execution
Continue finding an accessible provider with pre-match probable XIs for all five leagues and explicit API/usage rights. Request LeagueSpy API quote and written permission; do not claim ingestion until a key and live payload exist. Maintain provider-level snapshots and compare each predicted XI to official XI before feature activation. No coefficients changed; no fabricated snapshots; Phase 1 not closed.
