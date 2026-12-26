# Canonical team identity registry (V65)

This directory stores the five competition identifiers and separate global team, source-alias, and season-membership ledgers.

- `league_registry.csv`: five stable competition IDs, independent of team IDs.
- `team_registry.csv`: 96 global canonical team IDs for the 2026/27 participants. A team ID includes country and club slug, never a league ID; promotion/relegation does not change it.
- `team_aliases.csv`: 96 exact official-list aliases, scoped by source and league.
- `team_membership.csv`: 96 verified 2026/27 season memberships. This is a current-season baseline, not a complete multi-season promotion/relegation history.

## Evidence

All club names and 2026/27 competition memberships were captured from official league pages on 2026-12-27 02:14:50 Europe/Istanbul (UTC+3). The `observed_at_utc` field stores the equivalent UTC timestamp (2026-12-26T23:14:50Z); human-facing reports use Istanbul local time. Source URLs are recorded on each team, alias and membership row. SHA-256 hashes for all three ledgers are recorded in `SHA256SUMS.txt`.

- Premier League: https://www.premierleague.com/en/news/4365156
- LaLiga: https://www.laliga.com/en-NL/laliga-easports/clubs
- Bundesliga: https://www.bundesliga.com/en/bundesliga/clubs
- Serie A: https://en.legaseriea.it/serie-a/statistiche/clubs
- Ligue 1: https://ligue1.com/fr/competitions/ligue1mcdonalds/standings

The official source spelling is preserved as the source alias. Provider-specific ESPN, OpenLigaDB, PitchAPI, XGMind and 11footy aliases are not inferred from display-name similarity; add them only after inspecting the provider's own feed and recording a separate source ID. Historical memberships for earlier seasons remain to be populated from official season evidence.

## Resolution rules

- Missing, conflicting or ambiguous aliases resolve to `UNVERIFIED`.
- Fuzzy matching is prohibited.
- Alias and membership validity dates are enforced when resolving a fixture with its match date.
- Evidence timestamps must be timezone-aware ISO-8601 values.
- Duplicate team IDs and duplicate alias records fail closed.
- A fixture with the same canonical home and away team is rejected.
- No provider payloads, player data, private workbooks or API keys are stored here.

Run the isolated tests with `python -m unittest -v test_team_identity_registry.py`.
