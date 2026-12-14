# PHASE 1 TEAM-SEASON INTEGRITY AUDIT V94 — 2026-12-14

## Scope
Follow-up to V93. Read-only audit of `public.xgmind_public_archive_candidate_clean`; no source rows modified and no additional rows quarantined.

## Security verification
Supabase catalog inspection returned:
- `xgmind_public_archive_match_xg`: base table, RLS enabled; table grants only postgres and service_role.
- `xgmind_public_archive_quarantine`: base table, RLS enabled; table grants only postgres and service_role.
- `xgmind_public_archive_candidate_clean`: view; grants only postgres and service_role.
- Neither anon nor authenticated appears in the grants returned for these three objects.
Note: RLS is not a property enforced directly on an ordinary view (relrowsecurity=false is expected for relkind=v); the access boundary here is the view's grants and the underlying base-table privileges. Do not grant the view to client roles without a reviewed security-invoker design.

## Candidate dataset shape
6,719 candidate rows. The season/league groupings report expected team counts (18 for Bundesliga and Ligue 1 where applicable, 20 for the other league seasons), but this is not sufficient to establish valid competition membership. Distinct team lists include names that are not valid members for every season in which the source labels them:
- Bundesliga: FC Schalke 04, Hertha BSC, SC Paderborn 07, SV Darmstadt 98, SV Elversberg, Holstein Kiel, Hamburger SV.
- La Liga: Deportivo La Coruna, Malaga, Racing Santander, Levante, Almeria, Granada, Valladolid, Leganes, Elche, Oviedo.
- Ligue 1: Ajaccio, Le Mans, Estac Troyes, Reims, Saint Etienne, Montpellier, Lorient, Metz, Paris FC.
- Premier League: Coventry, Hull City, Ipswich, Luton, Leicester, Sheffield Utd, Southampton, Sunderland.
- Serie A: Empoli, Frosinone, Monza, Salernitana, Sampdoria, Sassuolo, Spezia, Venezia, Pisa, Cremonese, Parma.
These are review candidates, not automatically erroneous rows: many are legitimate top-flight clubs in some seasons. The correct test must be season-specific and should use competition IDs or authoritative official season rosters, not a timeless club allowlist.

## Independent reference evidence reviewed
- Official Premier League 2024/25 club list in the 2024/25 annual report: https://resources.premierleague.pulselive.com/premierleague/document/2025/11/17/40ca290f-0ea5-42ff-a9a8-a130ba584940/2024-25-Premier-League-Annual-Report.pdf
- Official Premier League 2025/26 club list: https://www.premierleague.com/en/news/4322395/important-details-on-the-202526-premier-league-campaign
- Official LaLiga 2025/26 roster reference: https://assets.laliga.com/assets/2025/09/19/originals/dec205c33d3ba88fbc11a7af9f6bfad6.pdf
- Official Lega Serie A clubs page: https://en.legaseriea.it/team

These sources demonstrate why roster validation must be season-specific. They do not yet provide a complete five-league, five-season crosswalk.

## Workflow notification diagnosis
Latest docs-only push `94ed8fb17a84ec15ef95fb721396e1ad77341156` created daily workflow run `49245164886`, conclusion failure, but job list was empty. The workflow's push path filter does not include the V93 report path; therefore the run did not execute the snapshot job. This is a skipped/no-job path-filter event, not evidence that the collector ran and failed. Do not remove the path filter broadly. A separate Python regression run `49245167027` succeeded.

## Decisions
1. Keep all 6,719 rows in candidate status only; do not promote to training-ready.
2. Keep the 882 known foreign-competition rows quarantined; preserve the raw source table.
3. Do not quarantine additional candidates until a row's league-season membership is proven false.
4. Build a season-specific team/competition crosswalk with provider competition IDs or official roster evidence, then audit each match's competition identity and both team memberships.
5. Keep XGMind match-level xG independent from PitchAPI; 124 exact overlap matches are a limited consistency sample, not an accuracy ranking.
6. Phase 1 remains HOLD. Existing 9 locks are not close to the requirement of 100 genuine prospective locks (at least 20 per league); historical post-kickoff xG must not be used as pre-match features.

## Current limitations not resolved
- No official complete roster crosswalk yet for all five leagues and seasons 2022/23–2026/27.
- XGMind upstream rights and model-training permission remain unverified.
- OpenPlay asset download remains blocked by HTTP 404; no ingestion occurred.
- PitchAPI historical match xG observations are post-kickoff; do not use as pre-match history.
- Canonical workbook remains absent from the private-model-vault bucket, so automated forecast locking remains held.
