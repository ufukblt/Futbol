# Phase 1 — OpenLigaDB Bundesliga team alias verification (V65)

Date: 2026-12-27 03:47 Istanbul (UTC+3)  
Source ID: `openligadb_bundesliga_results`  
API: https://api.openligadb.de/getavailableteams/bl1/{season-year}  
Status: `54/54_PROVIDER_TEAM_IDENTITIES_VERIFIED`

## Coverage

The bounded probe retrieved the exact team ID/name list for 2024/25, 2025/26 and 2026/27:
- 2024/25: 18/18 teams.
- 2025/26: 18/18 teams.
- 2026/27: 18/18 teams.
- No duplicate provider IDs or duplicate team names.
- Raw API payloads were parsed in memory and not retained; only the sanitized ID/name summary was retained for 14 days.
- Artifact: https://github.com/ufukblt/Futbol/actions/runs/52033698168/artifacts/17945855240

## 2025/26 mappings

| OpenLigaDB ID | Exact provider name | Canonical team ID |
|---:|---|---|
| 199 | 1. FC Heidenheim 1846 | team:DEU:fc-heidenheim-1846 |
| 65 | 1. FC Köln | team:DEU:fc-koln |
| 80 | 1. FC Union Berlin | team:DEU:union-berlin |
| 81 | 1. FSV Mainz 05 | team:DEU:mainz-05 |
| 6 | Bayer 04 Leverkusen | team:DEU:bayer-04-leverkusen |
| 7 | Borussia Dortmund | team:DEU:borussia-dortmund |
| 87 | Borussia Mönchengladbach | team:DEU:borussia-monchengladbach |
| 91 | Eintracht Frankfurt | team:DEU:eintracht-frankfurt |
| 95 | FC Augsburg | team:DEU:fc-augsburg |
| 40 | FC Bayern München | team:DEU:fc-bayern-munchen |
| 98 | FC St. Pauli | team:DEU:fc-st-pauli |
| 100 | Hamburger SV | team:DEU:hamburger-sv |
| 1635 | RB Leipzig | team:DEU:rb-leipzig |
| 112 | SC Freiburg | team:DEU:sc-freiburg |
| 134 | SV Werder Bremen | team:DEU:werder-bremen |
| 175 | TSG Hoffenheim | team:DEU:tsg-hoffenheim |
| 16 | VfB Stuttgart | team:DEU:vfb-stuttgart |
| 131 | VfL Wolfsburg | team:DEU:vfl-wolfsburg |

## 2026/27 mappings

| OpenLigaDB ID | Exact provider name | Canonical team ID |
|---:|---|---|
| 65 | 1. FC Köln | team:DEU:fc-koln |
| 80 | 1. FC Union Berlin | team:DEU:union-berlin |
| 81 | 1. FSV Mainz 05 | team:DEU:mainz-05 |
| 6 | Bayer 04 Leverkusen | team:DEU:bayer-04-leverkusen |
| 7 | Borussia Dortmund | team:DEU:borussia-dortmund |
| 87 | Borussia Mönchengladbach | team:DEU:borussia-monchengladbach |
| 91 | Eintracht Frankfurt | team:DEU:eintracht-frankfurt |
| 95 | FC Augsburg | team:DEU:fc-augsburg |
| 40 | FC Bayern München | team:DEU:fc-bayern-munchen |
| 9 | FC Schalke 04 | team:DEU:fc-schalke-04 |
| 100 | Hamburger SV | team:DEU:hamburger-sv |
| 1635 | RB Leipzig | team:DEU:rb-leipzig |
| 112 | SC Freiburg | team:DEU:sc-freiburg |
| 31 | SC Paderborn 07 | team:DEU:sc-paderborn-07 |
| 198 | SV 07 Elversberg | team:DEU:sv-elversberg |
| 134 | SV Werder Bremen | team:DEU:werder-bremen |
| 175 | TSG Hoffenheim | team:DEU:tsg-hoffenheim |
| 16 | VfB Stuttgart | team:DEU:vfb-stuttgart |

## Registry and code changes

- Added 54 OpenLigaDB aliases to `team_aliases.csv`, scoped by source ID and season validity.
- Added optional `source_team_id` to the alias schema; it is blank for sources without a provider team ID.
- Added `resolve_provider_id()` to resolve exact provider IDs without fuzzy matching.
- Duplicate provider team IDs within the same source/league/validity interval fail closed.
- Added regression tests for exact ID resolution, season expiry and duplicate provider IDs.
- Updated `source_rights_registry.csv`: OpenLigaDB remains cleared under ODbL 1.0 with attribution and share-alike.

## Limits and independence

- This verifies Bundesliga team identity only; it does not promote OpenLigaDB to an xG, lineup, injury or odds provider.
- OpenLigaDB results remain independent from ESPN and every xG provider. The prior 126/126 ESPN comparison was QA-only.
- OpenLigaDB API data is ODbL 1.0: attribution and share-alike obligations apply to redistributed database derivatives.
- No 529-match archive, model coefficients, xG provider records or forecast locks changed.
- Phase 1 remains HOLD; Phase 2 remains closed.

## 2024/25 mappings — additional probe

The follow-up bounded probe completed with 18/18 teams and no duplicate IDs/names. Exact mappings:

| OpenLigaDB ID | Exact provider name | Canonical team ID |
|---:|---|---|
| 199 | 1. FC Heidenheim 1846 | team:DEU:fc-heidenheim-1846 |
| 80 | 1. FC Union Berlin | team:DEU:union-berlin |
| 81 | 1. FSV Mainz 05 | team:DEU:mainz-05 |
| 6 | Bayer 04 Leverkusen | team:DEU:bayer-04-leverkusen |
| 7 | Borussia Dortmund | team:DEU:borussia-dortmund |
| 87 | Borussia Mönchengladbach | team:DEU:borussia-monchengladbach |
| 91 | Eintracht Frankfurt | team:DEU:eintracht-frankfurt |
| 95 | FC Augsburg | team:DEU:fc-augsburg |
| 40 | FC Bayern München | team:DEU:fc-bayern-munchen |
| 98 | FC St. Pauli | team:DEU:fc-st-pauli |
| 104 | Holstein Kiel | team:DEU:holstein-kiel |
| 1635 | RB Leipzig | team:DEU:rb-leipzig |
| 112 | SC Freiburg | team:DEU:sc-freiburg |
| 134 | SV Werder Bremen | team:DEU:werder-bremen |
| 175 | TSG Hoffenheim | team:DEU:tsg-hoffenheim |
| 16 | VfB Stuttgart | team:DEU:vfb-stuttgart |
| 129 | VfL Bochum | team:DEU:vfl-bochum-1848 |
| 131 | VfL Wolfsburg | team:DEU:vfl-wolfsburg |

- 2024/25 endpoint: https://api.openligadb.de/getavailableteams/bl1/2024
- Observed at: 2026-12-27T00:52:24.382244Z.
- The provider's exact alias `VfL Bochum` maps to the canonical club ID for `VfL Bochum 1848`; this is an explicit source-scoped alias, not fuzzy matching.
- Final coverage: 54/54 OpenLigaDB team identities (18 per season across 2024/25, 2025/26 and 2026/27).

2024/25 sanitized artifact: https://github.com/ufukblt/Futbol/actions/runs/52034201135/artifacts/17944699795
