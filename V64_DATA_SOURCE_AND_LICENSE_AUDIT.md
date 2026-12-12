# V64 Data Source and License Audit

Status date: 2026-12-13. This report preserves the distinction between source availability, open licensing and permission for commercial/model use.

| Source | Available fields / role | License or use status | V64 decision |
|---|---|---|---|
| OpenFootball football.json | Fixtures and results; independent cross-check | CC0/public-domain declaration in project metadata | Eligible for independent fixture/result checks, subject to freshness; no xG/lineup/odds |
| Open-Matchday | Fixtures, results and selected match statistics | Attribution; non-commercial compilation and underlying provider rights | Private non-commercial research only; not cleared for commercial feed or raw redistribution |
| ESPN public endpoints | Fixtures/results and selected match statistics | No blanket open dataset license verified | Operational cross-check only; no assumption of redistribution rights |
| StatsBomb Open Data | Selected historical event/shot data | Open-data terms require attribution; selected seasons/competitions | Research use where coverage applies; not a current complete 2026/27 five-league feed |
| XGMind | Historical xG dataset | CC BY 4.0; source is lagged (30-day lag described in source audit) | Independent research challenger only; not matchday live input |
| 11footy | Historical match/player/shot xG data | CC BY-NC 4.0 | Non-commercial research only; never merge into XGMind source rows |
| football-data.co.uk | Historical results/statistics/odds | Personal/academic use restrictions; no commercial/AI training use per published policy | Not automated production input |
| Understat, FBref, FotMob, SofaScore, WhoScored, Transfermarkt | Potential stats/xG/lineup context | Automated extraction and model-use rights not verified | Scraping excluded |
| StrikerAPI | Potential player/team/statistics feed | Account/private key and provider terms required; free quota is not an open license | Disabled until owner credentials and terms review |
| PitchAPI | Potential xG/statistics | Intended-use restrictions need written clarification | Excluded from betting-oriented pipeline pending permission |
| Odds feeds | Timestamped market data | No fully verified free/open five-league source with suitable redistribution/model-use terms | Odds and EV remain UNKNOWN |

No source is promoted based only on free access. Provider-specific terms and underlying data rights remain controlling. No restricted dataset is committed in raw form by this V64 work.
