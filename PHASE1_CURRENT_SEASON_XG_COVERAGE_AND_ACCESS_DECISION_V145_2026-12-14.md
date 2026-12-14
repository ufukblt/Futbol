# V145 — Current-season five-league xG coverage and provider access decision
Audit date: 2026-12-14
Phase 1 remains ACTIVE / HOLD.

## New verified coverage evidence: Football Charts
The GitHub Actions source-audit workflow fetched the provider's free coverage CSV:
- URL: https://www.football-charts.com/xg-data/coverage.csv
- Count date: 2026-12-13
- File size: 64,844 bytes
- SHA-256: 594c9810ca33bf525918d18e24df119904e7c6683c0e74568bc11cd7af06685c
- 949 league-season rows, 98 leagues represented in the source page.

2026/27 current-season counts:
| League | Results | Both teams xG | Closing 1X2 | Both xG + closing 1X2 |
|---|---:|---:|---:|---:|
| Premier League | 144 | 144 | 144 | 144 |
| La Liga | 157 | 157 | 157 | 157 |
| Bundesliga | 114 | 114 | 114 | 114 |
| Serie A | 144 | 144 | 144 | 144 |
| Ligue 1 | 123 | 123 | 123 | 123 |

All 682 recorded finished matches in the 2026/27 five-league rows have both team xG and market-average full-time closing 1X2 in this coverage snapshot. This is a coverage count, not a match-level data acquisition or independent xG accuracy test.

Official pages:
- https://www.football-charts.com/xg-data
- https://www.football-charts.com/match-statistics
- https://www.football-charts.com/developers
- https://www.football-charts.com/about

## Access, rights and limitations
- Per-match xG is paid-plan only; the free API returns current/previous-season results, tables, fixtures and probabilities but not match xG.
- Personal plan: €19/month; All-Seasons pass: €49 one-off; Commercial API plan: €39/month for apps/sites/bots/paid channels.
- Personal/academic/modelling use with attribution is described for Personal/All-Seasons; commercial app/service requires Commercial plan.
- xG comes from third-party data providers, and methods may vary by league. Underlying model/provider names are not disclosed on the reviewed pages.
- Data is team-match xG only: no shot-by-shot xG, no player xG, no event feed or lineups.
- xG starts in 2022; older seasons do not have xG.
- No match-level results CSV/API rows have been acquired; no paid purchase initiated.

Decision: keep as a conditional paid research source. The free coverage CSV is now valid QA evidence; do not treat it as a model input. It is a strong current-season coverage option if access is later authorized, but not a free match-level xG solution. Do not assume the underlying xG model is independent from other providers until provenance is disclosed.

## OpenPlay correction
The successful GitHub Actions job 49331165656 did not complete an OpenPlay data download. Its sanitized artifact states OpenPlay status BLOCKED with HTTP 404 from the release asset route. The workflow completed successfully because the script records provider-specific errors without failing the entire combined audit; it did successfully download the Football Charts coverage CSV. No OpenPlay Parquet file is claimed as downloaded or checksum-verified.

## Existing StrikerAPI automation status
The repository already contains private StrikerAPI probe and PIT-xG workflows, but they are workflow_dispatch-only and require STRIKERAPI_API_KEY. This assistant cannot read or create the user's GitHub secret and cannot dispatch these workflows with the available read-only GitHub actions interface. No API calls have been made and no provider credits spent.

## Next execution
1. Keep Football Charts coverage CSV as evidence; do not ingest xG without paid match-level rows and licence review.
2. Prioritize existing PitchAPI 2026/27 private dataset for exact 529-match current-season comparison.
3. For StrikerAPI, retain the existing private PIT workflow; no credentials assumed. It uses xg_point_in_time and exact team/fixture crosswalks with credit caps.
4. Revisit OpenPlay only when official release asset endpoints become reachable; do not rerun repeated failing downloads.
5. Continue free-source search for a current-season five-league match-level xG feed with explicit rights.
