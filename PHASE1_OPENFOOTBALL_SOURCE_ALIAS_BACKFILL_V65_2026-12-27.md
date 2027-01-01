# Phase 1 — OpenFootball source alias backfill (V65)

Date: 2026-12-27 03:31 Istanbul (UTC+3)  
Branch: `v65/autonomous-gap-closure-20261227`  
Status: `OPENFOOTBALL_2025_26_ALIASES_VERIFIED; OTHER_PROVIDER_ALIASES_PENDING`

## Scope

Added 96 exact, source-scoped OpenFootball team aliases for the five completed 2025/26 top-flight seasons. These aliases are bound to the global team IDs and 2025/26 season membership records created in the previous step.

| League | Exact OpenFootball aliases |
|---|---:|
| Premier League | 20 |
| La Liga | 20 |
| Bundesliga | 18 |
| Serie A | 20 |
| Ligue 1 | 18 |
| **Total** | **96** |

## Source pins and evidence

The alias string is taken verbatim from the pinned OpenFootball score file; each alias row stores that file's immutable commit URL as evidence. The corresponding team ID is the manually reviewed, exact crosswalk to the official 2025/26 league membership record. No fuzzy matching is performed.

| League | Pinned repository | Commit |
|---|---|---|
| Premier League | openfootball/england | `6e4993ec11ef5f5951ad0d6406f2c98eafa57c34` |
| La Liga | openfootball/espana | `2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd` |
| Bundesliga | openfootball/deutschland | `c34532ab6950aa0089ef1c736ffdb8c818c3356f` |
| Serie A | openfootball/italy | `a2397b0ffd9cbbb609c77950f9e496de28f4db99` |
| Ligue 1 | openfootball/europe | `63df627f3c87ce71708f016522ea236cf74332c3` |

Official membership cross-checks remain the five official league sources documented in `PHASE1_TEAM_MEMBERSHIP_BACKFILL_V65_2026-12-27.md`.

## Registry state

- Global team IDs: 110.
- Team aliases: 192 (96 official 2026/27 aliases + 96 OpenFootball 2025/26 aliases).
- Season memberships: 192 (96 each for 2025/26 and 2026/27).
- OpenFootball alias validity: 2025-07-01 through 2026-06-30.
- `source_id=openfootball_scores` is deliberately separate from ESPN, OpenLigaDB, PitchAPI, XGMind, 11footy and BSD.
- Added regression coverage proving that the exact alias resolves for OpenFootball and fails closed for a different provider source ID.
- Other provider aliases remain unpopulated until their own provider identifiers/names are observed and independently mapped.

## Limits

This does not make OpenFootball an xG, lineup, injury or odds source. It remains a results-only Form source. No match rows, 529-match archive, xG namespace, model coefficient or forecast lock was changed. Phase 1 remains HOLD; Phase 2 remains closed.
