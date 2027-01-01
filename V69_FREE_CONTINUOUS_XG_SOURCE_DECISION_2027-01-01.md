# V69 — Free continuous xG source decision and next verification gate

**Audit date:** 2027-01-01 (Europe/Istanbul, UTC+3)  
**Branch:** `v69/xg-source-rights-and-live-provider-gate-20270101`  
**Base:** V68 commit `2b64e77fdc19ffa249d3735ef838bff1953963c4`  
**Status:** PHASE 1 HOLD — no source promoted to production.

## 1. Decision in brief

The target is not a free historical download. It is a sustainable, automated, current-season, five-league, shot-level xG source that can lawfully support internal model development and the user's betting-prediction workflow.

**BSD (Bzzoiro Sports Data API) is the strongest currently testable candidate, but it is not yet accepted.** Its published v4.0 data licence (effective 2026-10-01) explicitly permits internal retention, historical snapshots, R&D, backtesting, model development/evaluation and ML training; derived outputs may be used/published/sold subject to the no-raw-data-reconstruction restriction. It does not expressly prohibit betting-model use, but requires the user to comply with gambling and third-party rights laws and disclaims suitability for wagering. The licence does not warrant that data is free of third-party rights. We therefore need a narrow written confirmation of intended derived-model use and must complete technical QA before promotion.

**PitchAPI is excluded for this project.** Its Terms of Use updated 2026-12-28 §5 expressly prohibit using the Service or Output, directly or indirectly, in connection with gambling, betting, sportsbook, wagering, daily-fantasy or prediction-market products/services, including betting models and betting-related analytics. This supersedes earlier V71 internal-only assumptions. Do not collect new PitchAPI data for this betting model and do not use existing PitchAPI data as a feature for it. Preserve existing historical records and hashes; do not delete or rewrite them.

## 2. Candidate assessment

| Candidate | Five leagues | Current / continuous | Shot-level xG | Free | Model/betting-use disposition |
|---|---|---|---|---|---|
| BSD / Bzzoiro Sports Data | Yes; dynamic country league resolver verified | Free API; refresh and fair-use limits apply | Yes; measured/estimated flags, shotmap and minute series | Yes; current docs say 7,500 requests/day | Best candidate; internal R&D and ML explicitly permitted. Betting-model use not expressly prohibited, but request written clarification; upstream rights are not warranted. |
| PitchAPI | Yes | Current + previous season on free tier; no SLA | Yes | 15,000/day | EXCLUDED: terms expressly prohibit betting models and betting-related analytics. |
| XGMind public archive | Five leagues historically | 30-day public-distribution lag | Match-level xG; shot-level scope not accepted as live source | Yes | Rights and upstream provenance unresolved; research only, separate namespace. |
| 11footy | Five leagues | Rebuilt after rounds, but latest audited release was stale | Yes | Yes | CC BY-NC 4.0; non-commercial only. Not eligible for betting-model use without separate permission. |
| OpenPlay | Five leagues, 2014/15–2025/26 snapshot | Static historical release, not current feed | Yes | Yes | Historical benchmark only; upstream rights need review. |
| Understat | Five leagues, historical and current site data | Site updates | Yes | Public site is free | No verified licence granting automated extraction, retention and model-training use; do not scrape absent permission. |
| xGstats | Five leagues | Updates several times daily | Shot maps and xG | Public site is free | Terms prohibit copying/scraping/republishing; not a data-ingestion source. |
| Open-Matchday | Five leagues | Daily CSV refresh | Current data dictionary's results schema does not define xG fields; README says enrichment is rolling out | Yes | Not accepted as xG source. Keep for fixtures/results reconciliation only; repository terms are non-commercial and upstream restrictions apply. |
| StatsBomb Open Data | Selected competitions/seasons | Static releases | Yes | Yes | Research/benchmark only; incomplete five-league/current-season coverage and non-commercial restrictions. |

## 3. BSD technical evidence already in the repository

The V65 BSD retest report records:
- Dynamic exact league resolution succeeded for England, Spain, Germany, Italy and France. Current provider IDs returned: Premier League 1, La Liga 3, Bundesliga 5, Serie A 4, Ligue 1 6.
- Current 2026/27 season IDs resolved for all five leagues.
- Bounded upcoming sample: 25/25 event details, 25/25 stats, 25/25 consensus odds; no 429s or collector errors.
- Corrected squad endpoint parsing: 1,488 player rows from 50/50 team squad endpoints. This validates endpoint/parser coverage, not matchday relevance or actual fitness. Upcoming sample had 13 predicted lineups, 12 missing/partial and 0 confirmed XIs.
- Historical sample: 15/15 finished matches had shotmaps; 445/445 shot rows had non-null xG and were marked measured (not estimated); 15/15 match-level xG aggregates existed.
- Match aggregate vs shotmap: only 9/15 matches within 0.05; absolute aggregate discrepancy sum 2.2572. Keep these two representations separate.
- Independent minute-series vs shotmap: 15/15 within 0.05; total absolute difference 0.0120.
- Duplicate shot keys appeared in 10/15 sampled matches (16 repeated rows/keys). The net duplicate xG sum is numerically close to the total aggregate discrepancy, but event-level subtraction does not reconcile. No deduplication is justified.
- Ligue 1 dominated this small sample's discrepancies; sample size is only three matches per league. Do not generalise.
- BSD API licence permits internal model R&D and ML training but does not guarantee upstream third-party rights or data accuracy/timeliness.

