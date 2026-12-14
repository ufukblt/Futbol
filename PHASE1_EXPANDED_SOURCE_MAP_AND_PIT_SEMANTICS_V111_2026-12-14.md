# PHASE 1 — Expanded source map and PIT semantics correction V111
Date: 2026-12-14

## Critical correction: xg_point_in_time is not a historical snapshot
StrikerAPI documents `xg_point_in_time` as an xG model trained only on earlier seasons. This reduces model-training leakage from later seasons, but it does NOT mean the event record itself was captured before the match kickoff, nor does it preserve the version of the event feed known at a historical forecast timestamp. StrikerAPI also explicitly says records are overwritten and no per-record revision history is retained.
Therefore distinguish two separate controls:
- Model-time-safe feature: the xG calculation is trained without that season or later seasons (`xg_point_in_time`).
- Observation-time-safe feature: a raw provider record was actually captured and timestamped before the forecast cutoff (`captured_at_utc < kickoff_utc`).
StrikerAPI can be useful for chronological historical model research, but it cannot alone prove immutable historical pre-match observations. Our own prospective snapshot ledger remains mandatory.
Source: https://strikerapi.com/docs/timing-and-rights

## Additional datasets found

### Wyscout public event dataset (Pappalardo et al.)
- Public event dataset for 2017/18 big-five leagues, plus 2018 World Cup and Euro 2016; approximately 1,941 matches.
- Published as CC BY 4.0 according to the curated open-football data index and the cited scientific dataset paper.
- It is event data, not a full multiseason shot-xG archive. It is useful for independent event-schema validation and training/benchmark experiments, subject to the paper's exact attribution and source terms.
- Candidate: supplementary 2017/18 five-league event benchmark only.
- Reference: https://www.nature.com/articles/s41597-019-0247-7 ; https://github.com/koenvo/wyscout

### Impect Open Data
- Full 2023/24 Bundesliga season (306 matches) event data.
- Includes packing, packing-xG, possession value (pxT), and per-match player KPIs.
- Coverage is one league and one season, so it cannot fill the five-league archive. It is useful as a Bundesliga-only independent feature benchmark.
- Reference: https://github.com/impect-gg/open-data

### SkillCorner Open Data
- Broadcast tracking data for 20 A-League 2024/25 matches; dynamic events and physical/off-ball aggregates; two matches include 3D body pose.
- MIT license stated by the curated data index. Not a five-league xG source; useful for testing tracking-derived features and methodology only.
- Reference: https://github.com/SkillCorner/opendata

### Metrica Sports sample data
- Synchronized tracking and event sample for three matches in CSV/EPTS/JSON formats.
- Very small sample; useful for pipeline format and tracking-feature tests, not season coverage.
- Reference: https://github.com/metrica-sports/sample-data

### IDSSE / TRACAB sample
- Synchronized TRACAB tracking and DFL event data for 7 Bundesliga / 2. Bundesliga matches, CC BY 4.0 according to the curated index.
- Small research sample, not an xG archive.
- Reference: https://github.com/IDSSE/IDSSE-data

### American Soccer Analysis (ASA)
- Free public app/API for MLS, NWSL and USL advanced metrics such as xG, goals added and xPass.
- Does not cover the five European leagues; useful only as a model methodology / API engineering reference.
- Reference: https://www.americansocceranalysis.com/

### ClubElo
- Daily Elo ratings for European clubs back to 1939 with a free keyless CSV API.
- Not xG, but a strong independent strength/prior feature candidate. Need document terms and team/competition mapping before production.
- Reference: https://clubelo.com/

### FBref / Opta
- Historical and broad coverage for results and basic match/player/team stats; advanced xG tables stopped in January 2026 after Opta license ended, per current open-data catalog.
- Do not use archived scraped xG as an active feed or assume a scraper's code license covers Opta data.
- Reference: https://fbref.com/

