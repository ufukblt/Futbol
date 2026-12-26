# Canonical team identity registry (V65)

This directory defines the five competition identifiers and the separate global team, source-alias, and season-membership ledgers.

- `league_registry.csv`: stable competition IDs, independent of team IDs.
- `team_registry.csv`: global canonical team IDs. A team ID must not contain a league ID; promotion/relegation does not change it.
- `team_aliases.csv`: exact source-scoped aliases, with validity dates and evidence provenance.
- `team_membership.csv`: season-scoped competition membership and promotion/relegation history.

The team, alias, and membership ledgers intentionally contain headers only at initial creation. No current-season team list has been populated from unverified cached fixture names. A row is eligible only with an explicit evidence URL and timezone-aware observation timestamp. An empty or ambiguous mapping resolves to `UNVERIFIED`; fuzzy matching is prohibited. Populate these ledgers only from official league/club or independently reconciled competition records. Do not import source payloads or private user workbooks into this public repository.

Run the isolated registry tests with `python -m unittest -v test_team_identity_registry.py`.
