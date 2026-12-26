# Canonical team registry — V1

This directory is a schema/template, not yet a populated five-league registry.

## Identity model

- A club's canonical identity is provider-independent and does not contain a league ID.
- team_id is deterministically generated from a curated country code and persistent canonical_key.
- Keep canonical_key stable across display-name changes and promotion/relegation.
- Competition membership is a separate, season-specific relation.
- Provider IDs and source spellings are aliases/crosswalks, never canonical IDs.
- Resolve only exact provider IDs or explicitly approved aliases. No fuzzy matching.
- A team is verified for a competition-season only when its membership row is VERIFIED and contains evidence.

## Files

- teams.csv: canonical club identities.
- team_aliases.csv: provider-specific IDs and explicit names, optionally scoped to a league.
- team_season_memberships.csv: competition and season membership evidence.

All CSVs start empty intentionally. Do not seed them from fuzzy name matching, current-state rosters applied retrospectively, or provider IDs treated as global identities. Populate only from official season rosters or independently verified competition records. Ambiguous candidates stay UNVERIFIED.

## Validation

Run:

    python canonical_team_registry.py --teams data/team_registry/teams.csv --aliases data/team_registry/team_aliases.csv --memberships data/team_registry/team_season_memberships.csv
    python -m unittest -v test_canonical_team_registry.py

A structural PASS with empty files is not a completed team registry. The V65 closeout gate requires populated and evidence-backed coverage for all five leagues and relevant seasons.
