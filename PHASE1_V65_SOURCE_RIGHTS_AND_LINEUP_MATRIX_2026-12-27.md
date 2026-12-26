# V65 — Five-league source, rights and lineup evidence matrix

Audit date: 2026-12-27 (Europe/Istanbul). Status: Phase 1 OPEN / HOLD.

## Operating rule

Only a source with explicit rights and point-in-time evidence may enter a production feature pipeline. Public accessibility is not a licence. Where the provider's rights are silent, the right is UNKNOWN, not implicitly granted. Raw third-party lineup/injury content is not redistributed or copied to the public repository. Retain only the minimum private evidence metadata, source URL, publication/observation timestamps, and a SHA-256 digest where permitted.

## Starting XI and availability sources

| League | Official confirmed-XI evidence | Predicted-XI / availability evidence | Free API and rights assessment | V65 decision |
|---|---|---|---|---|
| Premier League | Premier League match centre and the two clubs' official matchday announcements. Use CONFIRMED_LINEUP only after an official team sheet is published. | Club medical updates, manager press conferences and official disciplinary announcements. Media previews are REPORTED_INJURY or PREDICTED_LINEUP, never confirmed. | No free, official, rights-cleared bulk API grant was established in this audit. ESPN public endpoints remain unofficial/research-only. | Manual official-source capture; no scraping/bulk storage without written rights. |
| La Liga | Official LALIGA match page exposes lineups and starters. LALIGA's broadcast regulations say lineups are supplied at least 75 minutes before kickoff and verified by the Match Director before the match sheet is generated. | Club statements/press conferences and official disciplinary notices. Media previews remain predicted/reported. | No free public API right to retain/train/redistribute official match data was established. | Manual official match-page evidence; verified match-sheet timestamp is authoritative. |
| Bundesliga | Official Bundesliga match centre/live ticker and club matchday announcements. | Bundesliga editorial matchday previews explicitly label possible lineups and report injuries/suspensions; these are PREDICTED_LINEUP / REPORTED_INJURY, not confirmed XI. | No free official bulk API grant was established. ESPN/FotMob/SofaScore scraping rights are not cleared. | Use official editorial previews only as reported evidence; confirmed XI only from official match centre/team sheet. |
| Serie A | Lega Serie A match reports contain the official lineups; clubs such as Inter and AC Milan also publish official lineups before matches. | Club medical updates, coach press conferences and official disciplinary notices. | No free, official, rights-cleared bulk API grant was established. | Manual official club/league capture; keep club-specific evidence URL and publication time. |
| Ligue 1 | LFP match sheet / official match centre. LFP regulations require starters and substitutes to be communicated to the match delegate at least 75 minutes before kickoff for the definitive match sheet. | Ligue1.com editorial previews may publish probable lineups, absences and returns; these are PREDICTED_LINEUP / REPORTED_INJURY unless backed by an official club statement. | No free official API grant for bulk storage/model training was established. | Manual official match-sheet evidence; editorial previews remain separate. |

### Official references reviewed

- LALIGA broadcast regulations (lineups, Match Director verification and 75-minute rule): https://assets.laliga.com/assets/downloads/sala-de-prensa/reglamento-retransmision-1_en.pdf
- LALIGA official 2026/27 match page with starters and substitutes: https://www.laliga.com/en-EG/match/temporada-2026-2027-laliga-ea-sports-fc-barcelona-atletico-de-madrid-23
- Bundesliga probable lineups, injuries and suspensions article (04 Dec 2026): https://www.bundesliga.com/de/bundesliga/news/voraussichtliche-aufstellungen-12-spieltag-ausfalle-verletzungen-sperren-40258
- Bundesliga official match centre/live ticker example: https://www.bundesliga.com/en/bundesliga/matchday/2026-2027/14/fc-bayern-muenchen-vs-sv-werder-bremen/liveticker/
- Lega Serie A official match report with lineups: https://images.legaseriea.it/image/private/fl_attachment/prd/ucbix4kxoxfm8qhhdwvb.pdf
- Inter official pre-match lineups example: https://www.inter.it/en/news/lineups-official-inter-genoa-serie-a-2026-27
- AC Milan official match centre example: https://www.acmilan.com/en/match-center/2026-27-serie-a-milan-atalanta-7dqaeeptiswq1qp6sexkq8hsk
- Ligue 1 probable-lineup article (13 Dec 2026): https://ligue1.com/fr/articles/l1_article_5704-les-compositions-probables-l1-2026-2027
- LFP match-sheet regulations (75-minute lineup submission): https://www.lfp.fr/assets/23_24_Reglement_Championnats_France_24_01_2024_e1dfafcabb.pdf

## Evidence classes

| Status | Meaning | Permitted use |
|---|---|---|
| CONFIRMED_LINEUP | Official team sheet / official club or league match centre; publication timestamp captured before kickoff | May be used as confirmed XI after exact fixture/team/player identity checks |
| PREDICTED_LINEUP | Forecast from a club/media/editorial source, not the official team sheet | Separate model feature only; never relabel as confirmed |
| CONFIRMED_INJURY | Official club/league statement explicitly identifies an injury | May be used with source and timestamp; do not infer return date |
| REPORTED_INJURY | Reputable media or preview reports an injury without a primary official confirmation | Low-confidence reported evidence; keep separate from confirmed injury |
| UNKNOWN | No reliable evidence found | Keep null/unknown; do not infer fit or injured |
| MISSING | Expected evidence field/record absent from an otherwise valid source response | Preserve missingness; do not fill zero |
| UNVERIFIED | Source, publication time, fixture/player identity or rights cannot be verified | Exclude from production feature calculation |

