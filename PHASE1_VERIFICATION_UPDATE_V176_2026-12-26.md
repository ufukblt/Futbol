# Phase 1 Verification Update V176 — 2026-12-26

## Executive decision

**The 100-lock acceptance gate is not met. No additional locks were created.**

The existing lock inventory contains useful technical evidence, but no rights-cleared full Form+xG+Harman prospective set across all five leagues. The source audit identified a possible free Form-results source, but its model-training and betting-use scope is not explicit and no API key is connected.

## 1. Existing prospective lock inventory

Direct Supabase aggregation of `football_forecast_locks`, latest integrity audits and rights audits:

| Model track | Locks | Leagues | Pre-kickoff / valid record hash | Rights result |
|---|---:|---:|---:|---|
| `form-v1-last5-chronological-freshness-guard` | 390 | 5 | 390 / 390 | Excluded: canonical workbook row-level provenance, ESPN endpoint rights and Open-Matchday non-commercial scope unresolved |
| `form-v2-strikerapi-openfootball-cc0` | 39 | 4 | 39 / 39 | Rights-cleared Form-only records; no Ligue 1 |
| `pitchapi-free-form-xg-harman50-v1` | 50 | 5 | 50 / 50 | Excluded: PitchAPI source rights are internal-only or unverified; 6 integrity quarantines remain |

The 39 Form-v2 locks are distributed across Bundesliga (9), La Liga (10), Premier League (10) and Serie A (10). They are retained as historical evidence, but the StrikerAPI provider was previously rejected due to credit/cost constraints and no further calls are authorized.

The 390 Form-v1 locks are technically pre-kickoff and have valid record hashes, but their source-rights audits do not permit them to count toward a rights-cleared acceptance target.

The 50 PitchAPI locks contain the full Form+xG+Harman track. Forty-four are not currently marked integrity-quarantined, but all remain rights-excluded; six are quarantined. Two of those six pass the new technical as-of audit, but their rights status remains unresolved. No lock was reactivated.

### Acceptance count

- Rights-cleared Form-only locks: 39, across 4 leagues.
- Rights-cleared full Form+xG+Harman locks: 0.
- Rights-cleared locks covering all 5 leagues: 0.
- Required: at least 100 new, real, rights-cleared prospective locks across all 5 leagues.

Existing duplicates, predicted lineups, quarantined locks and rights-unverified records do not count.

## 2. OpenFootball 2026/27 current-season freshness audit

The OpenFootball `football.json` repository is CC0 1.0 at the dataset level, but its 2026/27 current-season files are stale.

All five league files share latest commit:
`e6744429ee395bc86f247348c6184bb08d4eb361`, dated 2026-09-22T09:33:49Z.

The last completed match date in every file is 2026-09-20.

| League | Scheduled fixtures | Completed results | Last completed date |
|---|---:|---:|---|
| Bundesliga | 306 | 33 | 2026-09-20 |
| Premier League | 380 | 45 | 2026-09-20 |
| La Liga | 380 | 64 | 2026-09-20 |
| Serie A | 380 | 50 | 2026-09-20 |
| Ligue 1 | 306 | 41 | 2026-09-20 |
| **Total** | **1,752** | **233** | **2026-09-20** |

The 2026/27 snapshot has only 233 completed results out of 1,752 scheduled fixtures and no results after 20 September. It is not suitable for current five-match Form as of 26 December. The 2025/26 CC0 prior-season snapshot remains useful as a historical prior, but cannot substitute for current-season results.

## 3. OpenLigaDB current-season scope

OpenLigaDB has been independently validated for the 2026 Bundesliga result backfill. Its 2026 Premier League endpoint is visible, but no current 2026/27 coverage was verified for La Liga, Serie A or Ligue 1 using the available league shortcuts. It cannot currently serve as a complete five-league current-form source.

## 4. New free Form-source candidate: Football-Data.org

Official documentation reviewed 2026-12-26:
- Free tier: 12 competitions, including Premier League, La Liga, Bundesliga, Serie A and Ligue 1.
- Free data: delayed scores, fixtures/schedules and league tables.
- Rate limit: 10 requests/minute.
- No xG, confirmed lineups or injury feed in the free tier.
- Terms require visible attribution and tie an API key to one application.
- Terms do not explicitly grant or prohibit model training or private betting-model use; written clarification is required.

Decision: register as `CONDITIONAL_PENDING_MODEL_TRAINING_AND_BETTING_USE_CLARIFICATION`. No API key has been connected and no live payload has been ingested. It is a candidate for a separate Form-only baseline, not the xG/Harman main model.

## 5. Next action

1. Obtain written clarification from Football-Data.org for private model training, storage of historical snapshots, derived score predictions and personal betting use.
2. If approved, obtain a free API key from the user and connect it only through a secret store.
3. Build a separate Form-only pipeline using Football-Data.org results/fixtures, retaining CC0 OpenFootball prior data separately.
4. Accumulate at least 20 new rights-cleared prospective locks per league; do not combine them with xG/Harman lock counts.
5. Keep the main Form+xG+Harman pipeline on HOLD until a current-season xG provider's rights are cleared.

**Final status: HOLD.** The 100-lock gate cannot be honestly marked complete. No unlicensed or rights-unclear records were added to inflate the count.
