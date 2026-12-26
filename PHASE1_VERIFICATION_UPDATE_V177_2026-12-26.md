# Phase 1 Verification Update V177 — 2026-12-26

## Executive decision

**A rights-compatible free Form-results source has been selected and its isolated ingestion infrastructure is deployed. Live ingestion is waiting for the user's API key. Phase 1 remains HOLD.**

No existing workbook, historical prediction lock, model coefficient, or xG-provider table was modified.

## 1. Football Charts free API — rights decision

Official Terms of Sale, last updated 2026-12-18, §§8–9, explicitly permit the free key for:
- Personal projects and private research.
- Local or private-database storage without a time limit.
- Saving fixtures and model probabilities before kickoff.
- Training private models and combining the source with other data, including CC0 data.
- Sharing derived statistics and model results with attribution.

The free key does not permit public apps, sites, bots or channels, commercial use, or redistribution/resale of raw responses or substantial extracts. Attribution is `Data by football-charts.com`.

The free tier covers the current and previous season, 200 requests/day after email confirmation (100 before confirmation), and all 100 listed leagues. The five target leagues are present. The free tier has results, fixtures, tables and provider probabilities, but no xG, shot statistics, odds, player data, injuries or lineups.

Decision: **CLEARED for private personal Form-model research/training and pre-kickoff snapshot storage only.** No extra written model-training permission is required by the published terms for that private use. No commercial/public use or raw-data redistribution is authorized.

Provider probabilities are deliberately excluded from our model inputs. This pipeline ingests completed results only, for independent chronological Form features.

## 2. Deployed isolated pipeline

### GitHub
- `scripts/football_charts_form_ingest.py`
- `.github/workflows/football-charts-form-ingest.yml`
- Workflow supports manual dispatch and daily schedule at 06:25 UTC (09:25 Europe/Istanbul), after the provider's stated daily refresh around 06:00 UTC.
- Workflow reads only the user-owned GitHub Actions secret `FOOTBALL_CHARTS_API_KEY`.
- GitHub OIDC is used for the Supabase ingest call; no Supabase service-role key is stored in GitHub.
- The workflow is restricted to the main-branch repository identity and the exact workflow reference.

### Supabase
- Migration `football_charts_form_snapshots_v1` applied successfully.
- Table: `public.football_charts_match_result_snapshots`.
- RLS enabled; no anon/authenticated grants.
- Append-only trigger blocks UPDATE and DELETE.
- Unique revision key: provider + provider match ID + match payload SHA-256.
- Stores league, season, kickoff, teams, full-time/half-time result, first-goal minute, observed-at time, source response SHA-256, match payload SHA-256 and raw match payload.
- Edge Function `football-charts-form-ingest` deployed ACTIVE, version 1, with custom GitHub OIDC validation.
- Source registry row updated to `pipeline_deployed_waiting_for_user_api_key`.

### Current database verification
- Snapshot table exists: yes.
- RLS enabled: yes.
- Append-only mutation trigger: yes.
- Source registry row: 1.
- Ingested match rows: 0.

Zero rows is intentional at this stage: no API key has been connected and no provider payload has been ingested. This avoids using a keyless trial tier as an ongoing production data source.

## 3. Activation step

The only remaining activation dependency for this Form source is the user's own free API key:
1. Register at `https://www.football-charts.com/developers` and confirm the email address.
2. In GitHub repository `ufukblt/Futbol`, open Settings → Secrets and variables → Actions → New repository secret.
3. Set the name to `FOOTBALL_CHARTS_API_KEY` and paste the key as its value.
4. Run Actions → `Football Charts Form-only Results Ingest` → Run workflow.

Do not paste the API key into chat, source code, workflow files or public commits.

## 4. Model-use constraints

- Use the source only for Form/results in the private personal model.
- For any target fixture, a prior result is eligible only if its stored `observed_at_utc` is strictly earlier than the target kickoff.
- Same-day future results are never included.
- Source revisions append new rows; no old payload is overwritten.
- No provider probabilities, xG, odds, lineup or injury fields are used.
- Never merge Football Charts result data with PitchAPI, XGMind, 11footy or OpenPlay xG tracks.
- No public redistribution of raw API data.

## 5. Remaining Phase 1 blockers

1. Add the API key and run the first real five-league ingestion; validate 5/5 league responses, source hashes, match hashes, result counts and observed-at ordering.
2. Build the Form V3 walk-forward test independently; compare against the existing Form tracks without changing coefficients.
3. Complete confirmed-lineup and structured injury/availability coverage across all five leagues. Current PitchAPI confirmed-both lineup count remains six, and no structured injury table exists.
4. Resolve PitchAPI betting-integration and upstream rights; keep it internal-only until then.
5. Resolve XGMind upstream provenance and historical point-in-time evidence; keep it out of production locks.
6. Keep all six old PitchAPI forecast locks quarantined; two passed technical as-of checks but all six remain rights-excluded.
7. Accumulate at least 100 new, real, prospective locks that meet the rights and integrity criteria for the relevant model track. The new Form source can support private Form-only locks; it does not by itself clear xG/Harman.
8. Complete final independent walk-forward and calibration acceptance.

**Final status: HOLD.** The free Form source is now rights-cleared for private personal model training under its published terms, and the isolated append-only pipeline is deployed. The remaining user-side step is adding the API key as a GitHub Actions secret; no data is ingested until that happens.