**Technical decision:** BSD shotmap/minute-series is a promising measured-xG feed, but the duplicate-key semantics and match-level aggregate discrepancies must be resolved. Do not use team aggregate xG as a substitute for shot-level xG. Preserve measured vs estimated flags at every row. No silent deduplication, no blending.

## 4. Immediate next verification work

1. Run the existing `.github/workflows/bsd-historical-shotmap-probe.yml` on the isolated V69 branch (or V68 branch) for a new 15-match sample, max three per league, with raw payloads runner-local and sanitized summary only.
2. Run the existing `.github/workflows/bsd-private-five-league-probe.yml` for a 14-day upcoming window. Confirm all five league/season IDs, request counts, quota headers, and freshness timestamps.
3. Extend the bounded historical sample over several rounds (not just 15 matches) and calculate per-league:
   - measured vs estimated vs null shot-xG counts;
   - unique shot IDs vs repeated IDs and whether repeated IDs are duplicate representations or distinct legitimate attempts;
   - shotmap xG vs minute-series xG;
   - shotmap xG vs match aggregate xG;
   - completeness by fixture and team;
   - retrieval time vs final whistle and correction lag.
4. Keep all raw BSD payloads private. Store SHA-256, provider version/terms version, observed_at_utc, event ID, league ID and collection run ID. Convert displayed timestamps to Europe/Istanbul.
5. Ask BSD support for a narrow written confirmation: whether its v4.0 licence permits use of derived xG/model outputs to generate personal football match predictions that may inform the user's own betting decisions; whether the answer differs for a private model vs a public betting product; and whether any league/provider restrictions apply to the five target leagues. Do not ask BSD to identify upstream providers (its licence says upstream sources are not disclosed).
6. Keep BSD's raw feed and derived model separate from XGMind, 11footy, OpenPlay and historical workbook xG.
7. If BSD confirms the intended use and multi-round QA passes, run a prospective-only shadow collection. No historical pre-kickoff locks may be reconstructed from post-match observations.
8. Compare the BSD-only model with Form-only using the same chronological walk-forward windows and no coefficient changes until evidence is complete.

## 5. Existing project workflow and required user action

The V68 repository contains:
- `.github/workflows/bsd-private-five-league-probe.yml`
- `.github/workflows/bsd-historical-shotmap-probe.yml`
- `bsd_collector.py`
- `test_bsd_collector.py`

Both BSD probe workflows are manual `workflow_dispatch` workflows. They require the existing GitHub Actions secret `BSD_API_KEY`. The GitHub connection available to this audit can read repository files and runs but does not expose a workflow-dispatch operation. Do not paste the key into chat or commit it. The user must manually start the two workflows from GitHub Actions using the stated inputs if no dispatch connector is available.

Recommended first inputs (UTC):
- Historical: `from_date=2026-10-01`, `to_date=2026-12-31` (collector caps at 15 events, three per league; sample selection logic applies).
- Upcoming: `from_date=2027-01-01`, `to_date=2027-01-15`, `status=upcoming`.

If the secret is missing, the workflow safely reports that no provider request was made. No API key is read or printed by this audit.

## 6. Preservation and non-negotiable controls

- No changes to `main`, the 529-match workbook/archive, model coefficients, historical forecasts, existing source payloads or Supabase rows.
- No Supabase writes.
- No PR #62 or #64 merge.
- No paid API calls or subscription.
- Do not use PitchAPI for this betting model under its 2026-12-28 Terms.
- Do not mix XGMind and 11footy.
- Do not treat a free web page as permission to scrape.
- Missing xG remains NULL/UNKNOWN; estimated xG remains separately labelled.
- No post-kickoff data in pre-match features or locks.
- Phase 1 remains HOLD until rights, repeated-shot semantics, freshness, five-league coverage and prospective locks are verified.

## 7. Source references

- BSD API data licence v4.0: https://sports.bzzoiro.com/docs/api-license/
- BSD Football API: https://sports.bzzoiro.com/docs/football/
- BSD event / measured vs estimated xG semantics: https://sports.bzzoiro.com/docs/football/events/
- BSD conventions / free quota: https://sports.bzzoiro.com/docs/conventions/
- PitchAPI terms (updated 2026-12-28): https://pitchapi.dev/terms
- PitchAPI free plan and shot-level xG: https://pitchapi.dev/football-data-api
- Open-Matchday current schema: https://github.com/oladeeayo/open-matchday/blob/master/DATA_DICTIONARY.md
- 11footy dataset and licence: https://github.com/fm-devlab/11footy-dataset
- OpenPlay historical release: https://github.com/lmmaster/openplay
- xGstats terms: https://xgstats.com/terms
- Existing BSD technical audit: `PHASE1_BSD_RETEST_V65_2026-12-27.md`
- Prior source reassessment (superseded where it conflicts with later provider terms): `FREE_XG_SOURCE_REASSESSMENT_V71_2026-12-13.md`
