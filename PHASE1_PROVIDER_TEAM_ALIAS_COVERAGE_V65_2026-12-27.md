# Phase 1 — Provider team alias coverage gate (V65)

Date: 2026-12-27 (Europe/Istanbul, UTC+3)  
Status: eligible source aliases integrated; restricted/unverified provider aliases quarantined.

## Integrated, exact and source-scoped

| Source ID | Season coverage | Aliases | Basis |
|---|---|---:|---|
| official:*_2024_25 | 2024/25 | 96 | Official league sources |
| openfootball_scores | 2025/26 | 96 | Pinned CC0 source files |
| official:*_2026_27 | 2026/27 | 96 | Official league sources |
| openligadb_bundesliga_results | 2024/25–2026/27 | 54 | Direct API IDs/names; 18 Bundesliga clubs per season |

Operational registry total: 121 global team IDs, 342 exact aliases and 288 official season memberships. OpenLigaDB numeric IDs are stored in the optional source_team_id field and resolved with exact source/league/validity scope.

## Provider aliases deliberately not imported

| Provider | Why no operational alias rows yet |
|---|---|
| ESPN | Used as a fixture/score cross-check; no explicit data redistribution licence or rights grant has been recorded for publishing provider-derived aliases in the public repository. |
| PitchAPI | Internal research use only pending written clarification; product terms do not clear betting integration and third-party competition rights remain unresolved. |
| XGMind | Provider-specific historical xG namespace must remain separate; upstream rights and alias provenance are not yet verified. |
| 11footy | CC BY-NC 4.0 and personal/non-commercial constraints; no provider alias set is copied into the public operational ledger. |
| BSD | Experimental/quarantined; upstream provenance and private betting-model rights remain pending. |
| OpenFootballBase-Data | 2024/25 comparison extract has 95/96 aliases and misses Bournemouth; publisher attribution includes Wikipedia CC BY-SA 4.0 and Wikidata CC0. Kept separate pending mixed-license review. |

No aliases are borrowed across providers, no fuzzy matching is used, and no missing provider alias is guessed. Where an alias source is not cleared, it remains absent/UNVERIFIED rather than being forced into the canonical resolver.

## Next ordered work

1. Continue the XGMind historical namespace/hash-gap verification, preserving XGMind independently from 11footy.
2. Reconcile OpenPlay mirror and provenance gaps.
3. Verify PitchAPI transfer and historical snapshot integrity without changing its quarantined status.
4. Continue prospective pre-kickoff capture and immutable-lock qualification; historical backfills do not count toward the 100-lock gate.

Phase 1 remains HOLD. Phase 2 remains closed. No 529-match archive, model coefficients or forecast locks changed.
