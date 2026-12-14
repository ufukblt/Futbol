# PHASE 1 — Historical membership extraction hardened (V102)
Date: 2026-12-14

## Change made
Updated `.github/workflows/verify-openfootballbase-rosters.yml` to use the source's explicit `competition_club` table as the primary season/competition participation relation, rather than treating `club_season` as the membership table.
- Workflow commit: 97a30a651259f4e2b16d35862cfba62f4d5fc0de
- It now reads `competition_club` and left-joins `club_season` on (season, competition, club).
- Output fields distinguish `squad_source_title` and `squad_source_revision`; these are supplementary squad-page provenance, not the source page proving league membership.
- Adds strict expected club-count checks for 25 league-season combinations:
  - Premier League 20; La Liga 20; Bundesliga 18; Serie A 20.
  - Ligue 1 20 in 2022/23 and 18 from 2023/24 onward.
- Fails closed on missing league-season groups or club-count mismatches.
- Output status, if count checks pass, is deliberately `STRUCTURAL_COUNTS_PASS_NOT_OFFICIALLY_VERIFIED`.

## Why this correction matters
The publisher's data dictionary defines `competition_club` as the set of clubs participating in a competition by season, including league clubs. `club_season` is specifically a club-season squad record and its `source_title`/`source_revid` identify the squad source page. Those fields must not be misrepresented as direct proof of the league standings page or league membership.
Source: https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/docs/en/data-model.md

The publisher's documentation says the scope is derived from season league standings pages and checks club counts, but the exported relation itself does not carry a per-row standings-page citation. Therefore, this source is a strong candidate cross-check, not independent official certification. Source: https://github.com/florentfougeres/OpenFootballBase-Data/blob/main/docs/en/adding-clubs-and-seasons.md

## Status and limitations
- Workflow is still manual-only and has not been dispatched from the connected tools.
- No archive downloaded, no digest independently verified, no manifest checked, no Parquet extracted, no artifact created.
- No Supabase changes, no XGMind changes, no workbook changes, no model coefficient changes, and no forecast locks created.
- CC BY-SA 4.0 obligations remain; no proprietary model-training or redistribution permission is inferred.

## Next actions
1. Run the manual GitHub Actions workflow.
2. Inspect counts and exported rows; any count mismatch blocks the crosswalk.
3. Independently corroborate the 25 league-season rosters against official league records.
4. Persist only exact, source-tagged, independently confirmed membership rows; all others remain UNKNOWN.
5. Continue remaining Phase 1 blockers (XGMind upstream rights, OpenPlay asset retrieval, PitchAPI pre-kickoff xG, private canonical workbook storage, prospective lock volume and walk-forward validation).

## Decision
Phase 1 remains HOLD. No Phase 2/3 transition.