Suspensions are not injuries. A player absent from a squad is not automatically injured. StrikerAPI's own documentation says its absence signal may mean injury, suspension, illness or being dropped; it is not an injury report. StrikerAPI is a paid-credit provider and is not used by the V65 free-source pipeline.

## Current private lineup evidence

Read-only Supabase audit:
- 412 immutable PitchAPI lineup snapshots;
- 53 distinct fixtures across four leagues;
- 7 fixtures with both home and away sides marked confirmed;
- confirmed-both by league: La Liga 3, Premier League 2, Serie A 2, Bundesliga 0, Ligue 1 0;
- Bundesliga: 73 rows / 9 fixtures, all predicted;
- Ligue 1: 0 rows;
- La Liga: 87 rows / 11 fixtures, 3 confirmed-both fixtures;
- Premier League: 159 rows / 21 fixtures, 2 confirmed-both fixtures;
- Serie A: 93 rows / 12 fixtures, 2 confirmed-both fixtures.

Repeated snapshots are not independent fixtures. The same fixture must be counted once for model accuracy. The PitchAPI lineups remain an independent provider track; commercial/betting use rights remain UNVERIFIED. No new provider calls or credits were used for this V65 audit.

## Rights matrix

Legend: YES = explicit licence/terms evidence; NO = explicit restriction; UNKNOWN = not established; CONDITIONAL = only within stated scope.

| Source | Personal/private use | Commercial use | ML/model training | Long-term storage | Derived data | Redistribution | Public repo |
|---|---|---|---|---|---|---|---|
| OpenFootball results | YES (CC0-1.0) | YES subject to CC0 scope | YES | YES | YES | YES | YES |
| Open-Matchday | YES for non-commercial research | NO for commercial production under current non-commercial terms | CONDITIONAL non-commercial research only; check exact release terms | CONDITIONAL within non-commercial licence | CONDITIONAL non-commercial | CONDITIONAL non-commercial with attribution | CONDITIONAL non-commercial; never use in commercial repo/model |
| OpenPlay / WhoScored-derived shot xG | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO until official release, file hash and upstream rights are verified |
| xGTables / Sportmonks legacy rows | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO; preserve the existing 529 legacy rows privately only |
| Football-Data.co.uk CSVs | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO until explicit training/retention/redistribution rights are clarified |
| The Open Model data | YES (CC BY 4.0 attribution) | YES with attribution | YES with attribution | YES with attribution | YES with attribution | YES with attribution | YES with attribution |
| 11footy | YES, non-commercial | NO (CC BY-NC 4.0) | CONDITIONAL non-commercial only; no commercial training | CONDITIONAL | CONDITIONAL non-commercial | NO commercial redistribution; comply with CC BY-NC attribution | NO commercial repo use |
| XGMind archive | YES under dataset CC BY 4.0, attribution required | CONDITIONAL; upstream provenance not itemized | CONDITIONAL; dataset licence does not cure upstream rights | YES under dataset licence, but provenance caveat remains | CONDITIONAL | YES under CC BY 4.0 only if upstream rights also permit | YES only for CC BY 4.0 dataset copy with attribution; not private user data |
| Football Charts free API | YES for personal/private project | NO on free tier | YES for private model training | YES in user's own database per published free terms | YES for private derived probabilities | NO raw responses/substantial extracts | NO raw data; publish no raw payloads |
| PitchAPI | UNKNOWN / internal-only in current decision | UNKNOWN | UNKNOWN | Internal private snapshots retained under existing setup; external grant UNKNOWN | UNKNOWN | UNKNOWN | NO private payloads or locks |
| ESPN public endpoints | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO raw payloads |
| FotMob / SofaScore public pages/endpoints | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO scraping-derived data |
| StatsBomb Open Data | CONDITIONAL on published open-data terms and attribution | UNKNOWN for commercial use | CONDITIONAL for open-data research | YES within dataset terms | CONDITIONAL | Conditional on dataset licence | YES with required attribution where allowed |
| StrikerAPI | YES while account is active | CONDITIONAL for derived forecasts under published terms/local law | YES for user's own model | YES while account open | YES for derived forecasts | NO raw data redistribution | NO raw provider data |
| LeagueSpy | UNKNOWN until paid quote and written rights | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO |
| API-Football | CONDITIONAL free-tier access | UNKNOWN / restricted use | UNKNOWN | UNKNOWN | UNKNOWN | Restricted; no raw resale | NO raw provider data |
| Football-Data.org | YES for free-tier access | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | NO raw data until clarified |

A YES/NO/UNKNOWN entry is not a blanket licence for every competition or data type. Review the provider's current terms and competition-level rights before any production or commercial use. No paid provider is enabled by this V65 branch.

## Data model and controls

Use `templates/manual_lineup_injury_evidence.csv` as a blank evidence ledger. The validator rejects:
- unknown status values;
- predicted lineups labelled as confirmed;
- injury evidence labelled as a lineup or vice versa;
- missing source URL/hash for sourced evidence;
- naive timestamps or source publication after observation;
- any evidence observation at or after the target kickoff.

Do not populate a record unless the source and rights can be documented. A blank template is not evidence coverage. The current 412 PitchAPI rows remain separate and unchanged.
