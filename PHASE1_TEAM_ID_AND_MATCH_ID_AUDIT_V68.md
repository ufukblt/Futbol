# Team and canonical match identity audit — V68
**Status: PARTIALLY_FIXED**

V66 baseline: 121 team IDs, 342 aliases, 288 season memberships, three-season coverage. Repository contains team_identity registry, alias and membership CSVs, SHA256SUMS, and regression tests. PR #64 description records a five-league 2026/27 seed of 96 participants (20/20/18/20/18), 96 official aliases and 96 memberships, plus 14/14 local tests and CI run #2084 success.

That evidence establishes a registry foundation, not complete multi-season/provider coverage. V67/V68 did not independently verify every alias against source records or prove every cross-provider match mapping. ESPN, PitchAPI, XGMind, 11footy and BSD mappings must remain source-scoped. No fuzzy auto-merge or historical identity rewrite is approved.

Open items: full season-by-season roster completeness, promotion/relegation and rename lineage, provider alias uniqueness, canonical match collision scan and evidence-backed provider match crosswalk. Unproven mappings remain UNVERIFIED. No identity files were modified.
