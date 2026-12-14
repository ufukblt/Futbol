# PHASE 1 — Historical roster source assessment V98
Date: 2026-12-14

## Decision
A new independent historical roster reference has been identified: OpenFootballBase-Data. It covers all five target leagues for the 2022/23–2025/26 seasons and exposes season-by-season club/squad and competition-club tables. It is approved for a controlled *verification reference pilot only*, not automatic certification or production model ingestion.

Repository: https://github.com/florentfougeres/OpenFootballBase-Data
README: https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/README.md

## Source facts from its published README
- Data scope includes season-by-season club squads, player careers/statistics, match results and honours.
- Five target leagues are covered from 2000/01 onward (Serie A from 2002/03).
- Main tables include `competition`, `competition_club`, `season`, `club_season`, `squad`, and `match`.
- Data lineage: Wikipedia, Wikidata and OpenFootball.
- Squad entries may be `inferred`; the README says 17,874 squad entries are inferred in the full dataset.
- Data license is declared CC BY-SA 4.0; the code is MIT. The data is largely derived from Wikipedia and is shared under CC BY-SA 4.0 with attribution.
- Release bundles include a manifest with SHA-256 values.

## Five-league coverage
| League | Country | Published coverage |
|---|---|---|
| Premier League | England | 2000/01–2026/27 |
| La Liga | Spain | 2000/01–2026/27 |
| Bundesliga | Germany | 2000/01–2026/27 |
| Serie A | Italy | 2002/03–2026/27 |
| Ligue 1 | France | 2000/01–2026/27 |

This range covers the four requested historical seasons (2022/23–2025/26).

## Data quality and use restrictions
- It is not an official league source. Its own lineage explicitly includes Wikipedia and Wikidata.
- A squad is assembled from season-page snapshots; some records are inferred. Inferred rows must never be used as hard evidence for a club's participation.
- Use only explicit `competition_club` membership / season records with source citations and non-inferred status where available.
- Cross-check club-season membership against official league publications or other independent records before assigning `OFFICIAL_ROSTER_CONFIRMED`.
- CC BY-SA 4.0 is a share-alike condition. This is not automatically compatible with private/proprietary model training or unrestricted redistribution. Keep it isolated in the verification layer; do not mix into xG feature tables or model inputs unless legal review confirms the intended use.
- The public README alone does not prove the exact contents of a downloaded release. Before ingestion, fetch the release asset, verify the release manifest SHA-256, inspect schema and row-level provenance, and record the exact tag/commit.

## Database audit results (read-only)
- Historical XGMind rows for 2023–2025 include Brazilian Serie A records under the same display label as Italian Serie A. Country and competition identity must remain part of the canonical key.
- 2022-tagged rows run only from January to June 2023, so the `season_year` semantics are not safe to infer as a complete season identifier.
- Across all groups checked, team names, xG pairs and payload hash fields are non-null / structurally valid. This is structural completeness only; it does not certify league membership, match authenticity, or pre-match timing.
- No XGMind raw rows or existing quarantine entries were changed by this audit.

## Next implementation gate
1. Obtain a pinned OpenFootballBase-Data release archive and manifest.
2. Extract only competition-club membership for the five target leagues and seasons 2022/23–2025/26.
3. Reject inferred/uncited membership records.
4. Compare XGMind home/away clubs against the season-specific reference using normalized aliases with exact, auditable mappings (no fuzzy auto-approval).
5. Independently compare the competition/country/season identity and date range; club names alone cannot validate a match.
6. Persist crosswalk records with source release tag, source row/page/revision, retrieval timestamp, checksum and confidence/status. Unresolved cases remain UNKNOWN.
7. Keep all reference data separate from prediction features until rights review is complete.

## Status
- Historical roster reference: candidate found; release artifact not yet ingested or checksum-verified.
- Historical XGMind match identity: UNVERIFIED.
- XGMind upstream rights and ML-training rights: UNVERIFIED.
- Phase 1: HOLD. No Phase 2/3 transition.
