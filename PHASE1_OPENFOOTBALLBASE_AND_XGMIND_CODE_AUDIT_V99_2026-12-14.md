# PHASE 1 — OpenFootballBase archive verification & XGMind code audit (V99)
Date: 2026-12-14

## 1. OpenFootballBase-Data release discovery
- Repository: https://github.com/florentfougeres/OpenFootballBase-Data
- Latest release observed: data-1.46.5, published 2026-12-14.
- Archive asset: openfootballbase-data.tar.gz
- Published asset size: 59,837,607 bytes.
- GitHub release asset digest: sha256:e4a287f39514aea41538f2e061189425613f2b923ad55b85bc1ff63929c82273
- Archive contains Parquet data and manifest.json with per-file SHA-256 values, per README.
- Download and independent digest verification were attempted but not completed in this execution environment. No archive contents have been ingested.

## 2. Source schema and suitability
- The data dictionary documents club_season as one club in a competition for one season, including source_title and source_revid.
- The source methodology says club membership is derived from season league standings pages; exact club counts are checked during backfill.
- Sources are Wikipedia (CC BY-SA 4.0) and Wikidata (CC0).
- This is a useful historical membership cross-check, not an official league source. It must remain an isolated verification layer.
- CC BY-SA share-alike obligations and upstream source provenance require legal review before proprietary model training, production use, or redistribution.
- Squad tables are not authoritative matchday lineups; they are season snapshots and may omit mid-season arrivals/departures.

## 3. XGMind league-code audit
Query: group raw XGMind archive by league_code, league, country, season_year; separately test whether any league_code spans more than one country.
- No league_code spans more than one country in the raw table.
- Serie A labels are disambiguated by separate codes: Italy QXC-LG-54ead29e; Brazil QXC-LG-a1254d6c.
- Bundesliga Austria contamination has distinct code QXC-LG-5f8bf161; Germany is QXC-LG-ba438cfe.
- Premier League Ukraine contamination has distinct code QXC-LG-b11559f6; England is QXC-LG-66a6cf07.
- Therefore country/competition code is a useful guardrail; the human-readable league label alone is unsafe.

### Season-level anomalies (raw table)
- 2022 rows cover only Jan–June 2023 for each target league (171–211 rows), not a full 306/380-match season. Season label semantics are start-year-like but this is a partial historical slice.
- 2023–2025 contain Brazilian Serie A rows under the label Serie A, with a distinct country and league_code. Keep them excluded from Italy Serie A.
- 2026 contains 51 Austrian Bundesliga rows and 6 Ukrainian Premier League rows, both distinct from target countries and codes.
- These results support country+league_code isolation; they do not prove every remaining match/team is valid or point-in-time safe.

## 4. Phase 1 decision
- XGMind raw data unchanged; no coefficients or model features changed.
- Candidate-clean view remains a candidate, not certified production data.
- OpenFootballBase is approved only as a verification candidate after a pinned archive can be downloaded, hash-verified, and its per-season club_season rows cross-checked against independent official league sources.
- Phase 1 remains HOLD. No Phase 2/3 transition.
- Still open: archive retrieval and row-level checks; official historical roster corroboration; XGMind upstream rights/training permission; OpenPlay asset 404; PitchAPI point-in-time xG gap; private canonical workbook upload; 100 prospective immutable locks (20 per league); three chronological walk-forward windows per league and calibration metrics.

## Sources
- Release metadata: https://github.com/florentfougeres/OpenFootballBase-Data/releases/tag/data-1.46.5
- README: https://github.com/florentfougeres/OpenFootballBase-Data
- Data dictionary: https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/docs/en/data-model.md
- Season/club methodology: https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/docs/en/adding-clubs-and-seasons.md
