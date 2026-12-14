# Phase 1 critical source-integrity remediation — V93
Date: 2026-12-14
Status: Phase 1 remains HOLD.

## 1. Critical finding: XGMind league labels contain foreign competitions
Live Supabase scan of public.xgmind_public_archive_match_xg found clubs from other countries assigned to five-league labels:
- Bundesliga label: Austrian clubs (Austria Lustenau, Austria Vienna, Grazer AK, LASK Linz, Rapid Vienna, Red Bull Salzburg, Ried, SCR Altach, Sturm Graz, TSV Hartberg, Wolfsberger AC, WSG Wattens).
- Premier League label: Ukrainian clubs (Chornomorets, Dynamo Kyiv, Epitsentr Dunayivtsi, Karpaty, Kudrivka, LNZ Cherkasy, Shakhtar Donetsk, Zorya Luhansk).
- Serie A label: Brazilian clubs (Atletico Paranaense, Atletico-MG, Bahia, Botafogo, Ceara, Chapecoense-sc, Corinthians, Coritiba, Cruzeiro, Flamengo, Fluminense, Fortaleza EC, Gremio, Internacional, Juventude, Mirassol, Palmeiras, RB Bragantino, Remo, Santos, Sao Paulo, Sport Recife, Vasco DA Gama, Vitoria).

## 2. Safe remediation applied
- Original XGMind source table was preserved unchanged: 7,601 rows.
- Created public.xgmind_public_archive_quarantine with source-row foreign key, explicit reason and metadata.
- Enabled RLS on quarantine table and revoked anon/authenticated access.
- Created internal candidate view public.xgmind_public_archive_candidate_clean excluding known quarantined rows; anon/authenticated grants revoked.
- 882 rows quarantined: Bundesliga 51, Premier League 6, Serie A 825.
- Candidate view now contains 6,719 rows: Bundesliga 1,170; La Liga 1,469; Ligue 1 1,198; Premier League 1,432; Serie A 1,450.
- Updated football_data_source_registry ingestion status to ACTIVE_WITH_882_KNOWN_FOREIGN_COMPETITION_ROWS_QUARANTINED and added explicit warnings.

Important: this is a targeted quarantine of known foreign clubs, not a full competition-ID allowlist. The 6,719 candidate rows are NOT certified clean until every remaining record is validated against season-specific league/team membership or provider competition IDs. Do not use the raw 7,601-row table as a clean five-league training dataset.

## 3. Cross-provider comparison recomputed against candidate view
Exact normalized join key: league + match date + home team + away team. No fuzzy matching.
- Bundesliga: 13 matches; home MAE 0.144; away MAE 0.144; total xG MAE 0.262.
- La Liga: 27; home 0.121; away 0.083; total 0.170.
- Ligue 1: 28; home 0.152; away 0.136; total 0.241.
- Premier League: 16; home 0.088; away 0.077; total 0.141.
- Serie A: 40; home 0.116; away 0.105; total 0.184.
Total exact matches: 124. This is only a small overlap and cannot establish global provider accuracy.

## 4. Canonical workbook inspection
Local Library-mounted file rechecked with SHA-256 and openpyxl:
- 529 unique match rows in Mac_Duzeyi.
- League counts: Premier League 107; La Liga 124; Serie A 114; Bundesliga 88; Ligue 1 96.
- 529/529 score pairs and 529/529 home-away xG pairs.
- No duplicate (league,date,home,away) keys.
- xG_Kaynak_Kapsam attributes the workbook's xG export to xGTables v1 CSV / Sportmonks; rights for this legacy export remain unverified.
- The workbook's 22_Kasim performance sheets and historical model tests are historical research artifacts; they do not substitute for new immutable prospective locks.

## 5. Automation run interpretation
Daily snapshot workflow YAML uses a push path filter limited to collector/model files. The latest audit-only commit changed PHASE1_PRIORITY_EXECUTION_AUDIT_V91_2026-12-14.md only (confirmed by GitHub compare). The corresponding daily workflow run had zero jobs. This specific zero-job event is consistent with a non-matching push path filter and is not evidence that a collector job started and failed. Separate earlier workflow failures still require their own job/log evidence.
Python regression run 49244513868 completed test and compile steps successfully.

## 6. Hard blockers still open
1. XGMind candidate view needs complete season-aware competition/team allowlist validation; the quarantine is not comprehensive.
2. Private workbook is not in Supabase Storage. Bucket private-model-vault remains empty. The workbook's local hash is verified, but runner-side private fetch is not.
3. OpenPlay assets failed twice with HTTP 404; no import or checksum verification. Rights/upstream provenance also unresolved.
4. PitchAPI 874 match xG snapshots are all post-kickoff; no historical point-in-time pre-match archive proven.
5. Forecast locks remain 9/100, with league counts PL 2, La Liga 2, Bundesliga 1, Serie A 3, Ligue 1 1. Target is at least 20 per league.
6. Need three chronological walk-forward windows and full scoreline/calibration metrics on eligible point-in-time data.
7. No coefficient changes and no fabricated/backdated locks.

Phase 2 and Phase 3 remain blocked.