## Expanded source roles
| Provider / dataset | Role | Coverage | License/rights status | Decision |
|---|---|---|---|---|
| StrikerAPI | Historical shot events/xG and PIT-model backtests | Five leagues, shot locations from 2012/13; mostly complete 2013/14+ | Provider states storage, training, commercial derived outputs allowed; no raw redistribution; no revision history | Priority validation; PIT model ≠ PIT capture |
| OpenPlay | Historical shot/event benchmark | Five leagues, 2014/15–2025/26 claim | CC BY 4.0 claim; upstream and archive checksum unresolved | Retry download |
| 11footy | Broad historical match/event/shot data | Five leagues and more since 2001 | CC BY-NC 4.0 | Research only, not commercial training |
| Wyscout Pappalardo | Independent event benchmark | Big five 2017/18 | CC BY 4.0 reported; confirm exact paper/data conditions | Supplementary benchmark |
| StatsBomb Open Data | Event/shot benchmark | Selected competitions/seasons | Research/publication attribution conditions | Supplementary benchmark |
| Impect Open Data | Advanced Bundesliga features | Bundesliga 2023/24 | Open repository; inspect exact data license before use | Bundesliga-only benchmark |
| Understat | Shot xG comparison | Top five European leagues | Underlying data license unclear | No automated production use pending permission |
| PitchAPI | Current shot xG and prospective capture | 77 competitions; free current+previous season | Explicitly not licensed for betting integration | Exclude from betting production pipeline |
| XGMind | Historical match xG | Broad archive; competition contamination already found | Upstream provenance unresolved | Quarantine |
| SkillCorner / Metrica / IDSSE | Tracking methodology and feature research | Small samples outside full big-five coverage | MIT/CC BY 4.0/sample terms as applicable | Research only |
| ClubElo | Team-strength prior | European clubs since 1939 | Verify terms before production | New candidate |
| FBref | Results/basic statistics | Broad historical | Opta advanced xG ended Jan 2026; scraping does not grant rights | Results/basic stats only after terms review |
| ASA | Model-method/API reference | MLS/NWSL/USL | Public API; not target league coverage | Method reference only |

## Immediate next technical tasks
1. Do not label StrikerAPI `xg_point_in_time` as point-in-time capture. Implement separate fields `xg_model_vintage` and `observed_at_utc`.
2. Test StrikerAPI all five league endpoints with the user's API key via a protected GitHub Actions secret. No key is available to this workflow yet; do not invent a test result.
3. Build a source-by-season matrix for StrikerAPI shot coverage and null-xG rates using `get_data_status`, `get_events`, `get_shot_map`, and `get_game`.
4. Test OpenPlay Python downloader against release metadata and checksum asset; preserve the raw asset only in private storage.
5. Evaluate Wyscout 2017/18 and Impect 2023/24 as isolated benchmarks, not replacements for full coverage.
6. Evaluate ClubElo as an independent strength prior, keeping it separate from Form, xG and Harman models.
7. Keep PitchAPI excluded from betting integration; it can remain a technical data-quality reference only.

## References
- Open football data map: https://github.com/withqwerty/open-football
- Wyscout dataset paper: https://www.nature.com/articles/s41597-019-0247-7
- Wyscout repackage: https://github.com/koenvo/wyscout
- Impect Open Data: https://github.com/impect-gg/open-data
- SkillCorner Open Data: https://github.com/SkillCorner/opendata
- Metrica Sports sample: https://github.com/metrica-sports/sample-data
- IDSSE data: https://github.com/IDSSE/IDSSE-data
- American Soccer Analysis: https://www.americansocceranalysis.com/
- ClubElo: https://clubelo.com/
- FBref: https://fbref.com/
- StrikerAPI timing and rights: https://strikerapi.com/docs/timing-and-rights

## Gate
This is an expanded source map and semantic correction. It does not claim any new API integration or data import. Phase 1 remains HOLD until the actual endpoint tests, immutable prospective captures, 100 real locks and chronological validation pass.